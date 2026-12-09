"""Build the sponsor package (assignment 14.3) in submissions/14.3_Final_Sponsor_Deliverable/.

Run:  .venv/bin/python -I src/build_package.py
Needs git and the local data folders. It reads data/raw and never changes it. submissions/ is not tracked.

Layout of ProjectGroup2_Protect_or_Plant_Final_Deliverable/:
    HOW_TO_RUN.md                      from package/HOW_TO_RUN.md, with the commit, date and raw data size
    Run_Dashboard_Mac.command          one-click launchers (they find the project in ./code)
    Run_Dashboard_Windows.bat
    Protect_or_Plant_Final_Report.pdf  report/protect_or_plant_report.pdf
    Protect_or_Plant_Final_Presentation.pdf  presentation/protect_or_plant_presentation.pdf (the 14.2 deck)
    Project_Plan_and_Timeline.pdf      package/ (built by src/make_pdf_report.py from package/specs/)
    Rubric_Map.pdf
    docs/                              data log, findings log, data dictionary, field map, review PDFs
    code/                              the project at the current commit (git archive), plus the data that git
                                       does not track: data/interim, data/processed and the raw files read

Raw data: only the files the pipeline reads (RAW_FILES), plus the source data dictionaries. The two canopy zips
(1.3 GB) become slim zips with only the five members the pipeline reads, at the same paths and member names,
so the code runs unchanged. src/download_boston.py fetches the full zips.

Left out of code/: presentation/ (the deck PDF sits at the top) and the review PDFs (they sit in docs/review_pdfs).
Then the folder is zipped as ProjectGroup2_Protect_or_Plant_Final_Deliverable.zip (zip keeps the launcher's
executable bit).
"""

from __future__ import annotations

import io
import shutil
import subprocess
import sys
import tarfile
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "ProjectGroup2_Protect_or_Plant_Final_Deliverable"
OUT_DIR = ROOT / "submissions" / "14.3_Final_Sponsor_Deliverable"
PKG = OUT_DIR / NAME
RAW = ROOT / "data" / "raw"

# Every raw file the pipeline reads (src/clean_hex.py, context.py, equity.py, build_master.py, eda.py,
# build_app_data.py, landsat.py), plus the source data dictionaries for readers.
SLIM_ZIPS = {
    "boston/canopy_2014_2019/2014-2019data.zip": ["2014-2019Data/HEX19_Land_Tree_Metrics.geojson",
                                                  "2014-2019Data/HEX19_Heat.geojson"],
    "boston/canopy_2019_2024/2019-2024-data.zip": ["2019-2024Data/HEX24_Land_Tree_Metrics.geojson",
                                                   "2019-2024Data/OS2024_Land_Tree_Metrics.geojson",
                                                   "2019-2024Data/ParcelsFY24_LandUse.geojson"],
}
RAW_FILES = [
    "boston/arcgis_hub/hub_hex_mean_heat_index.geojson",
    "boston/arcgis_hub/hub_hex_tree_canopy_change_metrics.geojson",
    "boston/boston_neighborhood_boundaries.geojson",
    "boston/city_land_audit_public.geojson",
    "boston/climate_ready_boston_social_vulnerability.geojson",
    "boston/fy2026-property-assessment-data_rev.csv",
    "boston/parcels_2025_geojson.zip",
    "boston/priority_zones.geojson",
    "boston/priority_zone_indicators_priority_ej_census_tracts.geojson",
    "boston/priority_zone_indicators_priority_heat_event_hours_.geojson",
    "boston/priority_zone_indicators_priority_holc_boundaries.geojson",
    "boston/priority_zone_indicators_priority_low_canopy_census_tracts.geojson",
    # data dictionaries (read by people, not by code)
    "boston/canopy_change_assessment_data_dictionary.pdf",
    "boston/canopy_change_assessment_data_dictionary.txt",
    "boston/property-assessment-fy2026-data-key.pdf",
    "boston/urban_forest_plan_datadictionary.xlsx",
]
RAW_GLOBS = ["landsat/*.tif"]
DOCS = ["data/DATA_LOG.csv", "reports/findings_log.md", "reports/hex_master_dictionary.md", "reports/field_map.md"]
REVIEW_PDFS = ["steps1to4", "step5", "step6", "step8", "step9", "step10"]  # no Step 7 review PDF exists
EXCLUDE = ["presentation", "reports/pdf/*.pdf"]


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def mb(path: Path) -> float:
    if path.is_file():
        return path.stat().st_size / 1e6
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file()) / 1e6


def export_code(dest: Path) -> None:
    """The tracked project at HEAD, without EXCLUDE."""
    spec = ["."] + [f":(exclude){e}" for e in EXCLUDE]
    tar = subprocess.run(["git", "archive", "--format=tar", "HEAD", "--", *spec], cwd=ROOT, check=True,
                         capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(dest, filter="tar")


def copy_untracked_data(code: Path) -> None:
    for sub in ["data/interim", "data/processed"]:
        shutil.copytree(ROOT / sub, code / sub, dirs_exist_ok=True)
    for rel in RAW_FILES + [str(p.relative_to(RAW)) for g in RAW_GLOBS for p in sorted(RAW.glob(g))]:
        dst = code / "data" / "raw" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(RAW / rel, dst)
    for rel, members in SLIM_ZIPS.items():
        dst = code / "data" / "raw" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(RAW / rel) as src, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as out:
            for m in members:
                out.writestr(src.getinfo(m), src.read(m))


def build() -> dict:
    commit = git("rev-parse", "--short", "HEAD")
    dirty = [ln for ln in git("status", "--porcelain", "--untracked-files=no").splitlines() if ln.strip()]
    if PKG.exists():
        shutil.rmtree(PKG)
    code = PKG / "code"
    code.mkdir(parents=True)
    export_code(code)
    copy_untracked_data(code)

    for f in ["Run_Dashboard_Mac.command", "Run_Dashboard_Windows.bat"]:
        shutil.copy2(ROOT / f, PKG / f)
    shutil.copy2(ROOT / "report" / "protect_or_plant_report.pdf", PKG / "Protect_or_Plant_Final_Report.pdf")
    shutil.copy2(ROOT / "presentation" / "protect_or_plant_presentation.pdf",
                 PKG / "Protect_or_Plant_Final_Presentation.pdf")
    for f in ["Project_Plan_and_Timeline.pdf", "Rubric_Map.pdf"]:
        shutil.copy2(ROOT / "package" / f, PKG / f)
    docs = PKG / "docs"
    (docs / "review_pdfs").mkdir(parents=True)
    for f in DOCS:
        shutil.copy2(ROOT / f, docs / Path(f).name)
    for s in REVIEW_PDFS:
        shutil.copy2(ROOT / "reports" / "pdf" / f"{s}_review.pdf", docs / "review_pdfs" / f"{s}_review.pdf")

    raw_mb = mb(code / "data" / "raw")
    how = (ROOT / "package" / "HOW_TO_RUN.md").read_text(encoding="utf-8")
    how = how.replace("{commit}", commit).replace("{date}", date.today().isoformat()).replace("{raw_mb}", f"{raw_mb:.0f}")
    (PKG / "HOW_TO_RUN.md").write_text(how, encoding="utf-8")

    zip_path = OUT_DIR / f"{NAME}.zip"
    zip_path.unlink(missing_ok=True)
    subprocess.run(["zip", "-r", "-q", "-X", zip_path.name, NAME, "-x", "*.DS_Store", "*__pycache__*"],
                   cwd=OUT_DIR, check=True)
    sizes = {p.name: round(mb(p), 1) for p in sorted(PKG.iterdir())}
    sizes.update({f"code/{p.name}": round(mb(p), 1) for p in sorted(code.iterdir()) if mb(p) > 1})
    sizes["code/data/raw"] = round(raw_mb, 1)
    return {"commit": commit, "uncommitted_tracked_changes": dirty, "folder_mb": round(mb(PKG), 1),
            "zip_mb": round(mb(zip_path), 1), "sizes": sizes}


if __name__ == "__main__":
    res = build()
    for k, v in res.items():
        print(f"{k}: {v}")
    sys.exit(0)
