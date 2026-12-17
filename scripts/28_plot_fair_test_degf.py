"""Chart the fair test for planners: accuracy by validation method, and the 3 pm map's typical error
in °F by distance to the nearest training reading, against simply using the city average.

Usage:
  .venv/bin/python -I scripts/28_plot_fair_test_degf.py outputs/fair_test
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
a1.set_title("Tested on unseen areas, the 3 pm model is much weaker", loc="left", fontsize=11, fontweight="bold", color=INK)

# Afternoon only, in °F. Bins with fewer than 1,000 readings are left out, as in the trust label.
g = ed[(ed.period == "af") & (ed.dist_hi <= 4000) & (ed.n >= 1000)]
mid = np.sqrt(np.maximum(g.dist_lo, 10) * g.dist_hi)
a2.fill_between(mid, g.rmse_rf, g.rmse_mean, color=COL["af"], alpha=0.12, lw=0)
a2.plot(mid, g.rmse_mean, color=INK, lw=1.6, ls="--", marker="o", ms=5, mec="white", mew=1.2)
a2.plot(mid, g.rmse_rf, color=COL["af"], lw=2.2, marker="o", ms=6, mec="white", mew=1.2)
a2.text(mid.iloc[0] * 1.08, g.rmse_rf.iloc[0] - 0.09, "3 pm heat map", color=COL["af"], fontsize=9, fontweight="bold", va="top")
a2.text(mid.iloc[0] * 1.08, g.rmse_mean.iloc[0] + 0.05, "one citywide number", color=INK, fontsize=9, va="bottom")
a2.axvline(250, color=MUTED, lw=1, ls=":")
a2.text(270, 0.12, "66% of the mapped area is\nmore than 250 m from a 3 pm reading", ha="left", va="bottom", fontsize=8.5, color=INK)
a2.set_xscale("log")
a2.set_xticks([15, 25, 50, 100, 250, 500, 1000, 2000, 4000], ["15 m", "25", "50", "100", "250", "500", "1 km", "2", "4 km"])
a2.set_ylim(0, 2.0)
a2.set_xlabel("Distance from the nearest reading the model learned from", color=MUTED, fontsize=9)
a2.set_ylabel("Typical error at 3 pm (°F, root mean square)", color=MUTED, fontsize=9)
a2.set_title("Past about 250 m, the map is barely better than one number", loc="left", fontsize=11, fontweight="bold", color=INK)
for ax in (a1, a2):
    ax.grid(True, color=GRID, lw=0.8)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=9)
out = FT / "fair_test_degf.png"
fig.savefig(out, dpi=160)
print("wrote", out)
print(g[["dist_lo", "dist_hi", "n", "rmse_rf", "rmse_mean"]].round(2).to_string(index=False))
