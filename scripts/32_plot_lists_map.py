"""Map the three priority lists side by side: plant (land only, October), plant (people-first), protect.

Usage:
  .venv/bin/python -I scripts/32_plot_lists_map.py data/processed outputs outputs/people_first/lists_map.png

Priority hexes are violet (as in the dashboard); hexes with fewer than 100 residents are hatched.
Each panel title gives the residents the list reaches (ACS 2015-2019, home allocation).
"""
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch

PROC, OUTS, DEST = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
hx = gpd.read_file(PROC / "hexagons.gpkg")[["grid_id", "geometry"]]
sc = pd.read_csv(OUTS / "screening" / "hex_screening.csv")[["grid_id", "ranked", "expansion_top_equal", "protection_top_equal"]]
pf = pd.read_csv(OUTS / "people_first" / "hex_people_first.csv")[["grid_id", "expansion_pf_top"]]
res = pd.read_csv(OUTS / "people_first" / "hex_residents_2019.csv")[["grid_id", "all"]]
D = hx.merge(sc, on="grid_id").merge(pf, on="grid_id", how="left").merge(res, on="grid_id", how="left")
D["all"] = D["all"].fillna(0)
D["expansion_pf_top"] = D.expansion_pf_top.fillna(False).astype(bool)
TOTAL = res["all"].sum()

INK, MUTED, BASE, RANKED, VIOLET = "#142026", "#56646c", "#eef1f3", "#dde3e7", "#6a59d4"
panels = [("expansion_top_equal", "Plant, land only (October)"), ("expansion_pf_top", "Plant, people-first (final)"),
          ("protection_top_equal", "Protect (final)")]
fig, axes = plt.subplots(1, 3, figsize=(15, 5.0), constrained_layout=True)
for ax, (col, title) in zip(axes, panels):
    on = D[col] == True  # noqa: E712
    empty = on & (D["all"] < 100)
    D.plot(ax=ax, color=BASE, edgecolor="white", linewidth=0.3)
    D[D.ranked == True].plot(ax=ax, color=RANKED, edgecolor="white", linewidth=0.3)  # noqa: E712
    D[on & ~empty].plot(ax=ax, color=VIOLET, edgecolor=INK, linewidth=0.6)
    if empty.any():
        D[empty].plot(ax=ax, facecolor="white", edgecolor=VIOLET, hatch="////", linewidth=0.8)
    r = D.loc[on, "all"].sum()
    ax.set_title(f"{title}\n{int(r):,} residents, {100 * r / TOTAL:.1f}% of Boston; {int(empty.sum())} near-empty",
                 loc="left", fontsize=11, color=INK, fontweight="bold")
    ax.set_axis_off()
fig.legend(handles=[Patch(facecolor=VIOLET, edgecolor=INK, label="on the list (top 49 of 493)"),
                    Patch(facecolor="white", edgecolor=VIOLET, hatch="////", label="on the list, under 100 residents"),
                    Patch(facecolor=RANKED, label="ranked, not on the list"), Patch(facecolor=BASE, label="not ranked")],
           loc="lower center", ncol=4, frameon=False, fontsize=10, bbox_to_anchor=(0.5, -0.07))
DEST.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(DEST, dpi=160, bbox_inches="tight", facecolor="white")
print("wrote", DEST)
