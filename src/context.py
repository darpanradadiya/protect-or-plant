"""Context layers per hexagon: neighborhood, Urban Forest Plan priority zones, city land, open space,
the Logan Airport area, special_area labels and the analysis set (exclusion_reason, in_analysis).

Priority zone columns are for comparison only. They must never be a score input.
The pz_heat_hours indicator comes from the 2022 Heat Resilience Plan model (Klimaat),
which is a different heat product from the Heat Watch data in heat_rank_2019.

Parcels 2025 and the FY2026 Property Assessment are used for one thing only: building the
Logan Airport area from parcels owned by the Massachusetts Port Authority (Massport).
"""

from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd

from src.clean_hex import Z24
from src.common import RAW
from src.meta import describe

B = RAW / "boston"
CRS = 2249
PZ_CUTOFF = 0.5  # a hexagon counts as inside a priority layer when at least half of it is covered

PARCELS_ZIP = B / "parcels_2025_geojson.zip"
PARCELS_MEMBER = "Parcels_2025.geojson"
ASSESSMENT_CSV = B / "fy2026-property-assessment-data_rev.csv"
MASSPORT = "MASSACHUSETTS PORT AUTHORITY"
AIRPORT_CITY = "EAST BOSTON"
AIRPORT_ANCHOR_PARCEL = "0104126000"  # the large airfield parcel (about 1,992 acres)
AIRPORT_JOIN_FT = 5  # parcels closer than this are treated as touching
AIRPORT_MIN_SHARE = 0.5
EXCLUSION_ORDER = ["tiny", "water", "airport", "harbor_islands", "heat_missing"]

PZ_LAYERS = {
    "ej": ("priority_zone_indicators_priority_ej_census_tracts.geojson",
           "Census areas (not open space) meeting at least one Massachusetts environmental justice criterion"),
    "heat_hours": ("priority_zone_indicators_priority_heat_event_hours_.geojson",
                   "Areas with 30+ hours of heat events in a week (top 40 percent), 2022 Heat Resilience Plan model "
                   "by Klimaat. NOT the Heat Watch data"),
    "holc": ("priority_zone_indicators_priority_holc_boundaries.geojson",
             "Areas graded C or D on the 1938 HOLC (redlining) maps"),
    "low_canopy": ("priority_zone_indicators_priority_low_canopy_census_tracts.geojson",
                   "Census tracts with under 10 percent canopy in the 2019 canopy assessment"),
}

NON_CITY_OWNER = {"Non-City"}


def _union(path_or_gdf) -> object:
    g = gpd.read_file(path_or_gdf) if not isinstance(path_or_gdf, gpd.GeoDataFrame) else path_or_gdf
    g = g.to_crs(CRS)
    g["geometry"] = g.geometry.make_valid()
    return g.geometry.union_all()


def _share(base: gpd.GeoDataFrame, geom, denom: pd.Series) -> pd.Series:
    inter = base.geometry.intersection(geom).area
    return inter / denom


# ---------------------------------------------------------------- neighborhood
def neighborhood(base: gpd.GeoDataFrame) -> tuple[pd.DataFrame, dict]:
    nb = gpd.read_file(B / "boston_neighborhood_boundaries.geojson").to_crs(CRS)
    nb["geometry"] = nb.geometry.make_valid()
    hexes = base[["geometry"]].reset_index()
    ov = gpd.overlay(hexes, nb[["name", "geometry"]], how="intersection", keep_geom_type=True)
    ov["a"] = ov.area
    ov = ov.sort_values("a", ascending=False)
    best = ov.drop_duplicates("hex_id").set_index("hex_id")
    out = pd.DataFrame(index=base.index)
    out["neighborhood"] = best["name"].reindex(base.index)
    out["neighborhood_share"] = (best["a"] / base["hex_area_sqft"]).reindex(base.index).clip(upper=1)
    n_split = ov.groupby("hex_id")["name"].nunique()
    src = "Boston Neighborhood Boundaries (BPDA, 26 areas)"
    describe("neighborhood", "Neighborhood with the largest overlap", "text", src, "Largest overlap area")
    describe("neighborhood_share", "Share of the hexagon's own area inside the assigned neighborhood", "0 to 1", src,
             "Overlap area / hex_area_sqft")
    return out, {"n_unassigned": int(out["neighborhood"].isna().sum()),
                 "unassigned_ids": list(out.index[out["neighborhood"].isna()]),
                 "n_split": int((n_split > 1).sum()),
                 "counts": out["neighborhood"].value_counts().to_dict(),
                 "n_neighborhoods_file": int(len(nb)), "names_file": sorted(nb["name"].tolist())}


# ---------------------------------------------------------------- priority zones
def priority_zones(base: gpd.GeoDataFrame) -> tuple[pd.DataFrame, dict]:
    own = base["hex_area_sqft"]
    out = pd.DataFrame(index=base.index)
    zone = _union(B / "priority_zones.geojson")
    out["pz_share"] = _share(base, zone, own).clip(upper=1)
    out["in_priority_zone"] = out["pz_share"] >= 0.5
    src = "Urban Forest Plan Priority Zones (Analyze Boston)"
    describe("pz_share", "Share of the hexagon inside the merged Urban Forest Plan priority zone. Comparison only, "
             "never a score input", "0 to 1", src, "Overlap area / hex_area_sqft (zone geometry repaired with make_valid)")
    describe("in_priority_zone", "Hexagon is mostly inside the priority zone. Comparison only", "yes/no", src,
             "pz_share >= 0.5")
    diag = {"zone_acres": float(zone.area / 43_560), "layers": {}}
    for key, (fname, meaning) in PZ_LAYERS.items():
        geom = _union(B / fname)
        share = _share(base, geom, own).clip(upper=1)
        out[f"pz_{key}_share"] = share
        out[f"pz_{key}"] = share >= PZ_CUTOFF
        describe(f"pz_{key}_share", f"Share of the hexagon covered by: {meaning}. Comparison only", "0 to 1",
                 f"{src}, indicator layer {fname}", "Overlap area / hex_area_sqft")
        describe(f"pz_{key}", f"At least half of the hexagon is covered by: {meaning}. Comparison only", "yes/no",
                 f"{src}, indicator layer {fname}", "pz_" + key + "_share >= 0.5")
        diag["layers"][key] = {
            "acres": float(geom.area / 43_560),
            "n_any": int((share > 0).sum()), "n_ge_1pct": int((share >= 0.01).sum()),
            "n_ge_50pct": int((share >= PZ_CUTOFF).sum()),
        }
    diag["n_in_zone"] = int(out["in_priority_zone"].sum())
    diag["n_any_zone"] = int((out["pz_share"] > 0).sum())
    return out, diag


# ---------------------------------------------------------------- land context
def land_context(base: gpd.GeoDataFrame) -> tuple[pd.DataFrame, dict]:
    land = base["land_sqft_2024"].where(base["land_sqft_2024"] > 0)
    out = pd.DataFrame(index=base.index)
    diag: dict = {}

    # City Land Audit (Public): city-controlled land
    cla = gpd.read_file(B / "city_land_audit_public.geojson")
    custody = cla["Care_and_Custody"].fillna("").str.strip()
    non_city = cla["Owner"].isin(NON_CITY_OWNER) | custody.str.lower().str.startswith("non-city")
    city = cla[~non_city]
    raw_share = _share(base, _union(city), land)
    out["city_land_share"] = raw_share.clip(upper=1)
    diag["city"] = {
        "records": int(len(cla)), "excluded_non_city": int(non_city.sum()),
        "excluded_breakdown": cla.loc[non_city, "Care_and_Custody"].value_counts().to_dict(),
        "owners_kept": city["Owner"].value_counts().to_dict(),
        "n_capped": int((raw_share > 1.0001).sum()), "n_positive": int((out["city_land_share"] > 0).sum()),
    }
    describe("city_land_share", "Share of the hexagon's land that is city controlled. Context only", "0 to 1",
             "City Land Audit (Public), Analyze Boston",
             "Area of city-controlled parcels (all records except owner 'Non-City' or care and custody 'Non-City ...'), "
             "merged, / land_sqft_2024; capped at 1; missing if no land")

    # Open space (2024 open space layer from the 2019-2024 canopy zip)
    os24 = gpd.read_file(f"zip://{Z24}!2019-2024Data/OS2024_Land_Tree_Metrics.geojson")
    raw_os = _share(base, _union(os24), land)
    out["open_space_share"] = raw_os.clip(upper=1)
    diag["open_space"] = {"acres": float(_union(os24).area / 43_560), "n_capped": int((raw_os > 1.0001).sum()),
                          "n_positive": int((out["open_space_share"] > 0).sum())}
    describe("open_space_share", "Share of the hexagon's land inside Boston open space. Context only", "0 to 1",
             "OS2024_Land_Tree_Metrics (2019-2024 zip)",
             "Open space overlap area / land_sqft_2024; capped at 1 (the open space layer includes some water); "
             "missing if no land")
    return out, diag


# ---------------------------------------------------------------- Logan Airport
def _norm_owner(s: pd.Series) -> pd.Series:
    return s.fillna("").str.upper().str.replace(r"\s+", " ", regex=True).str.strip()


def airport_area() -> tuple[object, dict]:
    """Logan Airport as one geometry, built from Massport-owned parcels.

    1. FY2026 assessment rows with owner Massachusetts Port Authority (spacing normalized) in East Boston.
    2. Join to Parcels 2025 polygons on GIS_ID = MAP_PAR_ID.
    3. Merge touching parcels (5 ft tolerance) into connected groups.
    4. Keep the group that holds the large airfield parcel. Other Massport land (Marginal St waterfront,
       Conley Terminal and other South Boston or Charlestown port land) is left out.
    """
    a = pd.read_csv(ASSESSMENT_CSV, low_memory=False, dtype={"GIS_ID": str, "PID": str},
                    usecols=["PID", "GIS_ID", "CITY", "OWNER", "ST_NAME", "LU_DESC"])
    mp = a[_norm_owner(a["OWNER"]).eq(MASSPORT)]
    mp_eb = mp[mp["CITY"].fillna("").str.upper().eq(AIRPORT_CITY)]
    p = gpd.read_file(f"zip://{PARCELS_ZIP}!{PARCELS_MEMBER}", columns=["MAP_PAR_ID"]).to_crs(CRS)
    g = p[p["MAP_PAR_ID"].isin(set(mp_eb["GIS_ID"]))].copy()
    g["geometry"] = g.geometry.make_valid()
    if AIRPORT_ANCHOR_PARCEL not in set(g["MAP_PAR_ID"]):
        raise RuntimeError(f"airfield parcel {AIRPORT_ANCHOR_PARCEL} not found among Massport parcels")
    groups = list(gpd.GeoSeries([g.geometry.buffer(AIRPORT_JOIN_FT).union_all()], crs=CRS).explode().geometry)
    anchor = g.loc[g["MAP_PAR_ID"] == AIRPORT_ANCHOR_PARCEL].geometry
    anchor = anchor.iloc[int(anchor.area.argmax())]
    keep = next(c for c in groups if c.intersects(anchor.representative_point()))
    members = g[g.geometry.representative_point().within(keep)]
    airport = members.geometry.union_all()
    left_out = g[~g.index.isin(members.index)]
    lo = left_out.assign(acres=left_out.area / 43_560).merge(
        mp_eb.drop_duplicates("GIS_ID")[["GIS_ID", "ST_NAME", "LU_DESC"]],
        left_on="MAP_PAR_ID", right_on="GIS_ID", how="left")
    diag = {
        "massport_rows_all": int(len(mp)), "massport_rows_by_city": mp["CITY"].value_counts().to_dict(),
        "massport_rows_east_boston": int(len(mp_eb)),
        "east_boston_parcel_polygons": int(len(g)),
        "n_groups": len(groups),
        "airport_parcel_polygons": int(len(members)), "airport_parcel_ids": int(members["MAP_PAR_ID"].nunique()),
        "airport_acres": float(airport.area / 43_560),
        "left_out_acres": float(left_out.area.sum() / 43_560),
        "left_out_by_street": lo.groupby("ST_NAME")["acres"].sum().round(2).sort_values(ascending=False).to_dict(),
    }
    return airport, diag


def special_area(base: gpd.GeoDataFrame, nb: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """special_area = airport, harbor_islands or blank, plus the airport share of each hexagon's land."""
    airport, diag = airport_area()
    land = base["land_sqft_2024"].where(base["land_sqft_2024"] > 0)
    raw = base.geometry.intersection(airport).area
    out = pd.DataFrame(index=base.index)
    out["airport_share"] = (raw / land).clip(upper=1).fillna(0.0)
    is_air = out["airport_share"] >= AIRPORT_MIN_SHARE
    is_hi = nb["neighborhood"].eq("Harbor Islands")
    out["special_area"] = np.select([is_air, is_hi], ["airport", "harbor_islands"], default="")
    src = "Parcels 2025 + FY2026 Property Assessment (owner Massachusetts Port Authority, East Boston)"
    describe("airport_share", "Share of the hexagon's 2024 land inside Logan Airport", "0 to 1", src,
             "Area of hexagon inside the airport (connected Massport parcels holding the airfield parcel "
             f"{AIRPORT_ANCHOR_PARCEL}) / land_sqft_2024; capped at 1; 0 if no land")
    describe("special_area", "Label for areas that are not ordinary city blocks: airport, harbor_islands or blank",
             "text", f"{src}; Boston Neighborhood Boundaries",
             "airport if airport_share >= 0.5; else harbor_islands if neighborhood is Harbor Islands; else blank")
    diag.update({
        "n_airport": int(is_air.sum()), "n_harbor_islands": int((out["special_area"] == "harbor_islands").sum()),
        "airport_hexes": sorted(base.index[is_air]),
        "airport_hexes_detail": out.loc[is_air, ["airport_share"]].join(
            base[["land_sqft_2024", "canopy_pct_2024"]]).join(nb["neighborhood"]).round(3)
            .reset_index().to_dict("records"),
        "near_airport_hexes": out.loc[(out["airport_share"] > 0.1) & ~is_air, "airport_share"].round(3).to_dict(),
        "share_over_hex_area": int((raw / base["hex_area_sqft"] >= AIRPORT_MIN_SHARE).sum()),
        "n_airport_and_harbor_islands": int((is_air & is_hi).sum()),
    })
    return out, diag


# ---------------------------------------------------------------- analysis set
def analysis_set(master: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """exclusion_reason lists every reason a hexagon is left out of the analysis (semicolon separated).

    tiny = flag_tiny, water = flag_water, airport / harbor_islands = special_area, heat_missing = flag_heat_missing.
    flag_partial hexagons stay in the analysis.
    """
    tests = {
        "tiny": master["flag_tiny"], "water": master["flag_water"],
        "airport": master["special_area"].eq("airport"),
        "harbor_islands": master["special_area"].eq("harbor_islands"),
        "heat_missing": master["flag_heat_missing"],
    }
    flags = pd.DataFrame(tests)[EXCLUSION_ORDER]
    reason = flags.apply(lambda r: ";".join(k for k in EXCLUSION_ORDER if r[k]), axis=1)
    out = pd.DataFrame({"exclusion_reason": reason, "in_analysis": reason.eq("")}, index=master.index)
    describe("exclusion_reason", "Why the hexagon is left out of the analysis; blank if it is in", "text",
             "Derived from flag_tiny, flag_water, special_area, flag_heat_missing",
             "Reasons in order tiny; water; airport; harbor_islands; heat_missing, joined by semicolons. "
             "flag_partial hexagons are kept")
    describe("in_analysis", "Hexagon is in the analysis set", "yes/no", "Derived", "exclusion_reason is blank")
    diag = {
        "n_in_analysis": int(out["in_analysis"].sum()), "n_excluded": int((~out["in_analysis"]).sum()),
        "by_reason_any": {k: int(v.sum()) for k, v in flags.items()},
        "by_reason_only": {k: int((flags[k] & (flags.sum(axis=1) == 1)).sum()) for k in EXCLUSION_ORDER},
        "combinations": reason[reason != ""].value_counts().to_dict(),
        "partial_in_analysis": int((master["flag_partial"] & out["in_analysis"]).sum()),
    }
    return out, diag
