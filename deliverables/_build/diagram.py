"""Methodology flow diagram for the proposal documents.

Usage: .venv/bin/python -I deliverables/_build/diagram.py <out.png>
"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

out = sys.argv[1]
fig, ax = plt.subplots(figsize=(13, 7.6), dpi=200)
ax.set_xlim(0, 132)
ax.set_ylim(0, 74)
ax.axis("off")

INK = "#1f2a30"
MUTED = "#5b6870"
BLUE = "#2a78d6"     # measured
ORANGE = "#eb6834"   # satellite predictors
GREEN = "#1d7a3e"    # canopy and land cover
GREY = "#8a949a"     # context
PURPLE = "#6b4fbb"   # outputs


def box(x, y, w, h, title, body, color, dashed=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.2",
                                linewidth=1.6, edgecolor=color, facecolor="#ffffff",
                                linestyle="--" if dashed else "-"))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.9), w, 0.9, boxstyle="square,pad=0",
                                linewidth=0, facecolor=color))
    ax.text(x + 1.2, y + h - 2.6, title, fontsize=9.2, fontweight="bold", color=INK, va="top")
    ax.text(x + 1.2, y + h - 5.6, body, fontsize=7.7, color=MUTED, va="top", linespacing=1.35)


def arrow(x1, y1, x2, y2, style="-|>"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=12,
                                 linewidth=1.3, color=INK, shrinkA=2, shrinkB=2))


def stage(x, label):
    ax.text(x, 72.5, label, fontsize=8.5, color=MUTED, fontweight="bold", ha="left", va="center")


stage(1, "1  DATA SOURCES")
stage(35, "2  PROVENANCE & AUDIT")
stage(66, "3  ANALYSIS")
stage(102, "4  OUTPUTS")

box(1, 55, 30, 15, "City canopy & heat table",
    "Analyze Boston, 682 hexagons\nCanopy, gain/loss, land cover\n2019 & 2024; heat July 2019\n(heat = modeled)", GREEN)
box(1, 37.5, 30, 15, "Heat Watch readings",
    "NOAA / OSF archive\n~57,000 car readings, 29-30 Jul 2019\n+ CAPA's six modeled heat maps", BLUE)
box(1, 20, 30, 15, "Sentinel-2 imagery",
    "ESA, via Earth Search (AWS)\n27 Jul 2019, 10 bands, 10 m\nPredictors for the rebuilt model", ORANGE)
box(1, 2.5, 30, 15, "ACS 5-year estimates",
    "U.S. Census Bureau, by tract\nIncome, age, race/ethnicity\nContext layer only", GREY, dashed=True)

box(35, 20, 27, 50, "Provenance & data audit",
    "Checksums, versions, licences\n\nKeys, joins, units, CRS\n(EPSG 2249 / 32619 / 4326)\n\n"
    "Data dictionary vs files:\n- 'all-day' heat field is 3-4 pm\n- areas in sq ft, not acres\n- 0 deg F = no data (37 hexes)\n\n"
    "Slivers (184 hexes < half size)\nDuplicate readings removed\n\nOutput: clean, documented\nanalysis layer", INK)

box(66, 51, 32, 19, "A. Association model (brief)",
    "Afternoon temperature ~ canopy\n+ land cover (reference class)\nOLS -> Moran's I on residuals\n-> spatial lag (LM tests)\n"
    "Area-weighted, geographic splits\nRe-fit within trusted hexagons", GREEN)
box(66, 27.5, 32, 21, "B. Fair test of the heat map",
    "Rebuild CAPA-style random forest\nValidate two ways:\n  random 70:30 (CAPA's test)\n  spatial blocks 250 m to 4 km\n"
    "Baselines: nearest reading, city mean\nOutput: error vs distance curve", BLUE)
box(66, 6, 32, 19, "C. Canopy change",
    "2019 -> 2024 gain and loss\nPercentage points vs relative %\nOne baseline per package\n(2019 was reprocessed)", GREEN)

box(102, 41, 29, 29, "Trust label per hexagon",
    "Distance to nearest reading\n(calibrated by test B)\n+ readings inside the hexagon\n+ land-cover dissimilarity\n  (area of applicability)\n\n"
    "-> Trust / Caution / Extrapolated", PURPLE)
box(102, 6, 29, 31, "Screening dashboard",
    "Two screens, top 10% each:\n  expansion: heat, low canopy,\n    impervious\n  protection: canopy loss,\n    net decline, heat\n"
    "Weights varied (Dirichlet)\n-> chance of being a priority\nCard: score + trust + why\nACS overlay for context", PURPLE)

for y in (62.5, 45, 27.5):
    arrow(31.4, y, 34.6, y)
arrow(31.4, 10, 34.6, 22)
arrow(62.4, 60.5, 65.6, 60.5)
arrow(62.4, 38, 65.6, 38)
arrow(62.4, 22, 65.6, 15.5)
arrow(98.4, 38, 101.6, 50)
arrow(98.4, 64, 101.6, 64, "<|-|>")
arrow(116.5, 40.6, 116.5, 37.4)
arrow(98.4, 15.5, 101.6, 15.5)

fig.savefig(out, bbox_inches="tight", facecolor="white")
print("wrote", out)
