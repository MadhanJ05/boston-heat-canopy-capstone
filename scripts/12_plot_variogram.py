"""Plot variograms as 'typical error if you used a reading h metres away' vs the city-average baseline.

Usage:
  .venv/bin/python -I scripts/12_plot_variogram.py outputs/variogram data/processed/traverse_points.parquet
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

VD, SRC = Path(sys.argv[1]), Path(sys.argv[2])
b = pd.read_csv(VD / "variogram_bins.csv")
d = pd.read_parquet(SRC).query("~flag_off_raster & ~flag_case_minority")
TITLES = {"am": "Morning, 6-7 am", "af": "Afternoon, 3-4 pm", "ev": "Evening, 7-8 pm"}
INK, MUTED, GRID = "#142026", "#56646c", "#e3e8eb"
C_MAIN, C_SAME = "#2a78d6", "#eb6834"

fig, axes = plt.subplots(1, 3, figsize=(13, 4.4), sharey=True, constrained_layout=True)
for ax, p in zip(axes, ["am", "af", "ev"]):
    s = d[d.period == p]
    t = s.sec_of_day_utc.to_numpy()
    th = (t - t.min()) / 3600
    b1, b0 = np.polyfit(th, s.t_f, 1)
    sd = (s.t_f - (b0 + b1 * th)).std()
    for variant, color, ls, label in [("A_detrended", C_MAIN, "-", "Readings from a different pass"),
                                      ("C_detrended_keep_samecar", C_SAME, "--", "Incl. same car, 1 s apart")]:
        q = b[(b.period == p) & (b.variant == variant) & (b.pairs >= 200)]
        ax.plot(q.h_mid, q.rms_diff_f, color=color, lw=2, ls=ls, label=label)
    ax.axhline(sd, color=INK, lw=1.2, ls=":")
    ax.text(11, sd - 0.05, f"just use the city average: {sd:.1f}°F", ha="left", va="top", fontsize=8.5, color=INK)
    ax.set_xscale("log")
    ax.set_xlim(10, 6000)
    ax.set_xticks([10, 25, 100, 250, 1000, 2500, 6000])
    ax.set_xticklabels(["10 m", "25", "100", "250", "1 km", "2.5", "6 km"])
    ax.set_title(TITLES[p], loc="left", fontsize=11, color=INK, fontweight="bold")
    ax.grid(True, color=GRID, lw=0.8)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.set_xlabel("Distance between two readings", color=MUTED, fontsize=9)
axes[0].set_ylabel("Typical difference between the two (°F)", color=MUTED, fontsize=9)
axes[0].set_ylim(0, 2.4)
axes[0].legend(loc="upper left", frameon=False, fontsize=8.5)
fig.suptitle("How far does one reading tell you about another spot?  Lower = more informative. Time-of-hour drift removed.",
             x=0.01, ha="left", fontsize=10.5, color=INK)
out = VD / "variogram_rms.png"
fig.savefig(out, dpi=160)
print("wrote", out)
