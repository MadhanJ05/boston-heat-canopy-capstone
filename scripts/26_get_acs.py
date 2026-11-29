"""Download ACS 5-year tract estimates for Suffolk County, MA from the Census API.

Usage:
  .venv/bin/python -I scripts/26_get_acs.py data/raw/acs

Vintages: 2015-2019 (2010 tracts; matches the 2019 campaign and the sponsor's CT19 layer, primary) and
2020-2024 (2020 tracts; matches CT24, sensitivity). Variables: total population; race and ethnicity
(B03002); under 5 and 65+ (B01001); median household income (B19013); estimates and margins of error.

The API key is read from .census_api_key in the project root (or CENSUS_API_KEY) and is never written to
disk: saved request URLs have it stripped.
"""
import hashlib
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
KEY_FILE = Path(__file__).resolve().parents[1] / ".census_api_key"
KEY = os.environ.get("CENSUS_API_KEY") or KEY_FILE.read_text().strip()
YEARS = {2019: "2015-2019", 2024: "2020-2024"}
VARS = (["B01003_001", "B03002_001", "B03002_003", "B03002_004", "B03002_006", "B03002_012",
         "B01001_003", "B01001_027", "B19013_001"]
        + [f"B01001_{i:03d}" for i in range(20, 26)] + [f"B01001_{i:03d}" for i in range(44, 50)])
GET = ",".join(["NAME"] + [v + s for v in VARS for s in ("E", "M")])

prov = {"source": "U.S. Census Bureau, American Community Survey 5-year estimates, api.census.gov",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "variables": VARS, "files": {}}
for yr, label in YEARS.items():
    url = f"https://api.census.gov/data/{yr}/acs/acs5?get={GET}&for=tract:*&in=state:25%20county:025"
    body = urllib.request.urlopen(url + "&key=" + KEY, timeout=60).read()
    rows = json.loads(body)
    name = f"acs5_{yr}_suffolk_tracts.json"
    (OUT / name).write_bytes(body)
    prov["files"][name] = {"acs": label, "url": url, "rows": len(rows) - 1, "sha256": hashlib.sha256(body).hexdigest()}
    print(f"{label}: {len(rows) - 1} tracts -> {OUT / name}")
(OUT / "acs_provenance.json").write_text(json.dumps(prov, indent=1))
