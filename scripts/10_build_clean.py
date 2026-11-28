"""Build the clean analysis layer: one traverse table, one hexagon table, distance rasters.

Usage:
  .venv/bin/python -I scripts/10_build_clean.py <heatwatch_dir> <analyze_boston_extracted_dir> <out_dir>

Decisions encoded here (see docs/session_01_findings.md for evidence):
- Periods are am / af / ev (readme's own af = afternoon). Boston_pm_revised is af, 3-4 pm EDT.
- Exact duplicate traverse rows are dropped. Near duplicates are kept.
- 'case' minority rows are flagged, not dropped (decision still open).
- Hex heat == 0 means outside CAPA's model domain -> NaN.
- Sponsor areas are US survey sq ft -> converted to hectares.
- Each canopy package keeps its own 2019 baseline; the two are not interchangeable.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from scipy.spatial import cKDTree

HW, AB, OUT = (Path(a) for a in sys.argv[1:4])
OUT.mkdir(parents=True, exist_ok=True)

SQFT_TO_HA = (1200 / 3937) ** 2 / 1e4  # EPSG:2249 uses the US survey foot
FULL_HEX_HA = 25.0
PERIODS = {  # code: (traverse file, raster prefix, sponsor field stem, local time window)
    "am": ("Boston_am", "Morning", "am", "06:00-07:00 EDT"),
    "af": ("Boston_pm_revised", "Afternoon", "p2", "15:00-16:00 EDT"),
    "ev": ("Boston_ev", "Evening", "ev", "19:00-20:00 EDT"),
}
log = {"periods": {k: {"file": v[0], "raster": v[1], "sponsor_stem": v[2], "window": v[3]} for k, v in PERIODS.items()}}


def read_raster(path):
    with rasterio.open(path) as r:
        band = r.read(1).astype("float64")
        band[band < -1e30] = np.nan
        return band, r.transform, r.crs, r.profile


# ---------------------------------------------------------------- traverse points
city = gpd.read_file(AB / "City19_Land_Tree_Metrics.geojson").to_crs(2249).union_all()
hexes = gpd.read_file(AB / "HEX19_Heat.geojson")[["GRID_ID", "geometry"]].rename(columns={"GRID_ID": "grid_id"})

frames = []
for code, (trav, rprefix, _, _) in PERIODS.items():
    g = gpd.read_file(HW / f"{trav}.shp")
    n_raw = len(g)
    g = g.reset_index(names="src_row")
    attrs = [c for c in g.columns if c not in ("geometry", "src_row")]
    dup = g.duplicated(subset=attrs)
    g = g.loc[~dup].copy()

    t = g.time_n
    ti = t.round().astype(int)
    g["flag_time_nonint"] = (t % 1 != 0)
    g["utc_hms"] = [f"{v // 10000:02d}:{v // 100 % 100:02d}:{v % 100:02d}" for v in ti]
    g["sec_of_day_utc"] = ti // 10000 * 3600 + ti // 100 % 100 * 60 + ti % 100
    major = g["case"].mode().iat[0]
    g["flag_case_minority"] = g["case"] != major

    g2249 = g.to_crs(2249)
    g["x_2249"], g["y_2249"] = g2249.geometry.x.values, g2249.geometry.y.values
    g["in_boston"] = g2249.within(city).values
    j = gpd.sjoin(g2249[["geometry"]], hexes, predicate="within", how="left")
    g["grid_id"] = j.loc[~j.index.duplicated(), "grid_id"].values

    for var, rname in [("t", "Temperature"), ("hi", "HeatIndex")]:
        band, tr, crs, _ = read_raster(HW / f"{rprefix}_Area-wide_{rname}_Boston.tif")
        gu = g.to_crs(crs)
        rows, cols = rasterio.transform.rowcol(tr, gu.geometry.x.values, gu.geometry.y.values)
        rows, cols = np.asarray(rows), np.asarray(cols)
        inside = (rows >= 0) & (rows < band.shape[0]) & (cols >= 0) & (cols < band.shape[1])
        vals = np.full(len(g), np.nan)
        vals[inside] = band[rows[inside], cols[inside]]
        g[f"model_{var}_f"] = vals
        g["x_utm"], g["y_utm"] = gu.geometry.x.values, gu.geometry.y.values
    g["flag_off_raster"] = g.model_t_f.isna()
    g["resid_t_f"] = g.T_F - g.model_t_f
    g["resid_hi_f"] = g.HI_F - g.model_hi_f
    g["period"] = code
    g["src_file"] = trav
    log["periods"][code].update({
        "rows_raw": int(n_raw), "exact_duplicates_dropped": int(dup.sum()), "rows_clean": int(len(g)),
        "case_majority": int(major), "case_minority_rows": int(g.flag_case_minority.sum()),
        "off_raster_rows": int(g.flag_off_raster.sum()), "nonint_time_rows": int(g.flag_time_nonint.sum()),
        "in_boston_share": round(float(g.in_boston.mean()), 4),
    })
    frames.append(pd.DataFrame(g.drop(columns="geometry")))

trav = pd.concat(frames, ignore_index=True).rename(columns={
    "long": "lon", "T_C": "t_c", "RH": "rh", "T_F": "t_f", "HI_F": "hi_f", "HI_C": "hi_c", "time_n": "time_n_raw"})
trav = trav[["period", "src_file", "src_row", "utc_hms", "sec_of_day_utc", "time_n_raw", "lat", "lon",
             "x_2249", "y_2249", "x_utm", "y_utm", "speed", "t_c", "rh", "t_f", "hi_f", "hi_c", "case",
             "model_t_f", "model_hi_f", "resid_t_f", "resid_hi_f", "grid_id", "in_boston",
             "flag_case_minority", "flag_off_raster", "flag_time_nonint"]]
trav.to_parquet(OUT / "traverse_points.parquet", index=False)

# ---------------------------------------------------------------- distance-to-reading rasters
af_band, tr, rcrs, profile = read_raster(HW / "Afternoon_Area-wide_Temperature_Boston.tif")
valid = ~np.isnan(af_band)
rr, cc = np.nonzero(valid)
cx, cy = rasterio.transform.xy(tr, rr, cc)
cells = np.c_[cx, cy]
prof = profile | {"dtype": "float32", "nodata": -9999.0, "count": 1, "compress": "deflate"}
hex_utm = hexes.to_crs(rcrs)
label = rasterize(((geom, i + 1) for i, geom in enumerate(hex_utm.geometry)), out_shape=af_band.shape,
                  transform=tr, fill=0, dtype="int32")
lab_valid = label[rr, cc]

hex_stats = pd.DataFrame({"grid_id": hexes.grid_id})
cells_per_hex = np.bincount(label[valid], minlength=len(hexes) + 1)[1:]
hex_stats["raster_cells"] = cells_per_hex
for code in PERIODS:
    p = trav[(trav.period == code) & ~trav.flag_off_raster]
    d, _ = cKDTree(p[["x_utm", "y_utm"]].to_numpy()).query(cells, workers=-1)
    out = np.full(af_band.shape, -9999.0, dtype="float32")
    out[rr, cc] = d
    with rasterio.open(OUT / f"dist_to_reading_{code}.tif", "w", **prof) as dst:
        dst.write(out, 1)
    df = pd.DataFrame({"lab": lab_valid, "d": d})
    df = df[df.lab > 0].groupby("lab").d
    agg = pd.DataFrame({"mean": df.mean(), "median": df.median(), "p90": df.quantile(0.9), "max": df.max()})
    agg.index = agg.index - 1
    for k in agg:
        hex_stats[f"dist_{k}_m_{code}"] = agg[k].reindex(range(len(hexes))).round(1).values
    hex_stats[f"n_readings_{code}"] = hex_stats.grid_id.map(p.grid_id.value_counts()).fillna(0).astype(int).values
    log["periods"][code]["raster_cells_within_100m_share"] = round(float((d <= 100).mean()), 4)
    log["periods"][code]["raster_cells_median_dist_m"] = round(float(np.median(d)), 1)

# ---------------------------------------------------------------- hexagons
heat = gpd.read_file(AB / "HEX19_Heat.geojson")
l19 = gpd.read_file(AB / "HEX19_Land_Tree_Metrics.geojson").drop(columns="geometry")
l24 = gpd.read_file(AB / "HEX24_Land_Tree_Metrics.geojson").drop(columns="geometry").rename(columns={"Hexagons_2": "GRID_ID"})

hx = heat[["GRID_ID", "geometry"]].rename(columns={"GRID_ID": "grid_id"}).copy()
hx["area_ha"] = hx.area * SQFT_TO_HA
hx["full_hex_frac"] = hx.area_ha / FULL_HEX_HA
hx["is_small"] = hx.full_hex_frac < 0.5
hx["raster_cover_frac"] = (hex_stats.raster_cells.values * 100 / 1e4) / hx.area_ha  # 10 m cells = 0.01 ha

heat_i = heat.set_index("GRID_ID")
for code, (_, _, stem, _) in PERIODS.items():
    for var, suffix in [("t", "T_"), ("hi", "HI")]:
        v = heat_i[f"Mean_{stem}_{suffix}"].reindex(hx.grid_id).to_numpy(dtype="float64")
        hx[f"heat_{code}_{var}_f"] = np.where(v == 0, np.nan, v)
hx["in_heat_domain"] = hx.heat_af_t_f.notna()


def canopy(df, prefix, land_col, y0, y1):
    d = df.set_index("GRID_ID").reindex(hx.grid_id)
    return pd.DataFrame({
        f"{prefix}_land_ha": d[land_col] * SQFT_TO_HA,
        f"{prefix}_tc{y0}_ha": d.TreeCanopy * SQFT_TO_HA,
        f"{prefix}_tc{y1}_ha": d.TreeCano_1 * SQFT_TO_HA,
        f"{prefix}_gain_ha": d.Gain * SQFT_TO_HA,
        f"{prefix}_loss_ha": d.Loss * SQFT_TO_HA,
        f"{prefix}_nochange_ha": d.No_Change * SQFT_TO_HA,
        f"{prefix}_net_ha": d.Change_Are * SQFT_TO_HA,
        f"{prefix}_cc{y0}_pct": d.TreeCano_2,
        f"{prefix}_cc{y1}_pct": d.TreeCano_3,
        f"{prefix}_change_pp": d.Change_P_1,
        f"{prefix}_change_rel_pct": d.Change_Per.where(d.TreeCanopy > 0),
    }).reset_index(drop=True)


def landcover(df, yr):
    d = df.set_index("GRID_ID").reindex(hx.grid_id)
    cols = {"Total_A": "total_ha"}
    out = pd.DataFrame({f"lc{yr}_total_ha": d.Total_A * SQFT_TO_HA})
    for k, name in [("Can", "canopy"), ("Grass", "grass"), ("Soil", "soil"), ("Water", "water"),
                    ("Build", "building"), ("Road", "road"), ("Paved", "paved"), ("Imperv", "imperv")]:
        out[f"lc{yr}_{name}_pct"] = d[f"{k}_P"]
    return out.reset_index(drop=True)


hx = pd.concat([hx.reset_index(drop=True),
                canopy(l19, "c1419", "LandArea", "2014", "2019"),
                canopy(l24, "c1924", "TC_Land_A_", "2019", "2024"),
                landcover(l19, "19"), landcover(l24, "24"),
                hex_stats.drop(columns=["grid_id", "raster_cells"]).reset_index(drop=True)], axis=1)
hx = gpd.GeoDataFrame(hx, geometry="geometry", crs=2249)

# consistency checks recorded in the log
b19, b24 = hx.c1419_tc2019_ha, hx.c1924_tc2019_ha
log["hex"] = {
    "n": int(len(hx)), "in_heat_domain": int(hx.in_heat_domain.sum()), "is_small_lt_half": int(hx.is_small.sum()),
    "partial_raster_cover_lt_95pct_in_domain": int(((hx.raster_cover_frac < 0.95) & hx.in_heat_domain).sum()),
    "no_af_reading_inside_in_domain": int(((hx.n_readings_af == 0) & hx.in_heat_domain).sum()),
    "baseline_2019_abs_diff_ha": {"median": round(float((b19 - b24).abs().median()), 4),
                                  "max": round(float((b19 - b24).abs().max()), 3),
                                  "total_19pkg": round(float(b19.sum()), 1), "total_24pkg": round(float(b24.sum()), 1)},
    "land_area_abs_diff_ha_19_vs_24": {"median": round(float((hx.c1419_land_ha - hx.c1924_land_ha).abs().median()), 4),
                                       "max": round(float((hx.c1419_land_ha - hx.c1924_land_ha).abs().max()), 3)},
    "rel_change_pct_max": {"c1419": round(float(hx.c1419_change_rel_pct.max()), 1),
                           "c1924": round(float(hx.c1924_change_rel_pct.max()), 1)},
}
hx.to_file(OUT / "hexagons.gpkg", layer="hexagons", driver="GPKG")
hx.drop(columns="geometry").to_csv(OUT / "hexagons.csv", index=False)
(OUT / "build_log.json").write_text(json.dumps(log, indent=2))
print(json.dumps(log, indent=2))
print("columns:", len(hx.columns), "| traverse rows:", len(trav))
