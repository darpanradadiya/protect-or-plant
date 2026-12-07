"""Climate Ready Boston social vulnerability spread from census tracts to hexagons.

Weight = residential land area from ParcelsFY24_LandUse (inside the 2019-2024 canopy zip).
That file is dissolved into one polygon per general land use class (field LU_General).
The class used is "Residential". Per the canopy data dictionary it holds the assessor
codes A, CM, CP, R1, R2, R3, R4 and RL. "Mixed Use" (code RC) is NOT included.

Counts:  hexagon count = sum over tracts of tract count x (res area in tract-hexagon piece / res area in tract)
Shares:  tract share = tract count / tract population (POP100_RE); hexagon share =
         residential-area-weighted mean of the tract shares over the pieces in the hexagon.
Hexagons with no residential land get counts of 0 and missing shares (flag_no_residential).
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
RES_CLASSES = ["Residential"]
RES_CODES_FROM_DICTIONARY = "A, CM, CP, R1, R2, R3, R4, RL"
CRS = 2249

# source field -> (short name, meaning)
SVI_FIELDS = {
    "POP100_RE": ("pop", "Total population (2010 Census count)"),
    "OlderAdult": ("older", "Older adults, age 65 and over (ACS 2008-2012)"),
    "TotChild": ("child", "Children (source says under age 5, but the citywide share of about 17 percent "
                          "matches children under 18; see the Step 2 report)"),
    "Low_to_No": ("lowinc", "People with low to no income, below 150 percent of the poverty level (ACS 2008-2012)"),
    "POC2": ("poc", "People of color: Black, Native American, Asian, Pacific Islander, other, multiracial, "
                    "and non-white Hispanic (ACS 2008-2012)"),
    "LEP": ("lep", "People with limited English proficiency (ACS 2008-2012; the citywide share of about 39 percent "
                   "looks high for this definition, see the Step 2 report)"),
    "TotDis": ("disab", "People with a disability, civilian non-institutionalized (ACS 2008-2012)"),
}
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


def run(base: gpd.GeoDataFrame) -> tuple[pd.DataFrame, dict]:
    lu = load_landuse()
    classes = lu[LU_FIELD].tolist()
    class_area = (lu.set_index(LU_FIELD).geometry.area / 43_560).round(1).to_dict()
    res = _parts(lu.loc[lu[LU_FIELD].isin(RES_CLASSES), "geometry"])
    mixed = _parts(lu.loc[lu[LU_FIELD] == "Mixed Use", "geometry"])

    tr = gpd.read_file(SVI_FILE).to_crs(CRS)
    tr["geometry"] = tr.geometry.make_valid()
    tr = tr[["GEOID10", "Name"] + list(SVI_FIELDS) + ["geometry"]].copy()
    for f in SVI_FIELDS:
        tr[f] = tr[f].astype(float)

    hexes = base[["geometry"]].reset_index()

    # Residential area per whole tract (denominator)
    tr_res = gpd.overlay(tr[["GEOID10", "geometry"]], res, how="intersection", keep_geom_type=True)
    tract_res = tr_res.assign(a=tr_res.area).groupby("GEOID10")["a"].sum()

    # Residential area per tract-hexagon piece (numerator)
    th = gpd.overlay(tr[["GEOID10", "geometry"]], hexes, how="intersection", keep_geom_type=True)
    thr = gpd.overlay(th, res, how="intersection", keep_geom_type=True)
    piece = thr.assign(a=thr.area).groupby(["GEOID10", "hex_id"])["a"].sum().rename("res_piece").reset_index()

    t = tr.set_index("GEOID10")
    piece = piece.join(t[list(SVI_FIELDS)], on="GEOID10")
    piece["tract_res"] = piece["GEOID10"].map(tract_res)
    piece["w"] = piece["res_piece"] / piece["tract_res"]

    out = pd.DataFrame(index=base.index)
    res_hex = piece.groupby("hex_id")["res_piece"].sum()
    out["res_sqft_2024"] = res_hex.reindex(base.index).fillna(0.0)
    out["flag_no_residential"] = out["res_sqft_2024"] <= 0
    for f, (short, meaning) in SVI_FIELDS.items():
        out[f"svi_{short}_n"] = (piece[f] * piece["w"]).groupby(piece["hex_id"]).sum().reindex(base.index).fillna(0.0)
        if f == "POP100_RE":
            continue
        share_t = (t[f] / t["POP100_RE"].where(t["POP100_RE"] > 0))
        piece["s"] = piece["GEOID10"].map(share_t)
        ok = piece["s"].notna()
        num = (piece.loc[ok, "s"] * piece.loc[ok, "res_piece"]).groupby(piece.loc[ok, "hex_id"]).sum()
        den = piece.loc[ok, "res_piece"].groupby(piece.loc[ok, "hex_id"]).sum()
        out[f"svi_{short}_share"] = (num / den).reindex(base.index)
        out.loc[out["flag_no_residential"], f"svi_{short}_share"] = np.nan

    out["res_share_land"] = (out["res_sqft_2024"] / base["land_sqft_2024"].where(base["land_sqft_2024"] > 0)).clip(upper=1)
    out["res_ac_2024"] = out["res_sqft_2024"] / 43_560

    # ---- metadata
    rule_n = "Sum over tracts of tract count x (residential area in tract-hexagon piece / residential area in tract)"
    rule_s = ("Tract share = tract count / POP100_RE; hexagon value = residential-area-weighted mean of tract shares; "
              "missing if no residential land")
    describe("res_sqft_2024", "Residential land area in the hexagon (FY2024 parcels, LU_General = Residential)",
             "sq ft", "ParcelsFY24_LandUse (2019-2024 zip)", f"Overlay area; assessor codes {RES_CODES_FROM_DICTIONARY}")
    describe("res_ac_2024", "Residential land area in the hexagon (acres, for display)", "acres",
             "ParcelsFY24_LandUse (2019-2024 zip)", "res_sqft_2024 / 43,560")
    describe("res_share_land", "Residential land as a share of the hexagon's 2024 land area", "0 to 1",
             "ParcelsFY24_LandUse + HEX24", "res_sqft_2024 / land_sqft_2024, capped at 1")
    describe("flag_no_residential", "No residential land in the hexagon, so no population is assigned", "yes/no",
             "ParcelsFY24_LandUse (2019-2024 zip)", "res_sqft_2024 = 0")
    for f, (short, meaning) in SVI_FIELDS.items():
        describe(f"svi_{short}_n", f"{meaning}, estimated count in the hexagon", "people", SOURCE,
                 f"Source field {f}. {rule_n}")
        if f != "POP100_RE":
            describe(f"svi_{short}_share", f"{meaning}, share of total population", "0 to 1", SOURCE,
                     f"Source field {f}. {rule_s}")

    # ---- diagnostics
    tract_pop = t["POP100_RE"]
    no_res_tracts = t[(tract_pop > 0) & (~t.index.isin(tract_res[tract_res > 0].index))]
    tract_shares = {f: (t[f] / tract_pop.where(tract_pop > 0)) for f in SVI_FIELDS if f != "POP100_RE"}
    hex_mixed = gpd.overlay(hexes, mixed, how="intersection", keep_geom_type=True)
    mixed_hex = hex_mixed.assign(a=hex_mixed.area).groupby("hex_id")["a"].sum()
    flip = out.index[out["flag_no_residential"] & out.index.isin(mixed_hex[mixed_hex > 0].index)]
    diag = {
        "lu_classes": classes, "lu_class_acres": class_area, "res_classes": RES_CLASSES,
        "res_codes_dictionary": RES_CODES_FROM_DICTIONARY,
        "tract_pop_total": float(tract_pop.sum()), "hex_pop_total": float(out["svi_pop_n"].sum()),
        "n_tracts": int(len(t)),
        "tracts_pop_no_res": no_res_tracts[["Name", "POP100_RE"]].reset_index().to_dict("records"),
        "pop_lost_no_res": float(no_res_tracts["POP100_RE"].sum()),
        "tract_share_max": {f: float(s.max()) for f, s in tract_shares.items()},
        "tract_shares_over_1": {f: int((s > 1).sum()) for f, s in tract_shares.items()},
        "city_shares": {f: float(t[f].sum() / tract_pop.sum()) for f in SVI_FIELDS if f != "POP100_RE"},
        "n_no_res": int(out["flag_no_residential"].sum()),
        "n_no_res_but_mixed": int(len(flip)),
        "flip_ids": list(flip),
        "res_outside_hexes_sqft": float(tract_res.sum() - piece["res_piece"].sum()),
    }
    return out, diag
