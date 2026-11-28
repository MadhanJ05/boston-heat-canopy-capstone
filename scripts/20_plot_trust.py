"""Map the hexagon trust labels for morning, afternoon and evening, side by side.

Usage:
  .venv/bin/python -I scripts/20_plot_trust.py data/processed/hexagons.gpkg outputs/trust
"""
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import pandas as pd

HEX, TR = Path(sys.argv[1]), Path(sys.argv[2])
hx = gpd.read_file(HEX)[["grid_id", "geometry"]].merge(pd.read_csv(TR / "hex_trust.csv"), on="grid_id")
INK, MUTED, SURF = "#142026", "#56646c", "#ffffff"
FILL = {"trust": "#2a78d6", "caution": "#c9ced3", "extrapolated": "#eb6834", "no data": SURF, "too small": "#c9ced3"}
TITLE = {"am": "Morning, 6-7 am", "af": "Afternoon, 3-4 pm (primary)", "ev": "Evening, 7-8 pm"}

fig, axes = plt.subplots(1, 3, figsize=(15, 6.2), constrained_layout=True)
for ax, p in zip(axes, ["am", "af", "ev"]):
    col = f"trust_{p}"
    for lab, color in FILL.items():
        sub = hx[hx[col] == lab]
        if sub.empty:
            continue
        hatch = "////" if lab == "no data" else None
        sub.plot(ax=ax, color=color, edgecolor=SURF if lab != "no data" else "#a9b0b6", linewidth=0.4, hatch=hatch)
    n = hx[col].value_counts()
    ax.set_title(TITLE[p], loc="left", fontsize=11.5, fontweight="bold", color=INK)
    ax.text(0.0, -0.02, f"trust {n.get('trust', 0)} · caution {n.get('caution', 0)} · extrapolated {n.get('extrapolated', 0)}",
            transform=ax.transAxes, fontsize=9.5, color=INK, va="top")
    ax.set_axis_off()
    if p == "af":
        for gid, dx, dy in [("L-11", -2600, 1800), ("AE-7", 1800, 1800)]:
            c = hx.loc[hx.grid_id == gid].geometry.iloc[0].representative_point()
            ax.annotate(gid, (c.x, c.y), (c.x + dx * 3.28, c.y + dy * 3.28), fontsize=9, color=INK,
                        arrowprops=dict(arrowstyle="-", color=INK, lw=0.8), ha="center")
handles = [Patch(facecolor=FILL["trust"], label="Trust: model removes at least half the error of the city average"),
           Patch(facecolor=FILL["caution"], label="Caution: removes 20-50%"),
           Patch(facecolor=FILL["extrapolated"], label="Extrapolated: removes under 20%"),
           Patch(facecolor=SURF, edgecolor="#a9b0b6", hatch="////", label="No data: outside CAPA's map")]
fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=9.5, bbox_to_anchor=(0.5, -0.07))
fig.suptitle("How much can each hexagon's heat value be trusted?  Expected skill from the fair test, by distance to the nearest reading and land-cover familiarity",
             x=0.01, ha="left", fontsize=11, color=INK)
out = TR / "trust_map.png"
fig.savefig(out, dpi=150, bbox_inches="tight")
print("wrote", out)
