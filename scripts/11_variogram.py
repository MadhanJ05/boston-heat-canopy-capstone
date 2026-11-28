"""Empirical variograms of measured traverse temperature, per period.

Usage:
  .venv/bin/python -I scripts/11_variogram.py data/processed/traverse_points.parquet outputs/variogram

Plain meaning: for readings a distance h apart, gamma(h) = half the mean squared difference.
sqrt(2 * gamma(h)) is the typical error if you used a reading to stand in for a spot h metres away.
When gamma(h) levels off (the sill), a reading tells you nothing more than the citywide spread does.

Handling:
- Time drift within each hour is removed two ways and compared:
  A) 'detrended': linear trend of t_f on time removed, all pairs used
  B) 'same_time': raw t_f, only pairs taken within 10 minutes of each other
- Pairs less than 60 s apart are excluded in both, to drop same-car consecutive readings
  (shared sensor, shared lag). Variant C keeps them, to show their effect.
- 'case' minority rows are excluded (sensitivity: included, variant D).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

EDGES = np.r_[np.arange(0, 500, 25), np.arange(500, 1500, 50), np.arange(1500, 6001, 250)].astype("float64")
MID = (EDGES[:-1] + EDGES[1:]) / 2
CHUNK = 800


def variogram(x, y, z, t, min_dt=60, max_dt=None):
    """Binned semivariance over all pairs i<j, chunked to keep memory flat."""
    n = len(z)
    sum_sq = np.zeros(len(MID))
    cnt = np.zeros(len(MID))
    for a in range(0, n, CHUNK):
        b = min(a + CHUNK, n)
        dx = x[a:b, None] - x[None, a:]
        dy = y[a:b, None] - y[None, a:]
        h = np.sqrt(dx * dx + dy * dy)
        dz2 = (z[a:b, None] - z[None, a:]) ** 2
        dt = np.abs(t[a:b, None] - t[None, a:])
        keep = np.triu(np.ones((b - a, n - a), dtype=bool), k=1) & (h < EDGES[-1])
        if min_dt:
            keep &= dt >= min_dt
        if max_dt is not None:
            keep &= dt <= max_dt
        idx = np.digitize(h[keep], EDGES) - 1
        sum_sq += np.bincount(idx, weights=dz2[keep], minlength=len(MID))[: len(MID)]
        cnt += np.bincount(idx, minlength=len(MID))[: len(MID)]
    with np.errstate(invalid="ignore", divide="ignore"):
        gamma = sum_sq / (2 * cnt)
    return gamma, cnt


def expo(h, nugget, psill, a):
    return nugget + psill * (1 - np.exp(-h / a))


def fit(gamma, cnt):
    ok = (cnt >= 200) & np.isfinite(gamma)
    p0 = [max(gamma[ok][:3].mean(), 1e-4), max(gamma[ok][-5:].mean() - gamma[ok][:3].mean(), 1e-3), 300]
    (nug, ps, a), _ = curve_fit(expo, MID[ok], gamma[ok], p0=p0, sigma=1 / np.sqrt(cnt[ok]),
                                bounds=([0, 0, 1], [10, 10, 20000]), maxfev=20000)
    sill = nug + ps
    # distance where the fitted curve reaches a given share of the way from nugget to sill
    reach = {f"d{int(q * 100)}_m": round(float(-a * np.log(1 - q)), 0) for q in (0.5, 0.95)}
    return {"nugget": round(float(nug), 4), "partial_sill": round(float(ps), 4), "sill": round(float(sill), 4),
            "range_param_m": round(float(a), 1), "nugget_share": round(float(nug / sill), 3), **reach}


d = pd.read_parquet(SRC).query("~flag_off_raster")
results, tables = {}, []
for p, g in d.groupby("period", sort=False):
    g_all = g
    g = g[~g.flag_case_minority]
    x, y, t = (g[c].to_numpy("float64") for c in ("x_utm", "y_utm", "sec_of_day_utc"))
    tz = (t - t.min()) / 3600
    slope, icpt = np.polyfit(tz, g.t_f, 1)
    z_det = g.t_f.to_numpy() - (icpt + slope * tz)
    z_raw = g.t_f.to_numpy("float64")
    variants = {
        "A_detrended": variogram(x, y, z_det, t),
        "B_same_time_10min": variogram(x, y, z_raw, t, max_dt=600),
        "C_detrended_keep_samecar": variogram(x, y, z_det, t, min_dt=0),
    }
    ga = g_all
    xa, ya, ta = (ga[c].to_numpy("float64") for c in ("x_utm", "y_utm", "sec_of_day_utc"))
    tza = (ta - ta.min()) / 3600
    s2, i2 = np.polyfit(tza, ga.t_f, 1)
    variants["D_detrended_incl_case"] = variogram(xa, ya, ga.t_f.to_numpy() - (i2 + s2 * tza), ta)

    results[p] = {"n": int(len(g)), "time_slope_f_per_h": round(float(slope), 3),
                  "var_raw": round(float(z_raw.var()), 4), "var_detrended": round(float(z_det.var()), 4)}
    for name, (gamma, cnt) in variants.items():
        try:
            results[p][name] = fit(gamma, cnt)
        except RuntimeError as e:
            results[p][name] = {"fit_error": str(e)}
        tables.append(pd.DataFrame({"period": p, "variant": name, "h_lo": EDGES[:-1], "h_hi": EDGES[1:],
                                    "h_mid": MID, "gamma": gamma, "pairs": cnt,
                                    "rms_diff_f": np.sqrt(2 * gamma)}))
    print(p, json.dumps(results[p], indent=1))

pd.concat(tables).to_csv(OUT / "variogram_bins.csv", index=False)
(OUT / "variogram_fits.json").write_text(json.dumps(results, indent=2))
