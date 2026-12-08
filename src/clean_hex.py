"""Hexagon base: load the three hexagon files, verify and rename fields, clean heat, add flags.

Sources (read straight from the canopy zips, never edited):
- HEX19_Land_Tree_Metrics: canopy 2014 and 2019, change 2014-2019, 2019 land cover
- HEX19_Heat: July 2019 Heat Watch means (morning, afternoon, evening)
- HEX24_Land_Tree_Metrics: canopy 2019 and 2024, change 2019-2024, 2024 land cover

All processing stays in EPSG:2249 (Massachusetts State Plane, US feet).
All area values are square feet (the data dictionary says acres, but the numbers are square feet).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import geopandas as gpd
import numpy as np
import pandas as pd

from src.common import RAW, pct_rank
from src.meta import COLUMNS, describe

EXPECTED_HEXES = 682
CRS = 2249
SQFT_PER_ACRE = 43_560
SQFT_PER_HECTARE = 1e4 / 0.09290304  # 1 ha = 10,000 m2; 1 sq ft = 0.09290304 m2

Z19 = RAW / "boston" / "canopy_2014_2019" / "2014-2019data.zip"
Z24 = RAW / "boston" / "canopy_2019_2024" / "2019-2024-data.zip"
SOURCES = {
    "lt19": (Z19, "2014-2019Data/HEX19_Land_Tree_Metrics.geojson", "GRID_ID"),
    "heat19": (Z19, "2014-2019Data/HEX19_Heat.geojson", "GRID_ID"),
    "lt24": (Z24, "2019-2024Data/HEX24_Land_Tree_Metrics.geojson", "Hexagons_2"),
}
SRC_LABEL = {
    "lt19": "HEX19_Land_Tree_Metrics (2014-2019 zip)",
    "heat19": "HEX19_Heat (2014-2019 zip)",
    "lt24": "HEX24_Land_Tree_Metrics (2019-2024 zip)",
}

# Thresholds for quality flags
TINY_LT = 0.10
PARTIAL_LT = 0.50
WATER_MIN_SHARE = 0.50  # water share of the hexagon's own mapped area


def load_sources() -> dict[str, gpd.GeoDataFrame]:
    out = {}
    for key, (zpath, member, idcol) in SOURCES.items():
        g = gpd.read_file(f"zip://{zpath}!{member}")
        if g.crs is None or g.crs.to_epsg() != CRS:
            raise RuntimeError(f"{member}: expected EPSG:{CRS}, got {g.crs}")
        g = g.rename(columns={idcol: "hex_id"})
        g["hex_id"] = g["hex_id"].astype(str)
        if len(g) != EXPECTED_HEXES or not g["hex_id"].is_unique:
            raise RuntimeError(f"{member}: {len(g)} rows, unique ids = {g['hex_id'].is_unique}")
        out[key] = g.set_index("hex_id").sort_index()
    ids = [set(g.index) for g in out.values()]
    if not all(s == ids[0] for s in ids):
        raise RuntimeError("hexagon ids differ between source files")
    return out


# ---------------------------------------------------------------- field specs
@dataclass
class Field:
    src: str
    old: str
    new: str | None  # None means the field is dropped
    meaning: str
    unit: str
    check: str  # the check in plain words
    fn: Callable[[pd.DataFrame], tuple[pd.Series, pd.Series | None]] | None
    tol: float = 0.0
    kind: str = "equal"  # "equal": compare df[old] to expected; "bool": fn returns pass/fail per row


LC_CLASSES = [
    ("Can", "canopy", "Tree canopy"),
    ("Grass", "grass", "Grass and shrubs"),
    ("Soil", "soil", "Bare soil"),
    ("Water", "water", "Water"),
    ("Build", "building", "Buildings"),
    ("Road", "road", "Roads and railroads"),
    ("Paved", "paved", "Other paved surfaces"),
    ("Perv", "pervious", "Pervious surface (canopy, grass/shrubs, bare soil, water)"),
    ("Imperv", "impervious", "Impervious surface (buildings, roads, other paved)"),
]
COMPONENTS = ["Can", "Grass", "Soil", "Water", "Build", "Road", "Paved"]


def _pos(s: pd.Series) -> pd.Series:
    return s > 0


def drop_fields(src: str) -> list[Field]:
    return [
        Field(src, "FID", None, "Row number from the GIS export", "none", "Not checked; no meaning", None),
        Field(src, "Shape_Area", None, "Polygon area from the GIS export", "sq ft",
              "Equals polygon area computed from the geometry (kept as hex_area_sqft)",
              lambda d: (d.geometry.area, None), tol=0.01),
        Field(src, "Shape_Leng", None, "Polygon perimeter from the GIS export", "ft",
              "Equals polygon perimeter computed from the geometry", lambda d: (d.geometry.length, None), tol=0.01),
    ]


def canopy_fields(src: str, period: str) -> list[Field]:
    if period == "1419":
        land_old, land_new, y0, y1 = "LandArea", "land_sqft_2019", "2014", "2019"
        start, end = "canopy_sqft_2014", "canopy_sqft_2019"
        pstart, pend = "canopy_pct_2014", "canopy_pct_2019"
        land_check = ("About equal to Total_A minus Water_A (tolerance 0.5 percent of a full hexagon)",
                      lambda d: (d.Total_A - d.Water_A, None), 0.005 * 2_690_977.6)
    else:
        land_old, land_new, y0, y1 = "TC_Land_A_", "land_sqft_2024", "2019", "2024"
        start, end = "canopy_sqft_2019_1924", "canopy_sqft_2024"
        pstart, pend = "canopy_pct_2019_1924", "canopy_pct_2024"
        land_check = ("Equals Total_A minus Water_A", lambda d: (d.Total_A - d.Water_A, None), 2.0)
    span = f"{y0}-{y1}"
    asmt = f"({span} assessment)"
    return [
        Field(src, land_old, land_new, f"Land area, water excluded, used for canopy percent {asmt}", "sq ft",
              land_check[0], land_check[1], land_check[2]),
        Field(src, "TreeCanopy", start, f"Tree canopy area in {y0} {asmt}", "sq ft",
              "Equals No_Change + Loss", lambda d: (d.No_Change + d.Loss, None), 2.0),
        Field(src, "TreeCano_1", end, f"Tree canopy area in {y1} {asmt}", "sq ft",
              "Equals No_Change + Gain", lambda d: (d.No_Change + d.Gain, None), 2.0),
        Field(src, "Gain", f"canopy_gain_sqft_{period}", f"Canopy gained {span}: canopy in {y1} that was not canopy in {y0}",
              "sq ft", "Equals Change_Are + Loss", lambda d: (d.Change_Are + d.Loss, None), 2.0),
        Field(src, "Loss", f"canopy_loss_sqft_{period}", f"Canopy lost {span}: canopy in {y0} that was not canopy in {y1}",
              "sq ft", "Equals TreeCanopy - No_Change", lambda d: (d.TreeCanopy - d.No_Change, None), 2.0),
        Field(src, "No_Change", f"canopy_nochange_sqft_{period}", f"Canopy present in both {y0} and {y1}", "sq ft",
              "Equals TreeCano_1 - Gain", lambda d: (d.TreeCano_1 - d.Gain, None), 2.0),
        Field(src, "Change_Are", f"canopy_chg_sqft_{period}", f"Net canopy change {span} (end minus start); can be negative",
              "sq ft", "Equals TreeCano_1 - TreeCanopy (also Gain - Loss)",
              lambda d: (d.TreeCano_1 - d.TreeCanopy, None), 2.0),
        Field(src, "Change_Per", f"canopy_chg_rel_{period}", f"Relative canopy change {span}: net change / start canopy x 100",
              "percent", "Equals Change_Are / TreeCanopy x 100 (rows with start canopy > 0)",
              lambda d: (d.Change_Are / d.TreeCanopy.where(_pos(d.TreeCanopy)) * 100, _pos(d.TreeCanopy)), 0.001),
        Field(src, "TreeCano_2", pstart, f"Canopy cover in {y0}: canopy / land area x 100 {asmt}", "percent",
              f"Equals TreeCanopy / {land_old} x 100 (rows with land > 0)",
              lambda d, lo=land_old: (d.TreeCanopy / d[lo].where(_pos(d[lo])) * 100, _pos(d[lo])), 0.001),
        Field(src, "TreeCano_3", pend, f"Canopy cover in {y1}: canopy / land area x 100 {asmt}", "percent",
              f"Equals TreeCano_1 / {land_old} x 100 (rows with land > 0)",
              lambda d, lo=land_old: (d.TreeCano_1 / d[lo].where(_pos(d[lo])) * 100, _pos(d[lo])), 0.001),
        Field(src, "Change_P_1", f"canopy_chg_pts_{period}", f"Change in canopy cover {span}, end percent minus start percent",
              "percentage points", "Equals TreeCano_3 - TreeCano_2", lambda d: (d.TreeCano_3 - d.TreeCano_2, None), 0.001),
    ]


def landcover_fields(src: str, year: str) -> list[Field]:
    out = [
        Field(src, "Total_A", f"lc_total_sqft_{year}", f"Total mapped area including water ({year} land cover)", "sq ft",
              "About equal to polygon area (tolerance 1 percent of the hexagon's own area)",
              lambda d: (d.geometry.area, None), None),  # tolerance set per row below
    ]
    comp_sum = lambda d: (sum(d[f"{c}_A"] for c in COMPONENTS), None)  # noqa: E731
    for code, name, label in LC_CLASSES:
        if code == "Perv":
            a_check = ("Equals Can_A + Grass_A + Soil_A + Water_A",
                       lambda d: (d.Can_A + d.Grass_A + d.Soil_A + d.Water_A, None))
        elif code == "Imperv":
            a_check = ("Equals Build_A + Road_A + Paved_A", lambda d: (d.Build_A + d.Road_A + d.Paved_A, None))
        else:
            a_check = ("The seven classes (canopy to other paved) sum to Total_A", None)
        if a_check[1] is None:
            out.append(Field(src, f"{code}_A", f"lc_{name}_sqft_{year}", f"{label} area ({year} land cover)", "sq ft",
                             a_check[0], lambda d, f=comp_sum: (f(d)[0], None), 2.0, kind="sum_total"))
        else:
            out.append(Field(src, f"{code}_A", f"lc_{name}_sqft_{year}", f"{label} area ({year} land cover)", "sq ft",
                             a_check[0], a_check[1], 2.0))
        out.append(Field(src, f"{code}_P", f"lc_{name}_pct_{year}", f"{label} share of total area ({year} land cover)",
                         "percent", f"Equals {code}_A / Total_A x 100 (rows with Total_A > 0)",
                         lambda d, c=code: (d[f"{c}_A"] / d.Total_A.where(_pos(d.Total_A)) * 100, _pos(d.Total_A)), 0.001))
    return out


def heat_fields() -> list[Field]:
    src = "heat19"
    valid = lambda d: (d[["Mean_am_T_", "Mean_p2_T_", "Mean_ev_T_"]] != 0).all(axis=1)  # noqa: E731
    out = []
    names = {"am": ("am", "morning (6 am)"), "p2": ("pm", "afternoon (3 pm)"), "ev": ("ev", "evening (7 pm)")}
    for code, (short, label) in names.items():
        t_old, hi_old = f"Mean_{code}_T_", f"Mean_{code}_HI"
        if code == "p2":
            t_check = ("Above both morning and evening in every valid row. So it is the 3 pm reading, "
                       "not the 'average of all times' the dictionary states",
                       lambda d: (d.Mean_p2_T_ > d[["Mean_am_T_", "Mean_ev_T_"]].max(axis=1), valid(d)))
        elif code == "ev":
            t_check = ("Between morning and afternoon in every valid row",
                       lambda d: ((d.Mean_ev_T_ > d.Mean_am_T_) & (d.Mean_ev_T_ < d.Mean_p2_T_), valid(d)))
        else:
            t_check = ("Lowest of the three periods and within 60 to 110 F in every valid row",
                       lambda d: ((d.Mean_am_T_ < d.Mean_ev_T_) & d.Mean_am_T_.between(60, 110), valid(d)))
        out.append(Field(src, t_old, f"heat_{short}_temp_f_2019", f"Mean air temperature, {label}, Heat Watch July 2019",
                         "deg F", t_check[0], t_check[1], kind="bool"))
        out.append(Field(src, hi_old, f"heat_{short}_hi_f_2019", f"Mean heat index, {label}, Heat Watch July 2019",
                         "deg F", f"Heat index is at or above air temperature ({t_old}) in every valid row",
                         lambda d, h=hi_old, t=t_old: (d[h] >= d[t], valid(d)), kind="bool"))
    return out


def all_fields() -> list[Field]:
    return (
        drop_fields("lt19") + canopy_fields("lt19", "1419") + landcover_fields("lt19", "2019")
        + drop_fields("lt24") + canopy_fields("lt24", "1924") + landcover_fields("lt24", "2024")
        + drop_fields("heat19") + heat_fields()
    )


# ---------------------------------------------------------------- verification
def verify_fields(srcs: dict[str, gpd.GeoDataFrame], fields: list[Field]) -> pd.DataFrame:
    rows = []
    covered = {k: set() for k in srcs}
    for f in fields:
        d = srcs[f.src]
        covered[f.src].add(f.old)
        n_checked = n_pass = 0
        max_diff = np.nan
        failing: list[str] = []
        if f.fn is not None:
            expected, mask = f.fn(d)
            mask = pd.Series(True, index=d.index) if mask is None else mask.fillna(False)
            if f.kind == "bool":
                ok = expected[mask].astype(bool)
                n_checked, n_pass = int(mask.sum()), int(ok.sum())
                failing = list(ok.index[~ok])
            else:
                actual = d[f.old].astype(float)
                diff = (actual - expected.astype(float)).abs()[mask]
                if f.kind == "sum_total":
                    diff = (expected.astype(float) - d.Total_A.astype(float)).abs()[mask]
                tol = f.tol if f.tol is not None else 0.01 * d.geometry.area[mask]
                ok = diff <= tol
                n_checked, n_pass = int(mask.sum()), int(ok.sum())
                failing = list(ok.index[~ok])
                max_diff = float(diff.max()) if len(diff) else np.nan
        if f.fn is None:
            result = "not checked"
        elif n_pass == n_checked:
            result = "PASS"
        else:
            result = f"PARTIAL ({n_checked - n_pass} rows outside tolerance)"
        rows.append({
            "source": SRC_LABEL[f.src], "old_name": f.old, "new_name": f.new or "(dropped)",
            "meaning": f.meaning, "unit": f.unit, "check": f.check,
            "rows_checked": n_checked, "rows_pass": n_pass, "max_abs_diff": max_diff, "result": result,
            "failing_ids": ", ".join(failing),
        })
    # Fail loudly if any source column was not mapped
    for key, d in srcs.items():
        missing = set(d.columns) - {"geometry"} - covered[key]
        if missing:
            raise RuntimeError(f"{SRC_LABEL[key]}: no field spec for {sorted(missing)}")
    return pd.DataFrame(rows)


def check_same_geometry(srcs: dict[str, gpd.GeoDataFrame]) -> float:
    ref = srcs["lt19"].geometry
    worst = 0.0
    for key in ("lt24", "heat19"):
        sym = ref.symmetric_difference(srcs[key].geometry.loc[ref.index]).area
        worst = max(worst, float(sym.max()))
    if worst > 1.0:
        raise RuntimeError(f"hexagon geometries differ between files (max symmetric difference {worst:.2f} sq ft)")
    return worst


# ---------------------------------------------------------------- base table
def build_base(srcs: dict[str, gpd.GeoDataFrame], fields: list[Field]) -> gpd.GeoDataFrame:
    geom = srcs["lt19"].geometry
    cols: dict[str, pd.Series] = {"hex_area_sqft": geom.area}
    describe("hex_id", "Hexagon ID (GRID_ID in 2014-2019 files, Hexagons_2 in 2019-2024 file)", "text",
             "HEX19 and HEX24 files", "Renamed to hex_id; same 682 IDs in every file")
    describe("hex_area_sqft", "Area of this hexagon's own polygon (clipped at the city edge)", "sq ft",
             "Hexagon geometry", "Computed from the EPSG:2249 geometry; equals Shape_Area in the source")
    for f in fields:
        if f.new is None:
            continue
        cols[f.new] = srcs[f.src][f.old].astype(float)
        describe(f.new, f.meaning, f.unit, SRC_LABEL[f.src], f"Renamed from {f.old}. Check: {f.check}")
    # Acre twins for display
    for col in [c for c in list(cols) if "_sqft" in c]:
        ac = col.replace("_sqft", "_ac")
        cols[ac] = cols[col] / SQFT_PER_ACRE
        m = COLUMNS[col]
        describe(ac, m["meaning"] + " (acres, for display)", "acres", m["source"], f"{col} / 43,560")
    return gpd.GeoDataFrame(pd.DataFrame(cols, index=geom.index), geometry=geom, crs=CRS)


def fix_undefined(base: gpd.GeoDataFrame) -> dict:
    """The source stores 0 where a ratio is undefined. Set those to missing."""
    counts = {}
    rules = [
        ("canopy_chg_rel_1419", base["canopy_sqft_2014"] == 0, "start canopy (2014) is 0"),
        ("canopy_chg_rel_1924", base["canopy_sqft_2019_1924"] == 0, "start canopy (2019) is 0"),
    ]
    for col in ["canopy_pct_2014", "canopy_pct_2019", "canopy_chg_pts_1419"]:
        rules.append((col, base["land_sqft_2019"] <= 0, "land_sqft_2019 is 0"))
    for col in ["canopy_pct_2019_1924", "canopy_pct_2024", "canopy_chg_pts_1924"]:
        rules.append((col, base["land_sqft_2024"] <= 0, "land_sqft_2024 is 0"))
    for year in ("2019", "2024"):
        for col in [c for c in base.columns if c.startswith("lc_") and c.endswith(f"_pct_{year}")]:
            rules.append((col, base[f"lc_total_sqft_{year}"] <= 0, f"lc_total_sqft_{year} is 0"))
    for col, mask, why in rules:
        n = int(mask.sum())
        if n:
            base.loc[mask, col] = np.nan
            COLUMNS[col]["rule"] += f". Set to missing where {why} (source stored 0)"
            counts[col] = {"n": n, "why": why}
    return counts


# ---------------------------------------------------------------- heat
HEAT_PERIODS = ["am", "pm", "ev"]


def add_heat(base: gpd.GeoDataFrame) -> dict:
    """Zero heat means missing. Rank the heat index per period, then average the ranks."""
    heat_cols = [c for c in base.columns if c.startswith("heat_") and c.endswith("_f_2019")]
    zeros = {c: int((base[c] == 0).sum()) for c in heat_cols}
    for c in heat_cols:
        base[c] = base[c].mask(base[c] == 0)
        COLUMNS[c]["rule"] += ". Value 0 set to missing"
    for p in HEAT_PERIODS:
        base[f"heat_rank_{p}"] = pct_rank(base[f"heat_{p}_hi_f_2019"])
        label = {"am": "morning", "pm": "afternoon", "ev": "evening"}[p]
        describe(f"heat_rank_{p}", f"Percentile rank of the {label} heat index across hexagons (1 = hottest)",
                 "0 to 1", "HEX19_Heat (2014-2019 zip)",
                 f"Rank of heat_{p}_hi_f_2019 among hexagons with a valid value; ties averaged")
    ranks = base[[f"heat_rank_{p}" for p in HEAT_PERIODS]]
    base["n_heat_periods"] = ranks.notna().sum(axis=1).astype(int)
    base["heat_rank_2019"] = ranks.mean(axis=1).where(base["n_heat_periods"] >= 2)
    describe("n_heat_periods", "Number of heat periods (morning, afternoon, evening) with valid data", "count 0 to 3",
             "HEX19_Heat (2014-2019 zip)", "Count of non-missing period ranks")
    describe("heat_rank_2019", "Combined July 2019 heat rank (Heat Watch heat index), 1 = hottest", "0 to 1",
             "HEX19_Heat (2014-2019 zip)", "Mean of the available period ranks; missing if fewer than 2 periods are valid")

    # Sensitivity for Step 4: the same rank built from air temperature instead of heat index
    t_ranks = pd.concat([pct_rank(base[f"heat_{p}_temp_f_2019"]) for p in HEAT_PERIODS], axis=1)
    n_air = t_ranks.notna().sum(axis=1)
    base["heat_rank_2019_air"] = t_ranks.mean(axis=1).where(n_air >= 2)
    describe("heat_rank_2019_air", "Combined July 2019 heat rank built from air temperature instead of heat index "
             "(sensitivity test only), 1 = hottest", "0 to 1", "HEX19_Heat (2014-2019 zip)",
             "Rank each period's air temperature (heat_*_temp_f_2019), then mean of the available period ranks; "
             "missing if fewer than 2 periods are valid")
    both = base[["heat_rank_2019", "heat_rank_2019_air"]].dropna()
    rho = both.rank().corr().iloc[0, 1] if len(both) > 2 else np.nan
    if not (base["heat_rank_2019"].isna() == base["heat_rank_2019_air"].isna()).all():
        raise RuntimeError("heat_rank_2019 and heat_rank_2019_air are missing for different hexagons")
    return {"zeros": zeros, "spearman_hi_vs_temp": float(rho), "n_valid": int(base["heat_rank_2019"].notna().sum()),
            "period_valid": {p: int(base[f"heat_rank_{p}"].notna().sum()) for p in HEAT_PERIODS},
            "n_periods_counts": base["n_heat_periods"].value_counts().sort_index().to_dict()}


# ---------------------------------------------------------------- flags
def add_flags(base: gpd.GeoDataFrame) -> dict:
    full = float(base["hex_area_sqft"].max())
    n_full = int((base["hex_area_sqft"] > full * 0.999).sum())
    if abs(full - 25 * SQFT_PER_HECTARE) / full > 0.001:
        raise RuntimeError(f"full hexagon area {full:.1f} sq ft is not 25 ha")
    base["land_share"] = base["land_sqft_2024"] / full
    base["flag_tiny"] = base["land_share"] < TINY_LT
    base["flag_partial"] = (base["land_share"] >= TINY_LT) & (base["land_share"] < PARTIAL_LT)
    water_frac = base["lc_water_sqft_2024"] / base["lc_total_sqft_2024"].where(base["lc_total_sqft_2024"] > 0)
    base["flag_water"] = (base["land_share"] < TINY_LT) & (water_frac.fillna(0) >= WATER_MIN_SHARE)
    base["flag_heat_missing"] = base["heat_rank_2019"].isna()
    src = "HEX24_Land_Tree_Metrics (2019-2024 zip)"
    describe("land_share", "Land area (2024) as a share of a full, unclipped hexagon", "0 to 1", src,
             f"land_sqft_2024 / {full:,.1f} sq ft (full hexagon = 25 ha)")
    describe("flag_tiny", "Very little land: clipped edge sliver or mostly water", "yes/no", src, "land_share < 0.10")
    describe("flag_partial", "Partial hexagon: clipped at the city edge or shoreline", "yes/no", src,
             "0.10 <= land_share < 0.50")
    describe("flag_water", "Mostly water with almost no land", "yes/no", src,
             "land_share < 0.10 and water is at least 50 percent of the hexagon's own mapped area (2024 land cover)")
    describe("flag_heat_missing", "No usable July 2019 heat value", "yes/no", "HEX19_Heat (2014-2019 zip)",
             "heat_rank_2019 is missing (fewer than 2 valid periods; source value was 0)")
    return {"full_hex_sqft": full, "full_hex_acres": full / SQFT_PER_ACRE, "full_hex_ha": full / SQFT_PER_HECTARE,
            "n_full": n_full}
