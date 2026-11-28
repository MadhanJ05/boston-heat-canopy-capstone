"""Build the screening dashboard: export per-hexagon data and inject it into dashboard/template.html.

Usage:
  .venv/bin/python -I scripts/24_build_dashboard.py data/processed outputs dashboard/template.html \
      outputs/dashboard/canopy-screen.html

Everything the page shows is computed by earlier scripts; the page only re-ranks hexes live from the
precomputed criterion percentiles when the weights change.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

PROC, OUTS, TEMPLATE, DEST = (Path(a) for a in sys.argv[1:5])
DEST.parent.mkdir(parents=True, exist_ok=True)

hx = gpd.read_file(PROC / "hexagons.gpkg")
tr = pd.read_csv(OUTS / "trust" / "hex_trust.csv")
sc = pd.read_csv(OUTS / "screening" / "hex_screening.csv")
rep = json.loads((OUTS / "screening" / "screening_report.json").read_text())
# distance and coverage measures come from the trust table (what the labels were built on);
# everything else that both tables carry comes from the hexagon layer
overlap = (set(hx.columns) & set(tr.columns)) - {"grid_id"}
from_trust = {c for c in overlap if c.startswith(("dist_", "share_"))}
D = hx.drop(columns=sorted(from_trust)).merge(tr.drop(columns=sorted(overlap - from_trust)), on="grid_id") \
      .merge(sc.drop(columns=["area_ha"]), on="grid_id")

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
    rec = {
        "id": r.grid_id, "d": path(r.geometry), "nb": r.nbhd if isinstance(r.nbhd, str) else None, "st": status,
        "ha": num(r.area_ha, 1), "land": num(r.c1924_land_ha, 1),
        "h": num(r.heat_af_t_f), "ham": num(r.heat_am_t_f), "hev": num(r.heat_ev_t_f),
        "cc19": num(r.c1924_cc2019_pct, 1), "cc24": num(r.c1924_cc2024_pct, 1), "imp": num(r.lc24_imperv_pct, 1),
        "loss": num(100 * r.c1924_loss_ha / r.c1924_land_ha if r.c1924_land_ha > 0 else np.nan),
        "gain": num(100 * r.c1924_gain_ha / r.c1924_land_ha if r.c1924_land_ha > 0 else np.nan),
        "net": num(r.c1924_change_pp),
        "t": {"am": r.trust_am, "af": r.trust_af, "ev": r.trust_ev},
        "sk": num(r.exp_skill_af), "n": int(r.n_readings_af), "dm": num(r.dist_median_m_af, 0),
        "w100": num(r.share_within_100m_af), "oa": num(r.share_outside_aoa_af),
    }
    if r.ranked:
        rec["p"] = {c: num(r[f"pct_{c}"], 4) for c in ("heat", "low_canopy", "impervious", "loss", "net_decline")}
        for scr in ("expansion", "protection"):
            rec[scr[:2]] = {"pa": num(r[f"{scr}_p_a4"], 3), "cls": r[f"{scr}_class"],
                            "r05": int(r[f"{scr}_rank_p05"]), "r95": int(r[f"{scr}_rank_p95"])}
    rows.append(rec)

meta = {
    "w": W, "h": H, "eligible": rep["eligible"], "k": rep["priority_set_size"], "not_ranked": rep["not_ranked"],
    "screens": {k: {"criteria": rep[k]["criteria"], "eff": rep[k]["effective_number_of_criteria"],
                    "core": rep[k]["alpha_4"]["stable_core_ge_0.9"], "noheat": rep[k]["top_overlap_with_vs_without_heat"]}
                for k in ("expansion", "protection")},
    "both": rep["in_both_equal_top_sets"],
}
html = TEMPLATE.read_text().replace("__DATA__", json.dumps({"meta": meta, "hex": rows}, separators=(",", ":")))
DEST.write_text(html)
print(f"wrote {DEST} ({DEST.stat().st_size / 1024:.0f} KB), {len(rows)} hexes, map {W}x{H}")
