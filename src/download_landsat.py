"""Download Landsat 8/9 surface temperature (ST_B10) and QA_PIXEL clips over Boston.

Source: Microsoft Planetary Computer STAC, collection landsat-c2-l2. No login needed.
Assets are signed with the planetary_computer package.

Steps:
1. Area of interest (AOI) = bounds of the 682-hexagon file in EPSG:4326, plus a small buffer.
2. Search Landsat 8 and 9 scenes, June 15 to August 31, 2024 and 2025, scene cloud cover < 10%.
3. For every candidate, read QA_PIXEL over the Boston hexagon footprint only and compute
   the share of clear pixels. Clear = not fill, no dilated cloud, no cirrus, no cloud,
   no cloud shadow, no snow (QA_PIXEL bits 0 to 5 all zero). Pixels outside the scene
   (fill) count as not clear, so a scene must cover all of Boston to score high.
4. Keep at most one scene per acquisition date (rows 030 and 031 overlap Boston on the
   same overpass). Keep up to 3 of the clearest dates per year with share >= 95%.
   If none reach 95% in a year, relax to 90% for that year and say so.
5. Save windowed clips of ST_B10 and QA_PIXEL (raw uint16 values, no unit conversion)
   to data/raw/landsat/ and log them in data/DATA_LOG.csv with scale and offset.

Run from the project root:
    .venv/bin/python src/download_landsat.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.common import INTERIM, RAW, ensure_log, log_download  # noqa: E402

STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
COLLECTION = "landsat-c2-l2"
HEX_FILE = RAW / "boston" / "canopy_2014_2019" / "HEX19_Heat.geojson"
OUT = RAW / "landsat"
CANDIDATES_CSV = INTERIM / "landsat_candidates.csv"

YEARS = [2024, 2025]
SEASON = ("06-15", "08-31")
MAX_SCENE_CLOUD = 10
PLATFORMS = ["landsat-8", "landsat-9"]
AOI_BUFFER_DEG = 0.01  # about 1 km
KEEP_PER_YEAR = 3
STRICT, RELAXED = 0.95, 0.90
NOT_CLEAR_BITS = 0b111111  # bits 0-5: fill, dilated cloud, cirrus, cloud, cloud shadow, snow

LICENSE = "Public domain (USGS Landsat Collection 2). Accessed via Microsoft Planetary Computer."

GDAL_ENV = dict(
    GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
    CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF",
    GDAL_HTTP_MAX_RETRY=4,
    GDAL_HTTP_RETRY_DELAY=2,
    VSI_CACHE="TRUE",
)


class PlanetaryComputerError(RuntimeError):
    pass


# ---------------------------------------------------------------- assets
def find_asset_key(item, kind: str) -> str:
    """Locate the ST_B10 or QA_PIXEL asset by its metadata, not by an assumed key."""
    for key, a in item.assets.items():
        desc = f"{a.title or ''} {a.description or ''}".upper()
        href = a.href.split("?")[0].upper()
        if kind == "st" and ("ST_B10" in desc or href.endswith("_ST_B10.TIF")):
            return key
        if kind == "qa" and ("QA_PIXEL" in desc or href.endswith("_QA_PIXEL.TIF")):
            return key
    raise KeyError(f"{kind} asset not found in {item.id}: {list(item.assets)}")


def scale_offset(asset) -> tuple[float, float, str, float | None]:
    bands = asset.extra_fields.get("raster:bands") or [{}]
    b = bands[0]
    return float(b.get("scale", 1.0)), float(b.get("offset", 0.0)), b.get("unit", ""), b.get("nodata")


# ---------------------------------------------------------------- AOI
def load_aoi() -> tuple[gpd.GeoDataFrame, tuple[float, float, float, float]]:
    hexes = gpd.read_file(HEX_FILE)
    h4326 = hexes.to_crs(4326)
    minx, miny, maxx, maxy = h4326.total_bounds
    bbox = (minx - AOI_BUFFER_DEG, miny - AOI_BUFFER_DEG, maxx + AOI_BUFFER_DEG, maxy + AOI_BUFFER_DEG)
    return hexes, bbox


def window_for(src, bbox4326):
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds

    b = transform_bounds("EPSG:4326", src.crs, *bbox4326, densify_pts=21)
    w = from_bounds(*b, transform=src.transform)
    w = w.round_offsets(op="floor").round_lengths(op="ceil")
    return w


def footprint_mask(hexes: gpd.GeoDataFrame, crs, transform, shape) -> np.ndarray:
    """True inside the Boston hexagon footprint."""
    from rasterio.features import geometry_mask

    geoms = hexes.to_crs(crs).geometry
    return geometry_mask(geoms, out_shape=shape, transform=transform, invert=True, all_touched=False)


# ---------------------------------------------------------------- scoring
def score_candidate(item, hexes, bbox4326) -> dict:
    import rasterio
    from rasterio.windows import transform as win_transform

    qa_key = find_asset_key(item, "qa")
    with rasterio.open(item.assets[qa_key].href) as src:
        win = window_for(src, bbox4326)
        qa = src.read(1, window=win, boundless=True, fill_value=1)  # 1 = fill bit set
        tr = win_transform(win, src.transform)
        inside = footprint_mask(hexes, src.crs, tr, qa.shape)
    vals = qa[inside]
    n = int(vals.size)
    fill = int(((vals & 1) == 1).sum())
    clear = int(((vals & NOT_CLEAR_BITS) == 0).sum())
    return {
        "scene_id": item.id,
        "date": item.datetime.date().isoformat(),
        "year": item.datetime.year,
        "platform": item.properties.get("platform"),
        "wrs_path": item.properties.get("landsat:wrs_path"),
        "wrs_row": item.properties.get("landsat:wrs_row"),
        "scene_cloud_cover": item.properties.get("eo:cloud_cover"),
        "boston_pixels": n,
        "boston_coverage": round(1 - fill / n, 4) if n else 0.0,
        "clear_share_boston": round(clear / n, 4) if n else 0.0,
    }


def select(cands: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    cands = cands.sort_values(["clear_share_boston", "boston_coverage"], ascending=False).copy()
    cands["best_for_date"] = ~cands.duplicated("date", keep="first")
    cands["selected"] = False
    cands["threshold_used"] = np.nan
    notes = {}
    for year in YEARS:
        pool = cands[(cands.year == year) & cands.best_for_date]
        for thr in (STRICT, RELAXED):
            ok = pool[pool.clear_share_boston >= thr].head(KEEP_PER_YEAR)
            if len(ok):
                cands.loc[ok.index, "selected"] = True
                cands.loc[ok.index, "threshold_used"] = thr
                notes[year] = f"{len(ok)} scene(s) at >= {int(thr * 100)}% clear"
                if thr == RELAXED:
                    notes[year] += " (RELAXED: none reached 95%)"
                break
        else:
            notes[year] = "NO scene reached 90% clear"
    return cands, notes


# ---------------------------------------------------------------- download
def save_clip(href: str, dest: Path, bbox4326, tags: dict, nodata) -> None:
    import rasterio
    from rasterio.windows import transform as win_transform

    with rasterio.open(href) as src:
        win = window_for(src, bbox4326)
        fill = nodata if nodata is not None else 0
        data = src.read(1, window=win, boundless=True, fill_value=fill)
        profile = {
            "driver": "GTiff",
            "dtype": src.dtypes[0],
            "count": 1,
            "width": data.shape[1],
            "height": data.shape[0],
            "crs": src.crs,
            "transform": win_transform(win, src.transform),
            "nodata": nodata,
            "compress": "deflate",
            "predictor": 2,
            "tiled": True,
            "blockxsize": 256,
            "blockysize": 256,
        }
    dest.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(dest, "w", **profile) as dst:
        dst.write(data, 1)
        dst.update_tags(**{k: str(v) for k, v in tags.items()})
    print(f"  saved {dest.relative_to(ROOT)} {data.shape} {profile['dtype']}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="overwrite existing clips")
    args = ap.parse_args()

    import planetary_computer
    import pystac_client
    import rasterio

    ensure_log()
    INTERIM.mkdir(parents=True, exist_ok=True)
    hexes, bbox = load_aoi()
    print(f"AOI bbox (EPSG:4326, +{AOI_BUFFER_DEG} deg buffer): {np.round(bbox, 5).tolist()}")

    try:
        catalog = pystac_client.Client.open(STAC_URL, modifier=planetary_computer.sign_inplace)
        items = []
        for year in YEARS:
            search = catalog.search(
                collections=[COLLECTION],
                bbox=list(bbox),
                datetime=f"{year}-{SEASON[0]}/{year}-{SEASON[1]}",
                query={"eo:cloud_cover": {"lt": MAX_SCENE_CLOUD}, "platform": {"in": PLATFORMS}},
            )
            found = list(search.items())
            print(f"{year}: {len(found)} candidate scenes with cloud cover < {MAX_SCENE_CLOUD}%")
            items.extend(found)
    except Exception as e:
        raise PlanetaryComputerError(f"STAC search failed: {e}") from e

    if not items:
        raise PlanetaryComputerError("STAC search returned no scenes.")

    first = items[0]
    print(f"Asset keys on {first.id}: {sorted(first.assets)}")
    st_key, qa_key = find_asset_key(first, "st"), find_asset_key(first, "qa")
    print(f"Using ST_B10 asset key '{st_key}' and QA_PIXEL asset key '{qa_key}'")

    rows, by_id = [], {it.id: it for it in items}
    with rasterio.Env(**GDAL_ENV):
        for it in items:
            try:
                r = score_candidate(it, hexes, bbox)
            except Exception as e:
                raise PlanetaryComputerError(f"QA read failed for {it.id}: {e}") from e
            print(f"  {r['scene_id']}  clear={r['clear_share_boston']:.3f}  coverage={r['boston_coverage']:.3f}")
            rows.append(r)

        cands, notes = select(pd.DataFrame(rows))
        cands.sort_values(["year", "date", "scene_id"]).to_csv(CANDIDATES_CSV, index=False)
        print(f"Candidate table: {CANDIDATES_CSV.relative_to(ROOT)}")
        for y, n in notes.items():
            print(f"  {y}: {n}")

        for _, r in cands[cands.selected].sort_values("date").iterrows():
            it = by_id[r.scene_id]
            st_k, qa_k = find_asset_key(it, "st"), find_asset_key(it, "qa")
            scale, offset, unit, st_nodata = scale_offset(it.assets[st_k])
            base_tags = {
                "scene_id": it.id,
                "acquired": it.datetime.isoformat(),
                "platform": r.platform,
                "wrs_path_row": f"{r.wrs_path}/{r.wrs_row}",
                "scene_cloud_cover": r.scene_cloud_cover,
                "clear_share_boston": r.clear_share_boston,
                "selection_threshold": r.threshold_used,
                "aoi_bbox_4326": ",".join(f"{v:.5f}" for v in bbox),
            }
            for kind, key, nodata in [("ST_B10", st_k, st_nodata if st_nodata is not None else 0), ("QA_PIXEL", qa_k, 1)]:
                dest = OUT / f"{it.id}_{r.date}_{kind}.tif"
                href = it.assets[key].href
                unsigned = href.split("?")[0]
                tags = {**base_tags, "band": kind, "asset_key": key, "source_href": unsigned}
                if kind == "ST_B10":
                    tags.update(scale_factor=scale, add_offset=offset, unit_after_scaling=unit,
                                note="Raw DN. Kelvin = DN * scale_factor + add_offset. Not converted.")
                if dest.exists() and not args.force:
                    print(f"  exists, skipping: {dest.relative_to(ROOT)}")
                else:
                    try:
                        save_clip(href, dest, bbox, tags, nodata)
                    except Exception as e:
                        raise PlanetaryComputerError(f"download failed for {it.id} {kind}: {e}") from e
                if kind == "ST_B10":
                    note = (f"Raw uint16 DN, not converted. scale_factor={scale}, add_offset={offset} "
                            f"(Kelvin = DN*{scale} + {offset}). nodata={nodata}. ")
                else:
                    note = "Raw QA_PIXEL bit flags. nodata=1 (fill bit). "
                note += (f"Asset key '{key}'. {r.platform}, path/row {r.wrs_path}/{r.wrs_row}, "
                         f"scene cloud {r.scene_cloud_cover}%, clear share over Boston hexagons {r.clear_share_boston:.3f} "
                         f"(threshold {r.threshold_used}). Window = hexagon bounds + {AOI_BUFFER_DEG} deg.")
                log_download(f"Landsat C2 L2 {kind} {it.id} ({r.date})", unsigned, dest, LICENSE, note)


if __name__ == "__main__":
    try:
        main()
    except PlanetaryComputerError as e:
        print(f"\nPLANETARY COMPUTER FAILED: {e}\nStopping the Landsat part. "
              "Download the scenes by hand from USGS EarthExplorer instead.")
        sys.exit(2)
