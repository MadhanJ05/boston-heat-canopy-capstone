"""Stage 2A: association of afternoon heat with canopy and land cover across hexagons.

Usage:
  .venv/bin/python -I scripts/21_association.py data/processed outputs/trust outputs/association

Outcome: sponsor afternoon temperature (heat_af_t_f = Mean_p2_T_, deg F), designated primary in advance.
Predictors: 2019 land-cover shares in points per 10 percentage points; grass/shrub is the reference class
(main) because the seven shares sum to 100; impervious-reference version as sensitivity.
Sample: hexes inside CAPA's map, not 'too small', total area > 0.

1. OLS weighted by area (WLS, all hexes) with HC1 errors.
2. Spatial diagnostics on hexes >= 50% of a full hexagon (spatial ML estimators take no regression
   weights, so slivers are excluded instead): Moran's I of OLS residuals, LM / robust LM tests,
   KNN-6 row-standardised weights. One spatial model chosen by the robust LM tests (Anselin's rule).
3. Geographic validation: 5-fold block CV (2 km and 4 km blocks) vs random 5-fold, out-of-sample R^2.
4. Refit by trust label (all / trust + caution / trust / extrapolated).
5. Circularity check on hexes with >= 50 afternoon readings: the same regression with three outcomes
   (a) measured readings averaged per hex (time drift removed), (b) CAPA's raster at those same reading
   locations, (c) the published whole-hex value. (b) -> (c) is what the model adds off the driven streets.
Everything is reported as association only.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import statsmodels.api as sm
from esda.moran import Moran
from libpysal.weights import KNN
import spreg
from statsmodels.stats.outliers_influence import variance_inflation_factor

PROC, TR, OUT = (Path(a) for a in sys.argv[1:4])
OUT.mkdir(parents=True, exist_ok=True)
CLASSES = ["canopy", "grass", "soil", "water", "building", "road", "paved"]
REF_MAIN = "grass"
rng = np.random.default_rng(0)

hx = gpd.read_file(PROC / "hexagons.gpkg")
tr = pd.read_csv(TR / "hex_trust.csv")[["grid_id", "trust_af", "exp_skill_af"]]
hx = hx.merge(tr, on="grid_id")
S = hx[hx.in_heat_domain & (hx.trust_af != "too small") & (hx.lc19_total_ha > 0)].reset_index(drop=True)
S["geometry"] = S.geometry.representative_point()


def design(df, ref):
    X = pd.DataFrame({c: df[f"lc19_{c}_pct"] / 10 for c in CLASSES if c != ref})
    return X


def wls(df, ref=REF_MAIN, y="heat_af_t_f", weight=True):
    X = sm.add_constant(design(df, ref))
    w = df.lc19_total_ha if weight else np.ones(len(df))
    return sm.WLS(df[y], X, weights=w).fit(cov_type="HC1")


def coef_table(fit, label):
    ci = fit.conf_int()
    return pd.DataFrame({"model": label, "term": fit.params.index, "coef": fit.params.values,
                         "se": fit.bse.values, "p": fit.pvalues.values, "ci_lo": ci[0].values, "ci_hi": ci[1].values})


rep, tables = {"n_sample": int(len(S))}, []

# 1. WLS, main and impervious-reference sensitivity -------------------------------------------------
m1 = wls(S)
tables.append(coef_table(m1, "WLS_all_ref_grass"))
rep["wls_all"] = {"n": int(m1.nobs), "r2": round(m1.rsquared, 3), "canopy_per10pp": round(m1.params["canopy"], 3)}
Xv = design(S, REF_MAIN)
rep["vif"] = {c: round(variance_inflation_factor(sm.add_constant(Xv).values, i + 1), 2) for i, c in enumerate(Xv.columns)}
S["imperv10"] = S.lc19_imperv_pct / 10
alt = sm.WLS(S.heat_af_t_f, sm.add_constant(pd.DataFrame({c: S[f"lc19_{c}_pct"] / 10 for c in ["canopy", "grass", "soil", "water"]})),
             weights=S.lc19_total_ha).fit(cov_type="HC1")
tables.append(coef_table(alt, "WLS_all_ref_impervious"))
rep["wls_all_ref_impervious"] = {"r2": round(alt.rsquared, 3), "canopy_per10pp": round(alt.params["canopy"], 3)}

# 2. spatial diagnostics and model ------------------------------------------------------------------
F = S[S.full_hex_frac >= 0.5].reset_index(drop=True)
w = KNN.from_dataframe(F, k=6)
w.transform = "r"
yF = F[["heat_af_t_f"]].to_numpy()
XF = design(F, REF_MAIN)
ols = spreg.OLS(yF, XF.to_numpy(), w=w, spat_diag=True, moran=True, name_y="heat_af", name_x=list(XF.columns))
diag = {"n": int(ols.n), "r2": round(float(ols.r2), 3), "moran_I_resid": round(float(ols.moran_res[0]), 3),
        "moran_p": float(ols.moran_res[2]),
        "LM_error": [round(float(v), 3) for v in ols.lm_error], "LM_lag": [round(float(v), 3) for v in ols.lm_lag],
        "robust_LM_error": [round(float(v), 3) for v in ols.rlm_error], "robust_LM_lag": [round(float(v), 3) for v in ols.rlm_lag]}
choose = "error" if ols.rlm_error[0] >= ols.rlm_lag[0] else "lag"
diag["chosen"] = choose
if choose == "error":
    sp = spreg.ML_Error(yF, XF.to_numpy(), w=w, name_y="heat_af", name_x=list(XF.columns))
    diag["lambda"] = round(float(sp.lam), 3)
    names = ["const"] + list(XF.columns) + ["lambda"]
else:
    sp = spreg.ML_Lag(yF, XF.to_numpy(), w=w, name_y="heat_af", name_x=list(XF.columns))
    diag["rho"] = round(float(sp.rho), 3)
    names = ["const"] + list(XF.columns) + ["rho"]
z = np.array(sp.z_stat)
tables.append(pd.DataFrame({"model": f"ML_{choose}_fullhex", "term": names, "coef": sp.betas.ravel(),
                            "se": sp.std_err, "p": z[:, 1], "ci_lo": sp.betas.ravel() - 1.96 * sp.std_err,
                            "ci_hi": sp.betas.ravel() + 1.96 * sp.std_err}))
resid_sp = sp.e_filtered if choose == "error" else sp.u
mi_sp = Moran(np.asarray(resid_sp).ravel(), w)
diag["moran_I_resid_spatial"] = round(float(mi_sp.I), 3)
diag["moran_p_resid_spatial"] = float(mi_sp.p_sim)
diag["canopy_per10pp_ols_fullhex"] = round(float(ols.betas[XF.columns.get_loc("canopy") + 1, 0]), 3)
diag["canopy_per10pp_spatial"] = round(float(sp.betas[XF.columns.get_loc("canopy") + 1, 0]), 3)
if choose == "lag":
    diag["canopy_total_impact_per10pp"] = round(diag["canopy_per10pp_spatial"] / (1 - sp.rho), 3)
tables.append(coef_table(sm.OLS(F.heat_af_t_f, sm.add_constant(XF)).fit(cov_type="HC1"), "OLS_fullhex"))
# same spatial model with impervious surface as the reference class (canopy vs pavement)
XI = pd.DataFrame({c: F[f"lc19_{c}_pct"] / 10 for c in ["canopy", "grass", "soil", "water"]})
spI = (spreg.ML_Lag if choose == "lag" else spreg.ML_Error)(yF, XI.to_numpy(), w=w, name_y="heat_af", name_x=list(XI.columns))
par = float(spI.rho if choose == "lag" else spI.lam)
bI = spI.betas.ravel()
zI = np.array(spI.z_stat)
tables.append(pd.DataFrame({"model": f"ML_{choose}_fullhex_ref_impervious", "term": ["const"] + list(XI.columns) + [choose],
                            "coef": bI, "se": spI.std_err, "p": zI[:, 1], "ci_lo": bI - 1.96 * spI.std_err,
                            "ci_hi": bI + 1.96 * spI.std_err}))
diag["ref_impervious"] = {"param": round(par, 3), "canopy_direct_per10pp": round(float(bI[1]), 3)}
if choose == "lag":
    diag["ref_impervious"]["canopy_total_impact_per10pp"] = round(float(bI[1]) / (1 - par), 3)
    diag["total_impacts_ref_grass_per10pp"] = {c: round(float(sp.betas[i + 1, 0]) / (1 - float(sp.rho)), 3)
                                               for i, c in enumerate(XF.columns)}
rep["spatial"] = diag

# 3. geographic validation of the hexagon model -----------------------------------------------------
x, y = S.geometry.x.to_numpy() * 0.3048006, S.geometry.y.to_numpy() * 0.3048006  # ft -> m


def cv_r2(folds):
    pred = np.full(len(S), np.nan)
    for k in np.unique(folds):
        te = folds == k
        f = wls(S[~te])
        pred[te] = f.predict(sm.add_constant(design(S[te], REF_MAIN), has_constant="add"))
    wts = S.lc19_total_ha.to_numpy()
    yy = S.heat_af_t_f.to_numpy()
    return float(1 - (wts * (yy - pred) ** 2).sum() / (wts * (yy - np.average(yy, weights=wts)) ** 2).sum())


cv = {}
for rep_i in range(5):
    cv.setdefault("random_5fold", []).append(cv_r2(rng.integers(0, 5, len(S))))
    for size in (2000, 4000):
        bx, by = np.floor(x / size).astype(int), np.floor(y / size).astype(int)
        _, inv = np.unique(np.c_[bx, by], axis=0, return_inverse=True)
        f = np.random.default_rng(200 + rep_i).integers(0, 5, inv.max() + 1)[inv.ravel()]
        cv.setdefault(f"block_{size}m", []).append(cv_r2(f))
rep["cv_r2_weighted"] = {k: round(float(np.mean(v)), 3) for k, v in cv.items()}
rep["cv_r2_in_sample"] = round(m1.rsquared, 3)

# 4. refit by trust group ---------------------------------------------------------------------------
groups = {"all": S, "trust_or_caution": S[S.trust_af.isin(["trust", "caution"])], "trust": S[S.trust_af == "trust"],
          "caution": S[S.trust_af == "caution"], "extrapolated": S[S.trust_af == "extrapolated"]}
rep["by_trust"] = {}
for g, d in groups.items():
    f = wls(d)
    tables.append(coef_table(f, f"WLS_{g}"))
    ci = f.conf_int().loc["canopy"]
    rep["by_trust"][g] = {"n": int(f.nobs), "r2": round(f.rsquared, 3), "canopy_per10pp": round(f.params["canopy"], 3),
                          "canopy_ci": [round(ci[0], 3), round(ci[1], 3)], "heat_sd": round(float(d.heat_af_t_f.std()), 3)}

# 5. circularity check ------------------------------------------------------------------------------
P = pd.read_parquet(PROC / "traverse_points.parquet").query("period == 'af' & ~flag_off_raster & ~flag_case_minority")
th = (P.sec_of_day_utc - P.sec_of_day_utc.min()) / 3600
b1, b0 = np.polyfit(th, P.t_f, 1)
P = P.assign(t_det=P.t_f - (b0 + b1 * th) + P.t_f.mean())
agg = P.groupby("grid_id").agg(n=("t_det", "size"), measured=("t_det", "mean"), raster_at_readings=("model_t_f", "mean"))
C = S.merge(agg, left_on="grid_id", right_index=True)
C = C[C.n >= 50].reset_index(drop=True)
outs = {"a_measured_at_readings": "measured", "b_capa_raster_at_readings": "raster_at_readings", "c_published_whole_hex": "heat_af_t_f"}
circ = {"n_hexes": int(len(C)), "readings": int(C.n.sum())}
fits = {}
for lab, col in outs.items():
    f = sm.OLS(C[col], sm.add_constant(design(C, REF_MAIN))).fit(cov_type="HC1")
    fits[lab] = f
    tables.append(coef_table(f, f"circ_{lab}"))
    circ[lab] = {"r2": round(f.rsquared, 3), "canopy_per10pp": round(f.params["canopy"], 3),
                 "canopy_ci": [round(v, 3) for v in f.conf_int().loc["canopy"]], "outcome_sd": round(float(C[col].std()), 3)}
# hex bootstrap of the canopy coefficient differences (iid over hexes; spatial dependence makes this optimistic)
diffs = {"c_minus_a": [], "c_minus_b": [], "b_minus_a": []}
for _ in range(2000):
    i = rng.integers(0, len(C), len(C))
    d = C.iloc[i]
    X = sm.add_constant(design(d, REF_MAIN))
    bc = {lab: np.linalg.lstsq(X.to_numpy(), d[col].to_numpy(), rcond=None)[0][X.columns.get_loc("canopy")] for lab, col in outs.items()}
    diffs["c_minus_a"].append(bc["c_published_whole_hex"] - bc["a_measured_at_readings"])
    diffs["c_minus_b"].append(bc["c_published_whole_hex"] - bc["b_capa_raster_at_readings"])
    diffs["b_minus_a"].append(bc["b_capa_raster_at_readings"] - bc["a_measured_at_readings"])
circ["bootstrap_canopy_diff_95ci"] = {k: [round(float(np.quantile(v, q)), 3) for q in (0.025, 0.5, 0.975)] for k, v in diffs.items()}
circ["corr_measured_vs_published"] = round(float(np.corrcoef(C.measured, C.heat_af_t_f)[0, 1]), 3)
circ["corr_measured_vs_raster_at_readings"] = round(float(np.corrcoef(C.measured, C.raster_at_readings)[0, 1]), 3)
rep["circularity"] = circ

# 6. inside CAPA's own map: on the driven streets vs away from them, within the same hexes ------------
# Both are averages of many model cells, so pass-to-pass noise does not differ between them.
import rasterio  # noqa: E402

g_aoa = pd.read_parquet(TR.parent / "aoa" / "grid_aoa.parquet")[["capa_row", "capa_col"]]
g_tr = pd.read_parquet(TR / "grid_trust.parquet")[["grid_id", "dist_af"]]
assert len(g_aoa) == len(g_tr)
with rasterio.open(PROC.parent.parent / "All Data_Boston_Heat Watch 2019" / "Afternoon_Area-wide_Temperature_Boston.tif") as r:
    band = r.read(1)
cells = g_tr.assign(v=band[g_aoa.capa_row.to_numpy(), g_aoa.capa_col.to_numpy()])
near = cells[cells.dist_af <= 50].groupby("grid_id").v.agg(["mean", "size"]).rename(columns={"mean": "raster_near", "size": "n_near"})
far = cells[cells.dist_af > 200].groupby("grid_id").v.agg(["mean", "size"]).rename(columns={"mean": "raster_far", "size": "n_far"})
NF = S.merge(near, left_on="grid_id", right_index=True).merge(far, left_on="grid_id", right_index=True)
NF = NF[(NF.n_near >= 20) & (NF.n_far >= 20)].reset_index(drop=True)
nf = {"n_hexes": int(len(NF)), "rule": "near = 30 m cells <= 50 m from an afternoon reading, far = > 200 m; >= 20 of each"}
for lab, col in {"raster_on_driven_streets": "raster_near", "raster_away_from_streets": "raster_far",
                 "published_whole_hex": "heat_af_t_f"}.items():
    f = sm.OLS(NF[col], sm.add_constant(design(NF, REF_MAIN))).fit(cov_type="HC1")
    tables.append(coef_table(f, f"nearfar_{lab}"))
    nf[lab] = {"r2": round(f.rsquared, 3), "canopy_per10pp": round(f.params["canopy"], 3),
               "outcome_sd": round(float(NF[col].std()), 3)}
r2d = []
for _ in range(2000):
    d = NF.iloc[rng.integers(0, len(NF), len(NF))]
    X = sm.add_constant(design(d, REF_MAIN))
    r2s = [sm.OLS(d[c], X).fit().rsquared for c in ("raster_near", "raster_far")]
    r2d.append(r2s[1] - r2s[0])
nf["bootstrap_r2_far_minus_near_95ci"] = [round(float(np.quantile(r2d, q)), 3) for q in (0.025, 0.5, 0.975)]

# 6b. same test, but each subset described by its OWN land cover (City 2019 land cover sampled inside
# those 30 m cells), so 'far' cannot win just because whole-hex land cover mostly describes the far part.
# The land-cover GeoTIFF has no CRS; its bounds fit EPSG:2249 (US ft) [INFERRED]. Read at 10 ft, nearest.
from pyproj import Transformer  # noqa: E402
from rasterio.enums import Resampling  # noqa: E402

LC_CODES = {1: "canopy", 2: "grass", 3: "soil", 4: "water", 5: "building", 6: "road", 7: "paved"}
with rasterio.open(PROC.parent / "raw" / "analyze_boston" / "extracted" / "landcover_2019_boston.tif") as lc:
    f10 = 10
    lca = lc.read(1, out_shape=(lc.height // f10, lc.width // f10), resampling=Resampling.nearest)
    lt = lc.transform * lc.transform.scale(lc.width / lca.shape[1], lc.height / lca.shape[0])
sel = cells[cells.grid_id.isin(NF.grid_id) & ((cells.dist_af <= 50) | (cells.dist_af > 200))].copy()
gx = pd.read_parquet(TR / "grid_trust.parquet")[["x_utm", "y_utm"]].loc[sel.index]
fx, fy = Transformer.from_crs(32619, 2249, always_xy=True).transform(gx.x_utm.to_numpy(), gx.y_utm.to_numpy())
offs = np.arange(-40, 41, 10)  # ft; 9 x 9 samples per 30 m (98 ft) cell
ox, oy = np.meshgrid(offs, offs)
px = fx[:, None] + ox.ravel()[None, :]
py = fy[:, None] + oy.ravel()[None, :]
cols = np.floor((px - lt.c) / lt.a).astype(int)
rows = np.floor((py - lt.f) / lt.e).astype(int)
inside = (rows >= 0) & (rows < lca.shape[0]) & (cols >= 0) & (cols < lca.shape[1])
codes = np.zeros(rows.shape, dtype="uint8")
codes[inside] = lca[rows[inside], cols[inside]]
valid = codes > 0
for k, name in LC_CODES.items():
    sel[f"cell_{name}"] = (codes == k).sum(1) / np.maximum(valid.sum(1), 1)
sel["lc_valid"] = valid.mean(1)
sel = sel[sel.lc_valid > 0.5]
sel["zone"] = np.where(sel.dist_af <= 50, "near", "far")
Z = sel.groupby(["grid_id", "zone"])[["v"] + [f"cell_{n}" for n in LC_CODES.values()]].mean().reset_index()


def own_design(d):
    return pd.DataFrame({n: 10 * d[f"cell_{n}"] for n in LC_CODES.values() if n != REF_MAIN})


nf_own = {"lc_samples_per_cell": int(offs.size ** 2)}
zfit = {}
for zone in ("near", "far"):
    d = Z[Z.zone == zone].reset_index(drop=True)
    f = sm.OLS(d.v, sm.add_constant(own_design(d))).fit(cov_type="HC1")
    tables.append(coef_table(f, f"nearfar_ownLC_{zone}"))
    zfit[zone] = d
    nf_own[zone] = {"n_hexes": int(len(d)), "r2": round(f.rsquared, 3), "canopy_per10pp": round(f.params["canopy"], 3),
                    "outcome_sd": round(float(d.v.std()), 3),
                    "mean_canopy_share": round(float(d.cell_canopy.mean()), 3), "mean_road_share": round(float(d.cell_road.mean()), 3)}
ids = sorted(set(zfit["near"].grid_id) & set(zfit["far"].grid_id))
zn, zf = (zfit[z].set_index("grid_id").loc[ids].reset_index() for z in ("near", "far"))
r2d = []
for _ in range(2000):
    i = rng.integers(0, len(ids), len(ids))
    a = sm.OLS(zn.v.iloc[i].to_numpy(), sm.add_constant(own_design(zn.iloc[i])).to_numpy()).fit().rsquared
    b = sm.OLS(zf.v.iloc[i].to_numpy(), sm.add_constant(own_design(zf.iloc[i])).to_numpy()).fit().rsquared
    r2d.append(b - a)
nf_own["bootstrap_r2_far_minus_near_95ci"] = [round(float(np.quantile(r2d, q)), 3) for q in (0.025, 0.5, 0.975)]
nf["own_land_cover"] = nf_own
rep["near_vs_far"] = nf

pd.concat(tables).round(4).to_csv(OUT / "coefficients.csv", index=False)
(OUT / "association_report.json").write_text(json.dumps(rep, indent=2))
print(json.dumps(rep, indent=1))
