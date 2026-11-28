"""Fair test: a CAPA-style random forest validated with random vs geographic (block) holdouts.

Usage:
  .venv/bin/python -I scripts/16_fair_test.py data/processed/traverse_points.parquet \
      outputs/features/point_features.parquet outputs/fair_test

Model: sklearn RandomForestRegressor, 300 trees, max_features = floor(sqrt(p)) (ranger's default mtry),
min_samples_leaf = 5 (close to ranger's min.node.size = 5 for regression). This is a reconstruction of
CAPA's approach from its own description, not CAPA's model.

Splits (out-of-fold predictions for every reading):
  random_70_30  : 5 repeats, 30% test drawn at random (CAPA's stated method)
  block_<S>m    : square blocks of side S, assigned at random to 5 folds; 2 repeats
Baselines on identical splits: train mean, nearest training reading (1-NN).
Targets: t_f as measured (primary, CAPA-like) and t_f with the within-hour linear time trend removed.
'case' minority rows excluded.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.ensemble import RandomForestRegressor

PTS, FEAT, OUT = (Path(a) for a in sys.argv[1:4])
OUT.mkdir(parents=True, exist_ok=True)
BLOCKS_M = [250, 500, 1000, 2000, 4000]
N_FOLDS, BLOCK_REPEATS, RANDOM_REPEATS = 5, 2, 5
DIST_BINS = [0, 25, 50, 100, 250, 500, 1000, 2000, 4000, 1e9]

P = pd.read_parquet(PTS)
F = pd.read_parquet(FEAT)
fcols = [c for c in F.columns if c not in ("period", "src_row")]
D = P.merge(F, on=["period", "src_row"]).query("~flag_off_raster & ~flag_case_minority").reset_index(drop=True)


def rf():
    return RandomForestRegressor(n_estimators=300, max_features=int(np.sqrt(len(fcols))), min_samples_leaf=5,
                                 n_jobs=-1, random_state=0)


def metrics(y, p):
    sse = ((y - p) ** 2).sum()
    return {"r2": round(float(1 - sse / ((y - y.mean()) ** 2).sum()), 4),
            "r2_pearson": round(float(np.corrcoef(y, p)[0, 1] ** 2), 4) if np.std(p) > 0 else 0.0,
            "rmse": round(float(np.sqrt(sse / len(y))), 4), "mae": round(float(np.abs(y - p).mean()), 4)}


def folds_random(n, seed):
    rng = np.random.default_rng(seed)
    test = np.zeros(n, bool)
    test[rng.permutation(n)[: int(round(0.3 * n))]] = True
    return [test]


def folds_block(x, y, size, seed):
    bx, by = np.floor(x / size).astype(int), np.floor(y / size).astype(int)
    keys, inv = np.unique(np.c_[bx, by], axis=0, return_inverse=True)
    fold_of_block = np.random.default_rng(seed).integers(0, N_FOLDS, len(keys))
    f = fold_of_block[inv.ravel()]
    return [f == k for k in range(N_FOLDS)]


summary, oof_rows, dist_rows = [], [], []
t_start = time.time()
for period in ["am", "af", "ev"]:
    s = D[D.period == period].reset_index(drop=True)
    X = s[fcols].to_numpy("float32")
    xy = s[["x_utm", "y_utm"]].to_numpy()
    t = s.sec_of_day_utc.to_numpy()
    th = (t - t.min()) / 3600
    b1, b0 = np.polyfit(th, s.t_f, 1)
    targets = {"measured": s.t_f.to_numpy(), "detrended": s.t_f.to_numpy() - (b0 + b1 * th)}
    schemes = [("random_70_30", r, folds_random(len(s), r)) for r in range(RANDOM_REPEATS)]
    schemes += [(f"block_{b}m", r, folds_block(xy[:, 0], xy[:, 1], b, 100 + r)) for b in BLOCKS_M for r in range(BLOCK_REPEATS)]
    for tname, y in targets.items():
        for scheme, rep, folds in schemes:
            pred = {"rf": np.full(len(y), np.nan), "nn1": np.full(len(y), np.nan), "mean": np.full(len(y), np.nan)}
            dist = np.full(len(y), np.nan)
            for test in folds:
                if test.sum() == 0 or (~test).sum() == 0:
                    continue
                tr = ~test
                pred["rf"][test] = rf().fit(X[tr], y[tr]).predict(X[test])
                tree = cKDTree(xy[tr])
                dd, nn = tree.query(xy[test])
                pred["nn1"][test] = y[tr][nn]
                pred["mean"][test] = y[tr].mean()
                dist[test] = dd
            m = ~np.isnan(pred["rf"])
            for model, pv in pred.items():
                summary.append({"period": period, "target": tname, "scheme": scheme, "repeat": rep, "model": model,
                                "n_test": int(m.sum()), "median_dist_to_train_m": round(float(np.median(dist[m])), 1),
                                **metrics(y[m], pv[m])})
            bins = pd.cut(dist[m], DIST_BINS, right=False)
            err = pd.DataFrame({"bin": bins, "rf": pred["rf"][m] - y[m], "nn1": pred["nn1"][m] - y[m],
                                "mean": pred["mean"][m] - y[m]})
            g = err.groupby("bin", observed=True)
            for b, grp in g:
                dist_rows.append({"period": period, "target": tname, "scheme": scheme, "repeat": rep,
                                  "dist_lo": b.left, "dist_hi": b.right, "n": len(grp),
                                  **{f"rmse_{k}": float(np.sqrt((grp[k] ** 2).mean())) for k in ("rf", "nn1", "mean")}})
            if tname == "measured" and rep == 0:
                oof_rows.append(pd.DataFrame({"period": period, "src_row": s.src_row, "scheme": scheme,
                                              "y": y, "pred_rf": pred["rf"], "dist_to_train_m": dist}))
            print(f"{period} {tname:9} {scheme:13} r{rep} rf R2 {summary[-3]['r2']:+.3f} nn1 {summary[-2]['r2']:+.3f} "
                  f"| median dist {summary[-3]['median_dist_to_train_m']:7.1f} m | {time.time() - t_start:5.0f}s", flush=True)

S = pd.DataFrame(summary)
S.to_csv(OUT / "cv_summary_all.csv", index=False)
agg = (S.groupby(["period", "target", "scheme", "model"])[["r2", "r2_pearson", "rmse", "mae", "median_dist_to_train_m"]]
       .mean().round(3).reset_index())
agg.to_csv(OUT / "cv_summary.csv", index=False)
pd.DataFrame(dist_rows).to_csv(OUT / "error_by_distance.csv", index=False)
pd.concat(oof_rows).to_parquet(OUT / "oof_predictions.parquet", index=False)
print(agg.to_string())
