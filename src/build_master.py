"""Build the master hexagon table (Step 2, with the Step 3 decisions applied).

Runs every cleaning step and writes:
- data/processed/hex_master.gpkg          (EPSG:2249, layer hex_master)
- data/processed/hex_master.csv           (no geometry)
- data/processed/hex_master_4326.geojson  (EPSG:4326, for the dashboard)
- data/interim/landsat_by_scene.csv       (per-scene Landsat values per hexagon)
- data/interim/master_diagnostics.json  (numbers used by the reports)
- reports/field_map.md, reports/hex_master_dictionary.md, reports/step2_cleaning_report.md

The run stops with an error if any check fails (682 rows, unique hex_id, ranks and shares
between 0 and 1, no negative areas, metadata for every column, analysis set rules).

Run from the project root:
    .venv/bin/python src/build_master.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import clean_hex, context, equity, landsat, reporting  # noqa: E402
from src.common import INTERIM, PROCESSED, RAW  # noqa: E402
from src.meta import COLUMNS  # noqa: E402

OUT_GPKG = PROCESSED / "hex_master.gpkg"
OUT_CSV = PROCESSED / "hex_master.csv"
OUT_GEOJSON = PROCESSED / "hex_master_4326.geojson"
DIAG_JSON = INTERIM / "master_diagnostics.json"
OLD_DIAG_JSON = INTERIM / "step2_diagnostics.json"  # Step 2 name, removed on rebuild

COLUMN_ORDER = [
    # identity and quality
    "hex_id", "neighborhood", "neighborhood_share", "hex_area_sqft", "hex_area_ac", "land_sqft_2024", "land_ac_2024",
    "land_share", "in_analysis", "exclusion_reason", "special_area", "airport_share",
    "flag_tiny", "flag_partial", "flag_water", "flag_heat_missing", "flag_no_residential",
    # heat
    "heat_rank_2019", "heat_rank_2019_air", "n_heat_periods", "heat_rank_am", "heat_rank_pm", "heat_rank_ev",
    # satellite
    "lst_rank_recent", "lst_rank_2024", "lst_rank_2025", "lst_c_recent", "n_scenes", "n_lst_scenes_2024",
    "n_lst_scenes_2025", "lst_pixels_per_scene",
]
GROUP_PREFIXES = [
    "canopy_pct_2024", "canopy_pct_2019_1924", "canopy_chg_pts_1924", "canopy_chg_rel_1924",
    "canopy_sqft_2024", "canopy_sqft_2019_1924", "canopy_gain_sqft_1924", "canopy_loss_sqft_1924",
    "canopy_nochange_sqft_1924", "canopy_chg_sqft_1924",
    "canopy_pct_2014", "canopy_pct_2019", "canopy_chg_pts_1419", "canopy_chg_rel_1419", "canopy_sqft_2014",
    "canopy_sqft_2019", "canopy_gain_sqft_1419", "canopy_loss_sqft_1419", "canopy_nochange_sqft_1419",
    "canopy_chg_sqft_1419", "land_sqft_2019",
    "lc_", "heat_am", "heat_pm", "heat_ev", "svi_", "children_", "res_", "in_priority_zone", "pz_", "city_land_share",
    "open_space_share",
]


def order_columns(df: pd.DataFrame) -> list[str]:
    cols = [c for c in df.columns if c != "geometry"]
    sqft_twins = {c for c in cols if "_ac" in c and c.replace("_ac", "_sqft") in cols}
    ordered = [c for c in COLUMN_ORDER if c in cols]
    for p in GROUP_PREFIXES:
        for c in cols:
            if c.startswith(p) and c not in ordered and c not in sqft_twins:
                ordered.append(c)
    rest = [c for c in cols if c not in ordered and c not in sqft_twins]
    twins = [c for c in cols if c in sqft_twins and c not in ordered]
    return ordered + rest + twins


def hub_check(srcs: dict) -> dict:
    """The ArcGIS Hub copies must hold the same values as the zip files (check only)."""
    out = {}
    pairs = {"lt19": "hub_hex_tree_canopy_change_metrics.geojson", "heat19": "hub_hex_mean_heat_index.geojson"}
    for key, fname in pairs.items():
        hub = gpd.read_file(RAW / "boston" / "arcgis_hub" / fname).set_index("GRID_ID")
        z = srcs[key]
        shared = [c for c in z.columns if c in hub.columns and c not in {"FID", "geometry"}
                  and pd.api.types.is_numeric_dtype(z[c])]
        diff = max(float((z[c] - hub.loc[z.index, c]).abs().max()) for c in shared)
        if diff > 1e-6:
            raise RuntimeError(f"Hub copy {fname} differs from the zip file (max diff {diff})")
        out[fname] = {"shared_columns": len(shared), "max_abs_diff": diff}
    return out


def validate(master: gpd.GeoDataFrame) -> list[str]:
    """Checks that must pass. Raises RuntimeError with every failure listed."""
    errors, passed = [], []

    def check(ok: bool, msg: str) -> None:
        (passed if ok else errors).append(msg)

    check(len(master) == clean_hex.EXPECTED_HEXES, f"row count = {clean_hex.EXPECTED_HEXES} (got {len(master)})")
    check(master["hex_id"].is_unique, "hex_id is unique")
    check(master["hex_id"].notna().all(), "hex_id has no missing values")
    check(master.crs is not None and master.crs.to_epsg() == clean_hex.CRS, "CRS is EPSG:2249")
    check(bool(master.geometry.is_valid.all()), "all hexagon geometries are valid")
    rank_cols = [c for c in master.columns if "rank" in c]
    bad = [c for c in rank_cols if not master[c].dropna().between(0, 1).all()]
    check(not bad, f"all {len(rank_cols)} rank columns are between 0 and 1" + (f" (bad: {bad})" if bad else ""))
    share_cols = [c for c in master.columns if "_share" in c or c.endswith("share_land")]
    share_cols = [c for c in share_cols if c != "land_share"]
    bad = [c for c in share_cols if not master[c].dropna().between(0, 1).all()]
    check(not bad, f"all {len(share_cols)} share columns are between 0 and 1" + (f" (bad: {bad})" if bad else ""))
    check(bool(master["land_share"].between(0, 1.01).all()),
          "land_share between 0 and 1.01 (raster land area can exceed the polygon by a pixel edge)")
    area_cols = [c for c in master.columns if ("_sqft" in c or c.endswith("_ac") or "_ac_" in c) and "_chg_" not in c]
    bad = [c for c in area_cols if (master[c].dropna() < 0).any()]
    check(not bad, f"no negative values in {len(area_cols)} area columns" + (f" (bad: {bad})" if bad else ""))
    count_cols = [c for c in master.columns if (c.startswith("svi_") and c.endswith("_n")) or c == "children_n_u18"]
    bad = [c for c in count_cols if (master[c] < 0).any()]
    check(not bad, "no negative population counts")
    missing_meta = [c for c in master.columns if c != "geometry" and c not in COLUMNS]
    check(not missing_meta, "every column has a dictionary entry" + (f" (missing: {missing_meta})" if missing_meta else ""))
    check(bool((master.loc[master["flag_no_residential"], "svi_pop_n"] == 0).all()),
          "hexagons without residential land have population 0")
    check(not (master["flag_tiny"] & master["flag_partial"]).any(), "flag_tiny and flag_partial never overlap")
    check(bool((master["flag_heat_missing"] == master["heat_rank_2019"].isna()).all()),
          "flag_heat_missing matches missing heat_rank_2019")
    check(bool((master["heat_rank_2019"].isna() == master["heat_rank_2019_air"].isna()).all()),
          "heat_rank_2019_air is missing for the same hexagons as heat_rank_2019")
    check(not [c for c in master.columns if "lep" in c.lower()], "no LEP column in the master table")
    check(bool(master["special_area"].isin(["", "airport", "harbor_islands"]).all()),
          "special_area is airport, harbor_islands or blank")
    check(bool((master["in_analysis"] == master["exclusion_reason"].eq("")).all()),
          "in_analysis is True exactly when exclusion_reason is blank")
    ok_reason = master["exclusion_reason"].str.split(";").explode().isin(["", *context.EXCLUSION_ORDER]).all()
    check(bool(ok_reason), "exclusion_reason holds only tiny, water, airport, harbor_islands, heat_missing")
    ins = master[master["in_analysis"]]
    check(bool(ins["heat_rank_2019"].notna().all() and not ins["flag_tiny"].any()
               and ins["special_area"].eq("").all()), "in_analysis hexagons have heat and are not tiny or special")
    few = master["n_scenes"] < landsat.MIN_SCENES_RECENT
    check(bool((master["lst_rank_recent"].isna() == few).all() and (master["lst_c_recent"].isna() == few).all()),
          "lst_rank_recent and lst_c_recent are missing exactly when n_scenes < 3")
    pz_flags = [c for c in master.columns if c.startswith("pz_") and not c.endswith("_share")]
    check(all((master[c] == (master[f"{c}_share"] >= context.PZ_CUTOFF)).all() for c in pz_flags),
          "priority zone yes/no columns use the 0.5 cutoff")
    if errors:
        raise RuntimeError("Master table checks FAILED:\n  - " + "\n  - ".join(errors))
    return passed


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    print("1. Load hexagon sources and verify fields")
    srcs = clean_hex.load_sources()
    fields = clean_hex.all_fields()
    field_results = clean_hex.verify_fields(srcs, fields)
    diag: dict = {"geometry_max_symdiff_sqft": clean_hex.check_same_geometry(srcs), "hub_check": hub_check(srcs)}
    base = clean_hex.build_base(srcs, fields)
    diag["undefined_set_missing"] = clean_hex.fix_undefined(base)

    print("2. Heat and quality flags")
    diag["heat"] = clean_hex.add_heat(base)
    diag["flags"] = clean_hex.add_flags(base)

    print("3. Landsat surface temperature")
    lst, diag["landsat"] = landsat.run(base)

    print("4. Social vulnerability")
    svi, diag["equity"] = equity.run(base)

    print("5. Neighborhood, priority zones, land context")
    nb, diag["neighborhood"] = context.neighborhood(base)
    pz, diag["priority_zones"] = context.priority_zones(base)
    sa, diag["special_area"] = context.special_area(base, nb)
    parts = [lst, svi, nb, pz, sa]
    try:
        land, diag["land_context"] = context.land_context(base)
        parts.append(land)
    except Exception as e:  # context only: skip and report
        print(f"   land context skipped: {e}")
        diag["land_context"] = {"skipped": str(e)}

    master = pd.concat([base] + parts, axis=1)
    ex, diag["analysis_set"] = context.analysis_set(master)
    master = pd.concat([master, ex], axis=1)
    master.index.name = "hex_id"
    master = master.reset_index()
    master = gpd.GeoDataFrame(master[order_columns(master)], geometry=master.geometry, crs=clean_hex.CRS)

    print("6. Checks")
    diag["checks_passed"] = validate(master)
    for msg in diag["checks_passed"]:
        print(f"   ok: {msg}")

    print("7. Write outputs")
    master.to_file(OUT_GPKG, layer="hex_master", driver="GPKG")
    pd.DataFrame(master.drop(columns="geometry")).to_csv(OUT_CSV, index=False)
    if OUT_GEOJSON.exists():
        OUT_GEOJSON.unlink()
    master.to_crs(4326).to_file(OUT_GEOJSON, driver="GeoJSON")
    DIAG_JSON.write_text(json.dumps(diag, indent=2, default=str), encoding="utf-8")
    if OLD_DIAG_JSON.exists():
        OLD_DIAG_JSON.unlink()
    reporting.write_all(master, field_results, diag)
    for p in [OUT_GPKG, OUT_CSV, OUT_GEOJSON]:
        print(f"   {p.relative_to(ROOT)} ({p.stat().st_size / 1e6:.2f} MB)")
    print(f"   {len(master)} rows x {master.shape[1] - 1} columns (+ geometry)")


if __name__ == "__main__":
    main()
