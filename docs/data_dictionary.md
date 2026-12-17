# Data dictionary for the delivered tables

Every table below is written by a script in `code/scripts/`; none is edited by hand. The key is
`grid_id`, the City's hexagon ID (682 hexagons, EPSG:2249), unless noted. The cleaned analysis layer
(`data/processed/`) has its own field guide in `data/processed/README.md`.

Period codes: `am` = morning (6 to 7 a.m.), `af` = afternoon (3 to 4 p.m.), `ev` = evening (7 to 8 p.m.),
all on 29 and 30 July 2019.

## outputs/trust/ (script 19, map from script 20)

**hex_trust.csv**: heat confidence per hexagon and period.

| Columns | Meaning |
|---|---|
| grid_id, area_ha, is_small, in_heat_domain | key, area, under half a full hexagon, has a published heat value |
| heat_af_t_f, c1924_cc2024_pct | published 3 p.m. temperature (°F) and 2024 canopy (%), for reference |
| n_readings_{p} | Heat Watch readings inside the hexagon in period p |
| cells_30m | 30 m grid cells of the published map inside the hexagon |
| exp_skill_{p} | expected skill: mean over the hexagon's cells of the skill-vs-distance curve from the geographic test, set to 0 outside the area of applicability |
| share_outside_aoa_{p} | share of the hexagon's cells outside the area of applicability |
| dist_median_m_{p} | median distance from the hexagon's cells to the nearest reading |
| share_within_100m_{p} | share of the hexagon's cells within 100 m of a reading |
| trust_{p} | label at the report cut-offs: trust (skill ≥ 0.5), caution (0.2 to 0.5), extrapolated (< 0.2), no data (no published value), too small |
| trust_{p}_strict, trust_{p}_lenient | the same at cut-offs 0.6 / 0.25 and 0.4 / 0.15 |
| trust_{p}..._no_reading_rule | label before the rule that caps a hexagon with no reading of that period at caution |

**hex_neighborhood.csv**: grid_id and neighborhood (largest overlap). **grid_trust.parquet**: the
30 m grid behind the hexagon values. **trust_report.json**, **run.log**: counts and settings.

## outputs/screening/ (script 23)

**hex_screening.csv**: land-based screening. Only the 493 `ranked` hexagons (at least half size and
inside the heat map) have scores.

| Columns | Meaning |
|---|---|
| pct_heat, pct_low_canopy, pct_impervious, pct_loss, pct_net_decline | percentile rank of each criterion among ranked hexagons (1 = highest need) |
| expansion_* / protection_* | the plant list (heat, low canopy, impervious) and the protect list (loss, net decline, heat) |
| *_score_equal, *_rank_equal, *_top_equal | equal-weight score, rank, in the top 49 (top 10%) |
| *_p_a1, *_p_a4 | share of 10,000 random weightings (Dirichlet alpha 1 and 4) that put the hexagon in the top 49 |
| *_rank_p05, *_rank_p95 | 5th and 95th percentile of its rank across the weightings |
| *_class | robustness from p_a4: stable core (≥ 0.9), likely (≥ 0.5), contested (≥ 0.1), unlikely |

The final protect list is `protection_top_equal`, with robustness from `protection_class`.

## outputs/people_first/ (scripts 29 and 32)

**hex_people_first.csv** (493 ranked hexagons): the people-first plant list.

| Columns | Meaning |
|---|---|
| trust_af | 3 p.m. heat confidence label |
| pop_home_2019 | residents (ACS 2015 to 2019) placed on buildings on residential or mixed-use parcels |
| pop_building_2019 | the same placed on all buildings (sensitivity) |
| pop_home_2024 | home allocation with ACS 2020 to 2024 (sensitivity) |
| dens_home_2019, pct_people | residents per hectare of land, and its percentile rank |
| expansion_pct_need | percentile rank of the equal-weight land score (heat, low canopy, impervious) |
| expansion_pf_score, _rank, _top | 0.5 × need + 0.5 × people; rank; in the top 49. **The final plant list is `expansion_pf_top`.** |
| expansion_pf_p_a1, _p_a4, _class | robustness over weightings of need against residents, classes as above |
| protection_pf_* | the same for a people-first protect list, tested and not adopted |

**hex_residents_2019.csv** (633 hexagons with residents): residents by group, home allocation, ACS
2015 to 2019. Columns: all, white, black, hispanic, asian (White, Black, and Asian are non-Hispanic),
under5, age65, inc_q1 to inc_q5 (residents of tracts in each citywide income quintile).

**people_first_report.json**, **run.log**: list comparisons and robustness checks.
**lists_map.png**: Figure 4 of the report.

## outputs/equity/ (script 27)

**hex_acs.csv**: hexagon shares of residents by group for ACS 2015 to 2019 and 2020 to 2024.

**exposure.csv**: for each allocation variant (`primary` = home buildings with ACS 2015 to 2019,
`alloc_land` = all land, `acs2020_24`), group, and outcome, the resident-weighted average of the outcome
(`value`) with a 95% interval from 1,000 draws of the census margins of error (`lo95`, `hi95`). For a
yes/no outcome such as `extrap_af` (lives where the 3 p.m. value is extrapolated) the value is the
share of the group's residents.

**tract_table_2019.csv**, **tract_tests.csv**: tract-level shares and rank and spatial regression
tests, with Holm-adjusted p-values.

The income-quintile rows and the combined `poc` group are computed but not reported, because the
income results were not robust and results are reported group by group.

## outputs/canopy_change/ and outputs/canopy_by_group/ (scripts 22 and 30)

**hex_canopy_change.csv**: canopy in hectares and percent from each City package (`c1419_*` for 2014
to 2019, `c1924_*` for 2019 to 2024): gain, loss, no change, net, cover at start and end, change in
points and percent. The two packages have different 2019 baselines, so do not mix them.

**canopy_change_by_group.json**: resident-weighted change in canopy cover (points, 2019 to 2024) by
group, for home and all-building allocations, with each neighborhood's contribution.
**canopy_change_lono.csv**: the same with one neighborhood left out at a time.

## outputs/fair_test/ and outputs/aoa/ (scripts 16 to 18 and 28)

**cv_summary.csv**: R², RMSE, and MAE for each period, target, validation scheme (random 70:30 or
spatial blocks of 250 m to 4 km), and model (`rf` random forest, `nn1` nearest reading, `mean`).
**error_by_distance_pooled.csv**: error and skill against the mean by distance to the nearest
training reading. **oof_predictions.parquet**: out-of-fold predictions per reading.
**aoa_calibration.csv**, **grid_aoa.parquet**: error by distance and dissimilarity band, and the area
of applicability on the 30 m grid. `fair_test_vs/` is the same test with the alternative buffer radii.

## outputs/association/ (script 21)

**coefficients.csv**: coefficients, standard errors, p-values, and 95% intervals for each model:
weighted least squares of 3 p.m. heat on land-cover shares (reference grass or impervious), the
spatial lag model, the models by confidence label, and the circularity and near-far checks.

## Other outputs

`variogram/` and `tracks/` (scripts 11 to 13), `traverse_residuals.parquet` and `hex_heat_audit.csv`
(audit scripts 04 and 08), `explainer/` and `explainer_map.json` (scripts 09 and 25),
`dashboard/` (scripts 24 and 31: the earlier dashboard and the final dashboard).
