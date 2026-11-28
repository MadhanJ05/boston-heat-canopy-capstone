"""Build the plain-language explainer page ("Measured or Guessed?") from the project's outputs.

Usage:
  .venv/bin/python -I scripts/25_build_explainer.py data/processed outputs docs/explainer/template.html \
      outputs/explainer/measured-or-guessed.html

Every number on the page is read from an output file here; nothing is typed into the template by hand
except the explanatory text.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask

PROC, OUTS, TEMPLATE, DEST = (Path(a) for a in sys.argv[1:5])
DEST.parent.mkdir(parents=True, exist_ok=True)
AB = PROC.parent / "raw" / "analyze_boston" / "extracted"

# ---- map: hexagons with afternoon coverage and trust label, plus afternoon readings as dots
hexes = gpd.read_file(PROC / "hexagons.gpkg")
trust = pd.read_csv(OUTS / "trust" / "hex_trust.csv")[["grid_id", "trust_af", "exp_skill_af", "dist_median_m_af"]] \
    .rename(columns={"dist_median_m_af": "dist_med_trust_af"})  # avoid clash with the hexagon layer column
nb = pd.read_csv(OUTS / "trust" / "hex_neighborhood.csv")
h = hexes.merge(trust, on="grid_id").merge(nb, on="grid_id", how="left")
h["cov"] = np.where(~h.in_heat_domain, "none", np.where(h.n_readings_af > 0, "measured", "guessed"))
tr = pd.read_parquet(PROC / "traverse_points.parquet").query("period == 'af' & ~flag_off_raster")
pts = gpd.GeoSeries(gpd.points_from_xy(tr.lon, tr.lat), crs=4326).to_crs(2249)
b = np.r_[np.minimum(h.total_bounds[:2], pts.total_bounds[:2]), np.maximum(h.total_bounds[2:], pts.total_bounds[2:])]
pad = 1500
minx, miny, maxx, maxy = b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad
W = 1000
s = W / (maxx - minx)
H = round((maxy - miny) * s)


def tx(x, y):
    return round((x - minx) * s, 1), round((maxy - y) * s, 1)


hex_out = []
for _, r in h.iterrows():
    g = r.geometry.simplify(15)
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    d = "".join("M" + "L".join(f"{a} {c}" for a, c in (tx(x, y) for x, y in pg.exterior.coords)) + "Z"
                for pg in polys if not pg.is_empty)
    if d:
        hex_out.append({"id": r.grid_id, "c": r["cov"], "tr": r.trust_af, "d": d, "nb": r.nbhd if isinstance(r.nbhd, str) else None,
                        "t": None if not r.in_heat_domain else round(float(r.heat_af_t_f), 1), "n": int(r.n_readings_af),
                        "km": None if pd.isna(r.dist_med_trust_af) else round(float(r.dist_med_trust_af) / 1000, 2),
                        "sk": None if pd.isna(r.exp_skill_af) else round(float(r.exp_skill_af), 2),
                        "cc": round(float(r.c1924_cc2024_pct), 1)})
xy = np.unique(np.round(np.array([tx(x, y) for x, y in zip(pts.x.values[::2], pts.y.values[::2])])).astype(int), axis=0)
MAP = {"w": W, "h": H, "hex": hex_out, "dots": "".join(f"M{a} {c}h0" for a, c in xy),
       "counts": h["cov"].value_counts().to_dict(), "trust_counts": h.trust_af.value_counts().to_dict()}

# ---- fair test
cv = pd.read_csv(OUTS / "fair_test" / "cv_summary.csv").query("target == 'measured'")
fair = {p: {sc: {m: round(float(cv[(cv.period == p) & (cv.scheme == sc) & (cv.model == m)].r2.iloc[0]), 2)
                 for m in ("rf", "nn1")} for sc in cv.scheme.unique()} for p in ("am", "af", "ev")}

# ---- accuracy by distance band (afternoon) and share of Boston's area in each band
e = pd.read_csv(OUTS / "fair_test" / "error_by_distance.csv").query("target == 'measured' & period == 'af'")
bands = [(0, 100), (100, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 1e9)]
city = gpd.read_file(AB / "City19_Land_Tree_Metrics.geojson").to_crs(32619)
with rasterio.open(PROC / "dist_to_reading_af.tif") as r:
    dist = r.read(1)
    inb = ~geometry_mask(city.geometry, out_shape=dist.shape, transform=r.transform) & (dist >= 0)
band_rows = []
for lo, hi in bands:
    m = (e.dist_lo >= lo) & (e.dist_hi <= hi)
    sse_rf = (e.rmse_rf[m] ** 2 * e.n[m]).sum()
    sse_mean = (e.rmse_mean[m] ** 2 * e.n[m]).sum()
    band_rows.append({"lo": lo, "hi": None if hi > 1e8 else hi, "skill": round(float(max(0, 1 - sse_rf / sse_mean)), 2),
                      "area": round(float(((dist[inb] >= lo) & (dist[inb] < hi)).mean()), 3)})

# ---- noise, neighbourhoods, circularity, association, canopy change, screening
tracks = json.loads((OUTS / "tracks" / "tracks_report.json").read_text())
noise = {p: round(tracks[p]["same_track_revisits"]["median_abs_f"], 1) for p in ("am", "af", "ev")}
hn = h[h.trust_af.isin(["trust", "caution", "extrapolated"])]
nbh = []
for name, g in hn.groupby("nbhd"):
    a = g.area_ha.sum()
    nbh.append({"nb": name, "extrap": round(float(g.loc[g.trust_af == "extrapolated", "area_ha"].sum() / a), 2),
                "trust": round(float(g.loc[g.trust_af == "trust", "area_ha"].sum() / a), 2),
                "readings": int(g.n_readings_af.sum()), "hexes": int(len(g))})
allp = pd.read_parquet(PROC / "traverse_points.parquet").query("~flag_off_raster").merge(nb, on="grid_id", how="left")
never = sorted(n for n in nb.nbhd.dropna().unique() if n != "Harbor Islands" and (allp.nbhd == n).sum() == 0)
assoc = json.loads((OUTS / "association" / "association_report.json").read_text())
coef = pd.read_csv(OUTS / "association" / "coefficients.csv")


def c(model, term):
    return round(float(coef[(coef.model == model) & (coef.term == term)].coef.iloc[0]), 2)


own = assoc["near_vs_far"]["own_land_cover"]
cc = json.loads((OUTS / "canopy_change" / "canopy_change_report.json").read_text())
cch = pd.read_csv(OUTS / "canopy_change" / "hex_canopy_change.csv").set_index("grid_id")
scr = json.loads((OUTS / "screening" / "screening_report.json").read_text())
STATS = {
    "fair": fair, "bands": band_rows, "noise": noise, "nbh": sorted(nbh, key=lambda d: -d["extrap"]), "never": never,
    "circle": {"near": own["near"]["r2"], "far": own["far"]["r2"], "n": own["near"]["n_hexes"],
               "ci": own["bootstrap_r2_far_minus_near_95ci"]},
    "assoc": {"trees_vs_pave": c("WLS_all_ref_impervious", "canopy"), "grass_vs_pave": c("WLS_all_ref_impervious", "grass"),
              "trees_vs_grass": c("WLS_all_ref_grass", "canopy"), "r2": assoc["wls_all"]["r2"],
              "spatial_trees_vs_pave": assoc["spatial"]["ref_impervious"]["canopy_total_impact_per10pp"],
              "spatial_trees_vs_grass": assoc["spatial"]["total_impacts_ref_grass_per10pp"]["canopy"],
              "moran": assoc["spatial"]["moran_I_resid"]},
    "canopy": {"c1924": cc["c1924"], "c1419": cc["c1419"],
               "af13": {k: round(float(cch.loc["AF-13", f"c1924_{k}"]), 2) for k in ("change_rel_pct", "change_pp", "net_ha")}},
    "screen": {k: {"core": scr[k]["alpha_4"]["stable_core_ge_0.9"], "eff": scr[k]["effective_number_of_criteria"],
                   "trust": scr[k]["equal_top_by_trust_af"], "nb": scr[k]["equal_top_by_neighbourhood"],
                   "noheat": scr[k]["top_overlap_with_vs_without_heat"]} for k in ("expansion", "protection")},
    "screen_meta": {"k": scr["priority_set_size"], "eligible": scr["eligible"], "both": scr["in_both_equal_top_sets"]},
}
html = TEMPLATE.read_text().replace("__MAP_DATA__", json.dumps(MAP, separators=(",", ":"))) \
                           .replace("__STATS__", json.dumps(STATS, separators=(",", ":")))
DEST.write_text(html)
print(f"wrote {DEST} ({DEST.stat().st_size / 1024:.0f} KB)")
print(json.dumps({k: v for k, v in STATS.items() if k in ("bands", "noise", "never", "circle", "assoc", "canopy")}, indent=1))
