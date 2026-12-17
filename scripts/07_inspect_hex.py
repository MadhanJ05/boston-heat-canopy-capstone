"""Inspect sponsor hexagon heat and land/tree files: schema, keys, CRS, zeros.

Usage:
  .venv/bin/python -I scripts/07_inspect_hex.py data/raw/analyze_boston/extracted
"""
import sys
from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 80)
pd.set_option("display.max_rows", 200)
D = Path(sys.argv[1])
for f in ["HEX19_Heat", "HEX19_Land_Tree_Metrics", "HEX24_Land_Tree_Metrics", "CT19_Heat"]:
    g = gpd.read_file(D / f"{f}.geojson")
    print(f"\n===== {f}: {len(g)} rows, crs {g.crs}, geom {g.geom_type.value_counts().to_dict()}")
    print(g.drop(columns="geometry").describe(include="all").T.to_string())
    print("geom area (m2 if projected) min/median/max:", np.round(np.percentile(g.area, [0, 50, 100]), 0))
