"""CAPA-style predictors: mean of each Sentinel-2 band within 15 circular buffers, sampled at every reading
and, optionally, at a regular subsample of CAPA's map cells.

Usage:
  .venv/bin/python -I scripts/15_features.py data/raw/sentinel2/s2_l2a_20190727_composite.tif \
      data/processed/traverse_points.parquet outputs/features \
      [--radii 10,20,...] [--grid-ref <CAPA tif> --grid-step 3]

CAPA's report describes "fifteen concentric buffer rings at varying radii across ten spectral bands"
but publishes neither the radii nor ring vs disk. Voelkel & Shandas (2017), which CAPA cites, used
15 distances between 50 m and 1,000 m (exact values not listed in our notes).
ASSUMPTION (main set): disks at roughly log-spaced radii from 10 m to 1.2 km.
Sensitivity set: 50-500 m by 50 m plus 600-1000 m by 100 m (15 radii in the paper's range).
Missing pixels (0.07%) are ignored in each mean.

With --grid-ref, every CAPA cell with a valid value whose row and column are both
(step // 2) mod step is also sampled, i.e. one cell per step x step block (30 m for step 3).
"""
import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from scipy.signal import fftconvolve

MAIN_RADII = [10, 20, 30, 50, 75, 100, 150, 200, 300, 400, 500, 650, 800, 1000, 1200]

ap = argparse.ArgumentParser()
ap.add_argument("s2", type=Path)
ap.add_argument("points", type=Path)
ap.add_argument("out", type=Path)
ap.add_argument("--radii", default=",".join(map(str, MAIN_RADII)))
ap.add_argument("--grid-ref", type=Path)
ap.add_argument("--grid-step", type=int, default=3)
args = ap.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
radii = [int(r) for r in args.radii.split(",")]

pts = pd.read_parquet(args.points).query("~flag_off_raster").reset_index(drop=True)
with rasterio.open(args.s2) as src:
    stack = src.read().astype("float32")
    names = list(src.descriptions)
    s2_tr = src.transform
    res = src.res[0]
assert max(radii) <= 1500, "radius exceeds the 1.5 km margin of the Sentinel-2 composite"


def to_rc(x, y):
    r, c = rasterio.transform.rowcol(s2_tr, x, y)
    r, c = np.asarray(r), np.asarray(c)
    assert (r >= 0).all() and (c >= 0).all() and (r < stack.shape[1]).all() and (c < stack.shape[2]).all()
    return r, c


targets = {"point": to_rc(pts.x_utm.values, pts.y_utm.values)}
if args.grid_ref:
    with rasterio.open(args.grid_ref) as g:
        band = g.read(1)
        gtr = g.transform
    s = args.grid_step
    rr, cc = np.nonzero(band > -1e30)
    keep = (rr % s == s // 2) & (cc % s == s // 2)
    rr, cc = rr[keep], cc[keep]
    gx, gy = rasterio.transform.xy(gtr, rr, cc)
    grid = pd.DataFrame({"capa_row": rr, "capa_col": cc, "x_utm": gx, "y_utm": gy})
    targets["grid"] = to_rc(grid.x_utm.values, grid.y_utm.values)

valid = np.isfinite(stack[0]).astype("float32")
feats = {k: {} for k in targets}
t0 = time.time()
for r_m in radii:
    rp = r_m / res
    k = int(np.ceil(rp))
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    disk = ((xx ** 2 + yy ** 2) <= rp ** 2 + 1e-9).astype("float32")
    den = fftconvolve(valid, disk, mode="same")
    for bi, name in enumerate(names):
        num = fftconvolve(np.nan_to_num(stack[bi]), disk, mode="same")
        for key, (r, c) in targets.items():
            feats[key][f"{name}_r{r_m}"] = (num[r, c] / den[r, c]).astype("float32")
    print(f"radius {r_m:>5} m ({disk.sum():.0f} px) done, {time.time() - t0:.0f}s", flush=True)

F = pd.DataFrame(feats["point"])
F.insert(0, "src_row", pts.src_row.values)
F.insert(0, "period", pts.period.values)
F.to_parquet(args.out / "point_features.parquet", index=False)
print("point features:", F.shape, "| any NaN:", int(F.isna().sum().sum()))
if "grid" in targets:
    G = pd.concat([grid, pd.DataFrame(feats["grid"])], axis=1)
    G.to_parquet(args.out / "grid_features.parquet", index=False)
    print("grid features:", G.shape, "| any NaN:", int(G.isna().sum().sum()))
