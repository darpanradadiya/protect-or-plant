"""Inventory of every raw file downloaded in Step 1.

Writes reports/step1_data_inventory.md with:
- vector and table files: rows, columns, dtypes, CRS, geometry type, hexagon ID column,
  nulls and zeros in numeric columns
- hexagon files: whether all share the same 682 hexagon IDs, plus geometry and value checks
  between the CKAN zip copies and the ArcGIS Hub copies
- rasters: size, CRS, resolution, nodata, scene date, clear-pixel share over Boston

This script only describes files. It does not clean or change anything.

Run from the project root:
    .venv/bin/python src/inventory.py
"""

from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.common import DATA_LOG, INTERIM, RAW, REPORTS  # noqa: E402

BOSTON = RAW / "boston"
LANDSAT = RAW / "landsat"
REPORT = REPORTS / "step1_data_inventory.md"
HEX_REF = BOSTON / "canopy_2014_2019" / "HEX19_Land_Tree_Metrics.geojson"
HEX_ID_PATTERN = re.compile(r"^[A-Z]{1,3}-\d{1,3}$")
EXPECTED_HEXES = 682
NOT_CLEAR_BITS = 0b111111  # same definition as src/download_landsat.py


# ---------------------------------------------------------------- helpers
def rel(p: Path | str) -> str:
    s = str(p)
    if s.startswith("zip://"):
        return s.replace(str(ROOT) + "/", "")
    return str(Path(p).relative_to(ROOT))


def md_table(df: pd.DataFrame) -> str:
    if df.empty:
        return "_none_\n"
    cols = [str(c) for c in df.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, row in df.iterrows():
        out.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in row.values) + " |")
    return "\n".join(out) + "\n"


def find_hex_id_column(df: pd.DataFrame) -> str | None:
    for c in df.columns:
        if c == "geometry" or df[c].dtype.kind in "iufb":
            continue
        s = df[c].dropna().astype(str)
        if len(s) and s.str.match(HEX_ID_PATTERN).mean() > 0.98 and s.nunique() > 100:
            return c
    return None


def numeric_null_zero(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for c in df.columns:
        if c == "geometry" or df[c].dtype.kind not in "iuf":
            continue
        s = df[c]
        rows.append({"column": c, "dtype": str(s.dtype), "nulls": int(s.isna().sum()), "zeros": int((s == 0).sum())})
    return pd.DataFrame(rows)


def dtype_summary(df: pd.DataFrame) -> str:
    parts = [f"`{c}` {df[c].dtype}" for c in df.columns if c != "geometry"]
    return ", ".join(parts)


# ---------------------------------------------------------------- vector files
def vector_sources() -> list[tuple[str, str]]:
    """(label, path or zip:// path) for every vector or table file."""
    out = []
    for p in sorted(BOSTON.rglob("*.geojson")):
        out.append((p.name, str(p)))
    parcels_zip = BOSTON / "parcels_2025_geojson.zip"
    if parcels_zip.exists():
        import zipfile

        with zipfile.ZipFile(parcels_zip) as z:
            for name in z.namelist():
                if name.lower().endswith(".geojson"):
                    out.append((f"{parcels_zip.name} > {name}", f"zip://{parcels_zip}!{name}"))
    for p in sorted(BOSTON.glob("*.csv")):
        out.append((p.name, str(p)))
    return out


def describe_vector(label: str, src: str) -> tuple[str, dict]:
    is_csv = src.endswith(".csv")
    if is_csv:
        df = pd.read_csv(src, low_memory=False)
        crs, geom = "n/a (table, no geometry)", "n/a"
    else:
        df = gpd.read_file(src)
        crs = df.crs.to_string() if df.crs else "missing"
        gt = df.geom_type.value_counts()
        geom = ", ".join(f"{k} ({v})" for k, v in gt.items())
        nulls = int(df.geometry.isna().sum())
        if nulls:
            geom += f"; {nulls} null geometries"
    hex_col = find_hex_id_column(df)
    info = {"label": label, "src": src, "rows": len(df), "cols": df.shape[1], "hex_col": hex_col, "df": df}
    nz = numeric_null_zero(df)
    other_nulls = {
        c: int(df[c].isna().sum()) for c in df.columns
        if c != "geometry" and df[c].dtype.kind not in "iuf" and df[c].isna().any()
    }
    lines = [
        f"### {label}",
        "",
        f"- Path: `{rel(src)}`",
        f"- Rows: {len(df):,}. Columns: {df.shape[1]} (including geometry)" if not is_csv
        else f"- Rows: {len(df):,}. Columns: {df.shape[1]}",
        f"- CRS: {crs}",
        f"- Geometry type: {geom}",
        f"- Hexagon ID column: {'`' + hex_col + '` (' + str(df[hex_col].nunique()) + ' unique)' if hex_col else 'none'}",
        f"- Dtypes: {dtype_summary(df)}",
    ]
    if other_nulls:
        lines.append("- Nulls in non-numeric columns: " + ", ".join(f"`{k}` {v:,}" for k, v in other_nulls.items()))
    lines += ["", "Nulls and zeros in numeric columns:", "", md_table(nz)]
    return "\n".join(lines), info


# ---------------------------------------------------------------- hexagon checks
def hex_checks(hex_infos: list[dict]) -> str:
    ref = next(i for i in hex_infos if Path(i["src"]) == HEX_REF)
    ref_ids = set(ref["df"][ref["hex_col"]].astype(str))
    rows = []
    for i in hex_infos:
        ids = i["df"][i["hex_col"]].astype(str)
        s = set(ids)
        rows.append({
            "file": i["label"],
            "id column": f"`{i['hex_col']}`",
            "rows": len(ids),
            "unique ids": len(s),
            "duplicates": int(ids.duplicated().sum()),
            "missing vs reference": len(ref_ids - s),
            "extra vs reference": len(s - ref_ids),
            "same 682 ids": "yes" if (s == ref_ids and len(s) == EXPECTED_HEXES and not ids.duplicated().any()) else "NO",
        })
    tbl = pd.DataFrame(rows)
    all_same = (tbl["same 682 ids"] == "yes").all()
    out = [
        "## Hexagon ID match",
        "",
        f"Reference file: `{rel(HEX_REF)}` ({len(ref_ids)} unique IDs).",
        "",
        md_table(tbl),
        f"**Result: {'all hexagon files share the same 682 IDs. No mismatches.' if all_same else 'MISMATCH. See the table above.'}**",
        "",
    ]
    mism = []
    for i in hex_infos:
        s = set(i["df"][i["hex_col"]].astype(str))
        if s != ref_ids:
            mism.append(f"- {i['label']}: missing {sorted(ref_ids - s)[:20]}, extra {sorted(s - ref_ids)[:20]}")
    if mism:
        out += ["Mismatched IDs (first 20 each):", ""] + mism + [""]

    # Geometry check: same hexagon shapes in every file?
    ref_g = ref["df"].to_crs(2249).set_index(ref["hex_col"]).geometry
    geo_rows = []
    for i in hex_infos:
        g = i["df"].to_crs(2249).set_index(i["hex_col"]).geometry
        g.index = g.index.astype(str)
        common = ref_g.index.intersection(g.index)
        a, b = ref_g.loc[common], g.loc[common]
        cdist = a.centroid.distance(b.centroid)
        adiff = (a.area - b.area).abs() / a.area
        geo_rows.append({
            "file": i["label"],
            "max centroid shift (ft)": f"{cdist.max():.3f}",
            "max relative area difference": f"{adiff.max():.2e}",
        })
    out += [
        "### Do the hexagon shapes match?",
        "",
        "Shapes compared to the reference after reprojecting to EPSG:2249 (feet).",
        "",
        md_table(pd.DataFrame(geo_rows)),
    ]

    # Small and clipped edge hexagons (flag only; no cleaning here)
    area = ref["df"].to_crs(2249).geometry.area
    full = area.max()
    small = (area < 0.5 * full).sum()
    out += [
        "### Clipped edge hexagons (flag only)",
        "",
        f"Largest hexagon area: {full / 43560:.1f} acres. Hexagons under half that area: {small}. "
        f"Under 10 percent: {(area < 0.1 * full).sum()}. These are clipped at the city edge or shoreline. "
        "They will be flagged in a later step, not removed here.",
        "",
    ]

    # Value check: CKAN zip copy vs ArcGIS Hub copy for the same product
    pairs = [
        ("HEX19_Land_Tree_Metrics.geojson", "hub_hex_tree_canopy_change_metrics.geojson"),
        ("HEX19_Heat.geojson", "hub_hex_mean_heat_index.geojson"),
    ]
    by_name = {Path(i["src"]).name: i for i in hex_infos}
    val_rows = []
    for a_name, b_name in pairs:
        if a_name not in by_name or b_name not in by_name:
            continue
        a, b = by_name[a_name], by_name[b_name]
        da = pd.DataFrame(a["df"].drop(columns="geometry")).set_index(a["hex_col"])
        db = pd.DataFrame(b["df"].drop(columns="geometry")).set_index(b["hex_col"])
        shared = [c for c in da.columns if c in db.columns and da[c].dtype.kind in "iuf" and c not in {"FID"}]
        db = db.loc[da.index]
        diffs = {c: float(np.nanmax(np.abs(da[c].to_numpy(float) - db[c].to_numpy(float)))) for c in shared}
        worst = max(diffs.items(), key=lambda kv: kv[1]) if diffs else ("n/a", float("nan"))
        val_rows.append({
            "CKAN zip file": a_name,
            "ArcGIS Hub file": b_name,
            "shared numeric columns": len(shared),
            "largest absolute difference": f"{worst[1]:.3g} (`{worst[0]}`)",
            "identical values": "yes" if diffs and worst[1] < 1e-6 else "no",
        })
    out += [
        "### Do the CKAN zip and ArcGIS Hub copies hold the same values?",
        "",
        md_table(pd.DataFrame(val_rows)),
    ]
    return "\n".join(out)


# ---------------------------------------------------------------- rasters
def raster_section() -> str:
    import rasterio
    from rasterio.features import geometry_mask

    hexes = gpd.read_file(HEX_REF)
    tifs = sorted(LANDSAT.glob("*.tif"))
    if not tifs:
        return "## Rasters\n\nNo Landsat rasters found.\n"
    rows, qa_share = [], {}
    for p in tifs:
        if not p.name.endswith("_QA_PIXEL.tif"):
            continue
        with rasterio.open(p) as src:
            qa = src.read(1)
            inside = geometry_mask(hexes.to_crs(src.crs).geometry, out_shape=qa.shape, transform=src.transform, invert=True)
            v = qa[inside]
            qa_share[p.name.replace("_QA_PIXEL.tif", "")] = ((v & NOT_CLEAR_BITS) == 0).mean()
    for p in tifs:
        with rasterio.open(p) as src:
            tags = src.tags()
            arr = src.read(1)
            inside = geometry_mask(hexes.to_crs(src.crs).geometry, out_shape=arr.shape, transform=src.transform, invert=True)
            key = re.sub(r"_(ST_B10|QA_PIXEL)\.tif$", "", p.name)
            band = tags.get("band", "?")
            row = {
                "file": p.name,
                "band": band,
                "size (cols x rows)": f"{src.width} x {src.height}",
                "CRS": src.crs.to_string(),
                "resolution (m)": f"{src.res[0]:g} x {src.res[1]:g}",
                "dtype": src.dtypes[0],
                "nodata": src.nodata,
                "scene date": tags.get("acquired", "")[:10],
                "clear share over Boston": f"{qa_share.get(key, float('nan')):.3f}",
            }
            if band == "ST_B10":
                v = arr[inside]
                valid = v[v != src.nodata] if src.nodata is not None else v
                row["nodata px in Boston"] = int((v == src.nodata).sum()) if src.nodata is not None else 0
                row["raw DN range in Boston"] = f"{valid.min()} to {valid.max()}" if valid.size else "n/a"
                row["scale / offset"] = f"{tags.get('scale_factor')} / {tags.get('add_offset')}"
            rows.append(row)
    df = pd.DataFrame(rows)
    st = df[df.band == "ST_B10"].drop(columns="band")
    qa = df[df.band == "QA_PIXEL"].drop(columns=["band"]).dropna(axis=1, how="all")
    parts = [
        "## Rasters (Landsat Collection 2 Level 2, Planetary Computer)",
        "",
        "Clear share is recomputed here from each QA_PIXEL clip over the Boston hexagon footprint. "
        "Clear means QA_PIXEL bits 0 to 5 are all zero (not fill, no dilated cloud, cirrus, cloud, cloud shadow or snow). "
        "Values are raw. Kelvin = DN x scale + offset. No conversion has been done yet.",
        "",
        "### Surface temperature (ST_B10)",
        "",
        md_table(st),
        "### Pixel quality (QA_PIXEL)",
        "",
        md_table(qa),
    ]
    cand = INTERIM / "landsat_candidates.csv"
    if cand.exists():
        c = pd.read_csv(cand)
        cols = ["scene_id", "date", "platform", "wrs_row", "scene_cloud_cover", "boston_coverage",
                "clear_share_boston", "best_for_date", "selected", "threshold_used"]
        parts += [
            "### All candidate scenes screened",
            "",
            "Scene cloud cover under 10 percent, June 15 to August 31. Row 030 scenes cover only about half of Boston, "
            "so they score low. When two scenes share a date, only the better one can be kept.",
            "",
            md_table(c[cols]),
        ]
    return "\n".join(parts)


# ---------------------------------------------------------------- main
def main() -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    sections, hex_infos = [], []
    for label, src in vector_sources():
        print(f"reading {label}")
        text, info = describe_vector(label, src)
        sections.append(text)
        if info["hex_col"] and info["rows"] < 5000:
            hex_infos.append(info)

    status_path = INTERIM / "boston_download_status.json"
    status = json.loads(status_path.read_text()) if status_path.exists() else {}
    missing = {k: v for k, v in status.items() if not v.get("found")}
    zips = {k: v for k, v in status.items() if k.startswith("canopy_zip_")}

    log = pd.read_csv(DATA_LOG) if DATA_LOG.exists() else pd.DataFrame()

    head = [
        "# Step 1 data inventory",
        "",
        f"Generated by `src/inventory.py` on {date.today().isoformat()}. This report only describes the raw files. "
        "Nothing has been cleaned or changed.",
        "",
        "## Download status",
        "",
        f"- Files logged in `data/DATA_LOG.csv`: {len(log)} (total {log['file_size_mb'].sum():,.1f} MB)." if len(log) else "- Data log is empty.",
        "- Items not found as a separate file:",
    ]
    if missing:
        head += [f"  - `{k}`: {v.get('note', 'not found')}" for k, v in missing.items()]
    else:
        head += ["  - none"]
    head += [
        "- The canopy change data dictionary is one Google Doc that covers both periods. It is saved as PDF and TXT.",
        "- The hexagon canopy and heat layers are not separate CKAN packages. They come from the two Canopy Change "
        "Assessment zips. ArcGIS Hub copies of the 2014-2019 layers were also saved, for a cross-check only.",
        "",
        "### Files inside the canopy zips (kept as downloaded; only hexagon files extracted)",
        "",
    ]
    for k, v in zips.items():
        head.append(f"- `{v['local_file']}`: " + ", ".join(f"`{Path(m).name}`" for m in v.get("members", [])))
    head.append("")

    body = [
        hex_checks(hex_infos) if hex_infos else "## Hexagon ID match\n\nNo hexagon files found.\n",
        raster_section(),
        "## Vector and table files",
        "",
        "\n".join(sections),
    ]
    REPORT.write_text("\n".join(head) + "\n" + "\n".join(body), encoding="utf-8")
    print(f"wrote {rel(REPORT)}")


if __name__ == "__main__":
    main()
