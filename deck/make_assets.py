"""Images for the midterm deck: title-slide readings map, afternoon trust map, cropped dashboard."""
import sys
from pathlib import Path
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image

ROOT = Path(sys.argv[1]); A = ROOT / "deck" / "assets"
hx = gpd.read_file(ROOT / "data/processed/hexagons.gpkg")[["grid_id", "geometry", "in_heat_domain"]]
hx = hx.merge(pd.read_csv(ROOT / "outputs/trust/hex_trust.csv")[["grid_id", "trust_af"]], on="grid_id")
tr = pd.read_parquet(ROOT / "data/processed/traverse_points.parquet").query("period == 'af' & ~flag_off_raster")
pts = gpd.GeoSeries(gpd.points_from_xy(tr.lon, tr.lat), crs=4326).to_crs(2249)

# 1. dark readings map (title slide): hexagons faint, readings bright
fig, ax = plt.subplots(figsize=(8, 8), dpi=220)
fig.patch.set_facecolor("#15232B"); ax.set_facecolor("#15232B")
hx.plot(ax=ax, facecolor="#1F313B", edgecolor="#2C434F", linewidth=0.5)
ax.scatter(pts.x[::3], pts.y[::3], s=0.35, color="#F08A4B", alpha=0.9, linewidths=0)
ax.set_axis_off(); ax.set_aspect("equal")
fig.savefig(A / "map_readings_dark.png", facecolor=fig.get_facecolor(), bbox_inches="tight", pad_inches=0.05)
plt.close(fig)

# 2. afternoon trust map, light background
COL = {"trust": "#2A78D6", "caution": "#B8C0C6", "extrapolated": "#EB6834", "too small": "#B8C0C6"}
fig, ax = plt.subplots(figsize=(8, 8), dpi=220)
fig.patch.set_facecolor("white")
for lab, c in COL.items():
    sub = hx[hx.trust_af == lab]
    if len(sub): sub.plot(ax=ax, color=c, edgecolor="white", linewidth=0.5)
hx[hx.trust_af == "no data"].plot(ax=ax, facecolor="white", edgecolor="#A9B0B6", hatch="////", linewidth=0.4)
ax.set_axis_off(); ax.set_aspect("equal")
fig.savefig(A / "map_trust_af.png", facecolor="white", bbox_inches="tight", pad_inches=0.05)
plt.close(fig)

# 3. dashboard crop: summary tiles, map and card
im = Image.open(A / "dashboard.png")
im.crop((150, 380, 2740, 2360)).save(A / "dashboard_crop.png", optimize=True)
for f in ("map_readings_dark.png", "map_trust_af.png", "dashboard_crop.png"):
    w, h = Image.open(A / f).size; print(f, w, h, round(w / h, 3))

# 4. light readings map (title slide, light mode): hexagons pale, readings in "measured" blue
fig, ax = plt.subplots(figsize=(8, 8), dpi=220)
fig.patch.set_facecolor("white"); ax.set_facecolor("white")
hx.plot(ax=ax, facecolor="#EEF1F3", edgecolor="#D3DADF", linewidth=0.5)
ax.scatter(pts.x[::3], pts.y[::3], s=0.4, color="#2A78D6", alpha=0.95, linewidths=0)
ax.set_axis_off(); ax.set_aspect("equal")
fig.savefig(A / "map_readings_light.png", facecolor="white", bbox_inches="tight", pad_inches=0.05)
plt.close(fig)
w, h = Image.open(A / "map_readings_light.png").size; print("map_readings_light.png", w, h, round(w / h, 3))
