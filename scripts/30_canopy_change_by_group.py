"""Canopy change 2019-2024 where each group lives, with a leave-one-neighbourhood-out check.

Usage:
  .venv/bin/python -I scripts/30_canopy_change_by_group.py data/processed outputs outputs/canopy_by_group

Findings section 19 reported that Black residents are the only group whose resident-weighted canopy fell
from 2019 to 2024 (-0.29 pp, 30 m cells, building allocation). That check was still open. Here:
  change_g = sum_h residents_g,h * (canopy 2024_h - canopy 2019_h) / sum_h residents_g,h
over hexagons, for two resident allocations:
  home      residents in Residential / Mixed Use buildings (outputs/people_first/hex_residents_2019.csv)
  building  residents in all buildings (outputs/equity/hex_acs.csv, as in section 19)
then repeated with each neighbourhood left out in turn. Canopy values are the City's per-hexagon
2019-2024 package figures. Land-cover classification error is not modeled. Descriptive only.
"""
import json
import sys
from pathlib import Path

import pandas as pd

PROC, OUTS, OUT = (Path(a) for a in sys.argv[1:4])
OUT.mkdir(parents=True, exist_ok=True)
GROUPS = ["all", "white", "black", "hispanic", "asian"]

h = pd.read_csv(PROC / "hexagons.csv")[["grid_id", "c1924_cc2019_pct", "c1924_cc2024_pct"]]
h["chg"] = h.c1924_cc2024_pct - h.c1924_cc2019_pct
nb = pd.read_csv(OUTS / "trust" / "hex_neighborhood.csv")
home = pd.read_csv(OUTS / "people_first" / "hex_residents_2019.csv")[["grid_id"] + GROUPS]
acs = pd.read_csv(OUTS / "equity" / "hex_acs.csv")
bldg = pd.DataFrame({"grid_id": acs.grid_id, "all": acs.pop_2019})
for g in GROUPS[1:]:
    bldg[g] = acs.pop_2019 * acs[f"pct_{g}_2019"].fillna(0) / 100

rep, rows = {}, []
for name, pop in {"home": home, "building": bldg}.items():
    D = h.merge(nb, on="grid_id", how="left").merge(pop, on="grid_id").dropna(subset=["chg"])
    D["nbhd"] = D.nbhd.fillna("(none)")

    def change(d):
        return {g: float((d[g] * d.chg).sum() / d[g].sum()) for g in GROUPS}

    full = change(D)
    lono = {n: change(D[D.nbhd != n]) for n in sorted(D.nbhd.unique())}
    r = {"change_pp": {g: round(v, 3) for g, v in full.items()}, "lono": {}}
    for g in GROUPS:
        vals = {n: v[g] for n, v in lono.items()}
        gap = {n: v[g] - v["white"] for n, v in lono.items()}
        lo, hi = min(vals, key=vals.get), max(vals, key=vals.get)
        glo, ghi = min(gap, key=gap.get), max(gap, key=gap.get)
        r["lono"][g] = {"min": [lo, round(vals[lo], 3)], "max": [hi, round(vals[hi], 3)],
                        "gap_vs_white_min": [glo, round(gap[glo], 3)], "gap_vs_white_max": [ghi, round(gap[ghi], 3)],
                        "sign_always_negative": bool(max(vals.values()) < 0)}
        rows += [{"allocation": name, "left_out": n, "group": g, "change_pp": round(v[g], 4)} for n, v in lono.items()]
    # where the Black-weighted decline comes from: each neighbourhood's share of the weighted sum
    w = D.assign(contrib=D.black * D.chg).groupby("nbhd").agg(black=("black", "sum"), contrib=("contrib", "sum"))
    w["pp_contribution"] = w.contrib / D.black.sum()
    w["mean_change_pp_black_weighted"] = w.contrib / w.black
    r["black_by_neighbourhood"] = w.sort_values("pp_contribution").round(3)[["black", "mean_change_pp_black_weighted", "pp_contribution"]] \
        .head(8).to_dict("index")
    rep[name] = r

pd.DataFrame(rows).to_csv(OUT / "canopy_change_lono.csv", index=False)
(OUT / "canopy_change_by_group.json").write_text(json.dumps(rep, indent=1))
for name, r in rep.items():
    print(f"\n== {name} allocation: change 2019-2024, pp")
    print("  ", r["change_pp"])
    for g in GROUPS:
        L = r["lono"][g]
        print(f"   {g:9s} LONO {L['min']} .. {L['max']}   gap vs white {L['gap_vs_white_min']} .. {L['gap_vs_white_max']}")
    print("   Black-weighted decline by neighbourhood (largest negative contributions):")
    for n, v in r["black_by_neighbourhood"].items():
        print(f"     {n:22s} black {v['black']:>8.0f}  mean {v['mean_change_pp_black_weighted']:+.2f} pp  contribution {v['pp_contribution']:+.3f} pp")
