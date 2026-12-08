"""Climate Ready Boston social vulnerability spread from census tracts to hexagons.

Weight = residential land area from ParcelsFY24_LandUse (inside the 2019-2024 canopy zip).
That file is dissolved into one polygon per general land use class (field LU_General).
Classes used as residential: "Residential" (assessor codes A, CM, CP, R1, R2, R3, R4, RL per the
canopy data dictionary) and "Mixed Use" (code RC). Mixed Use was added in Step 3.

Counts:  hexagon count = sum over tracts of tract count x (res area in tract-hexagon piece / res area in tract)
Shares:  tract share = tract count / tract population (POP100_RE); hexagon share =
         residential-area-weighted mean of the tract shares over the pieces in the hexagon.
Hexagons with no residential land get counts of 0 and missing shares (flag_no_residential).

LEP is not used (dropped in Step 3: its citywide share of about 39 percent does not fit the label).
TotChild is labeled children under 5 in the source, but its citywide share (about 17 percent)
matches children under 18, so it is stored as children_share_u18.
"""

from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd

from src.clean_hex import Z24
from src.common import RAW
from src.meta import describe

SVI_FILE = RAW / "boston" / "climate_ready_boston_social_vulnerability.geojson"
LANDUSE_MEMBER = "2019-2024Data/ParcelsFY24_LandUse.geojson"
LU_FIELD = "LU_General"
RES_CLASSES = ["Residential", "Mixed Use"]
RES_CLASSES_STEP2 = ["Residential"]  # kept only to report the effect of adding Mixed Use
RES_CODES_FROM_DICTIONARY = {"Residential": "A, CM, CP, R1, R2, R3, R4, RL", "Mixed Use": "RC"}
CRS = 2249

# source field -> (count column, share column or None, meaning)
SVI_FIELDS = {
    "POP100_RE": ("svi_pop_n", None, "Total population (2010 Census count)"),
    "OlderAdult": ("svi_older_n", "svi_older_share", "Older adults, age 65 and over (ACS 2008-2012)"),
    "TotChild": ("children_n_u18", "children_share_u18",
                 "Children under 18 (source field TotChild; the source dictionary says under 5, but the citywide "
                 "share of about 17 percent matches under 18)"),
    "Low_to_No": ("svi_lowinc_n", "svi_lowinc_share",
                  "People with low to no income, below 150 percent of the poverty level (ACS 2008-2012)"),
    "POC2": ("svi_poc_n", "svi_poc_share", "People of color: Black, Native American, Asian, Pacific Islander, other, "
                                           "multiracial, and non-white Hispanic (ACS 2008-2012)"),
    "TotDis": ("svi_disab_n", "svi_disab_share", "People with a disability, civilian non-institutionalized (ACS 2008-2012)"),
}
DROPPED_FIELDS = {"LEP": "Citywide share of about 39 percent is about twice the usual limited-English share",
                  "HU100_RE": "Housing units; not needed", "MedIllnes": "Modeled estimate; not requested"}
SOURCE = "Climate Ready Boston Social Vulnerability (2010 tracts) + ParcelsFY24_LandUse (2019-2024 zip)"


def load_landuse() -> gpd.GeoDataFrame:
    lu = gpd.read_file(f"zip://{Z24}!{LANDUSE_MEMBER}")
    if lu.crs.to_epsg() != CRS:
        lu = lu.to_crs(CRS)
    lu["geometry"] = lu.geometry.make_valid()
    return lu


def _parts(geoms: gpd.GeoSeries) -> gpd.GeoDataFrame:
    g = gpd.GeoDataFrame(geometry=geoms, crs=CRS).explode(index_parts=False)
    g = g[g.geom_type.isin(["Polygon", "MultiPolygon"])]
    return g.reset_index(drop=True)


def load_tracts() -> gpd.GeoDataFrame:
    tr = gpd.read_file(SVI_FILE).to_crs(CRS)
    tr["geometry"] = tr.geometry.make_valid()
    for f in list(SVI_FIELDS) + ["LEP"]:
        tr[f] = tr[f].astype(float)
    return tr


def residential_pieces(lu: gpd.GeoDataFrame, classes: list[str], tr: gpd.GeoDataFrame,
                       hexes: gpd.GeoDataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Residential area per tract-hexagon piece, and per whole tract."""
    res = _parts(lu.loc[lu[LU_FIELD].isin(classes), "geometry"])
    tr_res = gpd.overlay(tr[["GEOID10", "geometry"]], res, how="intersection", keep_geom_type=True)
    tract_res = tr_res.assign(a=tr_res.area).groupby("GEOID10")["a"].sum()
    th = gpd.overlay(tr[["GEOID10", "geometry"]], hexes, how="intersection", keep_geom_type=True)
    thr = gpd.overlay(th, res, how="intersection", keep_geom_type=True)
    piece = thr.assign(a=thr.area).groupby(["GEOID10", "hex_id"])["a"].sum().rename("res_piece").reset_index()
    return piece, tract_res


def unplaced(t: pd.DataFrame, tract_res: pd.Series) -> pd.DataFrame:
    """Tracts that have people but no residential land under the chosen weight."""
    has_res = t.index.isin(tract_res[tract_res > 0].index)
    return t.loc[(t["POP100_RE"] > 0) & ~has_res, ["Name", "POP100_RE"]]


def run(base: gpd.GeoDataFrame) -> tuple[pd.DataFrame, dict]:
    lu = load_landuse()
    class_area = (lu.set_index(LU_FIELD).geometry.area / 43_560).round(1).to_dict()
    tr = load_tracts()
    t = tr.set_index("GEOID10")
    hexes = base[["geometry"]].reset_index()

    piece, tract_res = residential_pieces(lu, RES_CLASSES, tr, hexes)
    piece = piece.join(t[list(SVI_FIELDS)], on="GEOID10")
    piece["w"] = piece["res_piece"] / piece["GEOID10"].map(tract_res)

    cols: dict[str, pd.Series] = {}
    res_hex = piece.groupby("hex_id")["res_piece"].sum().reindex(base.index).fillna(0.0)
    no_res = res_hex <= 0
    cols["res_sqft_2024"] = res_hex
    cols["flag_no_residential"] = no_res
    for f, (ncol, scol, _) in SVI_FIELDS.items():
        cols[ncol] = (piece[f] * piece["w"]).groupby(piece["hex_id"]).sum().reindex(base.index).fillna(0.0)
        if scol is None:
            continue
        share_t = t[f] / t["POP100_RE"].where(t["POP100_RE"] > 0)
        s = piece["GEOID10"].map(share_t)
        ok = s.notna()
        num = (s[ok] * piece.loc[ok, "res_piece"]).groupby(piece.loc[ok, "hex_id"]).sum()
        den = piece.loc[ok, "res_piece"].groupby(piece.loc[ok, "hex_id"]).sum()
        cols[scol] = (num / den).reindex(base.index).mask(no_res)
    land = base["land_sqft_2024"].where(base["land_sqft_2024"] > 0)
    cols["res_share_land"] = (res_hex / land).clip(upper=1)
    cols["res_ac_2024"] = res_hex / 43_560
    out = pd.DataFrame(cols, index=base.index)

    # ---- metadata
    codes = "; ".join(f"{k}: {v}" for k, v in RES_CODES_FROM_DICTIONARY.items())
    rule_n = "Sum over tracts of tract count x (residential area in tract-hexagon piece / residential area in tract)"
    rule_s = ("Tract share = tract count / POP100_RE; hexagon value = residential-area-weighted mean of tract shares; "
              "missing if no residential land")
    describe("res_sqft_2024", "Residential land in the hexagon (FY2024 parcels, LU_General Residential or Mixed Use)",
             "sq ft", "ParcelsFY24_LandUse (2019-2024 zip)", f"Overlay area; assessor codes {codes}")
    describe("res_ac_2024", "Residential land in the hexagon (acres, for display)", "acres",
             "ParcelsFY24_LandUse (2019-2024 zip)", "res_sqft_2024 / 43,560")
    describe("res_share_land", "Residential land as a share of the hexagon's 2024 land area", "0 to 1",
             "ParcelsFY24_LandUse + HEX24", "res_sqft_2024 / land_sqft_2024, capped at 1")
    describe("flag_no_residential", "No residential or mixed use land in the hexagon, so no population is assigned",
             "yes/no", "ParcelsFY24_LandUse (2019-2024 zip)", "res_sqft_2024 = 0")
    for f, (ncol, scol, meaning) in SVI_FIELDS.items():
        describe(ncol, f"{meaning}, estimated count in the hexagon", "people", SOURCE, f"Source field {f}. {rule_n}")
        if scol:
            describe(scol, f"{meaning}, share of total population", "0 to 1", SOURCE, f"Source field {f}. {rule_s}")

    # ---- diagnostics, including the Step 2 weight (Residential only) for comparison
    lost_now = unplaced(t, tract_res)
    piece2, tract_res2 = residential_pieces(lu, RES_CLASSES_STEP2, tr, hexes)
    lost_step2 = unplaced(t, tract_res2)
    no_res2 = ~base.index.isin(piece2.loc[piece2["res_piece"] > 0, "hex_id"])
    tract_pop = t["POP100_RE"]
    diag = {
        "lu_classes": lu[LU_FIELD].tolist(), "lu_class_acres": class_area, "res_classes": RES_CLASSES,
        "res_codes_dictionary": RES_CODES_FROM_DICTIONARY,
        "tract_pop_total": float(tract_pop.sum()), "hex_pop_total": float(out["svi_pop_n"].sum()),
        "n_tracts": int(len(t)),
        "tracts_pop_no_res": lost_now.reset_index().to_dict("records"),
        "pop_lost_no_res": float(lost_now["POP100_RE"].sum()),
        "n_no_res": int(no_res.sum()),
        "step2_residential_only": {
            "pop_lost": float(lost_step2["POP100_RE"].sum()), "n_tracts_lost": int(len(lost_step2)),
            "n_no_res": int(no_res2.sum()),
            "tracts": lost_step2.reset_index().to_dict("records"),
        },
        "hexes_gaining_residents": sorted(set(base.index[no_res2]) - set(base.index[no_res])),
        "tract_share_max": {f: float((t[f] / tract_pop.where(tract_pop > 0)).max()) for f, v in SVI_FIELDS.items() if v[1]},
        "city_shares": {f: float(t[f].sum() / tract_pop.sum()) for f in list(SVI_FIELDS) + ["LEP"] if f != "POP100_RE"},
        "dropped_fields": DROPPED_FIELDS,
        "res_outside_hexes_sqft": float(tract_res.sum() - piece["res_piece"].sum()),
    }
    _ = np
    return out, diag
