"""People-first screens: add residents to the plant (expansion) and protect (protection) screens.

Usage:
  .venv/bin/python -I scripts/29_people_first.py data/processed data/raw outputs outputs/people_first

Why: the v1 screens (scripts/23_screening.py) rank land, not people. 15 of the 49 v1 expansion
priorities house fewer than 100 residents, 10 of them in East Boston with 311 residents between them.

Residents (DRAFT): ACS 5-year tract counts spread over the 30 m trust grid in proportion to building
footprint inside Residential or Mixed Use parcels (City FY24 parcel land use, ParcelsFY24_LandUse.geojson
from the 2019-2024 package; buildings = 2019 land cover class 5, read at 4 ft). Fallback per tract: all
buildings, then land. This removes the "offices counted as homes" problem of scripts/27_equity.py for
this purpose. Limitation: dorm and other group-quarters residents on Institutional parcels are moved to
residential buildings in the same tract. Comparison: plain building allocation, as in 27_equity.py.
Primary ACS 2015-2019 (user decision, 29 Nov 2026); 2020-2024 on CT24 as a check.

Score (DRAFT, editorial calls open):
  need    = the v1 equal-weight screen score, as a percentile among the 493 ranked hexes
            (expansion: heat, low 2024 canopy, impervious; protection: gross loss, net decline, heat)
  people  = residents per hectare of land, as a percentile
  people-first score = mean of the two percentiles
The v1 expansion criteria are close to one dimension (effective number 1.39 of 3), so one need index
paired with one people index gives residents a real say instead of a quarter of the weight. Checks:
people as a fourth equal criterion; building allocation; ACS 2020-2024. Weight sensitivity: Dirichlet
over (need, people) with alpha 1 and 4, 10,000 draws; classes from alpha 4 as in v1. Priority set =
top 10% (49), as in v1.

Reach: residents in each priority set, their make-up, and the share of each group (among residents
living on hexagons) who live in one. Descriptive targeting only: no cooling or health claims.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject

PROC, RAW, OUTS, OUT = (Path(a) for a in sys.argv[1:5])
OUT.mkdir(parents=True, exist_ok=True)
AB = RAW / "analyze_boston" / "extracted"
NOT_BOSTON = ("16", "17", "18")  # Chelsea, Revere, Winthrop tract codes inside Suffolk County
AGE65 = [f"B01001_{i:03d}" for i in list(range(20, 26)) + list(range(44, 50))]
GROUPS = ["all", "white", "black", "hispanic", "asian", "under5", "age65"] + [f"inc_q{q}" for q in range(1, 6)]
HOME_LU = ["Residential", "Mixed Use"]
TOP_SHARE, N_DRAWS, FEW = 0.10, 10_000, 100
rng = np.random.default_rng(0)
log = {}


# ---- ACS (same definitions as scripts/27_equity.py)
def load_acs(yr):
    rows = json.loads((RAW / "acs" / f"acs5_{yr}_suffolk_tracts.json").read_text())
    a = pd.DataFrame(rows[1:], columns=rows[0])
    a.index = a.state + a.county + a.tract
    v = a.filter(regex=r"^B\d").apply(pd.to_numeric)
    v = v.mask(v < -1e5)
    E = lambda c: v[c + "E"]
    return pd.DataFrame({"pop": E("B01003_001"), "white": E("B03002_003"), "black": E("B03002_004"),
                         "asian": E("B03002_006"), "hispanic": E("B03002_012"),
                         "under5": E("B01001_003") + E("B01001_027"), "age65": sum(E(c) for c in AGE65),
                         "income": E("B19013_001")})


def group_counts(est):
    e = est.dropna(subset=["income"]).sort_values("income")
    mid = (e["pop"].cumsum() - e["pop"] / 2) / e["pop"].sum()
    q = np.minimum(np.floor(mid * 5) + 1, 5).reindex(est.index)
    g = est[["pop", "white", "black", "hispanic", "asian", "under5", "age65"]].fillna(0).rename(columns={"pop": "all"})
    for k in range(1, 6):
        g[f"inc_q{k}"] = g["all"].where(q == k, 0)
    return g[GROUPS]


def load_tracts(yr):
    f, k = ("CT19_Land_Tree_Metrics", "ID") if yr == 2019 else ("CT24_Land_Tree_Metrics", "GEOID")
    g = gpd.read_file(AB / f"{f}.geojson").rename(columns={k: "geoid"})
    keep = g.geoid.str.startswith("25025") & ~g.geoid.str[5:7].isin(NOT_BOSTON)
    return g.loc[keep, ["geoid", "geometry"]].to_crs(32619).reset_index(drop=True)


# ---- 30 m trust grid
gt = pd.read_parquet(OUTS / "trust" / "grid_trust.parquet")
X0, Y1 = gt.x_utm.min() - 15, gt.y_utm.max() + 15
NC = int(round((gt.x_utm.max() - gt.x_utm.min()) / 30)) + 1
NR = int(round((gt.y_utm.max() - gt.y_utm.min()) / 30)) + 1
TR = from_origin(X0, Y1, 30, 30)
gt["col"] = np.round((gt.x_utm - X0 - 15) / 30).astype(int)
gt["row"] = np.round((Y1 - 15 - gt.y_utm) / 30).astype(int)
CELL = gt[["row", "col", "grid_id"]]

# ---- building, home-building and land fractions per cell
with rasterio.open(AB / "landcover_2019_boston.tif") as r:
    lc = r.read(1, out_shape=(r.height // 4, r.width // 4))
    src_tr = r.transform * r.transform.scale(r.width / lc.shape[1], r.height / lc.shape[0])
    src_crs = r.crs
lu = gpd.read_file(AB / "ParcelsFY24_LandUse.geojson")
log["parcel_land_use_ha"] = {k: round(v, 0) for k, v in
                             (lu.set_index("LU_General").area * 0.3048 ** 2 / 1e4).items()}
home = rasterize(lu[lu.LU_General.isin(HOME_LU)].to_crs(src_crs).geometry, out_shape=lc.shape,
                 transform=src_tr, fill=0, dtype="uint8").astype(bool)
masks = {"building": lc == 5, "home_building": (lc == 5) & home, "land": np.isin(lc, [1, 2, 3, 5, 6, 7])}
del lc, home
FRAC = {}
for name, m in masks.items():
    FRAC[name] = np.zeros((NR, NC), "float32")
    reproject(m.astype("uint8"), FRAC[name], src_transform=src_tr, src_crs=src_crs, dst_transform=TR,
              dst_crs="EPSG:32619", resampling=Resampling.average)
del masks
log["on_grid_km2"] = {k: round(float(v.sum()) * 900 / 1e6, 2) for k, v in FRAC.items()}


def hex_counts(yr, weight):
    """Residents per hexagon by group. weight: 'home' (home buildings > buildings > land) or 'building'."""
    est = load_acs(yr)
    tracts = load_tracts(yr)
    G = group_counts(est.reindex(tracts.geoid)).reset_index(drop=True)
    tid = rasterize(((g, i + 1) for i, g in enumerate(tracts.geometry)), out_shape=(NR, NC), transform=TR,
                    fill=0, dtype="int32")
    rr, cc = np.nonzero(tid)
    C = pd.DataFrame({"row": rr, "col": cc, "t": tid[rr, cc] - 1, "land": FRAC["land"][rr, cc],
                      "building": FRAC["building"][rr, cc], "home": FRAC["home_building"][rr, cc]})
    C = C.merge(CELL, on=["row", "col"], how="left")
    order = ["home", "building", "land"] if weight == "home" else ["building", "land"]
    tot = {k: C[k].groupby(C.t).transform("sum") for k in order}
    s = np.zeros(len(C))
    used = np.zeros(len(C), bool)
    fallback = {}
    for k in order:
        use = ~used & (tot[k] > 0).to_numpy()
        s[use] = (C[k] / tot[k].where(tot[k] > 0, 1)).to_numpy()[use]
        fallback[k] = int(C.t[use].nunique())
        used |= use
    cnt = pd.DataFrame(G.to_numpy()[C.t.to_numpy()] * s[:, None], columns=GROUPS)
    cnt["grid_id"] = C.grid_id.to_numpy()
    log[f"alloc_{yr}_{weight}"] = {"tracts_by_weight": fallback, "residents": int(G["all"].sum()),
                                   "on_hexes": int(cnt.dropna(subset=["grid_id"])["all"].sum())}
    return cnt.dropna(subset=["grid_id"]).groupby("grid_id")[GROUPS].sum()


POP = {"home_2019": hex_counts(2019, "home"), "building_2019": hex_counts(2019, "building"),
       "home_2024": hex_counts(2024, "home")}

# ---- ranked hexes and v1 scores
h = pd.read_csv(PROC / "hexagons.csv")
t = pd.read_csv(OUTS / "trust" / "hex_trust.csv")[["grid_id", "trust_af", "exp_skill_af"]]
nb = pd.read_csv(OUTS / "trust" / "hex_neighborhood.csv")
sc = pd.read_csv(OUTS / "screening" / "hex_screening.csv")
H = h[["grid_id", "c1924_land_ha", "c1924_cc2024_pct", "heat_af_t_f"]].merge(t, on="grid_id").merge(
    nb, on="grid_id", how="left").merge(sc.drop(columns=["nbhd", "area_ha"]), on="grid_id")
E = H[H.ranked == True].reset_index(drop=True).copy()  # noqa: E712 (NaN-safe)
k_top = int(round(TOP_SHARE * len(E)))
for key, p in POP.items():
    E[f"pop_{key}"] = p["all"].reindex(E.grid_id).fillna(0).to_numpy()
    E[f"dens_{key}"] = E[f"pop_{key}"] / E.c1924_land_ha
assert len(E) == 493 and k_top == 49


def in_top(score):
    return score >= np.sort(score)[-k_top]


def reach(mask, key="home_2019"):
    """Who lives in the priority hexes (mask over E)."""
    p = POP[key].reindex(E.grid_id).fillna(0).to_numpy()
    allp = POP[key][GROUPS].sum()
    inset = pd.Series(p[mask.to_numpy()].sum(0), index=GROUPS)
    pe = E.loc[mask, f"pop_{key}"]
    return {"hexes": int(mask.sum()), "residents": int(inset["all"]),
            "hexes_under_100_residents": int((pe < FEW).sum()),
            "residents_in_those": int(pe[pe < FEW].sum()),
            "makeup_pct": {g: round(100 * inset[g] / inset["all"], 1) for g in GROUPS if g != "all"},
            "share_of_group_pct": {g: round(100 * inset[g] / allp[g], 1) for g in GROUPS},
            "canopy24_resident_weighted": round(float(np.average(E.loc[mask, "c1924_cc2024_pct"], weights=pe + 1e-9)), 1),
            "by_trust_af": E.loc[mask, "trust_af"].value_counts().to_dict(),
            "by_neighbourhood": E[mask].groupby("nbhd").agg(hexes=("grid_id", "size"), residents=(f"pop_{key}", "sum"))
                                 .round(0).astype(int).sort_values("residents", ascending=False).to_dict("index")}


rep = {"notes": "Descriptive targeting. Residents from ACS 5-year tract counts; see the script docstring.",
       "log": log, "city": {"canopy24_resident_weighted": round(float(np.average(
           E.c1924_cc2024_pct, weights=E.pop_home_2019 + 1e-9)), 1),
           "makeup_pct_on_hexes": {g: round(100 * POP["home_2019"][g].sum() / POP["home_2019"]["all"].sum(), 1)
                                   for g in GROUPS if g != "all"}}}
cmp = E[["pop_home_2019", "pop_building_2019"]]
moved = (cmp.pop_building_2019 - cmp.pop_home_2019)
rep["allocation_check"] = {
    "spearman_home_vs_building": round(float(cmp.corr(method="spearman").iloc[0, 1]), 3),
    "residents_moved_between_hexes": int(moved.clip(lower=0).sum()),
    "hexes_losing_most": E.assign(moved=moved).nlargest(8, "moved")[["grid_id", "nbhd", "pop_building_2019", "pop_home_2019"]]
                          .round(0).to_dict("records")}

SCREENS = {"expansion": ["heat", "low_canopy", "impervious"], "protection": ["loss", "net_decline", "heat"]}
for scr, crit in SCREENS.items():
    need = E[f"{scr}_score_equal"].rank(pct=True)
    ppl = E.dens_home_2019.rank(pct=True)
    E[f"{scr}_pct_need"], E["pct_people"] = need, ppl
    X = np.column_stack([need, ppl])
    sc_eq = X.mean(1)
    E[f"{scr}_pf_score"] = sc_eq
    E[f"{scr}_pf_rank"] = pd.Series(sc_eq).rank(ascending=False, method="min").astype(int)
    E[f"{scr}_pf_top"] = in_top(sc_eq)
    r = {}
    for alpha in (1, 4):
        W = rng.dirichlet(np.full(2, alpha), N_DRAWS)
        S = X @ W.T
        p = (S >= np.sort(S, axis=0)[-k_top]).mean(1)
        E[f"{scr}_pf_p_a{alpha}"] = p
        r[f"alpha_{alpha}"] = {"stable_core_ge_0.9": int((p >= 0.9).sum()), "likely_0.5_0.9": int(((p >= 0.5) & (p < 0.9)).sum()),
                               "contested_0.1_0.5": int(((p >= 0.1) & (p < 0.5)).sum()), "ever": int((p > 0).sum())}
    p4 = E[f"{scr}_pf_p_a4"]
    E[f"{scr}_pf_class"] = np.select([p4 >= 0.9, p4 >= 0.5, p4 >= 0.1], ["stable core", "likely", "contested"], "unlikely")
    top = E[f"{scr}_pf_top"]
    v1 = E[f"{scr}_top_equal"] == True  # noqa: E712
    four = in_top(np.column_stack([E[f"pct_{c}"] for c in crit] + [ppl]).mean(1))
    bld = in_top(np.column_stack([need, E.dens_building_2019.rank(pct=True)]).mean(1))
    v24 = in_top(np.column_stack([need, E.dens_home_2024.rank(pct=True)]).mean(1))
    need_nh = E[[f"pct_{c}" for c in crit if c != "heat"]].mean(axis=1).rank(pct=True)
    noheat = in_top(np.column_stack([need_nh, ppl]).mean(1))
    r["overlap_of_49"] = {"with_v1_land_only": int((top & v1).sum()), "people_as_fourth_criterion": int((top & four).sum()),
                          "building_allocation": int((top & bld).sum()), "acs_2020_24": int((top & v24).sum()),
                          "without_heat": int((top & noheat).sum())}
    r["spearman_need_vs_people"] = round(float(need.corr(ppl, method="spearman")), 3)
    r["v1_land_only"] = reach(v1)
    r["people_first"] = reach(top)
    r["people_first_reach_acs2020_24"] = reach(top, "home_2024")
    r["v1_reach_acs2020_24"] = reach(v1, "home_2024")
    r["people_first_class_counts"] = E[f"{scr}_pf_class"].value_counts().to_dict()
    r["dropped_from_v1"] = E[v1 & ~top][["grid_id", "nbhd", "pop_home_2019"]].round(0).sort_values("pop_home_2019").to_dict("records")
    r["top10"] = E.sort_values(f"{scr}_pf_rank").head(10)[["grid_id", "nbhd", "pop_home_2019", f"{scr}_pct_need", "pct_people",
                                                          "trust_af", f"{scr}_pf_class"]].round(2).to_dict("records")
    rep[scr] = r
rep["in_both_people_first_sets"] = int((E.expansion_pf_top & E.protection_pf_top).sum())

cols = ["grid_id", "nbhd", "trust_af", "pop_home_2019", "pop_building_2019", "pop_home_2024", "dens_home_2019", "pct_people"] + \
       [c for c in E.columns if c.startswith(("expansion_p", "protection_p")) and ("_pf_" in c or "_pct_need" in c)]
E[cols].to_csv(OUT / "hex_people_first.csv", index=False)
# residents by group on every hexagon (home allocation, ACS 2015-2019), for the dashboard's "who it reaches"
POP["home_2019"].round(2).rename_axis("grid_id").reset_index().to_csv(OUT / "hex_residents_2019.csv", index=False)
(OUT / "people_first_report.json").write_text(json.dumps(rep, indent=1, default=str))

pd.set_option("display.width", 200)
print(json.dumps({k: rep[k] for k in ("log", "city", "allocation_check")}, indent=1, default=str))
for scr in SCREENS:
    r = rep[scr]
    print(f"\n==== {scr.upper()}  overlap {r['overlap_of_49']}  need-vs-people rho {r['spearman_need_vs_people']}")
    print("classes alpha 4:", r["alpha_4"], " alpha 1:", r["alpha_1"])
    for lab in ("v1_land_only", "people_first", "v1_reach_acs2020_24", "people_first_reach_acs2020_24"):
        x = r[lab]
        print(f"\n-- {lab}: {x['hexes']} hexes, {x['residents']:,} residents, {x['hexes_under_100_residents']} hexes <100 "
              f"({x['residents_in_those']}), canopy {x['canopy24_resident_weighted']}%, trust {x['by_trust_af']}")
        print("   makeup %:", x["makeup_pct"])
        print("   share of group %:", x["share_of_group_pct"])
        print("   by nbhd:", {k: (v["hexes"], v["residents"]) for k, v in x["by_neighbourhood"].items()})
    print("\n top 10:"); print(pd.DataFrame(r["top10"]).to_string(index=False))
