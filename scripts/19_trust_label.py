"""Trust label per hexagon and period: trust / caution / extrapolated / no data.

Usage:
  .venv/bin/python -I scripts/19_trust_label.py data/processed outputs/fair_test outputs/aoa outputs/trust \
      [data/raw/analyze_boston/extracted/NBHD_wAP19_Land_Tree_Metrics.geojson]

Per 30 m map cell (from outputs/aoa/grid_aoa.parquet):
  1. distance to the nearest training reading (same readings the fair test trained on)
  2. expected skill = fair-test skill at that distance (error removed vs the citywide average),
     from the pooled error-by-distance curve, made monotone with isotonic regression and
     interpolated in log distance
  3. cells outside the area of applicability get expected skill 0 (no cross-validation support)
Per hexagon: mean expected skill over its cells, readings inside, share outside the AOA.
Labels (DRAFT cut-offs, sensitivity reported): trust >= 0.5, caution 0.2-0.5, extrapolated < 0.2;
'no data' for the 37 hexagons outside CAPA's map; 'too small' for slivers with no 30 m cell inside.
The skill curve ignores distance bins with fewer than 1,000 test readings and is clipped to [0, 1].
With the optional neighborhood file, also writes hex_neighborhood.csv: each hexagon takes the City
neighborhood (field Name) that contains its representative point.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.isotonic import IsotonicRegression

PROC, FT, AOA, OUT = (Path(a) for a in sys.argv[1:5])
NBHD = Path(sys.argv[5]) if len(sys.argv) > 5 else None
OUT.mkdir(parents=True, exist_ok=True)
CUTS = {"main": (0.5, 0.2), "strict": (0.6, 0.25), "lenient": (0.4, 0.15)}
PERIODS = ["am", "af", "ev"]
MIN_BIN_N = 1000
# A hexagon with no reading of that period inside is capped at 'caution' (East Boston and Charlestown
# were never driven in any period). The uncapped label is kept as trust_<p>_no_reading_rule.
REQUIRE_READING_FOR_TRUST = True

hx = gpd.read_file(PROC / "hexagons.gpkg")
trav = pd.read_parquet(PROC / "traverse_points.parquet").query("~flag_off_raster & ~flag_case_minority")
grid = pd.read_parquet(AOA / "grid_aoa.parquet")
curve = pd.read_csv(FT / "error_by_distance_pooled.csv")

cells = gpd.GeoDataFrame(grid, geometry=gpd.points_from_xy(grid.x_utm, grid.y_utm), crs=32619)
j = gpd.sjoin(cells[["geometry"]], hx[["grid_id", "geometry"]].to_crs(32619), predicate="within", how="left")
grid["grid_id"] = j.loc[~j.index.duplicated(), "grid_id"].values

skill_fn, report = {}, {}
for p in PERIODS:
    # bins with fewer than MIN_BIN_N test readings (the open-ended >4 km bin) are too thin to calibrate on
    c = curve[(curve.period == p) & (curve.n >= MIN_BIN_N)].sort_values("dist_lo")
    mid = np.log(np.sqrt(np.maximum(c.dist_lo, 10) * c.dist_hi))
    iso = IsotonicRegression(increasing=False).fit(mid, c.skill_rf_vs_mean, sample_weight=c.n)
    knots_x, knots_y = mid.to_numpy(), np.clip(iso.predict(mid), 0, 1)
    skill_fn[p] = (knots_x, knots_y)
    report[p] = {"skill_curve": {f"{np.exp(x):.0f}m": round(float(y), 3) for x, y in zip(knots_x, knots_y)}}

    r = trav[trav.period == p]
    d, _ = cKDTree(r[["x_utm", "y_utm"]].to_numpy()).query(grid[["x_utm", "y_utm"]].to_numpy(), workers=-1)
    grid[f"dist_{p}"] = d
    s = np.interp(np.log(np.maximum(d, 1)), knots_x, knots_y)  # clamps beyond the end knots
    in_aoa = grid[f"in_aoa_{p}"].to_numpy() & np.isfinite(grid[f"di_{p}"].to_numpy())
    grid[f"skill_{p}"] = np.where(in_aoa, s, 0.0)

g = grid.dropna(subset=["grid_id"]).groupby("grid_id")
H = pd.DataFrame({"cells_30m": g.size()})
for p in PERIODS:
    H[f"exp_skill_{p}"] = g[f"skill_{p}"].mean()
    H[f"share_outside_aoa_{p}"] = 1 - g[f"in_aoa_{p}"].mean()
    H[f"dist_median_m_{p}"] = g[f"dist_{p}"].median()
    H[f"share_within_100m_{p}"] = g[f"dist_{p}"].apply(lambda v: float((v <= 100).mean()))
T = hx[["grid_id", "area_ha", "is_small", "in_heat_domain", "heat_af_t_f", "c1924_cc2024_pct",
        "n_readings_am", "n_readings_af", "n_readings_ev"]].merge(H, left_on="grid_id", right_index=True, how="left")


def label(skill, domain, hi, lo):
    out = np.where(skill >= hi, "trust", np.where(skill >= lo, "caution", "extrapolated"))
    out = np.where(domain & np.isnan(skill), "too small", out)  # in CAPA's map but no 30 m cell inside
    return np.where(~domain, "no data", out)


for p in PERIODS:
    for name, (hi, lo) in CUTS.items():
        col = f"trust_{p}" if name == "main" else f"trust_{p}_{name}"
        lab = label(T[f"exp_skill_{p}"].to_numpy(), T.in_heat_domain.to_numpy(), hi, lo)
        if REQUIRE_READING_FOR_TRUST:
            T[f"{col}_no_reading_rule"] = lab
            lab = np.where((lab == "trust") & (T[f"n_readings_{p}"].to_numpy() == 0), "caution", lab)
        T[col] = lab
    report[p]["labels_main"] = T[f"trust_{p}"].value_counts().to_dict()
    report[p]["labels_strict"] = T[f"trust_{p}_strict"].value_counts().to_dict()
    report[p]["labels_lenient"] = T[f"trust_{p}_lenient"].value_counts().to_dict()
    report[p]["changed_vs_main"] = {n: int((T[f"trust_{p}_{n}"] != T[f"trust_{p}"]).sum()) for n in ("strict", "lenient")}
    dom = T.in_heat_domain
    report[p]["capped_by_reading_rule"] = int((T[f"trust_{p}"] != T[f"trust_{p}_no_reading_rule"]).sum())
    report[p]["trust_with_zero_readings"] = int(((T[f"trust_{p}"] == "trust") & (T[f"n_readings_{p}"] == 0)).sum())
    report[p]["extrapolated_with_readings"] = int(((T[f"trust_{p}"] == "extrapolated") & (T[f"n_readings_{p}"] > 0)).sum())
    report[p]["area_ha_by_label"] = T.groupby(f"trust_{p}").area_ha.sum().round(0).to_dict()

T.to_csv(OUT / "hex_trust.csv", index=False)
grid.drop(columns=["capa_row", "capa_col"]).to_parquet(OUT / "grid_trust.parquet", index=False)
(OUT / "trust_report.json").write_text(json.dumps(report, indent=2, default=str))
if NBHD:
    nb = gpd.read_file(NBHD)[["Name", "geometry"]].to_crs(hx.crs)
    pt = hx[["grid_id", "geometry"]].copy()
    pt["geometry"] = hx.geometry.representative_point()
    jn = gpd.sjoin(pt, nb, predicate="within", how="left")
    pt["nbhd"] = jn.loc[~jn.index.duplicated(), "Name"].values
    pt[["grid_id", "nbhd"]].to_csv(OUT / "hex_neighborhood.csv", index=False)
print(json.dumps(report, indent=1, default=str))
