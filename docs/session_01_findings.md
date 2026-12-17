# Session 01 findings: Heat Watch data and sponsor files

**Date:** 13 October 2026
**Status:** working notes, draft. Labels follow the handoff: [VERIFIED] read from data, [INFERRED] reasoned, [OPEN] unresolved.

Scripts are in `scripts/`, run with `.venv/bin/python -I scripts/NN_name.py <args>`. Outputs are in `outputs/`.

---

## 1. Handoff open questions

| # | Question | Result |
|---|---|---|
| 1 | Traverse columns | **[VERIFIED]** `lat, long, time_n, speed, T_C, RH, T_F, case, HI_F, HI_C`. No predictors, no model values at the points, no route or sensor ID, no date. Path A as written cannot be done with the shipped data. |
| 2 | `.prj` diff | **[VERIFIED]** Both are WGS84 / EPSG:4326, same meaning. They differ only in number formatting (`6378137` vs `6378137.0`, `0.017453292519943295` vs `0.0174532925199433`), so they came from different writing software. Not a projection problem. |
| 3 | Route identifier | **[VERIFIED]** None. Connected-component clustering at 100 to 800 m link distances does not recover ten separate study areas, because routes touch. Use spatial blocks for geographic holdouts. |
| 4 | 29 vs 30 July | **[OPEN]** No date field. Logan ASOS hourly obs (IEM archive) are too similar on both days at the traverse hours to tell them apart. `case` may encode day (see §3) but that is unconfirmed. |
| 5 | Afternoon point loss | **[OPEN, partly answered]** See §2. The afternoon file is a merge of two inputs, so "lost points" may be the wrong framing. |
| 6 | Six rasters | **[VERIFIED]** All six are present. Same grid: 1958 x 2244, 10 m, EPSG:32619 (UTM 19N), float32, 3,013,755 valid cells (301 km²). |
| 7 | Heat for 2019 to 2024 | **[VERIFIED]** None. Heat appears only in the 2014 to 2019 package, only as `HEX19_Heat` and `CT19_Heat`. There are no heat files at block group or precinct level. No before/after heat analysis is possible; this belongs up front in the provenance memo. |

## 2. Afternoon file lineage

- **[VERIFIED]** `Boston_pm_revised.shp.xml`: ArcGIS 10.7.1 ran a `Merge` of `Boston_pm` and `CAPA09_pm_2`, producing `Boston_p2.shp`, on 20 Sept 2019. Path: `C:\Users\vs\UHI_Auto\Boston\Boston_newpm\`. That is two weeks before the report date (100419).
- **[VERIFIED]** The `.cpg` declares UTF-8 in pm and ANSI 1252 in am and ev.
- **[VERIFIED]** The sponsor's afternoon heat field is named `Mean_p2_T_`. The "p2" matches `Boston_p2`.
- **[INFERRED]** A second afternoon input (possibly sensor 09's data) was added after the first processing run, and the sponsor's afternoon field comes from that revised output. The report never mentions this.
- **[VERIFIED]** `Boston_pm_revised` is the afternoon. `time_n` is UTC HHMMSS: am 10:00 to 11:00 UTC (6 to 7 am EDT), pm 19:00 to 20:00 UTC (3 to 4 pm EDT), ev 23:00 to 23:59 UTC (7 to 8 pm EDT). The readme's "pm = evening" is wrong for these files. The report's methodology text ("2 p.m.") is also contradicted by the data; 3 to 4 pm is right.

## 3. Traverse data quality

| | am | pm_revised | ev |
|---|---|---|---|
| Rows shipped **[VERIFIED]** | 20,062 | 17,029 | 20,247 |
| Report count | 20,185 | 17,129 | 20,270 |
| Difference | -123 | -100 | -23 |
| Exact duplicate rows | 86 | 81 | 194 |
| Rows after dedup | 19,976 | 16,948 | 20,053 |
| Off-raster points | 17 | 4 | 10 |
| Max simultaneous sensors | 10 | 10 | 11 |

- **[VERIFIED]** The shipped files have fewer points than the report states, in all three periods. This is a real provenance discrepancy, not a file-size rounding artifact.
- **[VERIFIED]** Speed is bounded 8.01 to 59.98 in every file, so a speed filter was applied. Units are not documented.
- **[VERIFIED]** `T_F` = `T_C` x 1.8 + 32 exactly, and `HI_C` is an exact conversion of `HI_F`. T and RH are recorded to 0.1.
- **[VERIFIED]** `case` is 1 or 2. am: 22 rows are case 2, in one downtown cluster (42.346 to 42.353, -71.061 to -71.057, 10:16 to 10:17 UTC), mean 82.0°F against a file mean of 75.1. ev: 137 rows are case 1, in one southwest cluster (42.260 to 42.276, -71.146 to -71.140), mean 79.3°F against 84.8. pm: all case 2. **[OPEN]** Meaning undocumented. These clusters are anomalous and need a decision before modelling.
- **[VERIFIED]** 7 / 11 / 15 `time_n` values are non-integer.
- **[VERIFIED]** About 34% of traverse points fall outside the Boston city boundary (Cambridge, Brookline).

## 4. Measured vs modeled in the CAPA report

**[VERIFIED]** The report's "Temperature Statistics" table is the modeled raster, not the measurements:

| | Report | Raster | Measured |
|---|---|---|---|
| Morning min / max / mean | 71.8 / 82.7 / 74.5 | 71.80 / 82.71 / 74.54 | 71.60 / 84.38 / 75.09 |
| Afternoon | 87.3 / 102.2 / 90.8 | 87.26 / 102.33 / 90.75 | 87.26 / 102.56 / 91.30 |
| Evening | 78.7 / 91.1 / 84.0 | 78.73 / 91.09 / 83.98 | 78.62 / 91.58 / 84.77 |

- The "maximum heat measured during the traverses was 102.3°F" is the raster maximum (102.33). The highest measured value is 102.56°F.
- The 15°F "highest concurrent differential" matches the raster range (15.07).
- 102.2 in the table vs 102.3 in the text: the raster value is 102.33, so 102.2 looks like a transcription error. **[INFERRED]**

This is exactly the measured/modeled distinction the brief asks us to establish, and the vendor's own report blurs it.

## 5. The published surface at the traverse points

Residual = measured - raster value at the point's 10 m cell, after dedup.

| | Bias | MAE | RMSE | r² |
|---|---|---|---|---|
| Morning T | +0.003 | 0.053 | 0.119 | 0.994 |
| Afternoon T | +0.001 | 0.097 | 0.219 | 0.982 |
| Evening T | -0.000 | 0.066 | 0.152 | 0.990 |
| Afternoon HI | +0.000 | 0.161 | 0.330 | 0.978 |

- **[VERIFIED]** The median absolute residual is 0.03 to 0.05°F, below the sensor's 0.1°C (0.18°F) resolution. Only 0.4 to 0.6% of residuals are exactly zero, so measurements were not written into the raster; the raster is a fit that nearly memorises its training points.
- **[VERIFIED]** Traversed 10 m cells are 0.45% (afternoon) to 0.55% of the raster's valid area.
- **[INFERRED]** The traverse points were the model's training data. So these residuals are in-sample and say nothing about error away from the routes.

**Consequence for the plan:** handoff Path B step 1 (residual vs distance to nearest observation) cannot be built from these residuals. At every traverse point the distance is about zero and the residual is about zero by construction. An error-vs-distance curve needs held-out predictions, which means refitting something. See §8.

## 6. Sponsor hexagon heat

- **[VERIFIED]** Hex heat fields equal zonal means of the CAPA rasters (645 non-zero hexes; MAE 0.0014 to 0.0019°F, max 0.16°F on slivers). The sponsor heat is model output end to end.
- **[VERIFIED]** 37 hexes have heat = 0 on all six fields (the classmate's count is confirmed). All 37 have **zero raster coverage**: they lie outside CAPA's model domain. Mostly Harbor Islands (lon up to -70.925, IDs `AN` to `AV`), plus `A-24`, `A-25`, `D-29`. Median area about 4 ha. These are no-data coded as 0, not traverse gaps. A LISA test on them is not needed; exclude them as out-of-domain and report the excluded area.
- **[VERIFIED]** 57 more hexes have under 95% raster coverage, so their heat value averages only part of the hex.
- **[VERIFIED]** Afternoon: 469 of 682 hexes contain no traverse point (432 of the 645 with heat values). The distance from a hex interior point to the nearest measurement has median 532 m, p90 3.0 km, max 7.5 km.
- Per-hex audit table: `outputs/hex_heat_audit.csv`.

## 7. Sponsor file notes for the audit memo

- **[VERIFIED]** All geometry is EPSG:2249 (US survey feet). `Shape_Area` 2,690,977 sq ft = 25.0 ha. Area fields are in sq ft.
- **[VERIFIED]** The join key is `GRID_ID` in HEX19 files but `Hexagons_2` in HEX24.
- **[VERIFIED]** `Change_Per` (relative change) reaches +4,758% in HEX19 and +2,065% in HEX24, on tiny baselines. `Change_P_1` looks like percentage-point change. Confirm against the data dictionary.
- **[OPEN]** 2019 canopy area appears three ways: HEX19 `TreeCano_1` mean 525,106, HEX19 `Can_A` 524,868, HEX24 `TreeCanopy` 525,199. Small, but they need reconciling against the dictionary.
- **[VERIFIED]** `landcover_2019_boston.tif` has no embedded CRS. Its bounds fit EPSG:2249 at 1 ft pixels **[INFERRED]**, classes 0 to 7, Boston only.
- **[VERIFIED]** Acquisition: Analyze Boston CKAN `package_show`, dataset modified 2026-02-24, license "not specified". SHA-256 in `data/raw/analyze_boston/SHA256SUMS.txt`.
- The Heat Watch readme inside the zip is 213 B (UTF-8 BOM, CRLF). The loose copy is 200 B. Same text.

## 8. Plan revision (proposal, not decided)

Path A: not possible as written, because no predictors are shipped.

Path B as written: step 1 does not work (see §5). Steps 2 and 3 still stand, with care: canopy vs in-sample residual is weak evidence, but the coverage and confidence map is solid.

Proposed replacement for the validation core:

1. **Model-free check:** a variogram of the measurements, per period. It shows how far a measurement actually informs its neighbourhood and gives a defensible distance threshold for trust / caution / extrapolated.
2. **Reconstruction:** a CAPA-style `ranger` random forest on region-wide predictors (multi-radius buffers, following the vendor's description), validated two ways: random 70:30 and spatial blocks. Report the gap and the error-vs-distance curve from the block holdout. This is a reconstruction, not CAPA's model, and must be labelled as one.

Decisions needed:
- **Predictor source:** the sponsor land cover covers Boston only (66% of points), while Sentinel-2 summer 2019 covers everything and is closer to CAPA's "10 m, ten bands".
- **R or Python** for the reconstruction (`ranger` is R; CAPA used it).
- **What to do with the `case` clusters** (22 am, 137 ev).

---

## 9. Sponsor data dictionary vs the data (added later in session 01)

Source: the public Google Doc linked from Analyze Boston, "Published: December 2025", exported to `data/raw/data_dictionary/`.

What it says about how the data were made:
- Canopy and land cover: by the University of Vermont Spatial Analysis Laboratory, commissioned by Boston Parks and Recreation. 2019 land cover is "primarily based on 2018 NAIP, 2019 Orthos, and 2019 LiDAR", 7 classes, stated cell size 0.5 ft. Canopy change raster: 1 = no change, 2 = gain, 3 = loss.
- Heat: "mean values of each Heat Watch program dataset" per hexagon and tract, July 2019. Credited to the Museum of Science and the Helmuth Lab. CAPA built the model but is credited only as the program. Not updated for 2019 to 2024 "because no new modeling has been conducted since 2019".

Where the dictionary is wrong, checked against HEX19 files:
- **[VERIFIED]** `Mean_p2_T_` / `Mean_p2_HI` are documented as the "average of all times (6 am, 3 pm, 7 pm)". They are the **afternoon (3 to 4 pm)** surface: zonal match to the afternoon raster at 0.002°F MAE; median 91.15 vs 83.56 for a three-period average. Anyone trusting the dictionary would mislabel the hottest period as a daily average.
- **[VERIFIED]** Area fields are documented in acres. They are in **US square feet**: a full hex is 2,690,978 sq ft = 25 ha = 61.8 acres.
- **[VERIFIED]** `Change_Area` is documented as "the sum of the gain, loss, and no change areas". It is **Gain - Loss** (exact).
- `Mean_ev_T` is documented as "Average morning (7 pm)". This is a typo; the field is `Mean_ev_T_`.
- **[VERIFIED]** The `landcover_2019_boston.tif` shipped has a cell size of 1.0 map unit, not the documented 0.5 ft. **[INFERRED]** The unit is US feet, so cells are 1 ft.

Field name mapping (dictionary names were truncated to 10 characters), **[VERIFIED]** by exact arithmetic:

| File field | Dictionary name | Meaning |
|---|---|---|
| `TreeCanopy` | TC_2014 | canopy area 2014, sq ft |
| `TreeCano_1` | TC_2019 | canopy area 2019, sq ft |
| `TreeCano_2` | CC_2014 | canopy % 2014 (of LandArea) |
| `TreeCano_3` | CC_2019 | canopy % 2019 = 100 x TreeCano_1 / LandArea |
| `Change_Are` | Change_Area | TreeCano_1 - TreeCanopy = Gain - Loss |
| `Change_Per` | Rel_Change | relative %, 100 x Change / TC_2014 |
| `Change_P_1` | Abs_Change | percentage points, TreeCano_3 - TreeCano_2 |

Note: `Can_P` (land cover table) and `TreeCano_3` are both "2019 canopy %" but use different denominators (Total_A incl. water vs LandArea excl. water).

---

## 10. Session 02 (15 Oct 2026): clean analysis layer

Built `data/processed/` with `scripts/10_build_clean.py`; field guide in `data/processed/README.md`, counts in `build_log.json`. Environment pinned in `requirements.txt`.

- **[VERIFIED]** HEX19_Heat, HEX19_Land and HEX24_Land join 682/682 on `GRID_ID` / `Hexagons_2`, with identical geometry and FID order.
- **[VERIFIED]** The 2019 canopy baseline differs between packages: HEX19 `TreeCano_1` vs HEX24 `TreeCanopy`, median 0.006 ha, max 0.31 ha per hex; city totals 3,327.1 vs 3,327.7 ha. The 2019 to 2024 analysis reprocessed 2019. Do not chain the two change periods off one baseline.
- **[VERIFIED]** Land area differs between packages by up to 6.86 ha in one hex (median 0.005 ha). Canopy % denominators are not identical across periods.
- **[VERIFIED]** Citywide canopy, area-weighted: 26.6% (2019, 2014-19 package) and 27.2% (2024).
- **[VERIFIED]** 184 hexes are under half a full hexagon (classmate's ~190 is close).
- **[VERIFIED]** HEX24 arithmetic matches the same field mapping as HEX19 (§9).
- **[VERIFIED]** Distance from CAPA's raster cells to the nearest reading: afternoon median 1,015 m, and only 9.7% of the raster lies within 100 m of a reading (am 12.0%, ev 11.9%). For in-domain hexes the mean distance has median 464 m and p90 2.4 km.
- Minority `case` rows after dedup: 21 am, 136 ev (was 22 / 137 before dedup).

## 11. Session 02: variogram of the measurements

Scripts: `scripts/11_variogram.py` (bins and fits in `outputs/variogram/`), `scripts/12_plot_variogram.py` (`outputs/variogram/variogram_rms.png`). Primary variant A: linear time trend removed, pairs under 60 s apart excluded (same car), `case` minority rows excluded.

- **[VERIFIED]** Within-hour drift is large relative to the spatial spread: am +2.1°F/h, af +0.6°F/h, ev -2.7°F/h, against an SD of about 1.5°F. **[OPEN]** Whether CAPA corrected for it is undocumented.
- **[VERIFIED]** Morning and evening: a reading from a different pass stands in for a spot within about 250 to 500 m with a typical difference of 0.7 to 0.8°F. It stays better than the citywide average out to about 2.3 to 2.5 km. There is no sill within 6 km (citywide gradient), so the fitted exponential ranges are not meaningful and are not used.
- **[VERIFIED]** Afternoon: a reading from a different pass is never better than the citywide average (1.6°F), even at the same spot. Readings within 25 m and 1 to 5 minutes apart differ by a median of 1.6°F (rms 2.0), against 0.4°F in am and ev.
- **[VERIFIED]** Same-car neighbours 1 s apart agree closely in every period (afternoon about 0.55°F at 10 m), which is what a random 70:30 holdout rewards.
- **[VERIFIED]** CAPA's raster reproduces same-spot disagreement: for af pairs within 25 m and 1 to 5 min apart, corr(measured diff, raster diff) = 0.78, and the raster changes by a median of 0.68°F over 25 m or less. **[INFERRED]** The model fits pass-to-pass noise as if it were spatial structure.
- **[OPEN]** Cause of afternoon noise: sensor offsets between cars (possibly the merged `CAPA09_pm_2` input), sun and shade on the sensor, afternoon turbulence, or real micro-scale differences at intersections. Next check: reconstruct car tracks and estimate per-track offsets at crossings.
- Proposed trust bands for am / ev: under 250 m close; 250 m to 2.5 km some information; over 2.5 km no better than the city average. Afternoon bands are on hold until the noise source is known.

## 12. Session 02: car track check (afternoon noise source)

Script: `scripts/13_tracks.py` (outputs in `outputs/tracks/`). Tracks were linked second by second with optimal assignment and a motion gate; gaps up to 180 s allowed.

- **[VERIFIED]** At most 10 / 10 / 11 tracks run at once (am / af / ev), consistent with about ten cars. Linking leaves 69 to 79 fragments per period; 96 to 97% of readings fall in fragments of 120+ readings.
- **[VERIFIED]** The speed field works out to 0.282 m/s per unit in all three periods. **[INFERRED]** Speed is in km/h (0.278 m/s), so the shipped filter is 8 to 60 km/h.
- **[VERIFIED]** Afternoon, same car back at the same spot (within 25 m) 1 to 5 minutes later: median disagreement 1.63°F (n = 1,028). Morning 0.29°F, evening 0.67°F. The afternoon noise is mostly within one sensor, so it is **not** mainly one miscalibrated car or the merged `CAPA09_pm_2` input.
- **[VERIFIED]** Morning: different cars disagree more than the same car (0.79 vs 0.29°F at 1 to 5 min), so between-sensor offsets of roughly 0.5°F exist there.
- **[VERIFIED]** Afternoon only: within a track, slow readings (8 to 15 km/h) run 0.17°F above the car's own 2-minute running mean and fast ones (45 to 60 km/h) 0.13°F below. This is consistent with sun heating poorly ventilated sensors but far too small to explain 1.6°F. The pair-based speed comparison points the other way, so the speed effect is small and not clean.
- **Per-car offsets are not reported.** Routes rarely cross: only 9 to 11 track pairs met enough times, which is barely more equations than unknowns. The "after correction" improvement is in-sample fitting.
- **[INFERRED]** Leading explanation: real minute-scale afternoon fluctuation at street level (sun and shade, convective plumes), possibly plus sensor lag when a car passes a spot in the opposite direction. Either way it cannot be removed with a per-car correction.
- **[INFERRED]** Consequence: a single afternoon pass pins the temperature at a spot only to about ±1.5 to 2°F. CAPA's map matching each reading to 0.1°F is fitting that noise. Afternoon trust should depend on how many independent passes support a value, not only on distance.
- **[OPEN]** Evening oddity: same car revisits disagree more than different cars (0.67 vs 0.20°F at 1 to 5 min). Not yet explained; the 136 `case` minority rows were not excluded in this check.

## 13. Session 02: Sentinel-2 predictors and reconstruction

Decisions (user, 15 Oct 2026): predictors from Sentinel-2; Python throughout.

**Imagery** (`scripts/14_get_sentinel2.py`, provenance in `data/raw/sentinel2/s2_provenance.json`):
- Element 84 Earth Search STAC (AWS open data), `sentinel-2-l2a`, processing baseline 05.00 items `S2B_19TCG_20190727_1_L2A` and `S2B_19TCH_20190727_1_L2A`; gap fill from `S2A_19TCG/TCH_20190719_1_L2A`.
- 27 July 2019 is the closest clear date before the 29-30 July campaign. Over our area it has 0.20% problem pixels by SCL, against 2.0% on 29 July. Composite: 99.84% from 27 July, 0.09% from 19 July, 0.07% unfilled.
- Ten bands (B02, B03, B04, B05, B06, B07, B08, B8A, B11, B12), the 10 m and 20 m set, which matches CAPA's "ten spectral bands". 20 m bands resampled bilinearly to 10 m on CAPA's own grid (EPSG:32619, same origin) plus a 1.5 km margin.
- **Gotcha:** Earth Search items carry `earthsearch:boa_offset_applied: True` but still list `offset: -0.1` in `raster:bands`. Applying the listed offset double-counts it (negative reflectances). Reflectance = DN x 1e-4.

**Features** (`scripts/15_features.py`): mean of each band within 15 disks (10, 20, 30, 50, 75, 100, 150, 200, 300, 400, 500, 650, 800, 1000, 1200 m), 150 features per reading. **ASSUMPTION:** CAPA publishes neither the radii nor whether they used rings or disks. Check Voelkel & Shandas (2017) before the report.

**Reconstruction check:** sklearn random forest (300 to 500 trees, mtry = floor(sqrt(150)) = 12, min_samples_leaf 5) on afternoon `t_f`, random 70:30: R² 0.955, squared Pearson r 0.962. CAPA reports 0.96 for afternoon temperature. **[VERIFIED]** The reconstruction matches CAPA's headline number under CAPA's own test.

## 14. Session 02: the fair test

Script: `scripts/16_fair_test.py` (results in `outputs/fair_test/`: `cv_summary.csv`, `error_by_distance*.csv`, `oof_predictions.parquet`), chart `scripts/17_plot_fair_test.py` -> `outputs/fair_test/fair_test.png`. CAPA-style random forest on 150 Sentinel-2 buffer features; target `t_f` as measured; `case` minority excluded. Out-of-sample R² = 1 - SSE/SST over pooled out-of-fold predictions.

| R² (RF) | Random 70:30 | 250 m blocks | 500 m | 1 km | 2 km | 4 km | CAPA reported |
|---|---|---|---|---|---|---|---|
| Morning | 0.983 | 0.846 | 0.774 | 0.675 | 0.595 | 0.499 | 0.98 |
| Afternoon | 0.945 | 0.620 | 0.415 | 0.289 | 0.200 | 0.091 | 0.96 |
| Evening | 0.969 | 0.765 | 0.650 | 0.543 | 0.394 | 0.210 | 0.98 |

- **[VERIFIED]** Under CAPA's random 70:30 the reconstruction reproduces CAPA's reported R² in all three periods (within 0.01 to 0.02). Under geographic holdouts, which the sponsor's brief requires, accuracy falls steadily with block size. At 4 km blocks (median distance from a test reading to the nearest training reading about 1 km) the afternoon model explains 9% of the variation; RMSE 1.50°F against 1.63°F for the city average.
- **[VERIFIED]** In the random split, simply copying the nearest training reading (1-NN) scores as well as the random forest (afternoon R² 0.954 vs 0.945; median distance to that neighbour 8.6 m). The random test cannot tell a satellite model from copying the neighbour. 1-NN also beats the forest for blocks up to 500 m; the forest only wins once readings are 1 km or more away, and in the afternoon both are weak there.
- **[VERIFIED]** Detrending for time barely changes the afternoon results; it helps morning and evening at large blocks (4 km: am 0.65, ev 0.48).
- **[VERIFIED]** Skill vs distance to the nearest training reading (error removed relative to the city average, pooled over all splits): afternoon 0.90 at under 25 m, 0.60 at 50 to 100 m, 0.35 at 100 to 250 m, 0.18 at 250 to 500 m, 0.13 at 0.5 to 1 km. Morning stays at 0.5 or more out to 2 km; evening drops to about 0.1 to 0.2 beyond 1 km.
- **[VERIFIED]** Share of the Boston-area map by distance to the nearest 3 pm reading: 15% within 100 m, 34% within 250 m, 66% beyond 250 m, 21% beyond 1 km.
- **[INFERRED]** For most of Boston, the afternoon heat value carries little more information than the citywide average, by this test. The test holds out streets, so it measures prediction at unseen streets. Off-road locations (parks, rooftops, yards) differ in land cover from anything driven, so accuracy there is unlikely to be better and cannot be checked with this data.
- Caveats to state in the report: this is a reconstruction (own radii, sklearn rather than ranger, all 150 features rather than CAPA's per-band selection), so it shows how a model built CAPA's way behaves, not CAPA's exact numbers. It matches CAPA under CAPA's test, which is the basis for the comparison.

---

## 15. Session 03 (26 Oct 2026): Stage 3 trust label

Proposal Stage 3 (`deliverables/Proposal_Design_Methodology_Jothimani.docx`). Scripts: `15_features.py` (now also samples a 30 m grid of CAPA cells, `--grid-ref`), `18_aoa.py`, `19_trust_label.py`, `20_plot_trust.py`. Outputs in `outputs/aoa/` and `outputs/trust/` (`hex_trust.csv`, `trust_map.png`, `hex_neighborhood.csv`).

Note: `outputs/features/point_features.parquet` was regenerated as float32 with the same radii; the fair test in §14 used the earlier float64 file. Differences are rounding only.

**Area of applicability** (Meyer & Pebesma 2021; importance-weighted standardised predictors, PCA to 99.5% variance (9 to 13 components), threshold = upper boxplot whisker of cross-validated DI with the 1 km block folds):
- **[VERIFIED]** About 92% of 30 m map cells fall inside the AOA in every period (af 91.5%). Thresholds from 250 m / 4 km folds give 77% / 97% for af; afternoon labels change for 25 / 12 of 636 hexes.
- **[VERIFIED]** Afternoon only: at a fixed distance band, error rises with DI. For 250 m to 1 km, test RMSE is 1.22 / 1.56 / 2.12°F for low / mid / near-threshold DI; under 100 m it is 0.90 / 1.29°F. Morning and evening show no such pattern. DI adds information beyond distance in the afternoon only.
- **[VERIFIED]** Hexes more than half outside the af AOA (58) are open ground: median buildings 0.7% vs 18.8%, roads 4.4% vs 14.4%, grass 28.9% vs 15.2% for hexes under 5% outside.
- **[VERIFIED]** The afternoon forest relies most on the widest buffers (NIR and red-edge at 0.8 to 1.2 km), i.e. neighbourhood-scale greenness.

**Label rule (DRAFT, editorial calls open):** per 30 m cell, expected skill = fair-test skill at the cell's distance to the nearest training reading (isotonic, bins with n >= 1,000, clipped to [0, 1]), set to 0 outside the AOA. Hex expected skill = mean over its cells. Trust >= 0.5, caution 0.2 to 0.5, extrapolated < 0.2. A hex with no reading of that period inside is capped at caution. 'No data' = 37 hexes outside CAPA's map; 'too small' = 9 slivers (0.01 to 0.23 ha) with no 30 m cell.

| Period | Trust | Caution | Extrapolated | Capped by reading rule |
|---|---|---|---|---|
| Morning | 255 | 334 | 47 | 280 |
| Afternoon (primary) | 73 | 200 | 363 | 3 |
| Evening | 254 | 237 | 145 | 47 |

- **[VERIFIED]** Afternoon, by area of in-domain hexes: trust 11.6%, caution 35.5%, extrapolated 52.8%; area-weighted expected skill 0.26.
- **[VERIFIED]** Cut-off sensitivity, afternoon: strict (0.6 / 0.25) gives 24 trust, lenient (0.4 / 0.15) gives 149. The trust count is sensitive to the cut-off; the extrapolated count less so (401 / 283). The dashboard should show the continuous expected skill as well as the label.
- **[VERIFIED]** Worked example holds: L-11 (Allston-Brighton) trust in all periods, expected skill 0.72; AE-7 (East Boston) extrapolated in af, expected skill 0.08.
- **[VERIFIED]** Of the 50 hottest full-size hexes at 3 pm, 19 have no afternoon reading; labels trust 14, caution 20, extrapolated 16.

**Coverage by neighbourhood** (City BPRD neighbourhoods, `NBHD_wAP19`):
- **[VERIFIED] East Boston (79 hexes, 1,220 ha) and Charlestown (26 hexes, 354 ha) have no Heat Watch readings in any period.** The published dataset still gives every one of their hexes six heat values. Both are 100% extrapolated at 3 pm.
- **[VERIFIED]** Fenway/Longwood has 395 morning and 416 evening readings but none in the afternoon; 95% of its area is extrapolated at 3 pm.
- **[VERIFIED]** The afternoon's ~3,000 fewer readings than the morning come mostly from Dorchester (-709), Cambridge/Brookline (-687), South Boston (-449), Mattapan (-425, from 631 to 206), Fenway (-395) and Back Bay/Beacon Hill (-309).
- **[VERIFIED]** Share of afternoon area extrapolated: Mattapan 74%, Dorchester 61%, Roslindale 57%, West Roxbury 51%, Hyde Park 43%, Roxbury 34%; lowest in Central Boston 9%, Allston-Brighton 18%, South End 20%, South Boston 21%.
- **[INFERRED]** A missing or failed afternoon route through Fenway/Back Bay and reduced afternoon coverage in Mattapan and Dorchester may relate to the 20 Sept 2019 merge of `CAPA09_pm_2`. Not tested.
- **[OPEN]** Whether thinner coverage aligns with tract demographics is the proposal's social responsibility test; it needs the ACS data (Stage 4).

**Buffer-size check** (`outputs/features_vs/`, `outputs/fair_test_vs/`): radii 50 to 500 m by 50 plus 600 to 1,000 m by 100, i.e. 15 radii in Voelkel & Shandas's stated 50 to 1,000 m range (exact values assumed).
- **[VERIFIED]** The random 70:30 R² is unchanged (af 0.949 vs 0.945). Every block result is 0.02 to 0.05 *lower* with the paper's range (af 4 km blocks 0.044 vs 0.091; 1 km 0.248 vs 0.289). Our main 10 m to 1.2 km set is, if anything, slightly generous to CAPA's approach. Conclusions unchanged; the main set stays as documented in the proposal.

---

## 16. Session 03: Stage 2C canopy change

Script `scripts/22_canopy_change.py` -> `outputs/canopy_change/`. Each period inside its own package.

| | 2014-2019 | 2019-2024 |
|---|---|---|
| City canopy (share of land) | 26.60% -> 26.62% | 26.66% -> 27.15% |
| Change | +0.02 pp (+0.07% relative) | +0.49 pp (+1.84% relative) |
| Gross gain / loss | 372 / 370 ha | 431 / 370 ha |
| Net | +2.3 ha | +61.1 ha |
| Gross turnover / net | 323x | 13x |
| Hexes net gain / loss | 391 / 253 | 429 / 216 |

- **[VERIFIED]** Net change hides large churn: 2019-2024 gained 431 ha and lost 370 ha for a net 61 ha. Loss is about the same in both periods (370 ha); the improvement after 2019 comes from more gain.
- **[VERIFIED]** Full-size hexes, 2019-2024 pp change: median +0.41, 5th to 95th percentile -1.81 to +2.72.
- **[VERIFIED]** Relative and percentage-point rankings disagree: the top 10% by relative gain and the top 10% by pp gain share only 15 of 49 full-size hexes; 22 of the 49 top relative gainers started under 5% canopy. Example: AF-13 shows +67% relative change, which is +0.36 pp, or 0.06 ha. 38 hexes have no relative change at all (zero starting canopy).
- Largest pp gains 2019-2024 (full-size): AO-17 +11.7, AK-16 +6.1, Q-23 +4.8, AG-18 +4.7, AA-10 +4.4. Largest losses: H-28 -4.7, Y-26 -3.6, V-27 -3.4, P-28 -3.0, U-25 -3.0.

## 17. Session 03: Stage 2A association model

Script `scripts/21_association.py` -> `outputs/association/` (`association_report.json`, `coefficients.csv`). Outcome: sponsor afternoon temperature. Predictors: 2019 land-cover shares per 10 percentage points. Sample: 636 hexes (in CAPA's map, not too small). All results are associations.

**Main model** (WLS by area, HC1 errors, grass reference): R² 0.655. Per 10 pp: canopy -0.14°F (-0.20 to -0.08), building +0.34, road +0.31, paved +0.20, soil +0.18, water -0.07 (n.s.). Max VIF 2.48.
- With impervious as the reference: canopy -0.42°F per 10 pp (-0.44 to -0.39), grass -0.29, water -0.36, soil -0.13. R² 0.645.

**Spatial diagnostics** (493 hexes at >= 50% of full size; KNN-6 row-standardised):
- **[VERIFIED]** OLS residuals are strongly clustered: Moran's I 0.40 (p < 1e-60). LM error 252, LM lag 307; robust LM error 24.3, robust LM lag 79.1, so **spatial lag** is chosen by Anselin's rule. rho = 0.746. Residual Moran's I after the lag model: 0.073 (p = 0.003), much reduced but not zero.
- **[VERIFIED]** Total impacts per 10 pp (grass reference): canopy +0.06, building +0.58, road +0.62, paved +0.43, water -0.20. Impervious reference: canopy total impact -0.49°F per 10 pp.
- **[INFERRED]** In the published surface, trees and grass are nearly interchangeable once spatial dependence is accounted for; vegetation vs pavement is what matters. A plausible reason is that 10 m satellite predictors see greenness and cannot separate tree canopy from lawn well. This contrasts with Ziter et al. (2019), who measured air temperature directly and found canopy associations larger than impervious ones. Not tested.

**Geographic validation of the hexagon model** (area-weighted out-of-sample R²): random 5-fold 0.635, 2 km blocks 0.602, 4 km blocks 0.548 (in-sample 0.655).
- **[INFERRED]** The published values stay predictable from land cover even in unseen areas. That is expected if the surface is largely a function of land cover, and contrasts with the fair test, where *measured* temperature was not predictable far from readings.

**By trust label** (WLS, grass reference): all 636: canopy -0.14 (R² 0.66). Trust (73): +0.17 (-0.23 to +0.58), R² 0.59. Caution (200): -0.28 (-0.43 to -0.14). Extrapolated (363): -0.12 (-0.19 to -0.06), R² 0.68.
- **[VERIFIED]** In the 73 trusted hexes the canopy association is not distinguishable from zero. With n = 73 this is not evidence that it is absent.

**Circularity, version A** (91 hexes with >= 50 afternoon readings, hex land cover): land cover explains 22% of variation in measured readings averaged per hex, 22% of CAPA's raster at the same reading locations (corr 0.994 with measured, i.e. in-sample), and 43% of the published whole-hex values. Canopy coefficients are all n.s. Confounded: measured averages carry pass-to-pass noise.

**Circularity, version B (headline)**: within CAPA's own afternoon map, in 141 hexes with at least 20 cells of each, comparing 30 m cells within 50 m of a reading (on the driven streets) with cells more than 200 m away. Each zone is described by its **own** land cover, sampled from the City's 2019 land-cover raster (81 samples per cell; road share 22% near vs 14% far confirms alignment).

| | On driven streets | Away from streets |
|---|---|---|
| R² of land cover | 0.38 | 0.64 |
| Canopy, °F per 10 pp | -0.07 (-0.32 to +0.17) | -0.27 (-0.39 to -0.16) |
| SD of map values | 1.29 | 1.03 |

- **[VERIFIED]** The R² gap is +0.25 (hex bootstrap 95% CI +0.13 to +0.37). Hexes were resampled independently, so this CI is optimistic under spatial dependence.
- **[VERIFIED]** The canopy intervals overlap, so a difference in the canopy coefficient itself is not established. On the streets it is not distinguishable from zero.
- **[INFERRED]** In the published surface, the land-cover pattern is markedly tighter where no thermometer went. Part of the lower on-street R² is pass-to-pass noise that the model reproduced at reading locations (§12). A genuinely stronger canopy signal inside parks and yards is physically plausible (Ziter et al.) but cannot be checked with this data. Either way, the cleanest part of the canopy-heat pattern in the sponsor's table lives in places no one measured.

---

## 18. Session 03: Stage 4 screening scores (dashboard not yet built)

Script `scripts/23_screening.py` -> `outputs/screening/` (`hex_screening.csv`, `screening_report.json`).

**Census data blocked:** the Census API now requires a key (`X-DataWebAPI-KeyError`, redirect to `missing_key.html`). The user is to save a free key to `.census_api_key` in the project folder. **[VERIFIED]** CT19 has 211 tracts: 181 in Suffolk (25025), 18 in Norfolk (25021), 12 in Middlesex (25017), clipped at the city line (smallest about 0 ha). CT24 has 240. Tract vintage against ACS 2015-2019 is still unchecked because of the key.

**Design (DRAFT):** 493 eligible hexes (in CAPA's map, at least half a full hexagon; 143 under half size, 37 no data and 9 too small not ranked). Four criteria as percentile ranks: afternoon heat, low 2024 canopy, 2024 impervious, gross canopy loss 2019-2024 as a share of land. Priority set = top 10% (49 hexes). 10,000 Dirichlet weight draws with alpha = 1 (any weighting) and alpha = 4 (near equal).

- **[VERIFIED]** Weight sensitivity is large. Alpha = 1: **no hexagon** is in the priority set in 90% or more of weightings; 39 are in it more than half the time, 207 at least once. Alpha = 4: 8 stable core (90%+), 37 likely (50 to 90%), 50 contested (10 to 50%).
- **[VERIFIED]** Double counting: Spearman correlations heat-impervious 0.80, heat-low canopy 0.69, low canopy-impervious 0.79. PCA eigenvalues 2.73 / 0.85 / 0.27 / 0.15, so the **effective number of criteria is 1.93**, not 4. 65% of the heat percentile is explained by the canopy and impervious percentiles.
- **[VERIFIED]** The heat criterion still changes the top of the list: the equal-weight top 49 with and without heat share 24 hexes; heat-only vs land-cover-only top sets share 20.
- **[VERIFIED]** Canopy loss runs against the other criteria (-0.27 to -0.50): loss happens where canopy exists. **[INFERRED]** One combined score blends two different goals, protection (where canopy is being lost) and expansion (hot, paved, low canopy). The brief names both, which argues for two screens.
- **[VERIFIED]** Trust inside the equal-weight top 49: 11 trust, 19 caution, 19 extrapolated. Alpha = 4 stable core (8): 2 trust, 4 caution, 2 extrapolated. Top 49 by neighbourhood: South Boston 16, Allston-Brighton 9, Dorchester 7, plus 3 in East Boston and 2 in Charlestown (never measured).

**Two screens** (user decision 26 Oct 2026: two screens, interactive web page, rank only hexes at least half size). Expansion = heat, low 2024 canopy, impervious 2024. Protection = gross loss 2019-2024 (share of land), net decline 2019-2024 (pp), heat. Same 493 eligible hexes, priority set 49 per screen.

| | Expansion | Protection |
|---|---|---|
| Stable core (alpha 4 / alpha 1) | 40 / 31 | 25 / 10 |
| Effective number of criteria | 1.39 of 3 | 2.29 of 3 |
| Heat R² from the other criteria | 0.65 | 0.14 |
| Equal-weight top 49, same without heat | 40 | 28 |
| Top 49 by af trust | 8 trust / 18 caution / 23 extrapolated | 5 / 16 / 28 |
| Top 49 by neighbourhood | South Boston 20, East Boston 10, Allston-Brighton 5, Central 5 | Dorchester 22, Mattapan 8, Allston-Brighton 7, Roxbury 5 |

- **[VERIFIED]** Only 2 hexes are in both equal-weight top sets: the screens pick out different places.
- **[VERIFIED]** Expansion is stable across weightings *because* its criteria are nearly redundant (effective 1.39); heat adds little (40 of 49 unchanged without it). Its stability is not evidence of robustness to independent considerations.
- **[VERIFIED]** 10 of the 49 expansion priorities are in East Boston, which has no readings in any period; their heat criterion is entirely modeled.
- **[VERIFIED]** The protection screen's top 49 are concentrated in Dorchester and Mattapan, where afternoon coverage is thinnest (§15); 28 of 49 are extrapolated.

**Dashboard prototype v1** (26 Oct 2026): `dashboard/template.html` + `scripts/24_build_dashboard.py` -> `outputs/dashboard/canopy-screen.html`, shared privately during development (link retired; the public dashboard is in §22). Two screens with live weight sliders, map views (priority score, robustness across weightings, heat trust), trust marked by pattern, a per-hexagon card with a plain-language recommendation, and the priority list. **[VERIFIED]** The page's equal-weight top 49 matches Python exactly for both screens. The census overlay is pending (API key).

---

## 19. Session 04 (28 Nov 2026): census equity test

Scripts `scripts/26_get_acs.py` (download) and `scripts/27_equity.py` -> `outputs/equity/` (`exposure.csv`, `tract_table_2019.csv`, `tract_tests.csv`, `hex_acs.csv`, `equity_report.json`, `run.log`). Descriptive only; no causal or health claims.

**Data [VERIFIED]:** ACS 5-year 2015-2019 (primary, matches the 2019 campaign) and 2020-2024 (sensitivity), Suffolk tracts, pulled 28 Nov 2026 with the key in `.census_api_key` (never written to disk). CT19 is the 2010 tract vintage: all 180 Boston tracts in it match ACS 2015-2019 exactly. CT24 is the 2020 vintage: all 207 match ACS 2020-2024. Dropped: the 30 out-of-county pieces (all under 2 ha) and the Winthrop / Revere slivers (`25025180500`, `25025170800`). The only Boston tract not in CT19 is `25025990101` (harbor water, 67 residents). Allocated total 684,312 vs the ACS city total 684,379.

**Method (DRAFT):** tract counts spread over the 30 m trust grid in proportion to building footprint (2019 land cover class 5; 23.6 km² on the grid vs the sponsor's 23.9). Each cell takes its hexagon's labels. Exposure = share of a group living in cells with the outcome. Uncertainty from 1,000 draws of the ACS margins, leave-one-neighbourhood-out, land-area allocation, strict / lenient cut-offs and the 2020-2024 vintage.

| Residents (ACS 2015-19) | All | White | Black | Hispanic | Asian | Income Q1 | Income Q5 |
|---|---|---|---|---|---|---|---|
| Live where 3 pm heat is extrapolated | 47.5% | 42.2% | 53.7% | 55.7% | 41.8% | 48.9% | 35.1% |
| Live in a 3 pm "trust" hexagon | 15.8% | 19.7% | 10.6% | 12.0% | 17.8% | 11.1% | 26.5% |
| Live in a never-measured neighbourhood | 9.8% | 10.1% | 1.4% | 21.3% | 5.8% | 2.0% | 10.2% |
| Mean hexagon canopy 2019 | 23.0% | 22.2% | 26.3% | 22.8% | 19.6% | 20.7% | 22.8% |
| Live in a protection priority with extrapolated heat | 8.2% | 2.9% | 20.2% | 8.2% | 5.0% | 7.0% | 0.4% |

(White, Black and Asian are non-Hispanic; Hispanic or Latino is any race. Nobody lives in a "no data" hexagon.)

- **[VERIFIED]** Black and Hispanic residents are more likely than White residents to live where the 3 pm map is extrapolated: gaps +11.6 pp (ACS 95% 10.3 to 12.8) and +13.5 pp (12.2 to 15.0). These hold with land-area allocation (+10.2, +12.2) and the 2020-2024 ACS (+12.4, +13.5). Dropping any single neighbourhood leaves at least +7.7 pp (without Dorchester) and +5.9 pp (without East Boston). The strict cut-offs widen the gaps (+12.8, +14.3). The lenient cut-offs shrink the Black gap to +3.5 pp but keep the Hispanic gap at +11.5.
- **[VERIFIED]** Where the gaps come from: 32% of all Black Bostonians live in extrapolated hexagons in just Dorchester (55% extrapolated) and Mattapan (74%). 20% of all Hispanic Bostonians live in East Boston, which was never measured at any time of day. White residents' exposure is more spread out, led by Fenway/Longwood (96% extrapolated, no 3 pm readings), East Boston, Charlestown and Dorchester.
- **[VERIFIED]** The gap is a 3 pm problem. At 7 am almost nobody lives in extrapolated areas (0.9%). At 7 pm Hispanic residents are at 22% vs White 10% (East Boston again), while Black residents are at 3%.
- **[VERIFIED]** Double burden: 28 protection-priority hexagons (canopy being lost) have extrapolated 3 pm heat. 56,400 people live there, 56% of them Black, mostly in Dorchester (33,600) and Mattapan (10,300). 20.2% of Black Bostonians live in one, vs 2.9% of White Bostonians (gap +17.3 pp, at least +9.3 without Dorchester). The expansion priorities run the other way: 10.7% of White and 16.3% of Asian residents live in one, vs 2.1% of Black residents.
- **[VERIFIED]** Canopy does not follow the usual story at the hexagon scale. Black residents' hexagons average 26.3% canopy, 4.2 pp above White (Mattapan and Hyde Park are leafy). Asian residents have the least (19.6%, -2.6 pp) and income Q1 is lowest among the quintiles (20.7%). Income patterns are not monotonic and shift between ACS vintages (the Q2 coverage gap goes from +22.7 to +2.3 pp), so **income results are not robust** enough to headline.
- **[VERIFIED]** Tract test (172 tracts with 200+ residents): tract coverage skill vs % Hispanic has Spearman -0.25 (p 0.001). Once spatial autocorrelation is modeled (residual Moran's I about 0.5), no demographic predicts coverage (all Holm p of 0.27 or more). For canopy, only % Asian (negative) and % 65+ (positive) survive (Holm p 0.03).
- **[INFERRED]** The resident-level gaps are real for Boston as it is, since this is the whole city, not a sample. But they come from a handful of neighbourhoods the 3 pm routes missed (Dorchester, Mattapan, East Boston), not from a citywide gradient by race or income. The honest framing is "the thin 3 pm evidence falls on these neighbourhoods, whose residents are mostly Black or Hispanic", not "the map is biased against group X".
- **Decisions (user, 29 Nov 2026):** (1) ACS 2015-2019 leads everywhere; 2020-2024 is reported only as a check. (2) Report the separate groups; "people of color" appears only as a row in the full table, never in a headline, because Asian residents do not share the coverage gap and the combined figure hides that. (3) Building allocation stays, with land-area allocation as the check; offices counted as homes (Downtown, Seaport, Longwood) is a stated limitation. `hex_acs.csv` is ready for the dashboard overlay.
- **[VERIFIED] Why 2015-2019 matches the City's heat data:**
  - The City's data dictionary says the six heat values "are from July 2019" and that heat modeling "has not been updated since 2019". The CAPA report (p. 12) dates the drives to 29 and 30 July 2019.
  - The City publishes heat by tract only in the 2014-2019 package (`CT19_Heat`). It uses the same 211 tract IDs as `CT19_Land_Tree_Metrics`, which are 2010 tracts, the geography of ACS 2015-2019.
  - Tract data exist only as 5-year estimates, and 2015-2019 is the window that ends in the year of the drives. It is a five-year average, not a July 2019 snapshot.
  - The 2019 land cover comes from 2018 NAIP plus 2019 orthophotos and LiDAR.
  - The one mismatch is that the screens use 2024 canopy and 2019-2024 change, where 2020-2024 ACS is the closer match. The double-burden gap is +17.3 pp on 2015-2019 vs +18.0 pp on 2020-2024.
- **[VERIFIED] Added 3 Dec 2026 from `exposure.csv`** (not in the original run summary):
  - Modeled 3 pm heat where each group lives spans only 91.38°F (Black) to 91.77°F (Asian); income Q1 91.81°F. Same under land allocation and 2020-2024.
  - Canopy change 2019-2024 where each group lives: Black -0.29 pp (the only group with a decline), all +0.28, Hispanic +0.27, Asian +0.45, White +0.53, income Q5 +0.80. Same sign and size under land allocation (-0.27) and 2020-2024 (-0.29). **[OPEN]** No leave-one-neighbourhood check yet, and land-cover change error is not modeled.

---

## 20. Session 05 (3 Dec 2026): people-first screens

Script `scripts/29_people_first.py` -> `outputs/people_first/` (`hex_people_first.csv`, `people_first_report.json`, `run.log`). Direction (user, 3 Dec 2026): close on a constructive targeting approach (where to plant and protect, and who each list reaches), not on the map's coverage gap. Descriptive targeting only.

**Why:** the v1 screens (§18) rank land, not people. The v1 expansion top 49 includes 17 hexes with fewer than 100 residents (20 residents in total): 10 in East Boston, 6 in South Boston, 1 in Allston. **[INFERRED]** These are the airport, the industrial waterfront and a campus hex; not checked on a map.

**Residents (DRAFT):** ACS tract counts spread by building footprint inside Residential or Mixed Use parcels (City FY24 parcel land use, `ParcelsFY24_LandUse.geojson`, 8 dissolved classes; Residential 4,040 ha, Mixed Use 295 ha). Home buildings on the grid 14.4 km² of 23.7 km² of buildings. 178 of 180 tracts (2019) and 201 of 207 (2024) have home buildings; the rest fall back to all buildings. Against plain building allocation (§19): Spearman 0.93 across hexes, about 66,000 residents (10%) change hexagon, mostly out of campus and hospital areas (Fenway/Longwood, Mission Hill, Allston). **Limitation:** dorm and other group-quarters residents on Institutional parcels are moved to residential buildings in the same tract.

**Score (DRAFT, editorial calls open):** people-first score = mean of two percentiles among the 493 ranked hexes: the v1 equal-weight screen score (need) and residents per hectare of land (people). Pairing one need index with one people index, because the v1 expansion criteria are nearly one dimension (§18, effective number 1.39). Weights: Dirichlet over (need, people), alpha 1 and 4, 10,000 draws. Top 49 as in v1.

| | Plant, v1 | Plant, people-first | Protect, v1 | Protect, people-first |
|---|---|---|---|---|
| Residents in the 49 hexes | 46,541 | 180,201 | 106,849 | 140,946 |
| Hexes with < 100 residents | 17 | 0 | 0 | 0 |
| Share of Boston residents reached | 6.8% | 26.3% | 15.6% | 20.6% |
| White / Black / Hispanic / Asian reached | 9.2 / 1.7 / 3.3 / 15.2% | 31.3 / 11.0 / 26.9 / 39.3% | 7.6 / 31.9 / 16.7 / 11.4% | 14.7 / 32.4 / 20.0 / 20.6% |
| Income Q1 / Q5 reached | 6.8 / 12.7% | 37.1 / 31.0% | 23.6 / 1.8% | 34.2 / 8.7% |
| Canopy where they live (resident-weighted) | 8.4% | 16.4% | 23.6% | 22.3% |
| 3 pm trust / caution / extrapolated | 8 / 18 / 23 | 10 / 17 / 22 | 5 / 16 / 28 | 4 / 21 / 24 |

(Share reached = share of each group, among residents living on hexagons, who live in one of the 49. City resident-weighted canopy 24.0%.)

- **[VERIFIED]** People-first plant list: 4x the residents of v1, no near-empty hexes, and only 10 of 49 shared with v1. All 17 near-empty v1 hexes drop out (16 of them have 0 or 1 residents). Neighbourhoods by residents: South End (8 hexes, 30,200), Fenway/Longwood (5, 24,300), East Boston (5, 22,400, the residential side), Central Boston (6, 20,200), South Boston (6, 19,600), Allston-Brighton (5, 15,500), then Back Bay/Beacon Hill, Roxbury, Charlestown, Mission Hill, Dorchester.
- **[VERIFIED]** Robust: of the 49, 45 stay the same with ACS 2020-2024, 40 with plain building allocation, 40 without heat, 38 with people as a fourth equal criterion. Alpha 4: 33 stable core, 16 likely. Reach with 2020-2024: 25.8% of residents; White 30.9, Black 10.9, Hispanic 25.3, Asian 36.5%.
- **[VERIFIED]** Who the plant list reaches: Asian (39%) and Hispanic (27%) residents above the city rate (26%), Black residents below (11%). Consistent with §19: Black residents' neighbourhoods are leafier, so a low-canopy list reaches them less.
- **[VERIFIED]** Room to plant is the catch. Median open ground (grass plus bare soil, 2024) in the people-first plant hexes is 5.9%, against 14.0% across all ranked hexes; 18 of 49 have under 5%. Roads plus other paved surfaces median 42%. **[INFERRED]** In a third of the plant list the realistic planting space is the street and paved lots, which is what the bus stop step (next) looks at.
- **[VERIFIED]** Protect, people-first: 34 of 49 shared with v1; 45 with 2020-2024, 44 with building allocation, 42 without heat. Reaches 141,000 residents vs 107,000. Black residents reached stays at 32%. It trades lower-density neighbourhoods for denser ones: Mattapan goes from 8 hexes to 3, and Fenway/Longwood, Back Bay and South Boston come in. 12 hexes are in both people-first lists, against 2 in v1.
- **[INFERRED]** For protection, the people weight does not fix a flaw (v1 has no hex under 100 residents); it is a value choice between protecting where most canopy is being lost and where most people live. For planting it fixes a real flaw. Suggested default: plant = people-first; protect = v1, with residents shown. **[OPEN]** editorial call for the team.
- **[OPEN]** Income reach (Q1 37% plant, 34% protect) looks strong but §19 found income patterns unstable across vintages; here Q1 reach holds in 2020-2024 (39%, 37%). Still not a headline until checked against the tract-level income test.

---

## 21. Session 06 (14 Dec 2026): canopy-loss check by group, and the final package

Script `scripts/30_canopy_change_by_group.py` -> `outputs/canopy_by_group/` (`canopy_change_by_group.json`, `canopy_change_lono.csv`, `run.log`). Closes the §19 OPEN item on canopy change by group. `scripts/29_people_first.py` now also writes `hex_residents_2019.csv` (residents by group per hexagon, home allocation); rerun gave byte-identical report and CSV.

- **[VERIFIED]** Hexagon-level recomputation with building allocation reproduces §19: change 2019-2024 where each group lives is Black -0.29 pp, all +0.28, Hispanic +0.27, Asian +0.45, White +0.53. With home allocation (§20): Black -0.37, all +0.21, Hispanic +0.22, Asian +0.38, White +0.48.
- **[VERIFIED]** Leave-one-neighbourhood-out: the Black figure stays negative whichever neighbourhood is dropped (building -0.36 to -0.13, home -0.46 to -0.23; least negative when Dorchester is dropped). The gap vs White stays between -0.97 and -0.71 pp (building) and -1.00 and -0.73 pp (home).
- **[VERIFIED]** Where it comes from (Black-weighted mean change, building allocation): Mattapan -1.07 pp, Hyde Park -0.79, Dorchester -0.60; Roxbury about 0. These three neighbourhoods carry the decline together, no single one drives it.
- **[OPEN]** Land-cover classification error between the 2019 and 2024 layers is not modeled; a 0.3 pp citywide difference is small next to plausible classification noise at the hexagon level, though both years come from the same 2019-2024 package, which reprocessed the 2019 baseline (§10). Report as "the only group whose neighbourhoods lost canopy on the City's figures", not as a measured rate.
- **[VERIFIED]** Reproducibility gap closed: `outputs/trust/hex_neighborhood.csv` (read by scripts 23, 25, 27, 29, 30) had been written by an ad hoc command in an earlier session, not by a script. `scripts/19_trust_label.py` now writes it when given the neighbourhood file as an optional fifth argument (each hexagon takes the `Name` of the `NBHD_wAP19` polygon containing its representative point). Rerun gave byte-identical `hex_neighborhood.csv`, `hex_trust.csv`, `grid_trust.parquet` and `trust_report.json`.
- Package: `deliverables/_build/make_package.py` assembles `deliverables/final_package/` (report, dashboard v2, `code/` with `run_quick.sh` / `run_all.sh`, `data/processed`, small raw inputs, `outputs/` without the buffer features, `docs/`), plus an optional add-on ZIP with the 2019 land cover raster and FY24 parcels that steps 27 and 29 read. The census key is not included.

## 22. 17 Dec 2026: public dashboard (City version)

- Live at https://madhanj05.github.io/boston-canopy-screen/ (GitHub Pages, repo `MadhanJ05/boston-canopy-screen`). This is the only public dashboard link; earlier hosted versions were removed.
- Source: `dashboard/template_v2_city.html`, built with `scripts/31_build_dashboard_v2.py data/processed outputs dashboard/template_v2_city.html outputs/dashboard/boston-canopy-screen-city.html`. Same scoring and self-test as v2 (`#selftest`: plant 180,201 residents, protect 106,849, mismatch 0); plain-language wording for City staff.
- Heat data labels on the City version: Reliable / Partial / Estimated = trust / caution / extrapolated in the report.
- `dashboard/template_v2_min.html` is the short presenting view used on 17 Dec (not hosted). The deliverable package keeps dashboard v2 (`dashboard/template_v2.html`).
- Slide 8 of `deliverables/Final_Presentation_Group7_with_link.pptx` links to the live dashboard; `Final_Presentation_Group7.pptx` / `.pdf` are the 14 Dec versions without the link.
