"""Sample published rasters at traverse points; residual = measured - modeled.

Usage:
  .venv/bin/python -I scripts/04_sample_residuals.py "All Data_Boston_Heat Watch 2019" outputs
"""
import sys
from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

DATA, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
PERIODS = {"Morning": "Boston_am", "Afternoon": "Boston_pm_revised", "Evening": "Boston_ev"}



def sample(src, xy):
    """Nearest-cell value at each point; NaN where nodata or off-raster."""
    vals = np.array([v[0] for v in src.sample(xy)], dtype="float64")
    vals[(vals == src.nodata) | (vals < -1e30)] = np.nan
    return vals


frames = []
for period, trav in PERIODS.items():
    g = gpd.read_file(DATA / f"{trav}.shp")
    n0 = len(g)
    g = g.loc[~g.drop(columns="geometry").duplicated()].copy()
    with rasterio.open(DATA / f"{period}_Area-wide_Temperature_Boston.tif") as rt, \
         rasterio.open(DATA / f"{period}_Area-wide_HeatIndex_Boston.tif") as rh:
        assert rt.transform == rh.transform and rt.crs == rh.crs
        gp = g.to_crs(rt.crs)
        xy = list(zip(gp.geometry.x, gp.geometry.y))
        g["model_T_F"] = sample(rt, xy)
        g["model_HI_F"] = sample(rh, xy)
        g["x_utm"], g["y_utm"] = gp.geometry.x.values, gp.geometry.y.values
    g["period"] = period
    g["res_T"] = g.T_F - g.model_T_F
    g["res_HI"] = g.HI_F - g.model_HI_F
    ok = g.res_T.notna()
    r = g.loc[ok]
    print(f"\n{period}: rows {n0} -> {len(g)} after exact-dup removal; {(~ok).sum()} points off-raster")
    for lab, res, obs, mod in [("T", r.res_T, r.T_F, r.model_T_F), ("HI", r.res_HI, r.HI_F, r.model_HI_F)]:
        r2 = np.corrcoef(obs, mod)[0, 1] ** 2
        print(f"  {lab}: mean bias {res.mean():+.3f}  MAE {res.abs().mean():.3f}  RMSE {np.sqrt((res**2).mean()):.3f}  "
              f"r2(obs,model) {r2:.3f}  |res|>2F: {(res.abs() > 2).mean():.1%}  obs sd {obs.std():.3f}")
    frames.append(g.drop(columns="geometry"))

allp = pd.concat(frames, ignore_index=True)
allp.to_parquet(OUT / "traverse_residuals.parquet")
print("\nwritten", OUT / "traverse_residuals.parquet", len(allp))
