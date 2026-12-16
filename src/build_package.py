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
    docs/                              data log, findings log, data dictionary, field map, naming guide, review PDFs
    code/                              the project at the current commit (git archive), plus the data that git
                                       does not track: data/interim, data/processed and the raw files read

Raw data: only the files the pipeline reads (RAW_FILES), plus the source data dictionaries. The two canopy zips
(1.3 GB) become slim zips with only the five members the pipeline reads, at the same paths and member names,
so the code runs unchanged. src/download_boston.py fetches the full zips.

Left out of code/: presentation/ (the deck PDF sits at the top) and the review PDFs (they sit in docs/review_pdfs).
Then the folder is zipped as ProjectGroup2_Protect_or_Plant_Final_Deliverable.zip (zip keeps the launcher's
executable bit).

A lighter backup, ProjectGroup2_Protect_or_Plant_Final_Deliverable_NoRawData.zip, holds the same folder without
code/data/raw, in case Canvas rejects the full zip for size. Its HOW_TO_RUN.md says the two download scripts
rebuild the raw data. The dashboard and its tests need no raw data, since data/processed and data/app are included.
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
DOCS = ["data/DATA_LOG.csv", "reports/findings_log.md", "reports/hex_master_dictionary.md", "reports/field_map.md",
        "docs/naming_guide.md"]
REVIEW_PDFS = ["steps1to4", "step5", "step6", "step8", "step9", "step10", "step11", "step12", "step13",
               "step16"]  # group steps: no Step 7 review PDF exists, Steps 14 and 15 cover individual work, Step 17 comes after
NAME_LIGHT = NAME + "_NoRawData"
# HOW_TO_RUN.md lines that change in the light package: (full package text, light package text).
LIGHT_HOW = [
    ("| `code/` | The whole project: code, tests, report source, processed data and the raw files the pipeline reads "
     "({raw_mb} MB). `code/PROJECT_RULES.md` lists every rule we followed. |",
     "| `code/` | The whole project: code, tests, report source and processed data. The raw data is left out to keep "
     "this zip small: the download scripts rebuild it (section 3). `code/PROJECT_RULES.md` lists every rule we "
     "followed. |"),
    ("The raw files are in `code/data/raw`, so you can skip the download scripts. The two canopy zips there are slim "
     "copies. They hold only the five files the pipeline reads, under the same names. The full city zips are 1.3 GB. "
     "To fetch every raw file again, run `src/download_boston.py` and `src/download_landsat.py` first (internet "
     "needed).",
     "This lighter package has no raw data. The dashboard and its tests do not need it. To rerun the pipeline, first "
     "rebuild the raw data with the two download scripts (internet needed, about 1.4 GB):\n\n"
     "```bash\n.venv/bin/python -I src/download_boston.py\n```\n\n"
     "```bash\n.venv/bin/python -I src/download_landsat.py\n```\n\n"
     "They fetch every raw file into `code/data/raw`. The city may post newer versions of some files later. The full "
     "package zip holds the exact raw files we used ({raw_mb} MB)."),
    ("- This package was built from commit {commit} on {date}.",
     "- This package was built from commit {commit} on {date}. This is the lighter copy, without raw data."),
]

EXCLUDE = ["presentation", "reports/pdf/*.pdf", ".gitignore", ".gitattributes", ".github", "*.gitkeep"]  # no git metadata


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
        shutil.copytree(ROOT / sub, code / sub, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".gitkeep", ".DS_Store"))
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


def make_zip(folder: str) -> Path:
    zip_path = OUT_DIR / f"{folder}.zip"
    zip_path.unlink(missing_ok=True)
    subprocess.run(["zip", "-r", "-q", "-X", zip_path.name, folder, "-x", "*.DS_Store", "*__pycache__*"],
                   cwd=OUT_DIR, check=True)
    return zip_path


def build_light(how: str, raw_mb: float, commit: str) -> Path:
    """The full package folder without code/data/raw, with a HOW_TO_RUN.md that points to the download scripts."""
    light = OUT_DIR / NAME_LIGHT
    if light.exists():
        shutil.rmtree(light)
    shutil.copytree(PKG, light, symlinks=True,
                    ignore=lambda d, names: names if Path(d) == PKG / "code" / "data" / "raw" else [])
    template = (ROOT / "package" / "HOW_TO_RUN.md").read_text(encoding="utf-8")
    today = date.today().isoformat()
    for full, lite in LIGHT_HOW:
        assert template.count(full) == 1, f"HOW_TO_RUN.md changed: {full[:60]}"
        full_txt = full.replace("{raw_mb}", f"{raw_mb:.0f}").replace("{commit}", commit).replace("{date}", today)
        assert how.count(full_txt) == 1
        how = how.replace(full_txt, lite.replace("{raw_mb}", f"{raw_mb:.0f}").replace("{commit}", commit)
                          .replace("{date}", today))
    (light / "HOW_TO_RUN.md").write_text(how, encoding="utf-8")
    return light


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

    zip_path = make_zip(NAME)
    light = build_light(how, raw_mb, commit)
    light_zip = make_zip(NAME_LIGHT)
    sizes = {p.name: round(mb(p), 1) for p in sorted(PKG.iterdir())}
    sizes.update({f"code/{p.name}": round(mb(p), 1) for p in sorted(code.iterdir()) if mb(p) > 1})
    sizes["code/data/raw"] = round(raw_mb, 1)
    return {"commit": commit, "uncommitted_tracked_changes": dirty, "folder_mb": round(mb(PKG), 1),
            "zip_mb": round(mb(zip_path), 1), "light_folder_mb": round(mb(light), 1),
            "light_zip_mb": round(mb(light_zip), 1), "sizes": sizes}


if __name__ == "__main__":
    res = build()
    for k, v in res.items():
        print(f"{k}: {v}")
    sys.exit(0)
