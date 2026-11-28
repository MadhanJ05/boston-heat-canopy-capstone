"""Area of applicability (Meyer & Pebesma, 2021) for the CAPA-style reconstruction, per period.

Usage:
  .venv/bin/python -I scripts/18_aoa.py data/processed/traverse_points.parquet outputs/features \
      outputs/fair_test outputs/aoa

Dissimilarity index (DI): predictors standardised with the training mean and SD, weighted by the
fitted forest's variable importance, then DI = distance to the nearest training reading in that
space / mean pairwise distance among training readings. Weight scaling cancels in the ratio.

Threshold: DI of each training reading to the training readings outside its own cross-validation
fold, using the same 1 km block folds as the fair test (seed 100); the threshold is the upper
boxplot whisker of those values (largest value <= Q3 + 1.5 IQR), as in the CAST package.
250 m and 4 km folds are reported as sensitivity.

Implementation note: the weighted space (150 highly correlated buffer means) is reduced with PCA
keeping 99.5% of its variance before nearest-neighbour search. Euclidean distances are preserved
up to the discarded 0.5%. Importance is impurity-based (sklearn), not permutation-based.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.spatial.distance import pdist
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestRegressor

PTS, FEAT, FT, OUT = (Path(a) for a in sys.argv[1:5])
OUT.mkdir(parents=True, exist_ok=True)
N_FOLDS = 5
FOLD_SIZES = {"250m": 250, "1000m": 1000, "4000m": 4000}
MAIN = "1000m"

P = pd.read_parquet(PTS)
F = pd.read_parquet(FEAT / "point_features.parquet")
G = pd.read_parquet(FEAT / "grid_features.parquet")
fcols = [c for c in F.columns if c not in ("period", "src_row")]
D = P.merge(F, on=["period", "src_row"]).query("~flag_off_raster & ~flag_case_minority").reset_index(drop=True)
g_ok = np.isfinite(G[fcols].to_numpy("float64")).all(axis=1)
oof = pd.read_parquet(FT / "oof_predictions.parquet")


def folds_block(x, y, size, seed):  # identical to scripts/16_fair_test.py
    bx, by = np.floor(x / size).astype(int), np.floor(y / size).astype(int)
    keys, inv = np.unique(np.c_[bx, by], axis=0, return_inverse=True)
    fold_of_block = np.random.default_rng(seed).integers(0, N_FOLDS, len(keys))
    return fold_of_block[inv.ravel()]


def whisker(v):
    q1, q3 = np.quantile(v, [0.25, 0.75])
    return float(v[v <= q3 + 1.5 * (q3 - q1)].max())


report, calib_rows = {}, []
grid_out = G[["capa_row", "capa_col", "x_utm", "y_utm"]].copy()
for period in ["am", "af", "ev"]:
    s = D[D.period == period].reset_index(drop=True)
    X = s[fcols].to_numpy("float64")
    y = s.t_f.to_numpy()
    rf = RandomForestRegressor(n_estimators=300, max_features=int(np.sqrt(len(fcols))), min_samples_leaf=5,
                               n_jobs=-1, random_state=0).fit(X, y)
    w = rf.feature_importances_
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1
    Xw = (X - mu) / sd * w
    pca = PCA(n_components=0.995, svd_solver="full").fit(Xw)
    Zt = pca.transform(Xw)
    Zg = np.full((len(G), pca.n_components_), np.nan)
    Zg[g_ok] = pca.transform((G.loc[g_ok, fcols].to_numpy("float64") - mu) / sd * w)
    rng = np.random.default_rng(0)
    dbar = float(pdist(Zt[rng.choice(len(Zt), min(4000, len(Zt)), replace=False)]).mean())

    thresholds, di_cv = {}, {}
    for name, size in FOLD_SIZES.items():
        fold = folds_block(s.x_utm.to_numpy(), s.y_utm.to_numpy(), size, 100)
        di = np.full(len(s), np.nan)
        for k in range(N_FOLDS):
            te = fold == k
            if te.any() and (~te).any():
                di[te] = cKDTree(Zt[~te]).query(Zt[te], workers=-1)[0] / dbar
        thresholds[name] = whisker(di[np.isfinite(di)])
        di_cv[name] = di

    di_grid = np.full(len(G), np.nan)
    di_grid[g_ok] = cKDTree(Zt).query(Zg[g_ok], workers=-1)[0] / dbar
    grid_out[f"di_{period}"] = di_grid.astype("float32")
    grid_out[f"in_aoa_{period}"] = di_grid <= thresholds[MAIN]

    # calibration: does error rise with DI, beyond what geographic distance explains?
    o = oof[(oof.period == period) & (oof.scheme == f"block_{MAIN}")].set_index("src_row")
    c = pd.DataFrame({"src_row": s.src_row, "di": di_cv[MAIN]}).set_index("src_row").join(o, how="inner")
    c["err2"] = (c.pred_rf - c.y) ** 2
    c["base2"] = (c.y - c.y.mean()) ** 2
    c["di_band"] = pd.cut(c.di, [0, 0.5 * thresholds[MAIN], thresholds[MAIN], 2 * thresholds[MAIN], np.inf],
                          labels=["low", "mid", "near_threshold", "outside_aoa"], include_lowest=True)
    c["dist_band"] = pd.cut(c.dist_to_train_m, [0, 100, 250, 1000, np.inf], labels=["<100m", "100-250m", "250m-1km", ">1km"],
                            include_lowest=True)
    for (db, ib), grp in c.groupby(["dist_band", "di_band"], observed=True):
        calib_rows.append({"period": period, "dist_band": db, "di_band": ib, "n": len(grp),
                           "rmse": float(np.sqrt(grp.err2.mean())),
                           "skill_vs_mean": float(1 - grp.err2.sum() / grp.base2.sum())})
    rho = c[["di", "err2"]].corr(method="spearman").iloc[0, 1]

    report[period] = {
        "n_train": int(len(s)), "pca_components": int(pca.n_components_), "mean_pairwise_dist": round(dbar, 6),
        "thresholds": {k: round(v, 4) for k, v in thresholds.items()},
        "grid_cells": int(g_ok.sum()),
        "grid_share_in_aoa": {k: round(float(np.mean(di_grid[g_ok] <= v)), 4) for k, v in thresholds.items()},
        "spearman_di_vs_sq_error_block1km": round(float(rho), 3),
        "top_features": [f for f, _ in sorted(zip(fcols, w), key=lambda t: -t[1])[:8]],
    }
    print(period, json.dumps(report[period], indent=1), flush=True)

grid_out.to_parquet(OUT / "grid_aoa.parquet", index=False)
cal = pd.DataFrame(calib_rows)
cal.to_csv(OUT / "aoa_calibration.csv", index=False)
(OUT / "aoa_report.json").write_text(json.dumps(report, indent=2))
print(cal.round(3).to_string(index=False))
