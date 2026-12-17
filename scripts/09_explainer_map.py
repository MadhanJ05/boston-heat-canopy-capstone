"""Build SVG map data for the explainer page: hexagons by afternoon coverage + traverse points.

Usage:
  .venv/bin/python -I scripts/09_explainer_map.py data/raw/analyze_boston/extracted outputs outputs/explainer_map.json
"""
import json
import sys
from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd

AB, OUTDIR, OUTJSON = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
hexes = gpd.read_file(AB / "HEX19_Heat.geojson")[["GRID_ID", "Mean_p2_T_", "geometry"]]
audit = pd.read_csv(OUTDIR / "hex_heat_audit.csv")[["GRID_ID", "npts_Afternoon", "dist_nearest_Afternoon_m"]]
land = gpd.read_file(AB / "HEX19_Land_Tree_Metrics.geojson")[["GRID_ID", "TreeCano_3"]]
h = hexes.merge(audit, on="GRID_ID").merge(land, on="GRID_ID")
h["cov"] = np.where(h.Mean_p2_T_ == 0, "none", np.where(h.npts_Afternoon > 0, "measured", "guessed"))

res = pd.read_parquet(OUTDIR / "traverse_residuals.parquet")
p = res[(res.period == "Afternoon")].dropna(subset=["res_T"])
pts = gpd.GeoSeries(gpd.points_from_xy(p.long, p.lat), crs=4326).to_crs(2249)

minx, miny, maxx, maxy = np.minimum(h.total_bounds[:2], pts.total_bounds[:2]).tolist() + \
    np.maximum(h.total_bounds[2:], pts.total_bounds[2:]).tolist()
pad = 1500
minx, miny, maxx, maxy = minx - pad, miny - pad, maxx + pad, maxy + pad
W = 1000
s = W / (maxx - minx)
H = round((maxy - miny) * s)

def tx(x, y):
    return round((x - minx) * s, 1), round((maxy - y) * s, 1)

def ring_d(coords):
    pts_ = [tx(x, y) for x, y in coords]
    return "M" + "L".join(f"{a} {b}" for a, b in pts_) + "Z"

hex_out = []
for _, r in h.iterrows():
    g = r.geometry.simplify(15)
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    d = "".join(ring_d(pg.exterior.coords) for pg in polys if not pg.is_empty)
    if not d:
        continue
    hex_out.append({"id": r.GRID_ID, "c": r["cov"], "d": d,
                    "t": None if r["cov"] == "none" else round(float(r.Mean_p2_T_), 1),
                    "n": int(r.npts_Afternoon), "km": round(float(r.dist_nearest_Afternoon_m) / 1000, 2),
                    "cc": round(float(r.TreeCano_3), 1)})

xy = np.array([tx(x, y) for x, y in zip(pts.x.values[::2], pts.y.values[::2])])
xy = np.unique(np.round(xy).astype(int), axis=0)
dots = "".join(f"M{a} {b}h0" for a, b in xy)
counts = h["cov"].value_counts().to_dict()
json.dump({"w": W, "h": H, "hex": hex_out, "dots": dots, "counts": counts,
           "npts": int(len(p))}, open(OUTJSON, "w"))
print("W,H", W, H, "| hexes", len(hex_out), counts, "| dots", len(xy), "| json KB", round(OUTJSON.stat().st_size / 1024))
