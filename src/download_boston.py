"""Download Boston datasets from Analyze Boston into data/raw/boston/.

Each dataset is found with the CKAN API (package_search, then package_show).
GeoJSON is preferred. A shapefile zip is used only when no GeoJSON exists.

The hexagon canopy and heat layers are not separate CKAN packages. They ship
inside the two "Canopy Change Assessment" zips (2014 to 2019 and 2019 to 2024).
We keep each zip as downloaded and extract only the hexagon members next to it.
The same hexagon layers are also served on the city's ArcGIS Hub under the names
"HEX Tree Canopy Change Metrics" and "HEX Mean Heat Index". We download those
too, so the inventory can check that both copies agree.

Run from the project root:
    .venv/bin/python src/download_boston.py            # everything
    .venv/bin/python src/download_boston.py --no-optional
    .venv/bin/python src/download_boston.py --force     # re-download
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.common import INTERIM, RAW, download_file, ensure_log, get_json, log_download, session  # noqa: E402

CKAN = "https://data.boston.gov/api/3/action"
OUT = RAW / "boston"
STATUS_FILE = INTERIM / "boston_download_status.json"

CANOPY_LICENSE = (
    "Not specified in CKAN. Data dictionary says: no restrictions on use; no warranty "
    "(City of Boston and University of Vermont)."
)

SESS = session()
STATUS: dict[str, dict] = {}


# ---------------------------------------------------------------- CKAN helpers
def package_search(q: str, rows: int = 50) -> list[dict]:
    return get_json(f"{CKAN}/package_search", {"q": q, "rows": rows}, SESS)["result"]["results"]


def package_show(name: str) -> dict:
    return get_json(f"{CKAN}/package_show", {"id": name}, SESS)["result"]


def find_package(query: str, expected: str | None = None, title_regex: str | None = None) -> dict | None:
    """Search CKAN and return the matching package, or None (and print close names)."""
    hits = package_search(query)
    for p in hits:
        if expected and p["name"] == expected:
            return package_show(p["name"])
        if title_regex and re.search(title_regex, p["title"], flags=re.I):
            return package_show(p["name"])
    print(f"  NOT FOUND for query {query!r}. Closest names:")
    for p in hits[:8]:
        print(f"    - {p['title']} ({p['name']})")
    return None


def fmt(res: dict) -> str:
    return (res.get("format") or "").strip().lower()


def url_name(url: str) -> str:
    return Path(urlparse(url).path).name


def pick_spatial_resource(resources: list[dict]) -> dict | None:
    """Prefer GeoJSON. Fall back to a shapefile zip."""
    for r in resources:
        if fmt(r) == "geojson" or url_name(r["url"]).lower().endswith(".geojson"):
            return r
    for r in resources:
        if fmt(r) in {"shp", "shapefile"} or "shapefile" in (r.get("name") or "").lower():
            return r
    for r in resources:
        if fmt(r) == "zip":
            return r
    return None


def mark(key: str, ok: bool, **info) -> None:
    STATUS[key] = {"found": ok, **info}


# ---------------------------------------------------------------- ArcGIS helper
def arcgis_layer_to_geojson(service_url: str, layer_name: str, dest: Path, force: bool = False) -> str:
    """Find a layer by exact name in a FeatureServer and save all features as GeoJSON (EPSG:4326)."""
    meta = get_json(service_url, {"f": "json"}, SESS)
    layers = {lyr["name"]: lyr["id"] for lyr in meta.get("layers", [])}
    if layer_name not in layers:
        raise KeyError(f"layer {layer_name!r} not in {service_url}. Layers: {list(layers)}")
    layer_url = f"{service_url}/{layers[layer_name]}"
    if dest.exists() and not force:
        print(f"  exists, skipping: {dest.relative_to(ROOT)}")
        return layer_url
    feats, offset = [], 0
    while True:
        page = get_json(
            f"{layer_url}/query",
            {"where": "1=1", "outFields": "*", "f": "geojson", "resultOffset": offset, "resultRecordCount": 1000},
            SESS,
        )
        batch = page.get("features", [])
        feats.extend(batch)
        if len(batch) < 1000 and not page.get("exceededTransferLimit"):
            break
        offset += len(batch)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": feats}, f)
    print(f"  downloaded: {dest.relative_to(ROOT)} ({len(feats)} features)")
    return layer_url


# ---------------------------------------------------------------- zip helper
def extract_members(zip_path: Path, member_names: list[str], dest_dir: Path, force: bool = False) -> list[Path]:
    """Extract named members (matched by base name) into dest_dir. Never writes outside dest_dir."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = []
    with zipfile.ZipFile(zip_path) as z:
        by_base = {Path(i.filename).name: i for i in z.infolist() if not i.is_dir()}
        for name in member_names:
            if name not in by_base:
                print(f"  member missing in {zip_path.name}: {name}")
                continue
            target = dest_dir / Path(name).name
            if target.exists() and not force:
                print(f"  exists, skipping: {target.relative_to(ROOT)}")
            else:
                with z.open(by_base[name]) as src, open(target, "wb") as dst:
                    while chunk := src.read(1 << 20):
                        dst.write(chunk)
                print(f"  extracted: {target.relative_to(ROOT)}")
            out.append(target)
    return out


def list_zip(zip_path: Path) -> list[str]:
    with zipfile.ZipFile(zip_path) as z:
        return [i.filename for i in z.infolist() if not i.is_dir()]


# ---------------------------------------------------------------- datasets
CANOPY_PERIODS = {
    "2014_2019": {
        "zip_suffix": "2014-2019data.zip",
        "members": ["HEX19_Land_Tree_Metrics.geojson", "HEX19_Heat.geojson"],
    },
    "2019_2024": {
        "zip_suffix": "2019-2024-data.zip",
        "members": ["HEX24_Land_Tree_Metrics.geojson"],
    },
}

MEMBER_LABELS = {
    "HEX19_Land_Tree_Metrics.geojson": (
        "HEX Tree Canopy Change Metrics 2014-2019 (with land cover)",
        "Hexagon canopy 2014 and 2019, change 2014-2019, and 2019 land cover areas and shares. ID column GRID_ID.",
    ),
    "HEX19_Heat.geojson": (
        "HEX Mean Heat Index July 2019 (Heat Watch)",
        "Hexagon mean air temperature and heat index, morning/afternoon/evening, July 2019. ID column GRID_ID.",
    ),
    "HEX24_Land_Tree_Metrics.geojson": (
        "HEX Tree Canopy Change Metrics 2019-2024 (with land cover)",
        "Hexagon canopy 2019 and 2024, change 2019-2024, and 2024 land cover areas and shares. ID column Hexagons_2.",
    ),
}


def get_canopy(force: bool) -> None:
    print("\n[1-5] Canopy Change Assessment (hexagon canopy, heat, land cover, data dictionary)")
    pkg = find_package("canopy change assessment", expected="tree-canopy-change-assessment")
    if pkg is None:
        for k in ["hex_canopy_2014_2019", "hex_heat_2019", "hex_canopy_2019_2024", "data_dictionary"]:
            mark(k, False)
        return
    for period, cfg in CANOPY_PERIODS.items():
        res = next((r for r in pkg["resources"] if r["url"].endswith(cfg["zip_suffix"])), None)
        if res is None:
            print(f"  zip for {period} not found in package resources")
            mark(f"canopy_zip_{period}", False)
            continue
        zpath = OUT / f"canopy_{period}" / url_name(res["url"])
        download_file(res["url"], zpath, sess=SESS, expected_size=res.get("size"), force=force)
        members = list_zip(zpath)
        log_download(
            f"Canopy Change Assessment {period.replace('_', '-')} full zip",
            res["url"],
            zpath,
            CANOPY_LICENSE,
            f"CKAN package {pkg['name']}. Kept as downloaded. {len(members)} files inside: "
            + "; ".join(Path(m).name for m in members),
        )
        mark(f"canopy_zip_{period}", True, local_file=str(zpath.relative_to(ROOT)), members=members)
        for p in extract_members(zpath, cfg["members"], zpath.parent, force=force):
            label, note = MEMBER_LABELS[p.name]
            log_download(label, f"{res['url']} (member {p.name})", p, CANOPY_LICENSE, f"Extracted from {zpath.name}. {note}")
            mark(p.stem, True, local_file=str(p.relative_to(ROOT)), source="CKAN zip")

    # Hexagon land use: check whether any hex-level land use file exists in either zip.
    hex_land_use = [
        m for k in CANOPY_PERIODS for m in STATUS.get(f"canopy_zip_{k}", {}).get("members", [])
        if "hex" in Path(m).name.lower() and "landuse" in Path(m).name.lower().replace("_", "")
    ]
    mark(
        "hex_land_use",
        bool(hex_land_use),
        note="No hexagon-level land use file in either zip. Land use is parcel-level only "
        "(ParcelsFY19_LandUse, ParcelsFY24_LandUse). Hexagon land COVER is inside HEX19/HEX24_Land_Tree_Metrics."
        if not hex_land_use else "",
    )

    # Data dictionary: the package links one Google Doc that covers both periods.
    doc = next((r for r in pkg["resources"] if "docs.google.com/document" in r["url"]), None)
    if doc is None:
        mark("data_dictionary", False)
    else:
        doc_id = re.search(r"/document/d/([^/]+)", doc["url"]).group(1)
        for ext in ["txt", "pdf"]:
            dest = OUT / f"canopy_change_assessment_data_dictionary.{ext}"
            export = f"https://docs.google.com/document/d/{doc_id}/export?format={ext}"
            download_file(export, dest, sess=SESS, force=force)
            log_download(
                "Canopy Change Assessment data dictionary (both periods)",
                doc["url"],
                dest,
                CANOPY_LICENSE,
                f"Google Doc linked from CKAN package {pkg['name']}, exported as {ext}. "
                "One document covers 2014-2019 and 2019-2024 (published Dec 2025).",
            )
        mark("data_dictionary", True, local_file="data/raw/boston/canopy_change_assessment_data_dictionary.pdf",
             note="One document covers both periods.")


HUB_LAYERS = [
    (
        "hub_hex_tree_canopy_change_metrics",
        "https://services.arcgis.com/sFnw0xNflSi8J0uh/arcgis/rest/services/Tree_Canopy_Change_Metrics/FeatureServer",
        "HEX Tree Canopy Change Metrics",
        "HEX Tree Canopy Change Metrics 2014-2019 (ArcGIS Hub copy)",
    ),
    (
        "hub_hex_mean_heat_index",
        "https://services.arcgis.com/sFnw0xNflSi8J0uh/arcgis/rest/services/Heat_Metrics/FeatureServer",
        "HEX Mean Heat Index",
        "HEX Mean Heat Index July 2019 (ArcGIS Hub copy)",
    ),
]


PZ_INDICATORS = [
    ("priority_zone_indicators_priority_ej_census_tracts.geojson", "priority zone indicator: environmental justice census tracts"),
    ("priority_zone_indicators_priority_heat_event_hours_.geojson", "priority zone indicator: heat event hours"),
    ("priority_zone_indicators_priority_holc_boundaries.geojson", "priority zone indicator: HOLC (redlining) boundaries"),
    ("priority_zone_indicators_priority_low_canopy_census_tracts.geojson", "priority zone indicator: low canopy census tracts"),
]


def get_hub_hex_layers(force: bool) -> None:
    print("\n[1-2 cross-check] ArcGIS Hub copies of the 2014-2019 hexagon layers")
    for key, svc, layer, label in HUB_LAYERS:
        dest = OUT / "arcgis_hub" / f"{key}.geojson"
        try:
            layer_url = arcgis_layer_to_geojson(svc, layer, dest, force=force)
        except Exception as e:  # keep going if the Hub is down
            print(f"  failed: {e}")
            mark(key, False, error=str(e))
            continue
        log_download(
            label, layer_url, dest, CANOPY_LICENSE,
            f"Layer '{layer}' from the city ArcGIS Hub (not a CKAN package). Saved as GeoJSON in EPSG:4326. "
            "Used only to cross-check the CKAN zip copy.",
        )
        mark(key, True, local_file=str(dest.relative_to(ROOT)), source="ArcGIS Hub")


def get_simple(key: str, label: str, query: str, expected: str, filename: str | None, force: bool,
               resource_filter=None, extra_note: str = "") -> Path | None:
    print(f"\n{label}")
    pkg = find_package(query, expected=expected)
    if pkg is None:
        mark(key, False)
        return None
    res = resource_filter(pkg["resources"]) if resource_filter else pick_spatial_resource(pkg["resources"])
    if res is None:
        print("  no usable resource in package")
        mark(key, False, package=pkg["name"])
        return None
    dest = OUT / (filename or url_name(res["url"]))
    try:
        download_file(res["url"], dest, sess=SESS, expected_size=res.get("size"), force=force)
        source_url = res["url"]
    except RuntimeError as e:
        # ArcGIS Hub download links can fail. Fall back to the GeoService in the same CKAN package.
        svc = next((r for r in pkg["resources"] if "featureserver" in r["url"].lower()), None)
        if svc is None:
            raise
        print(f"  GeoJSON link failed ({e}); using the package's ArcGIS GeoService instead")
        layer_url = svc["url"].rstrip("/")
        if not re.search(r"/\d+$", layer_url):
            layer_url += "/0"
        feats = get_json(f"{layer_url}/query", {"where": "1=1", "outFields": "*", "f": "geojson"}, SESS)
        dest.write_text(json.dumps(feats), encoding="utf-8")
        source_url = layer_url
    note = f"CKAN package {pkg['name']}; resource format {res.get('format') or 'n/a'}. {extra_note}".strip()
    log_download(label.split("] ", 1)[-1], source_url, dest, pkg.get("license_title") or "Not specified", note)
    mark(key, True, local_file=str(dest.relative_to(ROOT)), package=pkg["name"])
    return dest


def latest_parcels(force: bool) -> None:
    print("\n[9a] Parcels (latest year)")
    hits = package_search("parcels", rows=100)
    years = []
    for p in hits:
        m = re.fullmatch(r"Parcels \((\d{4})\)", p["title"].strip())
        if m:
            years.append((int(m.group(1)), p["name"]))
    if not years:
        print("  NOT FOUND. Closest names:", [p["title"] for p in hits[:8]])
        mark("parcels", False)
        return
    year, name = max(years)
    pkg = package_show(name)
    res = pick_spatial_resource(pkg["resources"])
    dest = OUT / url_name(res["url"])
    download_file(res["url"], dest, sess=SESS, force=force)
    log_download(
        f"Parcels ({year})", res["url"], dest, pkg.get("license_title") or "Not specified",
        f"CKAN package {name}. Latest parcels year on Analyze Boston. GeoJSON delivered inside a zip.",
    )
    mark("parcels", True, local_file=str(dest.relative_to(ROOT)), year=year)


def latest_assessment(force: bool) -> None:
    print("\n[9b] Property Assessment (latest fiscal year CSV and data key)")
    pkg = find_package("property assessment", expected="property-assessment")
    if pkg is None:
        mark("property_assessment", False)
        return

    def fy(url: str) -> int:
        m = re.search(r"fy(\d{4})", url_name(url).lower())
        return int(m.group(1)) if m else -1

    csvs = [r for r in pkg["resources"] if fmt(r) == "csv" and fy(r["url"]) > 0]
    best = max(csvs, key=lambda r: fy(r["url"]))
    year = fy(best["url"])
    dest = OUT / url_name(best["url"])
    download_file(best["url"], dest, sess=SESS, expected_size=best.get("size"), force=force)
    log_download(f"Property Assessment FY{year}", best["url"], dest, pkg.get("license_title") or "Not specified",
                 f"CKAN package {pkg['name']}. Latest fiscal year CSV.")
    key_pdf = next((r for r in pkg["resources"] if fmt(r) == "pdf" and f"fy{year}" in url_name(r["url"]).lower()), None)
    if key_pdf:
        kdest = OUT / url_name(key_pdf["url"])
        download_file(key_pdf["url"], kdest, sess=SESS, force=force)
        log_download(f"Property Assessment FY{year} data key", key_pdf["url"], kdest,
                     pkg.get("license_title") or "Not specified", "Column definitions for the assessment CSV.")
    mark("property_assessment", True, local_file=str(dest.relative_to(ROOT)), fiscal_year=year)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="re-download files that already exist")
    ap.add_argument("--no-optional", action="store_true", help="skip parcels and property assessment")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    INTERIM.mkdir(parents=True, exist_ok=True)
    ensure_log()

    get_canopy(args.force)
    get_hub_hex_layers(args.force)
    get_simple("social_vulnerability", "[6] Climate Ready Boston Social Vulnerability",
               "social vulnerability", "climate-ready-boston-social-vulnerability",
               "climate_ready_boston_social_vulnerability.geojson", args.force)
    get_simple("neighborhoods", "[7] Boston Neighborhood Boundaries",
               "neighborhood boundaries", "bpda-neighborhood-boundaries", None, args.force)
    get_simple("priority_zones", "[8] Urban Forest Plan Priority Zones",
               "urban forest plan", "boston-urban-forest-plan", None, args.force,
               resource_filter=lambda rs: next((r for r in rs if url_name(r["url"]) == "priority_zones.geojson"), None))
    get_simple("priority_zones_dictionary", "[8] Urban Forest Plan data dictionary",
               "urban forest plan", "boston-urban-forest-plan", "urban_forest_plan_datadictionary.xlsx", args.force,
               resource_filter=lambda rs: next((r for r in rs if url_name(r["url"]).lower() == "datadictionary.xlsx"), None),
               extra_note="Column definitions for the Urban Forest Plan layers.")
    for fname, label in PZ_INDICATORS:
        get_simple(f"pz_{Path(fname).stem}", f"[8] Urban Forest Plan {label}",
                   "urban forest plan", "boston-urban-forest-plan", None, args.force,
                   resource_filter=lambda rs, f=fname: next((r for r in rs if url_name(r["url"]) == f), None),
                   extra_note="Indicator layer behind the Urban Forest Plan priority zones (added in Step 2).")
    get_simple("city_land_audit", "[10] City Land Audit (Public)",
               "city land audit", "city-land-audit-public1", None, args.force,
               extra_note="City-controlled land. Context only (added in Step 2).")
    if not args.no_optional:
        latest_parcels(args.force)
        latest_assessment(args.force)

    previous = json.loads(STATUS_FILE.read_text()) if STATUS_FILE.exists() else {}
    STATUS_FILE.write_text(json.dumps({**previous, **STATUS}, indent=2), encoding="utf-8")
    print("\nSummary")
    for k, v in STATUS.items():
        print(f"  {'OK     ' if v['found'] else 'MISSING'} {k}: {v.get('local_file') or v.get('note') or ''}")


if __name__ == "__main__":
    main()
