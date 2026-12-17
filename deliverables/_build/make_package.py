"""Assemble the final sponsor deliverable: a package folder, its ZIP, and the optional data add-on ZIP.

Usage (from the repo root):
  python3 deliverables/_build/make_package.py

Writes deliverables/final_package/:
  Group7_Final_Sponsor_Deliverable/        the package (main ZIP contents)
  Group7_Final_Sponsor_Deliverable.zip
  Group7_AnalyzeBoston_addon.zip           2019 land cover raster + FY24 parcels for steps 27 and 29;
                                           unzips into the same folder layout
The census API key is never copied; the script stops if the key's value shows up anywhere in the package.
"""
import hashlib
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "deliverables" / "final_package"
NAME = "Group7_Final_Sponsor_Deliverable"
PKG = DEST / NAME
SRC_PKG = ROOT / "deliverables" / "_build" / "package"
AB = ROOT / "data" / "raw" / "analyze_boston"
SMALL_AB = ["City19_Land_Tree_Metrics.geojson", "CT19_Heat.geojson", "CT19_Land_Tree_Metrics.geojson",
            "CT24_Land_Tree_Metrics.geojson", "HEX19_Heat.geojson", "HEX19_Land_Tree_Metrics.geojson",
            "HEX24_Land_Tree_Metrics.geojson", "NBHD_wAP19_Land_Tree_Metrics.geojson"]
ADDON_AB = ["landcover_2019_boston.tif", "landcover_2019_boston.tif.ovr", "landcover_2019_boston.tif.aux.xml",
            "ParcelsFY24_LandUse.geojson"]
SKIP_NAMES = {".DS_Store", "__pycache__", ".census_api_key"}
SKIP_OUTPUTS = {"features", "features_vs"}


def copy(src, rel):
    dst = PKG / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    if dst.suffix == ".log":  # warnings captured in logs carry the local venv path; make it relative
        dst.write_bytes(dst.read_bytes().replace(str(ROOT).encode() + b"/", b""))


def copy_tree(src, rel, skip_dirs=()):
    for f in sorted(src.rglob("*")):
        parts = f.relative_to(src).parts
        if f.is_file() and not (SKIP_NAMES & set(parts)) and parts[0] not in skip_dirs:
            copy(f, Path(rel) / f.relative_to(src))


def zip_dir(base, files, out):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in files:
            info = zipfile.ZipInfo.from_file(f, f"{NAME}/{f.relative_to(base).as_posix()}")
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if f.suffix == ".sh" else 0o644) << 16
            with open(f, "rb") as fh:
                z.writestr(info, fh.read(), compresslevel=6)


if PKG.exists():
    shutil.rmtree(PKG)
PKG.mkdir(parents=True)

copy(SRC_PKG / "README.md", "README.md")
for ext in ("docx", "pdf"):
    copy(ROOT / "deliverables" / f"Final_Sponsor_Report_Group7.{ext}", f"report/Final_Sponsor_Report_Group7.{ext}")
copy(ROOT / "outputs" / "dashboard" / "boston-canopy-screen-v2.html", "dashboard/boston-canopy-screen-v2.html")

for f in sorted((ROOT / "scripts").glob("*.py")):
    copy(f, f"code/scripts/{f.name}")
copy(ROOT / "dashboard" / "template.html", "code/scripts/templates/dashboard_v1_template.html")
copy(ROOT / "dashboard" / "template_v2.html", "code/scripts/templates/dashboard_v2_template.html")
copy(ROOT / "docs" / "explainer" / "template.html", "code/scripts/templates/explainer_template.html")
for f in ("run_quick.sh", "run_all.sh"):
    copy(SRC_PKG / f, f"code/{f}")
    (PKG / "code" / f).chmod(0o755)
copy(ROOT / "requirements.txt", "code/requirements.txt")

copy_tree(ROOT / "data" / "processed", "data/processed")
for d in ("acs", "data_dictionary", "iem_asos"):
    copy_tree(ROOT / "data" / "raw" / d, f"data/raw/{d}")
copy(ROOT / "data" / "raw" / "sentinel2" / "s2_provenance.json", "data/raw/sentinel2/s2_provenance.json")
for f in ("SHA256SUMS.txt", "package_show_20261013.json"):
    copy(AB / f, f"data/raw/analyze_boston/{f}")
for f in SMALL_AB:
    copy(AB / "extracted" / f, f"data/raw/analyze_boston/extracted/{f}")
(PKG / "data/raw/heatwatch").mkdir(parents=True)
(PKG / "data/raw/heatwatch/PUT_HEAT_WATCH_FILES_HERE.txt").write_text(
    "Only needed for code/run_all.sh. Download the Heat Watch Boston 2019 files from https://osf.io/tdsy7\n"
    "and put them in this folder (Boston_am.shp, Afternoon_Area-wide_Temperature_Boston.tif, ...).\n")

copy_tree(ROOT / "outputs", "outputs", skip_dirs=SKIP_OUTPUTS)
copy(ROOT / "docs" / "session_01_findings.md", "docs/findings_log.md")
copy(ROOT / "docs" / "data_dictionary.md", "docs/data_dictionary.md")

# checksums of every shipped file, so a rerun can be compared with: shasum -a 256 -c MANIFEST.sha256
files = sorted(f for f in PKG.rglob("*") if f.is_file())
lines = [f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(PKG).as_posix()}" for f in files]
(PKG / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
files.append(PKG / "MANIFEST.sha256")

# safety: no key, no home-folder paths in text files
key_file = ROOT / ".census_api_key"
key = key_file.read_text().strip().encode() if key_file.exists() else None
for f in files:
    b = f.read_bytes()
    assert not (key and key in b), f"census key found in {f}"
    if f.suffix in {".md", ".py", ".sh", ".html", ".json", ".txt", ".csv", ".log"}:
        assert b"/Users/" not in b, f"home-folder path in {f}"

zip_dir(PKG, files, DEST / f"{NAME}.zip")
addon = [AB / "extracted" / f for f in ADDON_AB]
with zipfile.ZipFile(DEST / "Group7_AnalyzeBoston_addon.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for f in addon:
        z.write(f, f"{NAME}/data/raw/analyze_boston/extracted/{f.name}")

mb = lambda p: p.stat().st_size / 1e6
print(f"{len(files)} files, {sum(f.stat().st_size for f in files) / 1e6:.1f} MB in {PKG.relative_to(ROOT)}")
print(f"main ZIP {mb(DEST / f'{NAME}.zip'):.1f} MB; add-on ZIP {mb(DEST / 'Group7_AnalyzeBoston_addon.zip'):.1f} MB")
