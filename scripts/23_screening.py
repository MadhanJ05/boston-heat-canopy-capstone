"""Stage 4 screening: two screens (expansion, protection), weight uncertainty, double-counting checks.

Usage:
  .venv/bin/python -I scripts/23_screening.py data/processed outputs/trust outputs/screening

Decisions (user, 26 Oct 2026): two screens instead of one combined score; rank only hexes that are at
least half a full hexagon (493). Criteria are percentile ranks among eligible hexes (1 = highest priority).
  EXPANSION   heat (afternoon temperature, hotter = higher), low_canopy (2024 canopy share, lower =
              higher), impervious (2024 impervious share, higher = higher)
  PROTECTION  loss (gross canopy loss 2019-2024 as a share of land, more = higher), net_decline
              (2019-2024 percentage-point change, more negative = higher), heat
Score = weighted mean of percentiles. Priority set = top 10% of eligible hexes per screen.
Weights: equal (baseline) and 10,000 Dirichlet draws, alpha = 1 (any weighting) and alpha = 4 (near
equal; used for the stable-core classes). An earlier single four-criterion score is recorded in
docs/session_01_findings.md section 18.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

PROC, TR, OUT = (Path(a) for a in sys.argv[1:4])
OUT.mkdir(parents=True, exist_ok=True)
TOP_SHARE, N_DRAWS = 0.10, 10_000
rng = np.random.default_rng(0)

h = pd.read_csv(PROC / "hexagons.csv")
t = pd.read_csv(TR / "hex_trust.csv")[["grid_id", "trust_am", "trust_af", "trust_ev", "exp_skill_af"]]
nb = pd.read_csv(TR / "hex_neighborhood.csv")
h = h.merge(t, on="grid_id").merge(nb, on="grid_id", how="left")
elig = h.in_heat_domain & (h.trust_af != "too small") & (h.full_hex_frac >= 0.5) & (h.c1924_land_ha > 0)
h["ranked"] = elig
E = h[elig].reset_index(drop=True).copy()

RAW = {
    "heat": E.heat_af_t_f,
    "low_canopy": -E.c1924_cc2024_pct,
    "impervious": E.lc24_imperv_pct,
    "loss": 100 * E.c1924_loss_ha / E.c1924_land_ha,
    "net_decline": -E.c1924_change_pp,
}
P = pd.DataFrame(RAW).rank(pct=True)
for c in RAW:
    E[f"pct_{c}"] = P[c]
SCREENS = {"expansion": ["heat", "low_canopy", "impervious"], "protection": ["loss", "net_decline", "heat"]}
k_top = int(round(TOP_SHARE * len(E)))
rep = {"eligible": int(len(E)), "priority_set_size": k_top,
       "not_ranked": {"under half size": int((h.in_heat_domain & (h.trust_af != "too small") & ~elig).sum()),
                      "no data": int((~h.in_heat_domain).sum()), "too small": int((h.trust_af == "too small").sum())}}


def in_top(scores):
    return scores >= np.sort(scores)[-k_top]


for scr, crit in SCREENS.items():
    X = P[crit].to_numpy()
    E[f"{scr}_score_equal"] = X.mean(1)
    E[f"{scr}_rank_equal"] = pd.Series(X.mean(1)).rank(ascending=False, method="min").astype(int)
    E[f"{scr}_top_equal"] = in_top(X.mean(1))
    r = {"criteria": crit}
    for alpha in (1, 4):
        W = rng.dirichlet(np.full(len(crit), alpha), N_DRAWS)
        S = X @ W.T
        inset = S >= np.sort(S, axis=0)[-k_top]
        p = inset.mean(1)
        rank = (-S).argsort(0).argsort(0) + 1
        E[f"{scr}_p_a{alpha}"] = p
        if alpha == 4:
            E[f"{scr}_rank_p05"] = np.percentile(rank, 5, axis=1)
            E[f"{scr}_rank_p95"] = np.percentile(rank, 95, axis=1)
        r[f"alpha_{alpha}"] = {"stable_core_ge_0.9": int((p >= 0.9).sum()), "likely_0.5_0.9": int(((p >= 0.5) & (p < 0.9)).sum()),
                               "contested_0.1_0.5": int(((p >= 0.1) & (p < 0.5)).sum()), "ever": int((p > 0).sum())}
    p4 = E[f"{scr}_p_a4"]
    E[f"{scr}_class"] = np.select([p4 >= 0.9, p4 >= 0.5, p4 >= 0.1], ["stable core", "likely", "contested"], "unlikely")
    lam = np.linalg.eigvalsh(np.corrcoef(X.T))[::-1]
    r["spearman"] = P[crit].corr(method="spearman").round(3).to_dict()
    r["effective_number_of_criteria"] = round(float(lam.sum() ** 2 / (lam ** 2).sum()), 2)
    others = [c for c in crit if c != "heat"]
    r["heat_r2_from_other_criteria"] = round(sm.OLS(P.heat, sm.add_constant(P[others])).fit().rsquared, 3)
    no_heat = in_top(P[others].to_numpy().mean(1))
    r["top_overlap_with_vs_without_heat"] = f"{int((E[f'{scr}_top_equal'] & no_heat).sum())} of {k_top}"
    r["equal_top_by_trust_af"] = E[E[f"{scr}_top_equal"]].trust_af.value_counts().to_dict()
    r["class_by_trust_af"] = pd.crosstab(E[f"{scr}_class"], E.trust_af).to_dict()
    r["equal_top_by_neighbourhood"] = E[E[f"{scr}_top_equal"]].nbhd.value_counts().to_dict()
    rep[scr] = r
both = E.expansion_top_equal & E.protection_top_equal
rep["in_both_equal_top_sets"] = int(both.sum())

cols = ["grid_id"] + [f"pct_{c}" for c in RAW] + [c for c in E.columns if c.startswith(("expansion_", "protection_"))]
out = h[["grid_id", "nbhd", "area_ha", "ranked"]].merge(E[cols], on="grid_id", how="left")
out.to_csv(OUT / "hex_screening.csv", index=False)
(OUT / "screening_report.json").write_text(json.dumps(rep, indent=2, default=str))
print(json.dumps(rep, indent=1, default=str))
for scr in SCREENS:
    print(f"\nTop 10, {scr} (equal weights):")
    print(E.sort_values(f"{scr}_rank_equal").head(10)[["grid_id", "nbhd", "trust_af", f"{scr}_rank_equal", f"{scr}_p_a4",
                                                        f"{scr}_class"]].round(3).to_string(index=False))
