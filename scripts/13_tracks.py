"""Reconstruct car tracks from second-by-second readings, then test sensor offsets at crossings.

Usage:
  .venv/bin/python -I scripts/13_tracks.py data/processed/traverse_points.parquet outputs/tracks

Linking: seconds are processed in order. Each reading joins the active track whose predicted
position (last position + last velocity * gap) is nearest, within a gate, via an optimal
assignment per second. Gaps up to MAX_GAP s are allowed (stops at lights fall below the speed
filter and drop out). Unmatched readings start a new track.

Offset test, per period, on detrended temperature:
  same-track revisits  (same car, same spot, >= 60 s later): air change only
  cross-track meetings (different cars, same spot):         air change + sensor offset
Offsets are then solved by least squares over cross-track meetings (sum-to-zero), and the
same-spot disagreement is recomputed after removing them.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
MAX_GAP = 180
NEAR_M = 25
MIN_TRACK = 120  # readings; shorter fragments are kept but not used for offsets


def gate(gap):
    return 20 + 12 * gap  # metres; generous for turns and GPS jitter


def link(s):
    s = s.sort_values("sec_of_day_utc").reset_index(drop=True)
    xy = s[["x_utm", "y_utm"]].to_numpy()
    t = s.sec_of_day_utc.to_numpy()
    track = np.full(len(s), -1)
    active = {}  # id -> (last_xy, last_t, velocity)
    nxt = 0
    for sec in np.unique(t):
        idx = np.nonzero(t == sec)[0]
        ids = [k for k, (_, lt, _) in active.items() if 0 < sec - lt <= MAX_GAP]
        if ids:
            pred = np.array([active[k][0] + active[k][2] * (sec - active[k][1]) for k in ids])
            gaps = np.array([sec - active[k][1] for k in ids])
            cost = np.linalg.norm(xy[idx, None, :] - pred[None, :, :], axis=2)
            big = cost > gate(gaps)[None, :]
            cost[big] = 1e9
            r, c = linear_sum_assignment(cost)
            ok = cost[r, c] < 1e9
            matched = dict(zip(idx[r[ok]], [ids[j] for j in c[ok]]))
        else:
            matched = {}
        for i in idx:
            k = matched.get(i)
            if k is None:
                k, nxt = nxt, nxt + 1
                vel = np.zeros(2)
            else:
                lxy, lt, _ = active[k]
                vel = (xy[i] - lxy) / (sec - lt)
            track[i] = k
            active[k] = (xy[i], sec, vel)
        for k in [k for k, (_, lt, _) in active.items() if sec - lt > MAX_GAP]:
            del active[k]
    s["track"] = track
    return s


def near_pairs(s, z):
    xy = s[["x_utm", "y_utm"]].to_numpy()
    t = s.sec_of_day_utc.to_numpy()
    pr = cKDTree(xy).query_pairs(NEAR_M, output_type="ndarray")
    dt = np.abs(t[pr[:, 0]] - t[pr[:, 1]])
    pr = pr[dt >= 60]
    tr = s.track.to_numpy()
    same = tr[pr[:, 0]] == tr[pr[:, 1]]
    return pr, same, z[pr[:, 0]] - z[pr[:, 1]]


def summarize(diff):
    return {"pairs": int(len(diff)), "median_abs_f": round(float(np.median(np.abs(diff))), 3),
            "rms_f": round(float(np.sqrt(np.mean(diff ** 2))), 3)} if len(diff) else {"pairs": 0}


d = pd.read_parquet(SRC).query("~flag_off_raster")
report, track_tables = {}, []
for p in ["am", "af", "ev"]:
    s = link(d[d.period == p])
    t = s.sec_of_day_utc.to_numpy()
    th = (t - t.min()) / 3600
    b1, b0 = np.polyfit(th, s.t_f, 1)
    z = s.t_f.to_numpy() - (b0 + b1 * th)

    # speed units: distance per second between consecutive same-track readings vs the speed field
    s2 = s.sort_values(["track", "sec_of_day_utc"])
    step = s2.groupby("track")[["x_utm", "y_utm", "sec_of_day_utc"]].diff()
    one = step.sec_of_day_utc == 1
    mps = np.hypot(step.x_utm, step.y_utm)[one]
    ratio = (mps / s2.speed[one]).median()

    sizes = s.track.value_counts()
    big = sizes[sizes >= MIN_TRACK].index
    pr, same, diff = near_pairs(s, z)
    tr = s.track.to_numpy()
    both_big = np.isin(tr[pr[:, 0]], big) & np.isin(tr[pr[:, 1]], big)

    # least-squares offsets over cross-track pairs among big tracks, aggregated per track pair
    cross = (~same) & both_big
    a, b_ = tr[pr[cross, 0]], tr[pr[cross, 1]]
    g = pd.DataFrame({"a": a, "b": b_, "d": diff[cross]})
    g[["a", "b", "d"]] = np.where((g.a > g.b).to_numpy()[:, None], np.c_[g.b, g.a, -g.d], g[["a", "b", "d"]])
    agg = g.groupby(["a", "b"]).d.agg(["mean", "size"]).reset_index()
    agg = agg[agg["size"] >= 10]
    tracks_used = sorted(set(agg.a) | set(agg.b))
    col = {k: i for i, k in enumerate(tracks_used)}
    A = np.zeros((len(agg) + 1, len(tracks_used)))
    for r, (ta, tb) in enumerate(zip(agg.a, agg.b)):
        A[r, col[int(ta)]], A[r, col[int(tb)]] = 1, -1
    A[-1, :] = 1  # offsets sum to zero
    w = np.r_[np.sqrt(agg["size"].to_numpy()), 10.0]
    y = np.r_[agg["mean"].to_numpy(), 0.0]
    off, *_ = np.linalg.lstsq(A * w[:, None], y * w, rcond=None)
    offset = pd.Series(off, index=tracks_used)

    z_adj = z - s.track.map(offset).fillna(0).to_numpy()
    _, same2, diff2 = near_pairs(s, z_adj)
    m_cross = (~same2) & both_big

    tt = s.groupby("track").agg(n=("t_f", "size"), start_utc=("utc_hms", "min"), end_utc=("utc_hms", "max"),
                                x=("x_utm", "mean"), y=("y_utm", "mean"),
                                mean_detrended_f=("t_f", lambda v: float(np.mean(z[v.index]))),
                                case_minority=("flag_case_minority", "sum"))
    tt["offset_f"] = offset.reindex(tt.index).round(3)
    tt["period"] = p
    track_tables.append(tt.reset_index())
    s[["period", "src_row", "track"]].to_parquet(OUT / f"track_ids_{p}.parquet", index=False)

    report[p] = {
        "tracks_total": int(sizes.size), "tracks_ge_min": int(len(big)),
        "readings_in_big_tracks_share": round(float(sizes[big].sum() / len(s)), 3),
        "max_simultaneous_tracks": int(s.groupby("sec_of_day_utc").track.nunique().max()),
        "speed_field_ratio_m_per_s_per_unit": round(float(ratio), 4),
        "same_track_revisits": summarize(diff[same]),
        "cross_track_meetings": summarize(diff[(~same) & both_big]),
        "track_pairs_used_for_offsets": int(len(agg)),
        "offsets_f": {"sd": round(float(offset.std()), 3), "min": round(float(offset.min()), 3),
                      "max": round(float(offset.max()), 3), "n_abs_gt_1": int((offset.abs() > 1).sum())},
        "cross_track_after_offsets": summarize(diff2[m_cross]),
        "same_track_after_offsets": summarize(diff2[same2]),
    }
    print(p, json.dumps(report[p], indent=1))

pd.concat(track_tables).to_csv(OUT / "tracks.csv", index=False)
(OUT / "tracks_report.json").write_text(json.dumps(report, indent=2))
