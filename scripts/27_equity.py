"""Census equity test: which residents live where the heat evidence is thinnest and canopy is lowest?

Usage:
  .venv/bin/python -I scripts/27_equity.py data/processed data/raw outputs outputs/equity

Descriptive only, no causal claim. Population: ACS 5-year tract counts (scripts/26_get_acs.py). Primary
2015-2019 on the sponsor's CT19 tracts; sensitivity 2020-2024 on CT24. Boston tracts = Suffolk tracts
minus Chelsea / Revere / Winthrop slivers (tract codes 16xx-18xx); out-of-county pieces are all under
2 ha and are dropped.

Allocation: each tract's counts are spread over the 30 m trust grid in proportion to building footprint
area per cell (2019 land cover class 5, read at 4 ft), so people sit where buildings are, not in parks
or water. Tracts without buildings fall back to land area. Sensitivity: land area for every tract.
Each cell takes its hexagon's trust labels, canopy, modeled heat and screening result, and its own
expected skill and distance to readings (scripts/19_trust_label.py).

Exposure = share of a group living in cells with an outcome (or the group's mean of a continuous one).
Groups: non-Hispanic White, Black, Asian; Hispanic or Latino (any race); people of color (everyone
except non-Hispanic White); under 5; 65 and over; quintiles of tract median household income
(population-weighted, Q1 lowest).
Uncertainty: 1,000 draws of tract counts from the ACS margins (90% MOE / 1.645, normal, clipped at 0);
leave-one-neighbourhood-out range; strict / lenient trust cut-offs; allocation; ACS vintage.
Tract test (tracts with 200+ residents): Spearman correlation, then a one-predictor spatial model per
pair (KNN-6, error or lag by robust LM) for p-values that respect spatial autocorrelation, Holm-adjusted.
"""
import contextlib
import io
import json
import sys
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import spreg
from esda.moran import Moran
from libpysal.weights import KNN
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy.stats import spearmanr
from statsmodels.stats.multitest import multipletests

PROC, RAW, OUTS, OUT = (Path(a) for a in sys.argv[1:5])
warnings.filterwarnings("ignore", module="spreg")
OUT.mkdir(parents=True, exist_ok=True)
AB = RAW / "analyze_boston" / "extracted"
NOT_BOSTON = ("16", "17", "18")  # Chelsea, Revere, Winthrop tract codes inside Suffolk County
AGE65 = [f"B01001_{i:03d}" for i in list(range(20, 26)) + list(range(44, 50))]
SIM = ["white", "black", "asian", "hispanic", "under5", "age65"]
GROUPS = ["all", "white", "black", "hispanic", "asian", "poc", "under5", "age65"] + [f"inc_q{q}" for q in range(1, 6)]
HEAD = ["extrap_af", "trust_af", "nodata_af", "never_measured", "skill_af", "canopy19", "heat_af",
        "exp_priority", "exp_priority_extrap", "pro_priority", "pro_priority_extrap"]
MIN_POP = 200
N_SIM = 1000
rng = np.random.default_rng(0)
log = {}


# ---- ACS
def load_acs(yr):
    rows = json.loads((RAW / "acs" / f"acs5_{yr}_suffolk_tracts.json").read_text())
    a = pd.DataFrame(rows[1:], columns=rows[0])
    a.index = a.state + a.county + a.tract
    v = a.filter(regex=r"^B\d").apply(pd.to_numeric)
    v = v.mask(v < -1e5)  # Census sentinels (-666666666 etc.) mean not available
    E, M = (lambda c: v[c + "E"]), (lambda c: v[c + "M"].fillna(0))
    est = pd.DataFrame({"pop": E("B01003_001"), "white": E("B03002_003"), "black": E("B03002_004"),
                        "asian": E("B03002_006"), "hispanic": E("B03002_012"),
                        "under5": E("B01001_003") + E("B01001_027"), "age65": sum(E(c) for c in AGE65),
                        "income": E("B19013_001")})
    moe = pd.DataFrame({"white": M("B03002_003"), "black": M("B03002_004"), "asian": M("B03002_006"),
                        "hispanic": M("B03002_012"), "under5": np.hypot(M("B01001_003"), M("B01001_027")),
                        "age65": np.sqrt(sum(M(c) ** 2 for c in AGE65))})
    return est, moe


def income_quintile(est):
    e = est.dropna(subset=["income"]).sort_values("income")
    mid = (e["pop"].cumsum() - e["pop"] / 2) / e["pop"].sum()
    return np.minimum(np.floor(mid * 5) + 1, 5).reindex(est.index)


def group_counts(est, q):
    g = est[["pop", "white", "black", "asian", "hispanic", "under5", "age65"]].fillna(0).rename(columns={"pop": "all"})
    g["poc"] = (g["all"] - g.white).clip(lower=0)
    for k in range(1, 6):
        g[f"inc_q{k}"] = g["all"].where(q == k, 0)
    return g[GROUPS]


# ---- tracts
def load_tracts(yr):
    f, k = ("CT19_Land_Tree_Metrics", "ID") if yr == 2019 else ("CT24_Land_Tree_Metrics", "GEOID")
    g = gpd.read_file(AB / f"{f}.geojson").rename(columns={k: "geoid"})
    keep = g.geoid.str.startswith("25025") & ~g.geoid.str[5:7].isin(NOT_BOSTON)
    log[f"tracts_{yr}"] = {"pieces": len(g), "kept": int(keep.sum()),
                           "dropped_by_county": g.geoid[~keep].str[:5].value_counts().to_dict(),
                           "dropped_suffolk": sorted(g.geoid[~keep & g.geoid.str.startswith("25025")])}
    return g.loc[keep, ["geoid", "geometry"]].to_crs(32619).reset_index(drop=True)


# ---- 30 m grid (the trust grid), with hexagon attributes per cell
gt = pd.read_parquet(OUTS / "trust" / "grid_trust.parquet")
X0, Y1 = gt.x_utm.min() - 15, gt.y_utm.max() + 15
NC = int(round((gt.x_utm.max() - gt.x_utm.min()) / 30)) + 1
NR = int(round((gt.y_utm.max() - gt.y_utm.min()) / 30)) + 1
TR = from_origin(X0, Y1, 30, 30)
gt["col"] = np.round((gt.x_utm - X0 - 15) / 30).astype(int)
gt["row"] = np.round((Y1 - 15 - gt.y_utm) / 30).astype(int)
assert np.allclose(X0 + 15 + 30 * gt.col, gt.x_utm) and np.allclose(Y1 - 15 - 30 * gt.row, gt.y_utm)

hx = gpd.read_file(PROC / "hexagons.gpkg")
ht = pd.read_csv(OUTS / "trust" / "hex_trust.csv")
nb = pd.read_csv(OUTS / "trust" / "hex_neighborhood.csv")
sc = pd.read_csv(OUTS / "screening" / "hex_screening.csv")
H = hx[["grid_id", "heat_af_t_f", "c1924_cc2019_pct", "c1924_cc2024_pct", "in_heat_domain"]] \
    .merge(ht[["grid_id"] + [c for c in ht.columns if c.startswith("trust_") and not c.endswith("_rule")]], on="grid_id") \
    .merge(nb, on="grid_id", how="left") \
    .merge(sc[["grid_id", "expansion_top_equal", "protection_top_equal"]], on="grid_id", how="left")
H["heat_af_t_f"] = H.heat_af_t_f.where(H.in_heat_domain)
CELL = gt[["row", "col", "grid_id", "skill_af", "dist_am", "dist_af", "dist_ev"]].merge(H, on="grid_id", how="left")

tp = pd.read_parquet(PROC / "traverse_points.parquet").query("~flag_off_raster").merge(nb, on="grid_id", how="left")
NEVER = sorted(n for n in nb.nbhd.dropna().unique() if n != "Harbor Islands" and (tp.nbhd == n).sum() == 0)
log["never_measured_neighbourhoods"] = NEVER

# building, canopy and land fractions per 30 m cell from the 2019 land cover (1 ft, read at 4 ft)
with rasterio.open(AB / "landcover_2019_boston.tif") as r:
    lc = r.read(1, out_shape=(r.height // 4, r.width // 4))
    src_tr = r.transform * r.transform.scale(r.width / lc.shape[1], r.height / lc.shape[0])
    src_crs = r.crs
FRAC = {}
for name, cls in {"building": [5], "canopy": [1], "land": [1, 2, 3, 5, 6, 7]}.items():
    FRAC[name] = np.zeros((NR, NC), "float32")
    reproject(np.isin(lc, cls).astype("uint8"), FRAC[name], src_transform=src_tr, src_crs=src_crs,
              dst_transform=TR, dst_crs="EPSG:32619", resampling=Resampling.average)
del lc
log["land_cover_on_grid_km2"] = {k: round(float(v.sum()) * 900 / 1e6, 2) for k, v in FRAC.items()}


def cells_for(tracts):
    tid = rasterize(((g, i + 1) for i, g in enumerate(tracts.geometry)), out_shape=(NR, NC), transform=TR,
                    fill=0, dtype="int32")
    rr, cc = np.nonzero(tid)
    C = pd.DataFrame({"row": rr, "col": cc, "t": tid[rr, cc] - 1, "bldg": FRAC["building"][rr, cc] * 900,
                      "land": FRAC["land"][rr, cc] * 900, "canopy": FRAC["canopy"][rr, cc] * 900})
    C = C.merge(CELL, on=["row", "col"], how="left")
    C["nbhd"] = C.nbhd.fillna("(outside hexagons)")
    return C


def allocation_share(C, wcol):
    """Share of its tract's residents each cell gets; building area, land area where a tract has none."""
    tot = C[wcol].groupby(C.t).transform("sum")
    land = C.land.groupby(C.t).transform("sum")
    return np.where(tot > 0, C[wcol] / tot.where(tot > 0, 1), C.land / land.where(land > 0, 1))


def outcomes(C):
    in_hex = C.grid_id.notna()
    ind = lambda m: np.where(in_hex, m, np.nan)
    o = {}
    for lab in [f"trust_{p}" for p in ("am", "af", "ev")] + ["trust_af_strict", "trust_af_lenient"]:
        o[lab.replace("trust", "extrap")] = ind(C[lab] == "extrapolated")
    o["trust_af"] = ind(C.trust_af == "trust")
    o["caution_af"] = ind(C.trust_af == "caution")
    o["nodata_af"] = ind(C.trust_af.isin(["no data", "too small"]))
    o["never_measured"] = ind(C.nbhd.isin(NEVER))
    dmin = C[["dist_am", "dist_af", "dist_ev"]].min(axis=1)
    o["far_1km_any"] = np.where(dmin.notna(), dmin > 1000, np.nan)
    o["skill_af"] = C.skill_af
    o["canopy19"] = C.c1924_cc2019_pct
    o["canopy24"] = C.c1924_cc2024_pct
    o["heat_af"] = C.heat_af_t_f
    for scr, k in (("expansion", "exp"), ("protection", "pro")):
        top = C[f"{scr}_top_equal"].eq(True)
        o[f"{k}_priority"] = ind(top)
        o[f"{k}_priority_extrap"] = ind(top & (C.trust_af == "extrapolated"))
    return pd.DataFrame(o, index=C.index).astype(float)


def sums(C, O, s, by):
    val = O.to_numpy()
    ok = ~np.isnan(val)
    keys = [C[k].to_numpy() for k in by]
    num = pd.DataFrame(np.where(ok, val, 0) * s[:, None], columns=O.columns).groupby(keys).sum()
    den = pd.DataFrame(ok * s[:, None], columns=O.columns).groupby(keys).sum()
    return num, den


def exposure(G, num, den):
    """G: tract x group counts by tract position; num/den: per tract (first index level) x outcome."""
    Gm = G.to_numpy()[num.index.get_level_values(0).to_numpy()]
    return pd.DataFrame((Gm.T @ num.to_numpy()) / (Gm.T @ den.to_numpy()), index=G.columns, columns=num.columns)


def run(yr, wcol, simulate=False, lono=False):
    est, moe = load_acs(yr)
    tracts = load_tracts(yr)
    missing = sorted(set(tracts.geoid) - set(est.index))
    boston = est[~est.index.str[5:7].isin(NOT_BOSTON)]
    not_in_layer = {t: int(boston.loc[t, "pop"]) for t in sorted(set(boston.index) - set(tracts.geoid))}
    est_t, moe_t = est.reindex(tracts.geoid), moe.reindex(tracts.geoid).fillna(0)
    q = income_quintile(est_t)
    G = group_counts(est_t, q).reset_index(drop=True)
    C = cells_for(tracts)
    s = allocation_share(C, wcol)
    O = outcomes(C)
    num, den = sums(C, O, s, ["t"])
    res = {"exposure": exposure(G, num, den), "C": C, "s": s, "O": O, "G": G, "tracts": tracts, "est": est_t, "q": q,
           "meta": {"acs_tracts_matched": int(len(tracts) - len(missing)), "missing_in_acs": missing,
                    "acs_boston_tracts_not_in_layer": not_in_layer, "acs_boston_residents": int(boston["pop"].sum()),
                    "tracts_without_cells": sorted(set(range(len(tracts))) - set(C.t)),
                    "residents": int(G["all"].sum()),
                    "residents_on_hexes": round(float(den["extrap_af"].mul(G["all"].to_numpy()[den.index]).sum()), 0),
                    "tracts_on_land_fallback": int((C.bldg.groupby(C.t).sum() <= 0).sum()),
                    "building_km2_in_tracts": round(float(C.bldg.sum()) / 1e6, 2)}}
    if simulate:
        draws = []
        for _ in range(N_SIM):
            e = est_t.copy()
            for k in SIM:
                e[k] = np.clip(rng.normal(est_t[k].fillna(0), moe_t[k] / 1.645), 0, None)
            draws.append(exposure(group_counts(e, q).reset_index(drop=True), num, den).to_numpy())
        res["sim"] = np.stack(draws)
    if lono:
        numn, denn = sums(C, O, s, ["t", "nbhd"])
        res["lono"] = {}
        for n in sorted(C.nbhd.unique()):
            keep = numn.index.get_level_values(1) != n
            res["lono"][n] = exposure(G, numn[keep].groupby(level=0).sum(), denn[keep].groupby(level=0).sum())
    return res


# ---- primary and sensitivity runs
P = run(2019, "bldg", simulate=True, lono=True)
L = run(2019, "land")
V = run(2024, "bldg")
log["primary_meta"], log["land_meta"], log["acs2024_meta"] = P["meta"], L["meta"], V["meta"]

rows = []
for variant, R in (("primary", P), ("alloc_land", L), ("acs2020_24", V)):
    for g in GROUPS:
        for o in R["exposure"].columns:
            rows.append({"variant": variant, "group": g, "outcome": o, "value": R["exposure"].loc[g, o]})
ex = pd.DataFrame(rows)
gi, oi = {g: i for i, g in enumerate(GROUPS)}, {o: i for i, o in enumerate(P["exposure"].columns)}
lo, hi = np.nanpercentile(P["sim"], [2.5, 97.5], axis=0)
prim = ex.variant == "primary"
ex.loc[prim, "lo95"] = [lo[gi[g], oi[o]] for g, o in zip(ex.group[prim], ex.outcome[prim])]
ex.loc[prim, "hi95"] = [hi[gi[g], oi[o]] for g, o in zip(ex.group[prim], ex.outcome[prim])]
ex.to_csv(OUT / "exposure.csv", index=False)

# gaps vs non-Hispanic White, with ACS-margin intervals and the leave-one-neighbourhood-out range
gaps = {}
for g in [x for x in GROUPS if x not in ("all", "white")]:
    for o in HEAD:
        d = P["sim"][:, gi[g], oi[o]] - P["sim"][:, gi["white"], oi[o]]
        lono = {n: float(E.loc[g, o] - E.loc["white", o]) for n, E in P["lono"].items()}
        nmin, nmax = min(lono, key=lono.get), max(lono, key=lono.get)
        gaps[f"{g}|{o}"] = {"gap": round(float(P["exposure"].loc[g, o] - P["exposure"].loc["white", o]), 4),
                            "acs_moe_95": [round(float(v), 4) for v in np.nanpercentile(d, [2.5, 97.5])],
                            "lono_min": [nmin, round(lono[nmin], 4)], "lono_max": [nmax, round(lono[nmax], 4)],
                            "land_alloc": round(float(L["exposure"].loc[g, o] - L["exposure"].loc["white", o]), 4),
                            "acs2020_24": round(float(V["exposure"].loc[g, o] - V["exposure"].loc["white", o]), 4)}

# ---- tract test (primary vintage)
C, s, O, est, tracts = P["C"], P["s"], P["O"], P["est"], P["tracts"]
num, den = sums(C, O, s, ["t"])
T = tracts.copy()
T["pop"] = est["pop"].to_numpy()
with np.errstate(invalid="ignore"):  # tracts with no residents
    for k in ("white", "black", "hispanic", "asian", "under5", "age65"):
        T[f"pct_{k}"] = 100 * est[k].to_numpy() / est["pop"].to_numpy()
T["pct_poc"] = 100 - T.pct_white
T["income_10k"] = est["income"].to_numpy() / 1e4
tv = (num / den).reindex(range(len(T)))
T["skill_af"] = 100 * tv.skill_af.to_numpy()  # percentage points of error removed
T["extrap_af"] = 100 * tv.extrap_af.to_numpy()
ca = C.groupby("t")[["canopy", "land"]].sum().reindex(range(len(T)))
T["canopy19_pct"] = (100 * ca.canopy / ca.land).to_numpy()
T["heat_af"] = tv.heat_af.to_numpy()
T.drop(columns="geometry").to_csv(OUT / "tract_table_2019.csv", index=False)

TT = T[T["pop"] >= MIN_POP].reset_index(drop=True)
log["tract_test_n"] = {"tracts": len(TT), "excluded_under_min_pop": int((T["pop"] < MIN_POP).sum())}
XS = {"pct_poc": 10, "pct_black": 10, "pct_hispanic": 10, "pct_asian": 10, "income_10k": 1, "pct_under5": 1, "pct_age65": 1}
YS = ["skill_af", "canopy19_pct"]
tests = []
for y in YS:
    for x, per in XS.items():
        d = TT[["geometry", y, x]].dropna().reset_index(drop=True)
        rho, p_s = spearmanr(d[x], d[y])
        w = KNN.from_dataframe(gpd.GeoDataFrame(geometry=d.geometry.centroid), k=6)
        w.transform = "r"
        Y, X = d[[y]].to_numpy(), d[[x]].to_numpy()
        ols = spreg.OLS(Y, X, w=w, spat_diag=True, moran=True)
        kind = "error" if ols.rlm_error[0] >= ols.rlm_lag[0] else "lag"
        with contextlib.redirect_stdout(io.StringIO()):  # spreg prints the estimator name
            m = (spreg.ML_Error if kind == "error" else spreg.ML_Lag)(Y, X, w=w)
        if kind == "error":
            b, z, p = float(m.betas[1][0]), float(m.z_stat[1][0]), float(m.z_stat[1][1])
            eff = b
        else:
            b, z, p = float(m.betas[1][0]), float(m.z_stat[1][0]), float(m.z_stat[1][1])
            eff = b / (1 - float(m.rho))  # total impact
        tests.append({"y": y, "x": x, "per": per, "n": len(d), "spearman": round(float(rho), 3), "spearman_p": float(p_s),
                      "ols_per": round(float(ols.betas[1][0]) * per, 3), "moran_I_ols": round(float(ols.moran_res[0]), 3),
                      "spatial_model": kind, "spatial_effect_per": round(eff * per, 3), "z": round(z, 2), "p": p})
tests = pd.DataFrame(tests)
tests["p_holm"] = multipletests(tests.p, method="holm")[1]
tests.to_csv(OUT / "tract_tests.csv", index=False)

# ---- people per hexagon, for the dashboard overlay (both vintages)
hex_out = []
for yr, R in ((2019, P), (2024, V)):
    C, s, G, est = R["C"], R["s"], R["G"], R["est"]
    cnt = pd.DataFrame(G.to_numpy()[C.t.to_numpy()] * s[:, None], columns=G.columns)
    cnt["income_x_pop"] = est["income"].fillna(0).to_numpy()[C.t.to_numpy()] * cnt["all"]
    cnt["pop_with_income"] = est["income"].notna().to_numpy()[C.t.to_numpy()] * cnt["all"]
    cnt["grid_id"] = C.grid_id.to_numpy()
    h = cnt.dropna(subset=["grid_id"]).groupby("grid_id").sum()
    o = pd.DataFrame({f"pop_{yr}": h["all"].round(0)})
    for k in ("white", "black", "hispanic", "asian", "poc", "under5", "age65"):
        o[f"pct_{k}_{yr}"] = (100 * h[k] / h["all"]).round(1)
    o[f"income_tract_median_popw_{yr}"] = (h.income_x_pop / h.pop_with_income).round(-2)
    hex_out.append(o)
hex_acs = hx[["grid_id"]].set_index("grid_id").join(hex_out[0]).join(hex_out[1])
hex_acs.to_csv(OUT / "hex_acs.csv")

# ---- report
E = P["exposure"]
report = {
    "notes": "Descriptive. Exposure = share of a group's residents living in 30 m cells with the outcome "
             "(or the group's mean for skill_af, canopy and heat_af). Gaps are group minus non-Hispanic White.",
    "log": log,
    "exposure_primary": {g: {o: round(float(E.loc[g, o]), 4) for o in HEAD} for g in GROUPS},
    "group_totals_primary": {g: int(P["G"][g].sum()) for g in GROUPS},
    "gaps_vs_white": gaps,
    "sensitivity_extrap_af": {v: {g: round(float(P["exposure"].loc[g, f"extrap_af{v}"]), 4) for g in GROUPS}
                              for v in ("", "_strict", "_lenient")},
    "periods_extrap": {p: {g: round(float(E.loc[g, f"extrap_{p}"]), 4) for g in GROUPS} for p in ("am", "af", "ev")},
    "tract_tests": tests.to_dict("records"),
}
(OUT / "equity_report.json").write_text(json.dumps(report, indent=1, default=str))

pd.set_option("display.width", 200)
print(json.dumps(log, indent=1, default=str))
show = E[HEAD].copy()
show.insert(0, "residents", P["G"].sum().round(0).astype(int))
print("\nPRIMARY exposure (ACS 2015-19, building allocation):")
print(show.round(3).to_string())
print("\nGaps vs non-Hispanic White (primary), ACS 95% and leave-one-neighbourhood-out:")
for k in ("poc|extrap_af", "black|extrap_af", "hispanic|extrap_af", "asian|extrap_af", "inc_q1|extrap_af",
          "poc|never_measured", "hispanic|never_measured", "poc|skill_af", "black|skill_af", "hispanic|skill_af",
          "poc|canopy19", "black|canopy19", "hispanic|canopy19", "inc_q1|canopy19",
          "poc|exp_priority_extrap", "poc|pro_priority_extrap"):
    print(k, gaps[k])
print("\nSensitivity, extrapolated share at 3 pm:")
print(pd.DataFrame({v: [ex[(ex.variant == v) & (ex.group == g) & (ex.outcome == "extrap_af")].value.iloc[0] for g in GROUPS]
                    for v in ("primary", "alloc_land", "acs2020_24")}, index=GROUPS).assign(
    strict=[E.loc[g, "extrap_af_strict"] for g in GROUPS], lenient=[E.loc[g, "extrap_af_lenient"] for g in GROUPS]).round(3).to_string())
print("\nTract tests:")
print(tests.round(4).to_string())
