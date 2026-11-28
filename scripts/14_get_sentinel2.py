"""Download Sentinel-2 L2A surface reflectance onto CAPA's 10 m grid (plus margin), as a cloud-masked composite.

Usage:
  .venv/bin/python -I scripts/14_get_sentinel2.py <CAPA reference tif> <out_dir>

Source: Element 84 Earth Search STAC (AWS open data, no login), collection sentinel-2-l2a,
processing baseline 05.00 items (id suffix _1). Primary date 2019-07-27 (closest clear date
before the 29-30 July campaign); pixels flagged as cloud, shadow, cirrus, unclassified or
no-data are filled from 2019-07-19. 20 m bands are resampled to 10 m bilinearly.
"""
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from pystac_client import Client
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject

REF, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
STAC = "https://earth-search.aws.element84.com/v1"
DATES = ["2019-07-27", "2019-07-19"]  # primary, then fill
BANDS = ["blue", "green", "red", "rededge1", "rededge2", "rededge3", "nir", "nir08", "swir16", "swir22"]
S2_NAMES = ["B02", "B03", "B04", "B05", "B06", "B07", "B08", "B8A", "B11", "B12"]
BAD_SCL = {0, 3, 7, 8, 9, 10}
MARGIN = 1500

with rasterio.open(REF) as r:
    L, B, R, T = r.bounds
    crs = r.crs
L, B, R, T = L - MARGIN, B - MARGIN, R + MARGIN, T + MARGIN
W, H = int(round((R - L) / 10)), int(round((T - B) / 10))
tr = from_origin(L, T, 10, 10)

cat = Client.open(STAC)
meta = {"stac": STAC, "collection": "sentinel-2-l2a", "grid": {"crs": crs.to_string(), "transform": list(tr)[:6], "width": W, "height": H},
        "bands": dict(zip(S2_NAMES, BANDS)), "dates": {}}
refl = np.full((len(BANDS), H, W), np.nan, dtype="float32")
filled_from = np.zeros((H, W), dtype="uint8")  # 0 none, 1 primary, 2 fill date

for di, date in enumerate(DATES, start=1):
    items = [i for i in cat.search(collections=["sentinel-2-l2a"], bbox=[-71.24, 42.20, -70.92, 42.45],
                                   datetime=date).items() if i.id.endswith("_1_L2A")]
    meta["dates"][date] = [{"id": i.id, "baseline": i.properties.get("s2:processing_baseline"),
                            "cloud_tile_pct": i.properties.get("eo:cloud_cover")} for i in items]
    for it in items:
        scl = np.zeros((H, W), "uint8")
        with rasterio.open(it.assets["scl"].href) as src:
            reproject(rasterio.band(src, 1), scl, dst_transform=tr, dst_crs=crs, resampling=Resampling.nearest, dst_nodata=0)
        good = ~np.isin(scl, list(BAD_SCL))
        take = good & (filled_from == 0)
        if not take.any():
            continue
        for bi, band in enumerate(BANDS):
            a = it.assets[band]
            rb = (a.extra_fields.get("raster:bands") or [{}])[0]
            scale, offset = rb.get("scale", 1e-4), rb.get("offset", 0.0)
            # Earth Search already subtracts the baseline-04+ BOA offset from the stored DN
            # but still lists offset -0.1 in raster:bands; applying it again double-counts.
            if it.properties.get("earthsearch:boa_offset_applied"):
                offset = 0.0
            arr = np.zeros((H, W), "float32")
            with rasterio.open(a.href) as src:
                reproject(rasterio.band(src, 1), arr, dst_transform=tr, dst_crs=crs, resampling=Resampling.bilinear,
                          src_nodata=0, dst_nodata=0)
            vals = arr * scale + offset
            refl[bi][take] = vals[take]
        filled_from[take] = di
        print(date, it.id, "pixels taken", int(take.sum()))

meta["pixel_source_share"] = {d: round(float((filled_from == i).mean()), 5) for i, d in enumerate(DATES, start=1)}
meta["pixel_unfilled_share"] = round(float((filled_from == 0).mean()), 5)
prof = {"driver": "GTiff", "dtype": "float32", "width": W, "height": H, "count": len(BANDS), "crs": crs,
        "transform": tr, "nodata": np.nan, "compress": "deflate", "tiled": True, "predictor": 3}
with rasterio.open(OUT / "s2_l2a_20190727_composite.tif", "w", **prof) as dst:
    dst.write(refl)
    for i, n in enumerate(S2_NAMES, start=1):
        dst.set_band_description(i, n)
with rasterio.open(OUT / "s2_pixel_source.tif", "w", **(prof | {"dtype": "uint8", "count": 1, "nodata": None, "predictor": 1})) as dst:
    dst.write(filled_from, 1)
(OUT / "s2_provenance.json").write_text(json.dumps(meta, indent=2))
print(json.dumps({k: meta[k] for k in ("pixel_source_share", "pixel_unfilled_share")}))
for i, n in enumerate(S2_NAMES):
    b = refl[i]
    print(n, "reflectance p1/p50/p99:", np.round(np.nanpercentile(b, [1, 50, 99]), 4))
