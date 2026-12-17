"""Compare the report's 'Temperature Statistics' table against traverse and raster values.

Usage:
  .venv/bin/python -I scripts/03_report_stats_vs_data.py "All Data_Boston_Heat Watch 2019"
"""
import sys
from pathlib import Path
import geopandas as gpd
import rasterio

DATA = Path(sys.argv[1])
REPORT = {"Morning": (71.8, 82.7, 74.5), "Afternoon": (87.3, 102.2, 90.8), "Evening": (78.7, 91.1, 84.0)}
TRAV = {"Morning": "Boston_am", "Afternoon": "Boston_pm_revised", "Evening": "Boston_ev"}

print(f"{'period':10} {'source':8} {'min':>7} {'max':>7} {'mean':>7}")
for period, (rmin, rmax, rmean) in REPORT.items():
    print(f"{period:10} {'report':8} {rmin:7.2f} {rmax:7.2f} {rmean:7.2f}")
    with rasterio.open(DATA / f"{period}_Area-wide_Temperature_Boston.tif") as r:
        b = r.read(1, masked=True)
        print(f"{'':10} {'raster':8} {b.min():7.2f} {b.max():7.2f} {b.mean():7.2f}")
    g = gpd.read_file(DATA / f"{TRAV[period]}.shp")
    print(f"{'':10} {'measured':8} {g.T_F.min():7.2f} {g.T_F.max():7.2f} {g.T_F.mean():7.2f}")
