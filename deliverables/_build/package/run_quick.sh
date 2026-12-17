#!/usr/bin/env bash
# Rebuild the results from the data included in this package.
#
#   bash code/run_quick.sh            (from the package folder; about 5 minutes)
#
# Runs every step that needs no large download: 11-13, 17, 19, 20, 22-25, 28, 30-32, plus 27 and 29
# when the Analyze Boston add-on is unpacked into data/raw/analyze_boston/extracted/.
# Steps 01-10 and 21 need the Heat Watch archive, 14-16 and 18 the Sentinel-2 image and buffer features,
# and 26 a Census API key; their outputs are included, so the later steps start from them.
# Every file this writes should match the shipped copy byte for byte (see README).
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PY:-.venv/bin/python}"
S=code/scripts
T=code/scripts/templates
AB=data/raw/analyze_boston/extracted
run() { echo >&2; echo ">>> $*" >&2; "$PY" -I "$@"; }

run $S/11_variogram.py data/processed/traverse_points.parquet outputs/variogram
run $S/12_plot_variogram.py outputs/variogram data/processed/traverse_points.parquet
run $S/13_tracks.py data/processed/traverse_points.parquet outputs/tracks
run $S/17_plot_fair_test.py outputs/fair_test
run $S/28_plot_fair_test_degf.py outputs/fair_test
run $S/19_trust_label.py data/processed outputs/fair_test outputs/aoa outputs/trust \
    $AB/NBHD_wAP19_Land_Tree_Metrics.geojson | tee outputs/trust/run.log
run $S/20_plot_trust.py data/processed/hexagons.gpkg outputs/trust
run $S/22_canopy_change.py data/processed outputs/canopy_change
run $S/23_screening.py data/processed outputs/trust outputs/screening
if [ -f $AB/ParcelsFY24_LandUse.geojson ] && [ -f $AB/landcover_2019_boston.tif ]; then
  run $S/27_equity.py data/processed data/raw outputs outputs/equity | tee outputs/equity/run.log
  run $S/29_people_first.py data/processed data/raw outputs outputs/people_first | tee outputs/people_first/run.log
else
  echo; echo ">>> Analyze Boston add-on not found: keeping the shipped outputs of steps 27 and 29"
fi
run $S/30_canopy_change_by_group.py data/processed outputs outputs/canopy_by_group | tee outputs/canopy_by_group/run.log
run $S/32_plot_lists_map.py data/processed outputs outputs/people_first/lists_map.png
run $S/24_build_dashboard.py data/processed outputs $T/dashboard_v1_template.html outputs/dashboard/canopy-screen.html
run $S/25_build_explainer.py data/processed outputs $T/explainer_template.html outputs/explainer/measured-or-guessed.html
run $S/31_build_dashboard_v2.py data/processed outputs $T/dashboard_v2_template.html outputs/dashboard/boston-canopy-screen-v2.html
echo; echo "Done. The final dashboard is outputs/dashboard/boston-canopy-screen-v2.html"
