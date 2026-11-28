"""Stage 2C: canopy gain and loss per hexagon, percentage points vs relative change.

Usage:
  .venv/bin/python -I scripts/22_canopy_change.py data/processed outputs/canopy_change

Each period is computed inside its own package (c1419 = 2014-2019, c1924 = 2019-2024) because the two
packages carry slightly different 2019 baselines. Percentage-point change = cc_end - cc_start (share of
land area). Relative change = net change / starting canopy area; undefined when the start is 0.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
h = pd.read_csv(PROC / "hexagons.csv")
rep = {}
for pk, (y0, y1) in {"c1419": ("2014", "2019"), "c1924": ("2019", "2024")}.items():
    land, t0, t1 = h[f"{pk}_land_ha"], h[f"{pk}_tc{y0}_ha"], h[f"{pk}_tc{y1}_ha"]
    gain, loss, net = h[f"{pk}_gain_ha"], h[f"{pk}_loss_ha"], h[f"{pk}_net_ha"]
    ok = land > 0
    city_pp = 100 * (t1[ok].sum() / land[ok].sum() - t0[ok].sum() / land[ok].sum())
    pp, rel = h[f"{pk}_change_pp"], h[f"{pk}_change_rel_pct"]
    full = ok & ~h.is_small
    # rank disagreement: hexes in the top 10% of relative gain vs top 10% of pp gain (full-size hexes)
    f = h[full]
    top_rel = set(f.nlargest(int(0.1 * len(f)), f"{pk}_change_rel_pct").grid_id)
    top_pp = set(f.nlargest(int(0.1 * len(f)), f"{pk}_change_pp").grid_id)
    small_base = f[f"{pk}_cc{y0}_pct"] < 5
    rep[pk] = {
        "period": f"{y0}-{y1}",
        "city_canopy_pct": [round(float(100 * t0[ok].sum() / land[ok].sum()), 2), round(float(100 * t1[ok].sum() / land[ok].sum()), 2)],
        "city_change_pp": round(float(city_pp), 2),
        "city_change_rel_pct": round(float(100 * net[ok].sum() / t0[ok].sum()), 2),
        "city_gain_ha": round(float(gain.sum()), 1), "city_loss_ha": round(float(loss.sum()), 1),
        "city_net_ha": round(float(net.sum()), 1),
        "gross_turnover_vs_net": round(float((gain.sum() + loss.sum()) / abs(net.sum())), 1),
        "hexes_net_gain": int((net[ok] > 0).sum()), "hexes_net_loss": int((net[ok] < 0).sum()),
        "pp_quantiles_full_hexes": {q: round(float(pp[full].quantile(q)), 2) for q in (0.05, 0.25, 0.5, 0.75, 0.95)},
        "rel_pct_max": round(float(rel.max()), 1), "rel_pct_undefined_zero_start": int(rel.isna().sum()),
        "top10pct_overlap_rel_vs_pp": f"{len(top_rel & top_pp)} of {len(top_rel)}",
        "top10pct_rel_with_start_under_5pct": int(f[f.grid_id.isin(top_rel)][f"{pk}_cc{y0}_pct"].lt(5).sum()),
        "full_hexes_start_under_5pct": int(small_base.sum()),
    }
    print(pk, json.dumps(rep[pk], indent=1))

cols = ["grid_id", "area_ha", "is_small"] + [c for c in h.columns if c.startswith("c1924_") or c.startswith("c1419_")]
h[cols].to_csv(OUT / "hex_canopy_change.csv", index=False)
(OUT / "canopy_change_report.json").write_text(json.dumps(rep, indent=2))

# worked illustration of the relative-change trap: biggest relative gainers among full-size hexes, 2019-2024
f = h[~h.is_small & (h.c1924_land_ha > 0)]
ill = f.nlargest(5, "c1924_change_rel_pct")[["grid_id", "c1924_cc2019_pct", "c1924_cc2024_pct", "c1924_change_pp",
                                             "c1924_change_rel_pct", "c1924_net_ha"]]
print("\nLargest relative gains, full-size hexes, 2019-2024:\n", ill.round(2).to_string(index=False))
ill2 = f.nlargest(5, "c1924_change_pp")[["grid_id", "c1924_cc2019_pct", "c1924_cc2024_pct", "c1924_change_pp",
                                         "c1924_change_rel_pct", "c1924_net_ha"]]
print("\nLargest percentage-point gains, full-size hexes, 2019-2024:\n", ill2.round(2).to_string(index=False))
ill3 = f.nsmallest(5, "c1924_change_pp")[["grid_id", "c1924_cc2019_pct", "c1924_cc2024_pct", "c1924_change_pp",
                                          "c1924_change_rel_pct", "c1924_net_ha"]]
print("\nLargest percentage-point losses, full-size hexes, 2019-2024:\n", ill3.round(2).to_string(index=False))
