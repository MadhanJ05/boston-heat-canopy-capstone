"""Do the sponsor hex heat values equal zonal means of the published rasters?
Also: zero-heat hexes, raster coverage, traverse coverage per hex.

Usage:
  .venv/bin/python -I scripts/08_hex_vs_raster.py "All Data_Boston_Heat Watch 2019" data/raw/analyze_boston/extracted outputs/traverse_residuals.parquet
"""
import sys
from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.mask import mask
from scipy.spatial import cKDTree

HW, AB, RES = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
hex_ = gpd.read_file(AB / "HEX19_Heat.geojson")
land = gpd.read_file(AB / "HEX19_Land_Tree_Metrics.geojson")
FIELDS = {"Morning": "Mean_am_T_", "Afternoon": "Mean_p2_T_", "Evening": "Mean_ev_T_"}

zero = hex_[list(FIELDS.values())].eq(0)
print("hexes with heat == 0 per field:", zero.sum().to_dict(), "| all three zero:", zero.all(axis=1).sum(),
      "| any zero:", zero.any(axis=1).sum())

out = hex_[["GRID_ID", *FIELDS.values()]].copy()
with rasterio.open(HW / "Afternoon_Area-wide_Temperature_Boston.tif") as r0:
    hx = hex_.to_crs(r0.crs)
for period, fld in FIELDS.items():
    with rasterio.open(HW / f"{period}_Area-wide_Temperature_Boston.tif") as r:
        means, covers = [], []
        for geom in hx.geometry:
            try:
                arr, _ = mask(r, [geom], crop=True, filled=False)
                a = arr[0]
                valid = (~a.mask) & (a.data > -1e30)
                inside = ~np.ma.getmaskarray(arr[0]) | False
                n_in = np.ma.count(a) if np.ma.is_masked(a) else a.size
                means.append(a.data[valid].mean() if valid.any() else np.nan)
                covers.append(valid.sum())
            except ValueError:
                means.append(np.nan); covers.append(0)
    out[f"zonal_{period}"] = means
    out[f"cells_{period}"] = covers

out["hex_area_m2"] = hx.area.values
out["raster_cover_frac"] = out.cells_Afternoon * 100 / out.hex_area_m2
for period, fld in FIELDS.items():
    nz = out[fld] > 0
    diff = out.loc[nz, fld] - out.loc[nz, f"zonal_{period}"]
    print(f"{period}: nonzero hexes {nz.sum()}, hex - zonal mean: median {diff.median():+.4f}, "
          f"MAE {diff.abs().mean():.4f}, max |d| {diff.abs().max():.4f}, corr {np.corrcoef(out.loc[nz, fld], out.loc[nz, f'zonal_{period}'].fillna(0))[0,1]:.5f}")

z = zero.all(axis=1)
print("\nzero-heat hexes: raster cover frac quantiles", np.round(out.loc[z, "raster_cover_frac"].quantile([0, .5, 1]).values, 3),
      "| non-zero hexes:", np.round(out.loc[~z, "raster_cover_frac"].quantile([0, .05, .5, 1]).values, 3))
lz = land.set_index("GRID_ID").loc[out.GRID_ID[z]]
print("zero-heat hexes: LandArea (sq ft) median", lz.LandArea.median(), "| Water_P median", lz.Water_P.median(),
      "| Can_P median", round(lz.Can_P.median(), 1), "| Shape_Area median", lz.Shape_Area.median())
print("nonzero hexes with partial raster cover (<95%):", ((~z) & (out.raster_cover_frac < 0.95)).sum())

# Traverse coverage per hex (afternoon, the hottest/primary candidate)
res = pd.read_parquet(RES).dropna(subset=["res_T"])
pts = gpd.GeoDataFrame(res, geometry=gpd.points_from_xy(res.x_utm, res.y_utm), crs=hx.crs)
for period in FIELDS:
    p = pts[pts.period == period]
    j = gpd.sjoin(p[["geometry"]], hx[["GRID_ID", "geometry"]], predicate="within")
    out[f"npts_{period}"] = out.GRID_ID.map(j.GRID_ID.value_counts()).fillna(0).astype(int)
    tree = cKDTree(np.c_[p.geometry.x, p.geometry.y])
    c = hx.geometry.representative_point()
    out[f"dist_nearest_{period}_m"] = tree.query(np.c_[c.x, c.y])[0]
for period in FIELDS:
    n = out[f"npts_{period}"]
    print(f"{period}: hexes with 0 traverse points {(n == 0).sum()} of 682 | among nonzero-heat hexes: {((n == 0) & ~z).sum()} "
          f"| dist from hex interior pt to nearest measurement median {out[f'dist_nearest_{period}_m'].median():.0f} m, "
          f"p90 {out[f'dist_nearest_{period}_m'].quantile(.9):.0f} m, max {out[f'dist_nearest_{period}_m'].max():.0f} m")
out.to_csv(Path(RES).parent / "hex_heat_audit.csv", index=False)
print("wrote hex_heat_audit.csv")
