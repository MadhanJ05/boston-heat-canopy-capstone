"""Chart the fair test: accuracy by validation method, and skill by distance to the nearest training reading.

Usage:
  .venv/bin/python -I scripts/17_plot_fair_test.py outputs/fair_test
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

FT = Path(sys.argv[1])
cv = pd.read_csv(FT / "cv_summary.csv").query("target == 'measured' & model == 'rf'")
ed = pd.read_csv(FT / "error_by_distance_pooled.csv")
INK, MUTED, GRID = "#142026", "#56646c", "#e3e8eb"
COL = {"am": "#2a78d6", "af": "#eb6834", "ev": "#1baf7a"}
LAB = {"am": "Morning", "af": "Afternoon", "ev": "Evening"}
CAPA = {"am": 0.98, "af": 0.96, "ev": 0.98}
CAPA_X = {"am": -0.38, "af": -0.28, "ev": -0.18}
SCHEMES = ["random_70_30", "block_250m", "block_500m", "block_1000m", "block_2000m", "block_4000m"]
XT = ["Random\n70:30", "250 m", "500 m", "1 km", "2 km", "4 km"]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.8), constrained_layout=True)
x = np.arange(len(SCHEMES))
for p in ["am", "af", "ev"]:
    r2 = cv[cv.period == p].set_index("scheme").loc[SCHEMES, "r2"].to_numpy()
    a1.plot(x, r2, color=COL[p], lw=2, marker="o", ms=7, mec="white", mew=1.5)
    a1.text(x[-1] + 0.12, r2[-1], f"{LAB[p]} {r2[-1]:.2f}", color=INK, va="center", fontsize=9)
    a1.scatter([CAPA_X[p]], [CAPA[p]], s=60, facecolor="white", edgecolor=COL[p], lw=2, zorder=3)
a1.text(-0.28, 1.005, "CAPA\nreported", ha="center", va="bottom", fontsize=8, color=MUTED)
a1.axvspan(0.5, len(SCHEMES) - 0.5, color=GRID, alpha=0.45, lw=0)
a1.text(3, 0.03, "whole areas hidden (block size)", ha="center", fontsize=8.5, color=MUTED)
a1.set_xticks(x, XT)
a1.set_xlim(-0.6, len(SCHEMES) + 0.6)
a1.set_ylim(0, 1.08)
a1.set_ylabel("Share of temperature variation predicted (R²)", color=MUTED, fontsize=9)
a1.set_title("Same model, two kinds of test", loc="left", fontsize=11, fontweight="bold", color=INK)

for p in ["am", "af", "ev"]:
    g = ed[(ed.period == p) & (ed.dist_hi <= 4000)]
    mid = np.sqrt(np.maximum(g.dist_lo, 10) * g.dist_hi)
    a2.plot(mid, g.skill_rf_vs_mean, color=COL[p], lw=2, marker="o", ms=6, mec="white", mew=1.2, label=LAB[p])
a2.axhline(0, color=INK, lw=1, ls=":")
a2.text(3900, -0.015, "no better than the city average", ha="right", va="top", fontsize=8.5, color=INK)
a2.axvline(250, color=MUTED, lw=1, ls="--")
a2.text(270, 0.98, "Boston area beyond 250 m\nof a 3 pm reading: 66%", ha="left", va="top", fontsize=8.5, color=INK)
a2.set_xscale("log")
a2.set_xticks([15, 25, 50, 100, 250, 500, 1000, 2000, 4000], ["15 m", "25", "50", "100", "250", "500", "1 km", "2", "4 km"])
a2.set_ylim(-0.1, 1.05)
a2.set_xlabel("Distance from the nearest reading the model learned from", color=MUTED, fontsize=9)
a2.set_ylabel("Error removed vs the city average", color=MUTED, fontsize=9)
a2.set_title("Accuracy fades with distance from a driven street", loc="left", fontsize=11, fontweight="bold", color=INK)
a2.legend(frameon=False, fontsize=9, loc="lower left", bbox_to_anchor=(0.0, 0.08))
for ax in (a1, a2):
    ax.grid(True, color=GRID, lw=0.8)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=9)
out = FT / "fair_test.png"
fig.savefig(out, dpi=160)
print("wrote", out)
