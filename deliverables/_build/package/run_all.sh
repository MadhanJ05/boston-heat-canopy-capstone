#!/usr/bin/env bash
# Rebuild everything from the raw downloads (see README, "Full rebuild", for where each goes).
#
#   bash code/run_all.sh                          (from the package folder; about 1 hour)
#   HEATWATCH_DIR=/path/to/heatwatch bash code/run_all.sh
#
# Needs: the Heat Watch Boston 2019 files in data/raw/heatwatch/ (or HEATWATCH_DIR), the Analyze
# Boston files in data/raw/analyze_boston/extracted/, and internet access for the Sentinel-2 download.
# The census download (step 26) runs only if CENSUS_API_KEY is set; otherwise the included extracts
# in data/raw/acs/ are used.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PY:-.venv/bin/python}"
HW="${HEATWATCH_DIR:-data/raw/heatwatch}"
AB=data/raw/analyze_boston/extracted
S=code/scripts
T=code/scripts/templates
REF="$HW/Afternoon_Area-wide_Temperature_Boston.tif"
run() { echo >&2; echo ">>> $*" >&2; "$PY" -I "$@"; }
for f in "$REF" "$HW/Boston_pm_revised.shp" "$AB/HEX19_Heat.geojson" "$AB/ParcelsFY24_LandUse.geojson"; do
  [ -f "$f" ] || { echo "Missing input: $f (see README)"; exit 1; }
done
mkdir -p outputs

# 1. Audit of the published data (prints checks; 04, 08, 09 also write files used later)
run $S/01_inspect_traverses.py "$HW"
run $S/02_inspect_time_case.py "$HW"
run $S/03_report_stats_vs_data.py "$HW"
run $S/04_sample_residuals.py "$HW" outputs
run $S/05_memorisation_check.py "$HW" outputs/traverse_residuals.parquet
run $S/06_study_area_clusters.py outputs/traverse_residuals.parquet
run $S/07_inspect_hex.py $AB
run $S/08_hex_vs_raster.py "$HW" $AB outputs/traverse_residuals.parquet
run $S/09_explainer_map.py $AB outputs outputs/explainer_map.json

# 2. Clean analysis layer and measurement structure
run $S/10_build_clean.py "$HW" $AB data/processed
run $S/11_variogram.py data/processed/traverse_points.parquet outputs/variogram
run $S/12_plot_variogram.py outputs/variogram data/processed/traverse_points.parquet
run $S/13_tracks.py data/processed/traverse_points.parquet outputs/tracks

# 3. Fair test: satellite predictors, random vs geographic validation, area of applicability
run $S/14_get_sentinel2.py "$REF" data/raw/sentinel2
run $S/15_features.py data/raw/sentinel2/s2_l2a_20190727_composite.tif data/processed/traverse_points.parquet \
    outputs/features --grid-ref "$REF" --grid-step 3
run $S/16_fair_test.py data/processed/traverse_points.parquet outputs/features/point_features.parquet \
    outputs/fair_test | tee outputs/fair_test_run.log
run $S/15_features.py data/raw/sentinel2/s2_l2a_20190727_composite.tif data/processed/traverse_points.parquet \
    outputs/features_vs --radii 50,100,150,200,250,300,350,400,450,500,600,700,800,900,1000
run $S/16_fair_test.py data/processed/traverse_points.parquet outputs/features_vs/point_features.parquet \
    outputs/fair_test_vs | tee outputs/fair_test_vs_run.log
run $S/17_plot_fair_test.py outputs/fair_test
run $S/28_plot_fair_test_degf.py outputs/fair_test
run $S/18_aoa.py data/processed/traverse_points.parquet outputs/features outputs/fair_test outputs/aoa

# 4. Heat confidence, association, canopy change, screening
mkdir -p outputs/trust outputs/association
run $S/19_trust_label.py data/processed outputs/fair_test outputs/aoa outputs/trust \
    $AB/NBHD_wAP19_Land_Tree_Metrics.geojson | tee outputs/trust/run.log
run $S/20_plot_trust.py data/processed/hexagons.gpkg outputs/trust
run $S/21_association.py data/processed outputs/trust outputs/association | tee outputs/association/run.log
run $S/22_canopy_change.py data/processed outputs/canopy_change
run $S/23_screening.py data/processed outputs/trust outputs/screening

# 5. Residents: census download (optional), equity tests, people-first lists, canopy change by group
if [ -n "${CENSUS_API_KEY:-}" ]; then run $S/26_get_acs.py data/raw/acs; else echo; echo ">>> No CENSUS_API_KEY: using the included census extracts"; fi
mkdir -p outputs/equity outputs/people_first outputs/canopy_by_group
run $S/27_equity.py data/processed data/raw outputs outputs/equity | tee outputs/equity/run.log
run $S/29_people_first.py data/processed data/raw outputs outputs/people_first | tee outputs/people_first/run.log
run $S/30_canopy_change_by_group.py data/processed outputs outputs/canopy_by_group | tee outputs/canopy_by_group/run.log
run $S/32_plot_lists_map.py data/processed outputs outputs/people_first/lists_map.png

# 6. Pages
run $S/24_build_dashboard.py data/processed outputs $T/dashboard_v1_template.html outputs/dashboard/canopy-screen.html
run $S/25_build_explainer.py data/processed outputs $T/explainer_template.html outputs/explainer/measured-or-guessed.html
run $S/31_build_dashboard_v2.py data/processed outputs $T/dashboard_v2_template.html outputs/dashboard/boston-canopy-screen-v2.html
echo; echo "Done. The final dashboard is outputs/dashboard/boston-canopy-screen-v2.html"
