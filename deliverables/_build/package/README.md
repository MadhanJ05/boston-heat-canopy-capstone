# Where Boston Should Plant and Protect Trees, and How Far to Trust the Heat Map

Final sponsor deliverable, ALY 6980 Capstone, Group 7 (Soutrik Roy, Madhan Jothimani,
Vaibhavi Bogaraja Raj). Instructor: Dr. Roy Wada. December 14, 2026.

Student prototype built on public data. It is not an official City of Boston tool.

## What is here

| Folder or file | Contents |
|---|---|
| `report/` | The final report, Word and PDF |
| `dashboard/boston-canopy-screen-v2.html` | The dashboard: one HTML file that works offline |
| `code/scripts/` | The pipeline, 32 Python scripts numbered in run order. Each file's header gives its usage. `templates/` holds the HTML templates the page-building scripts fill |
| `code/run_quick.sh` | Rebuilds the results from the data included here (about 5 minutes) |
| `code/run_all.sh` | Rebuilds everything from the raw downloads (about 1 hour) |
| `code/requirements.txt` | Pinned Python 3.12 environment |
| `data/processed/` | Cleaned analysis layer: hexagons with every joined field, deduplicated Heat Watch readings, distance-to-reading rasters. Field guide in `data/processed/README.md` |
| `data/raw/` | Small public inputs: census extracts with their provenance record, the City's data dictionary export, Logan airport weather (used in one manual audit check), the City download record and checksums, the Sentinel-2 provenance record, and the small City geography files |
| `outputs/` | Every intermediate result: fair test, area of applicability, heat confidence labels, association model, canopy change, screening, census tests, people-first lists, figures, and the earlier dashboard |
| `docs/findings_log.md` | Every result in the report, with how it was checked |
| `docs/data_dictionary.md` | Columns of the delivered tables |
| `MANIFEST.sha256` | SHA-256 checksum of every file in the package |

A second, optional ZIP (`Group7_AnalyzeBoston_addon.zip`, about 120 MB) holds the two large City files
that the census steps (27 and 29) read: the 2019 land cover raster and the FY24 parcel land use. Unzip
it in the same place as the main ZIP; its files land in `data/raw/analyze_boston/extracted/`.

## Open the dashboard

Double-click `dashboard/boston-canopy-screen-v2.html`. It opens in any current browser with no internet
connection: no server, no external fonts or libraries.

- Switch between the plant list and the protect list at the top.
- Move the sliders to change how much each criterion counts, including residents on the plant list.
  The map, the table, and the "who this list reaches" panel update as you move them.
- Change the map view to see robustness, heat confidence, or residents.
- Change the heat confidence cut-offs with the presets or the two sliders; labels update live.
- Click a hexagon for its card: recommendation, who lives there, criteria, room to plant, and how far
  its heat value can be trusted.
- Download the current list as CSV.

Opening the file with `#selftest` at the end of the address runs the built-in checks and writes the
results in a box at the bottom of the page.

## Reproduce the results

### 1. Set up Python 3.12

With [uv](https://docs.astral.sh/uv/):

```
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r code/requirements.txt
```

Or with plain Python 3.12:

```
python3.12 -m venv .venv
.venv/bin/pip install -r code/requirements.txt
```

Run every command from this folder (the one holding this README). The run scripts use `.venv/bin/python`;
set `PY=/path/to/python` to use another interpreter. The usage lines in the script headers use the
project's own layout (`scripts/...`, `dashboard/template_v2.html`); here the scripts are in `code/scripts/`
and the templates in `code/scripts/templates/`. The run scripts already use the package paths, and the
same applies to paths quoted in `docs/findings_log.md`.

### 2. Quick rebuild from the included data

```
bash code/run_quick.sh
```

This reruns steps 11 to 13, 17, 19, 20, 22 to 25, 28, and 30 to 32, and also 27 and 29 if the add-on is unpacked. Step 21 also reads the Heat Watch raster, so it runs only in the full rebuild.
It overwrites the files in `outputs/` with freshly computed ones. They should match the shipped files
byte for byte: we checked this on macOS by running the script on a clean copy of this package and
comparing every file (see "What we checked" below). All random draws use fixed seeds. To compare
after a run:

```
shasum -a 256 -c MANIFEST.sha256 | grep -v ': OK$'     # on Linux: sha256sum -c MANIFEST.sha256
```

Only the `run.log` files should show up, if anything does: they also record warnings that can depend on
library versions. Results on another operating system can differ in the last decimal places.

The steps it skips need large downloads (Heat Watch archive, Sentinel-2 image, buffer features of
about 300 MB) or a Census API key. Their outputs are included, so the later steps start from them.

### 3. Full rebuild from the raw downloads

Download these first:

| Data | Where it goes | Source |
|---|---|---|
| Heat Watch Boston 2019 traverses and rasters (CAPA Strategies) | `data/raw/heatwatch/`, files at the top level (`Boston_am.shp`, `Afternoon_Area-wide_Temperature_Boston.tif`, ...) | https://osf.io/tdsy7, folder for Boston 2019 |
| City of Boston Tree Canopy Change Assessment, both ZIPs | unzip, then copy the files listed below into `data/raw/analyze_boston/extracted/` | https://data.boston.gov/dataset/tree-canopy-change-assessment |
| Sentinel-2 L2A, 27 July 2019 | fetched by step 14, no login | Earth Search by Element 84 |
| ACS 5-year tract estimates | already in `data/raw/acs/`; step 26 refetches them if you set `CENSUS_API_KEY` | https://api.census.gov |

Files used from the City ZIPs: `City19_Land_Tree_Metrics`, `CT19_Heat`, `CT19_Land_Tree_Metrics`,
`HEX19_Heat`, `HEX19_Land_Tree_Metrics`, `NBHD_wAP19_Land_Tree_Metrics` (2014-2019 ZIP), `CT24_Land_Tree_Metrics`,
`HEX24_Land_Tree_Metrics`, `ParcelsFY24_LandUse` (2019-2024 ZIP), all `.geojson`, plus
`landcover_2019_boston.tif` with its `.ovr` and `.aux.xml`. The SHA-256 sums of the ZIPs we downloaded
on 13 October 2026 are in `data/raw/analyze_boston/SHA256SUMS.txt`, next to the City's metadata record
(`package_show_20261013.json`).

Then:

```
bash code/run_all.sh
```

The slowest steps are the buffer features (15) and the fair test (16, about 20 minutes on a laptop).
Step 14 downloads Sentinel-2 imagery, so the image can differ slightly if the archive is reprocessed;
`data/raw/sentinel2/s2_provenance.json` records the exact scenes we used.

## Pipeline steps

| Step | Script | What it does |
|---|---|---|
| Audit | 01 to 09 | Check the published Heat Watch files and the City hexagons: counts, times, duplicates, raster vs report statistics, residuals at readings, whether hexagon heat equals zonal means of the rasters, coverage maps |
| Clean | 10 | Build the analysis layer in `data/processed/` |
| Structure | 11 to 13 | How fast measured temperatures decorrelate with distance (variogram), and car tracks |
| Fair test | 14 to 18, 28 | Sentinel-2 predictors, random vs geographic validation, figures, area of applicability |
| Confidence | 19, 20 | Expected skill and heat confidence label per hexagon, neighborhood of each hexagon, map |
| Association | 21 | Heat against land cover, with spatial checks and circularity checks |
| Canopy change | 22 | Canopy change 2014 to 2019 and 2019 to 2024 per hexagon |
| Screening | 23 | Land-based plant and protect lists, robustness over 10,000 weightings |
| Dashboard v1, explainer | 24, 25 | Earlier dashboard and the "measured or guessed" explainer page |
| Residents | 26, 27 | Census download; who lives where the heat evidence is thin |
| People-first | 29, 32 | Residents placed on home buildings; the people-first plant list; Figure 4 |
| By group | 30 | Canopy change where each group lives |
| Dashboard v2 | 31 | The final dashboard |

## What we checked

- `run_quick.sh` was run on a clean copy of this package with the add-on unpacked, and every file it
  rewrote was compared with the shipped copy.
- The dashboard's built-in checks (`#selftest`) pass: its live re-ranking and relabelling reproduce the
  Python results exactly.
- The numbers in the report were checked against the files in `outputs/`; `docs/findings_log.md` records
  each result and how it was checked.

## Not included

- The Census API key used for the census download. The extracts it produced are included.
- The Heat Watch archive, the full City ZIPs (1.3 GB), the Sentinel-2 image, and the buffer features
  (`outputs/features/`, `outputs/features_vs/`), because of size. `run_all.sh` rebuilds them from the
  downloads above.

## Sources

CAPA Strategies Heat Watch Boston 2019 (OSF, https://osf.io/tdsy7); City of Boston Parks and
Recreation, Tree Canopy Change Assessment (Analyze Boston); U.S. Census Bureau, American Community
Survey 5-year estimates 2015-2019 and 2020-2024; European Space Agency Sentinel-2 Level-2A via Earth
Search; Iowa Environmental Mesonet ASOS records for Boston Logan. Full APA references are in the report.
