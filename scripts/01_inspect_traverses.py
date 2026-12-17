"""Step 1 inspection: traverse attribute tables, CRS, point counts, rasters.

Usage:
  .venv/bin/python -I scripts/01_inspect_traverses.py "All Data_Boston_Heat Watch 2019"
"""
import sys
from pathlib import Path
import geopandas as gpd
import pandas as pd
import rasterio

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 50)

DATA = Path(sys.argv[1])
REPORT_COUNTS = {"Boston_am": 20185, "Boston_pm_revised": 17129, "Boston_ev": 20270}

for name, reported in REPORT_COUNTS.items():
    gdf = gpd.read_file(DATA / f"{name}.shp")
    print(f"\n===== {name} =====")
    print(f"rows: {len(gdf)}  (report: {reported}, diff {len(gdf) - reported})")
    print(f"crs: {gdf.crs}")
    print(f"geom types: {gdf.geom_type.value_counts().to_dict()}")
    print(f"bounds: {gdf.total_bounds}")
    print("columns:", gdf.columns.tolist())
    print(gdf.drop(columns="geometry").dtypes.to_string())
    print(gdf.head(3).drop(columns="geometry").T.to_string())
    print(gdf.drop(columns="geometry").describe(include="all").T.to_string())

print("\n===== rasters =====")
for tif in sorted(DATA.glob("*.tif")):
    with rasterio.open(tif) as r:
        b = r.read(1, masked=True)
        print(f"{tif.name}: {r.width}x{r.height} res={r.res} crs={r.crs.to_epsg() if r.crs else None} "
              f"dtype={r.dtypes[0]} nodata={r.nodata} min={b.min():.2f} max={b.max():.2f} "
              f"mean={b.mean():.2f} valid={b.count()}")
