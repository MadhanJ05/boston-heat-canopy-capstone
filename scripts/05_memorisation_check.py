"""Is the raster at traverse cells a model prediction or the measurements burned in?

Usage:
  .venv/bin/python -I scripts/05_memorisation_check.py "All Data_Boston_Heat Watch 2019" outputs/traverse_residuals.parquet
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio

DATA = Path(sys.argv[1])
d = pd.read_parquet(sys.argv[2]).dropna(subset=["res_T"])
for period, sub in d.groupby("period", sort=False):
    with rasterio.open(DATA / f"{period}_Area-wide_Temperature_Boston.tif") as r:
        rows, cols = rasterio.transform.rowcol(r.transform, sub.x_utm.values, sub.y_utm.values)
        band = r.read(1)
        valid = band > -1e30
        sub = sub.assign(cell=np.array(rows) * r.width + np.array(cols))
        # Distance from traverse cells: value distribution of untraversed vs traversed cells
        trav_mask = np.zeros(band.shape, bool)
        trav_mask[np.array(rows), np.array(cols)] = True
    exact = (sub.res_T.abs() < 1e-4).mean()
    g = sub.groupby("cell")
    per_cell = g.agg(n=("T_F", "size"), obs_mean=("T_F", "mean"), obs_sd=("T_F", "std"),
                     model=("model_T_F", "first"))
    multi = per_cell[per_cell.n > 1]
    print(f"\n{period}: points {len(sub)}, distinct cells {len(per_cell)}, exact-zero residuals {exact:.1%}")
    print(f"  multi-point cells {len(multi)}: |model - cell mean obs| median {np.median(np.abs(multi.model - multi.obs_mean)):.3f}, "
          f"within-cell obs sd median {multi.obs_sd.median():.3f}")
    print(f"  single-point cells: |res| median {np.median(np.abs(per_cell[per_cell.n == 1].model - per_cell[per_cell.n == 1].obs_mean)):.3f}")
    print(f"  traversed cells: {trav_mask.sum()} of {valid.sum()} valid cells ({trav_mask.sum() / valid.sum():.2%} of raster area)")
    print(f"  residual quantiles: {np.round(sub.res_T.quantile([.01, .05, .5, .95, .99]).values, 3)}")
