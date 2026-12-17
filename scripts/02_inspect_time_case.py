"""Step 2: decode time_n, the case field, simultaneous sensors, duplicates.

Usage:
  .venv/bin/python -I scripts/02_inspect_time_case.py "All Data_Boston_Heat Watch 2019"
"""
import sys
from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd

DATA = Path(sys.argv[1])
for name in ["Boston_am", "Boston_pm_revised", "Boston_ev"]:
    g = gpd.read_file(DATA / f"{name}.shp")
    t = g.time_n.astype(int)
    hh, mm, ss = t // 10000, (t // 100) % 100, t % 100
    print(f"\n===== {name} (n={len(g)}) =====")
    print("non-integer time_n:", (g.time_n % 1 != 0).sum(), "| bad mm/ss:", ((mm > 59) | (ss > 59)).sum())
    print("UTC hours:", hh.value_counts().sort_index().to_dict(), "-> EDT = UTC-4")
    secs = hh * 3600 + mm * 60 + ss
    per_sec = secs.value_counts()
    print("points per second (simultaneous sensors):", per_sec.value_counts().sort_index().to_dict())
    print("distinct seconds:", per_sec.size, "of", secs.max() - secs.min() + 1)
    print("case counts:", g["case"].value_counts().to_dict())
    for c, sub in g.groupby("case"):
        print(f"  case {c}: n={len(sub)} lat {sub.lat.min():.4f}-{sub.lat.max():.4f} "
              f"lon {sub.long.min():.4f}-{sub.long.max():.4f} time {int(sub.time_n.min())}-{int(sub.time_n.max())} "
              f"T_F mean {sub.T_F.mean():.2f}")
    dup_xy = g.duplicated(["lat", "long"]).sum()
    dup_all = g.drop(columns="geometry").duplicated().sum()
    print("duplicate coords:", dup_xy, "| fully duplicate rows:", dup_all)
    print("geometry vs lat/long max offset (deg):",
          np.abs(g.geometry.x - g.long).max(), np.abs(g.geometry.y - g.lat).max())
    # Check T_F derived from T_C, and HI formula consistency
    print("max |T_F - (T_C*1.8+32)|:", np.abs(g.T_F - (g.T_C * 1.8 + 32)).max().round(4))
    print("max |HI_C - (HI_F-32)/1.8|:", np.abs(g.HI_C - (g.HI_F - 32) / 1.8).max().round(4))
    print("T_C decimals:", (np.round(g.T_C * 10) / 10 - g.T_C).abs().max().round(6),
          "| RH decimals:", (np.round(g.RH * 10) / 10 - g.RH).abs().max().round(6))
    print("speed min/max:", g.speed.min(), g.speed.max(), "| HI_F<T_F rows:", (g.HI_F < g.T_F).sum())
