"""Recover study areas from point geometry: connected components at several link distances.

Usage:
  .venv/bin/python -I scripts/06_study_area_clusters.py outputs/traverse_residuals.parquet
"""
import sys
import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components
from sklearn.neighbors import radius_neighbors_graph

d = pd.read_parquet(sys.argv[1]).dropna(subset=["res_T"])
for period, sub in d.groupby("period", sort=False):
    xy = sub[["x_utm", "y_utm"]].to_numpy()
    out = []
    for eps in [100, 200, 300, 500, 800]:
        G = radius_neighbors_graph(xy, eps, mode="connectivity", include_self=False)
        n, lab = connected_components(G, directed=False)
        sizes = np.sort(np.bincount(lab))[::-1]
        out.append(f"eps {eps}m: {n} comps, top sizes {sizes[:12].tolist()}")
    print(period, "\n  " + "\n  ".join(out))
