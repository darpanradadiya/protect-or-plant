"""Landsat surface temperature per hexagon (2024 and 2025 summer scenes).

For each scene clip in data/raw/landsat/:
1. Convert ST_B10 to Celsius: DN x 0.00341802 + 149.0 - 273.15 (scale and offset read from the file tags).
2. Mask with QA_PIXEL. Bit positions checked against the USGS Landsat Collection 2 QA band page
   ("Landsat 8-9 QA_PIXEL Bit Index") and the USGS bitfield metadata in the STAC item:
       bit 0 fill, bit 1 dilated cloud, bit 2 cirrus, bit 3 cloud, bit 4 cloud shadow,
       bit 5 snow, bit 6 clear, bit 7 water.
   A pixel is kept only if bits 0-5 and bit 7 are all 0 (and ST is not nodata).
3. Hexagons are reprojected to the raster CRS. A pixel belongs to the hexagon that contains its center.
4. Per hexagon: mean Celsius of valid pixels and the valid pixel count. Fewer than 10 valid pixels = missing.
5. Percentile rank of the hexagon mean within each scene (1 = hottest).
"""

from __future__ import annotations

import re

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize

from src.common import INTERIM, RAW, pct_rank
from src.meta import describe

LANDSAT = RAW / "landsat"
BY_SCENE_CSV = INTERIM / "landsat_by_scene.csv"
KELVIN_TO_C = 273.15
EXPECTED_SCALE, EXPECTED_OFFSET = 0.00341802, 149.0
MASK_BITS = {0: "fill", 1: "dilated cloud", 2: "cirrus", 3: "cloud", 4: "cloud shadow", 5: "snow", 7: "water"}
MASK = sum(1 << b for b in MASK_BITS)  # 0b10111111 = 191
MIN_VALID_PIXELS = 10
MIN_SCENES_RECENT = 3  # lst_rank_recent and lst_c_recent need at least 3 valid scenes
SOURCE = "Landsat 8/9 Collection 2 Level-2 ST_B10 + QA_PIXEL (Planetary Computer)"


def list_scenes() -> list[dict]:
    scenes = []
    for st in sorted(LANDSAT.glob("*_ST_B10.tif")):
        qa = st.with_name(st.name.replace("_ST_B10.tif", "_QA_PIXEL.tif"))
        if not qa.exists():
            raise RuntimeError(f"missing QA_PIXEL file for {st.name}")
        with rasterio.open(st) as src:
            tags = src.tags()
        m = re.search(r"_(\d{4}-\d{2}-\d{2})_ST_B10", st.name)
        scenes.append({
            "scene_id": tags["scene_id"], "date": m.group(1), "year": int(m.group(1)[:4]),
            "platform": tags.get("platform"), "st": st, "qa": qa,
            "scale": float(tags["scale_factor"]), "offset": float(tags["add_offset"]),
        })
    scenes.sort(key=lambda s: s["date"])
    if len(scenes) != 6:
        raise RuntimeError(f"expected 6 Landsat scenes, found {len(scenes)}")
    return scenes


def zonal(base: gpd.GeoDataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    hex_ids = base.index.to_numpy()
    n = len(hex_ids)
    rows, diag = [], {"scenes": []}
    idx_cache: dict[tuple, np.ndarray] = {}
    for sc in list_scenes():
        if abs(sc["scale"] - EXPECTED_SCALE) > 1e-12 or abs(sc["offset"] - EXPECTED_OFFSET) > 1e-9:
            raise RuntimeError(f"{sc['scene_id']}: unexpected scale/offset {sc['scale']}/{sc['offset']}")
        with rasterio.open(sc["st"]) as s_src, rasterio.open(sc["qa"]) as q_src:
            if (s_src.crs != q_src.crs) or (s_src.transform != q_src.transform) or (s_src.shape != q_src.shape):
                raise RuntimeError(f"{sc['scene_id']}: ST and QA grids differ")
            st = s_src.read(1)
            qa = q_src.read(1)
            st_nodata = s_src.nodata if s_src.nodata is not None else 0
            key = (s_src.crs.to_string(), tuple(s_src.transform), s_src.shape)
            if key not in idx_cache:
                geoms = base.to_crs(s_src.crs).geometry.to_numpy()
                idx_cache[key] = rasterize(
                    ((g, i + 1) for i, g in enumerate(geoms)), out_shape=s_src.shape,
                    transform=s_src.transform, fill=0, dtype="int32", all_touched=False,
                )
            idx = idx_cache[key]
        inside = idx > 0
        valid = inside & (st != st_nodata) & ((qa & MASK) == 0)
        celsius = st.astype("float64") * sc["scale"] + sc["offset"] - KELVIN_TO_C
        n_pix = np.bincount(idx[inside], minlength=n + 1)[1:]
        n_val = np.bincount(idx[valid], minlength=n + 1)[1:]
        s_val = np.bincount(idx[valid], weights=celsius[valid], minlength=n + 1)[1:]
        with np.errstate(invalid="ignore", divide="ignore"):
            mean_c = np.where(n_val >= MIN_VALID_PIXELS, s_val / n_val, np.nan)
        df = pd.DataFrame({
            "hex_id": hex_ids, "scene_id": sc["scene_id"], "date": sc["date"], "year": sc["year"],
            "platform": sc["platform"], "n_pixels": n_pix, "n_valid": n_val, "mean_c": mean_c,
        })
        df["rank"] = pct_rank(df["mean_c"])
        rows.append(df)
        q_in = qa[inside]
        diag["scenes"].append({
            "scene_id": sc["scene_id"], "date": sc["date"],
            "pixels_in_hexagons": int(inside.sum()),
            "share_valid": float(valid.sum() / inside.sum()),
            "share_water": float(((q_in >> 7) & 1).mean()),
            "share_cloud_or_shadow": float(((q_in & 0b11110) > 0).mean()),
            "hexes_with_value": int(np.isfinite(mean_c).sum()),
            "median_c": float(np.nanmedian(mean_c)),
        })
    long = pd.concat(rows, ignore_index=True)
    return long, aggregate(long, base.index), diag


def aggregate(long: pd.DataFrame, index: pd.Index) -> tuple[pd.DataFrame, dict]:
    rank = long.pivot(index="hex_id", columns="date", values="rank").reindex(index)
    temp = long.pivot(index="hex_id", columns="date", values="mean_c").reindex(index)
    d24 = [c for c in rank.columns if c.startswith("2024")]
    d25 = [c for c in rank.columns if c.startswith("2025")]
    out = pd.DataFrame(index=index)
    n_scenes = rank.notna().sum(axis=1).astype(int)
    enough = n_scenes >= MIN_SCENES_RECENT
    out["lst_rank_2024"] = rank[d24].median(axis=1, skipna=True)
    out["lst_rank_2025"] = rank[d25].median(axis=1, skipna=True)
    out["lst_rank_recent"] = rank.median(axis=1, skipna=True).where(enough)
    out["lst_c_recent"] = temp.median(axis=1, skipna=True).where(enough)
    out["n_lst_scenes_2024"] = rank[d24].notna().sum(axis=1).astype(int)
    out["n_lst_scenes_2025"] = rank[d25].notna().sum(axis=1).astype(int)
    out["n_scenes"] = n_scenes
    n_pix = long.pivot(index="hex_id", columns="date", values="n_pixels").reindex(index)
    out["lst_pixels_per_scene"] = n_pix.max(axis=1).astype(int)
    rule = "Scenes with fewer than 10 valid pixels in the hexagon are skipped"
    describe("lst_rank_2024", "Median within-scene surface temperature rank, summer 2024 (1 = hottest)", "0 to 1", SOURCE,
             f"Median of per-scene percentile ranks over the 2024 scenes ({', '.join(d24)}). {rule}")
    describe("lst_rank_2025", "Median within-scene surface temperature rank, summer 2025 (1 = hottest)", "0 to 1", SOURCE,
             f"Median of per-scene percentile ranks over the 2025 scenes ({', '.join(d25)}). {rule}")
    describe("lst_rank_recent", "Median within-scene surface temperature rank over the 6 scenes (1 = hottest)", "0 to 1",
             SOURCE, f"Median of the valid per-scene percentile ranks. {rule}. Missing if n_scenes < 3")
    describe("lst_c_recent", "Median land surface temperature over the 6 scenes (display only; dates differ)", "deg C",
             SOURCE, "Median of valid per-scene hexagon means; DN x 0.00341802 + 149.0 - 273.15; QA-masked. "
             "Missing if n_scenes < 3")
    describe("n_lst_scenes_2024", "Number of 2024 scenes with a valid hexagon mean", "count 0 to 3", SOURCE, ">= 10 valid pixels")
    describe("n_lst_scenes_2025", "Number of 2025 scenes with a valid hexagon mean", "count 0 to 3", SOURCE, ">= 10 valid pixels")
    describe("n_scenes", "Number of Landsat scenes (of 6) with a valid hexagon mean", "count 0 to 6", SOURCE,
             ">= 10 valid pixels after QA masking")
    describe("lst_pixels_per_scene", "Number of 30 m Landsat pixels whose center falls in the hexagon", "count", SOURCE,
             "Pixel-center rule; before cloud and water masking")
    corr = rank.rank().corr()
    off = corr.where(~np.eye(len(corr), dtype=bool)).stack()
    agg_diag = {
        "min_pairwise_spearman": float(off.min()), "max_pairwise_spearman": float(off.max()),
        "n_scenes_dist": out["n_scenes"].value_counts().sort_index().to_dict(),
        "n_dropped_lt3": int(((n_scenes > 0) & ~enough).sum()),
    }
    return out, agg_diag


def run(base: gpd.GeoDataFrame) -> tuple[pd.DataFrame, dict]:
    long, (hexdf, agg_diag), diag = zonal(base)
    INTERIM.mkdir(parents=True, exist_ok=True)
    long.to_csv(BY_SCENE_CSV, index=False)
    diag.update(agg_diag)
    diag["mask_bits"] = MASK_BITS
    return hexdf, diag
