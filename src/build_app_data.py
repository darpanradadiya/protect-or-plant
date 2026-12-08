"""Small map files for the Streamlit dashboard (EPSG:4326, tracked in git).

Run after build_master.py and build_lists.py:  .venv/bin/python -I src/build_app_data.py

Writes to data/app/:
- hexagons_4326.geojson       hex_id and shape only (attributes come from data/processed/hex_scored.csv)
- neighborhoods_4326.geojson  neighborhood names and outlines
- priority_zone_4326.geojson  the merged Urban Forest Plan priority zone outline (comparison only)

Shapes are simplified by 10 to 15 feet and coordinates rounded to 5 decimals (about 1 m),
which keeps the files small. data/raw is not tracked, so the app cannot read it.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import geopandas as gpd  # noqa: E402
import shapely  # noqa: E402

from src.common import DATA, PROCESSED, RAW  # noqa: E402

APP_DATA = DATA / "app"
FT = "EPSG:2249"


def write(gdf: gpd.GeoDataFrame, path: Path, tolerance_ft: float) -> None:
    g = gdf.to_crs(FT)
    g["geometry"] = g.geometry.make_valid().simplify(tolerance_ft, preserve_topology=True)
    g = g[~g.geometry.is_empty].to_crs(4326)
    g["geometry"] = shapely.set_precision(g.geometry.values, 1e-5)
    g = g[~g.geometry.is_empty]
    data = json.loads(g.to_json(drop_id=True))
    path.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"{path.relative_to(ROOT)}: {len(g)} shapes, {path.stat().st_size / 1e3:.0f} KB")


def main() -> None:
    APP_DATA.mkdir(parents=True, exist_ok=True)
    hexes = gpd.read_file(PROCESSED / "hex_master.gpkg", layer="hex_master")[["hex_id", "geometry"]]
    write(hexes, APP_DATA / "hexagons_4326.geojson", 10)
    nb = gpd.read_file(RAW / "boston" / "boston_neighborhood_boundaries.geojson")[["name", "geometry"]]
    write(nb, APP_DATA / "neighborhoods_4326.geojson", 15)
    pz = gpd.read_file(RAW / "boston" / "priority_zones.geojson").to_crs(FT)
    pz["geometry"] = pz.geometry.make_valid()
    zone = gpd.GeoDataFrame({"name": ["Urban Forest Plan priority zone"]}, geometry=[pz.geometry.union_all()], crs=FT)
    write(zone, APP_DATA / "priority_zone_4326.geojson", 15)


if __name__ == "__main__":
    main()
