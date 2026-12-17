# Urban Heat Exposure and Tree Canopy in Boston

ALY6980 Capstone, Northeastern MPS Analytics, Fall 2026 (Group 7).

How does the published Boston heat surface perform when validated the way the sponsor's brief requires
(geographic, not random splits), and where across the city can its values be trusted?

## Dashboard

**Live dashboard: https://madhanj05.github.io/boston-canopy-screen/**

Where Boston should plant new trees and protect existing ones, who lives in each area, and how far to trust
the heat data behind each priority. Choose a list, click an area, and read the advice card.

## Layout

- `scripts/`: the pipeline, numbered in run order (`10_build_clean.py` onward builds and analyses)
- `docs/session_01_findings.md`: the findings log, every result with how it was checked
- `dashboard/`, `docs/explainer/`: HTML templates the scripts fill with results
- `deck/`: midterm slide deck source (`build.js`, `make_assets.py`)
- `deliverables/`: submitted documents and slides; `_build/` holds their builders
- `CAPSTONE_HANDOFF.md`: project brief and scope limits

## Not in the repo

`data/`, `outputs/`, the raw Heat Watch download and the CAPA report are left out for size; the scripts
rebuild `data/` and `outputs/` from the raw download. The Census API key lives in `.census_api_key`
locally and is never committed.

## Setup

```
uv venv --python 3.12 .venv && uv pip install -r requirements.txt
cd deck && npm install
```
