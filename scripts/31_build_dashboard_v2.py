"""Build dashboard v2 (people-first plant list, protect list, who each reaches, user-set heat confidence).

Usage:
  .venv/bin/python -I scripts/31_build_dashboard_v2.py data/processed outputs dashboard/template_v2.html \
      outputs/dashboard/boston-canopy-screen-v2.html

One self-contained HTML file: no network requests, no external fonts or libraries, works offline.
Everything shown is computed by earlier scripts (19 trust, 23 screening, 29 people-first, 16 fair test);
the page only re-ranks hexes live from precomputed percentiles and re-labels heat confidence from the
stored expected skill when the user moves the cut-offs.

Plant list = people-first expansion (scripts/29): need = percentile of the weighted heat / low canopy /
impervious score, then score = residents share x residents-per-hectare percentile + (1 - share) x need.
Protect list = v1 protection screen (scripts/23), residents shown but not weighted (user decision,
14 Dec 2026).
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

PROC, OUTS, TEMPLATE, DEST = (Path(a) for a in sys.argv[1:5])
DEST.parent.mkdir(parents=True, exist_ok=True)
GROUPS = ["all", "white", "black", "hispanic", "asian"]

hx = gpd.read_file(PROC / "hexagons.gpkg")
tr = pd.read_csv(OUTS / "trust" / "hex_trust.csv")
sc = pd.read_csv(OUTS / "screening" / "hex_screening.csv")
pf = pd.read_csv(OUTS / "people_first" / "hex_people_first.csv")
res = pd.read_csv(OUTS / "people_first" / "hex_residents_2019.csv")
rep_sc = json.loads((OUTS / "screening" / "screening_report.json").read_text())
rep_pf = json.loads((OUTS / "people_first" / "people_first_report.json").read_text())
ed = pd.read_csv(OUTS / "fair_test" / "error_by_distance_pooled.csv")
cv = pd.read_csv(OUTS / "fair_test" / "cv_summary.csv").query("target == 'measured' & model == 'rf' & period == 'af'")

overlap = (set(hx.columns) & set(tr.columns)) - {"grid_id"}
from_trust = {c for c in overlap if c.startswith(("dist_", "share_"))}
D = hx.drop(columns=sorted(from_trust)).merge(tr.drop(columns=sorted(overlap - from_trust)), on="grid_id") \
      .merge(sc.drop(columns=["area_ha"]), on="grid_id") \
      .merge(pf.drop(columns=["nbhd", "trust_af"]), on="grid_id", how="left") \
      .merge(res[["grid_id"] + GROUPS], on="grid_id", how="left")
D[GROUPS] = D[GROUPS].fillna(0)
assert len(D) == 682

minx, miny, maxx, maxy = D.total_bounds
pad = 800
minx, miny, maxx, maxy = minx - pad, miny - pad, maxx + pad, maxy + pad
W = 1000
s = W / (maxx - minx)
H = int(round((maxy - miny) * s))


def path(geom):
    g = geom.simplify(12)
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    out = []
    for pg in polys:
        if pg.is_empty:
            continue
        pts = [(round((x - minx) * s, 1), round((maxy - y) * s, 1)) for x, y in pg.exterior.coords]
        out.append("M" + "L".join(f"{a} {b}" for a, b in pts) + "Z")
    return "".join(out)


def num(v, nd=2):
    return None if v is None or (isinstance(v, float) and np.isnan(v)) else round(float(v), nd)


rows = []
for _, r in D.iterrows():
    status = "ranked" if r.ranked else ("nodata" if not r.in_heat_domain else ("small" if r.trust_af == "too small" else "half"))
    land = r.c1924_land_ha
    rec = {
        "id": r.grid_id, "d": path(r.geometry), "nb": r.nbhd if isinstance(r.nbhd, str) else None, "st": status,
        "ha": num(r.area_ha, 1), "land": num(land, 1),
        "h": num(r.heat_af_t_f), "cc19": num(r.c1924_cc2019_pct, 1), "cc24": num(r.c1924_cc2024_pct, 1),
        "imp": num(r.lc24_imperv_pct, 1), "og": num(r.lc24_grass_pct + r.lc24_soil_pct, 1),
        "pv": num(r.lc24_road_pct + r.lc24_paved_pct, 1),
        "loss": num(100 * r.c1924_loss_ha / land if land > 0 else np.nan),
        "gain": num(100 * r.c1924_gain_ha / land if land > 0 else np.nan),
        "net": num(r.c1924_change_pp),
        "ts": {"am": r.trust_am, "af": r.trust_af, "ev": r.trust_ev},  # stored labels (main cut-offs)
        "sk": num(r.exp_skill_af, 6), "n": int(r.n_readings_af), "dm": num(r.dist_median_m_af, 0),
        "w100": num(r.share_within_100m_af), "oa": num(r.share_outside_aoa_af),
        "r": [num(r[g], 1) for g in GROUPS],
        "dn": num(r["all"] / land if land > 0 else np.nan, 1),
    }
    if r.ranked:
        rec["p"] = {c: num(r[f"pct_{c}"], 6) for c in ("heat", "low_canopy", "impervious", "loss", "net_decline")}
        rec["p"]["people"] = num(r.pct_people, 6)
        rec["pl"] = {"pa": num(r.expansion_pf_p_a4, 3), "cls": r.expansion_pf_class}
        rec["pr"] = {"pa": num(r.protection_p_a4, 3), "cls": r.protection_class,
                     "r05": int(r.protection_rank_p05), "r95": int(r.protection_rank_p95)}
        rec["ref"] = {"pl": bool(r.expansion_pf_top), "pr": bool(r.protection_top_equal)}  # Python equal-weight sets
    rows.append(rec)

chart = ed[(ed.period == "af") & (ed.dist_hi <= 4000) & (ed.n >= 1000)]
ranked = D[D.ranked == True]  # noqa: E712
meta = {
    "w": W, "h": H, "eligible": rep_sc["eligible"], "k": rep_sc["priority_set_size"],
    "city_canopy_resw": rep_pf["city"]["canopy24_resident_weighted"],
    "open_ground_median_ranked": round(float((ranked.lc24_grass_pct + ranked.lc24_soil_pct).median()), 1),
    "screens": {
        "plant": {"core": rep_pf["expansion"]["alpha_4"]["stable_core_ge_0.9"],
                  "noheat": rep_pf["expansion"]["overlap_of_49"]["without_heat"],
                  "v1_overlap": rep_pf["expansion"]["overlap_of_49"]["with_v1_land_only"],
                  "v1_empty": rep_pf["expansion"]["v1_land_only"]["hexes_under_100_residents"],
                  "acs24": rep_pf["expansion"]["overlap_of_49"]["acs_2020_24"]},
        "protect": {"core": rep_sc["protection"]["alpha_4"]["stable_core_ge_0.9"],
                    "noheat": int(str(rep_sc["protection"]["top_overlap_with_vs_without_heat"]).split()[0]),
                    "eff": rep_sc["protection"]["effective_number_of_criteria"]},
    },
    "chart": [[float(a), float(b), round(float(c), 3), round(float(d), 3), int(n)]
              for a, b, c, d, n in chart[["dist_lo", "dist_hi", "rmse_rf", "rmse_mean", "n"]].to_numpy()],
    "r2": {k: round(float(v), 3) for k, v in cv.set_index("scheme").r2.items()},
}
html = TEMPLATE.read_text().replace("__DATA__", json.dumps({"meta": meta, "hex": rows}, separators=(",", ":")))
assert "http" not in html.replace("http://www.w3.org/2000/svg", ""), "page must not reference the network"
DEST.write_text(html)
print(f"wrote {DEST} ({DEST.stat().st_size / 1024:.0f} KB), {len(rows)} hexes, map {W}x{H}")
print("plant equal-weight set (Python):", int(ranked.expansion_pf_top.sum()), " protect:", int(ranked.protection_top_equal.sum()))
