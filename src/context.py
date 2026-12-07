"""Context layers per hexagon: neighborhood, Urban Forest Plan priority zones, city land, open space.

Priority zone columns are for comparison only. They must never be a score input.
The pz_heat_hours indicator comes from the 2022 Heat Resilience Plan model (Klimaat),
which is a different heat product from the Heat Watch data in heat_rank_2019.
"""

from __future__ import annotations

import geopandas as gpd
import pandas as pd

from src.clean_hex import Z24
from src.common import RAW
from src.meta import describe

B = RAW / "boston"
CRS = 2249
SLIVER = 0.01  # overlaps under 1 percent of the hexagon are treated as boundary noise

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
        out[f"pz_{key}"] = share >= SLIVER
        describe(f"pz_{key}_share", f"Share of the hexagon covered by: {meaning}. Comparison only", "0 to 1",
                 f"{src}, indicator layer {fname}", "Overlap area / hex_area_sqft")
        describe(f"pz_{key}", f"Hexagon overlaps: {meaning}. Comparison only", "yes/no",
                 f"{src}, indicator layer {fname}",
                 "pz_" + key + "_share >= 0.01 (overlaps under 1 percent are boundary slivers)")
        diag["layers"][key] = {
            "acres": float(geom.area / 43_560),
            "n_any": int((share > 0).sum()), "n_ge_1pct": int((share >= SLIVER).sum()),
            "n_ge_50pct": int((share >= 0.5).sum()),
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
