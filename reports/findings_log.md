# Findings log

One row per data issue. Each row says what was found, the evidence, and how it is handled.
This file is updated in every step. Numbers come from `data/interim/master_diagnostics.json`,
`reports/step2_cleaning_report.md`, `reports/field_map.md`, the Step 3 EDA tables and
`reports/tables/step4_results.json`.

Status: Steps 1 to 6, including the Step 6 final report checks (as of 2026-12-08).

## Sources and files

| ID | Step | What | Evidence | How handled |
|---|---|---|---|---|
| F01 | 1 | The hexagon layers are not their own CKAN packages. They exist only inside the two canopy zips. | CKAN search found no hexagon package. The zip listings hold `HEX19_Land_Tree_Metrics`, `HEX19_Heat` and `HEX24_Land_Tree_Metrics` (Step 1 inventory). | Read the three hexagon files straight from the zips. Rule in PROJECT_RULES.md. |
| F02 | 1 | ArcGIS Hub has copies of the two 2014-2019 hexagon layers. | Same 682 IDs and the same values in every shared numeric column (largest difference 0). | Hub copies are a check only. The build stops if they ever differ. |
| F03 | 1 | The canopy data dictionary is one Google Doc for both periods. | Only one dictionary link on both CKAN pages. | Saved as PDF and TXT in `data/raw/boston`. |
| F04 | 1 | There is no hexagon-level land use file. | Neither zip has one. Land use is parcel level only (`ParcelsFY19_LandUse`, `ParcelsFY24_LandUse`). | Residential weight is built from `ParcelsFY24_LandUse` by overlay. |
| F05 | 1 | The hexagon ID column has a different name in each period. | `GRID_ID` in the 2014-2019 files, `Hexagons_2` in the 2019-2024 file. Same 682 IDs. The three zip files have identical shapes (centroid shift 0 ft). | Both renamed to `hex_id`. The build checks that the shapes match. |
| F06 | 1 | `ParcelsFY24_LandUse` is dissolved into one polygon per general class. It has no assessor codes. | Field `LU_General` only, 8 classes (Residential, Mixed Use, Commercial, Industrial, Institutional, Open Space, ROW, Unknown). | Classes are used directly. The codes they group are taken from the data dictionary. |

## Canopy data dictionary errors

| ID | Step | What | Evidence | How handled |
|---|---|---|---|---|
| F07 | 2 | Area units are wrong. The dictionary says acres. The values are square feet. | 2024 land summed over all hexagons is 30,840 acres when read as square feet, which matches Boston's land area. The full hexagon is 2,690,977.6 sq ft = 25 ha, the size the dictionary names. | All areas treated as square feet. Acre twins added (divide by 43,560). Rule in PROJECT_RULES.md. |
| F08 | 2 | `Mean_p2_T_` and `Mean_p2_HI` are called the average of all three times. They are the afternoon (3 pm) reading. | In all 645 valid hexagons the p2 value is higher than both the morning and the evening value, so it cannot be their average. | Renamed `heat_pm_temp_f_2019` and `heat_pm_hi_f_2019`. |
| F09 | 2 | `Mean_ev_T_` and `Mean_ev_HI` are labeled "morning (7 pm)". | 7 pm is evening, and the values sit between the morning and afternoon values. | Renamed `heat_ev_*` (evening). |
| F10 | 2 | Canopy percent (`CC_XXXX`) is said to use total area. It uses land area (water excluded). | Recomputed canopy / land area matches to 10 decimal places in every hexagon. | Documented in the field map. Canopy percent is canopy share of land. |
| F11 | 2 | `Change_Area` is said to be the sum of gain, loss and no change. It is gain minus loss. | Gain minus loss matches in every hexagon. | Stored as `canopy_chg_sqft_*` with the correct meaning. |

## Canopy values

| ID | Step | What | Evidence | How handled |
|---|---|---|---|---|
| F12 | 2 | The 2019 canopy baseline differs between the two assessments. | Citywide they agree (8,221 vs 8,223 acres; 26.62 vs 26.66 percent). Per hexagon the gap reaches 19.4 points. 30 hexagons differ by more than 1 point, mostly Harbor Islands and edge pieces. Inside the analysis set only 9 differ by more than 1 point (largest 2.1). | Never compute change across assessments. Each period uses its own change field. 2019 is stored twice: `canopy_pct_2019` (2014-2019 file) and `canopy_pct_2019_1924` (2019-2024 file). Rule in PROJECT_RULES.md. |
| F13 | 2 | The source stores 0 where a ratio is undefined. | Relative change with zero start canopy: 38 hexagons per period. Canopy percent with zero land: 1 hexagon (2019) and 2 (2024). | Set to missing. |
| F14 | 2 | `LandArea` (2014-2019) does not match total minus water in 22 hexagons. | Largest gap 6.4 acres. 19 of the 22 contain water, so a different water mask was likely used. | Documented. Canopy percent for 2014 and 2019 uses `LandArea`, so it stays internally consistent. |
| F15 | 2 | The land cover total differs from the polygon area by more than 1 percent in a few hexagons. | 8 hexagons in 2019, 2 in 2024. All small or shoreline pieces. | Documented. Land cover shares use the land cover total, so they stay consistent. |
| F16 | 2 | Raster land area can be a little larger than the polygon. | `land_share` is above 1 in 154 hexagons, at most 1.0001. | The build check allows `land_share` up to 1.01. |
| F17 | 2 | Many hexagons are clipped at the city edge or the shore. | Only 370 of 682 are full size. 65 have under 10 percent land (`flag_tiny`), 126 have 10 to 50 percent (`flag_partial`). | Tiny hexagons are left out of the analysis. Partial hexagons stay in and carry their flag. |
| F18 | 2 | Most hexagons with no canopy are not water. | 38 hexagons have no 2024 canopy: 21 Logan Airport, 11 tiny edge slivers, 4 water, 2 other (AE-12 port land, AK-3 marsh). | Airport now has its own label and is left out (F35 to F38). |

## Heat

| ID | Step | What | Evidence | How handled |
|---|---|---|---|---|
| F19 | 2 | Heat value 0 means missing. | 37 hexagons are 0 in all six heat fields at once. No hexagon has only some periods missing. | Zeros set to missing. `flag_heat_missing`. These hexagons are left out. |
| F20 | 2 | The Heat Watch campaign did not cover the Harbor Islands. | 34 of the 51 Harbor Islands hexagons have no heat. The other 3 missing are tiny or partial West Roxbury edge pieces (A-24, A-25, D-29). | Harbor Islands get `special_area = harbor_islands` and are left out. |
| F21 | 2 | Heat index and air temperature ranks agree less than expected. | Rank correlation 0.90 between `heat_rank_2019` and the air temperature version. | `heat_rank_2019` keeps the heat index. `heat_rank_2019_air` added as a Step 4 sensitivity test. |
| F22 | 2 | A second July 2019 heat product is inside the priority zone data. | The `heat_hours` indicator is from the 2022 Heat Resilience Plan model (Klimaat), not Heat Watch. | `pz_heat_hours` is comparison only and never mixed with Heat Watch. Rule in PROJECT_RULES.md. |

## Satellite (Landsat)

| ID | Step | What | Evidence | How handled |
|---|---|---|---|---|
| F23 | 1 | Few clear summer scenes. Dates and satellites differ. | 6 scenes kept (3 per year, all path 12 row 31, 95 percent or more clear over the hexagons). Dates run from June 25 to August 31. | Ranks are computed within each scene and the median is taken. `lst_c_recent` in degrees C is for display only. |
| F24 | 2 | 33 hexagons have no valid Landsat value. | All 33 are tiny. QA water and edge pixels leave fewer than 10 valid pixels. None are in the analysis set. | Missing. `lst_rank_recent` and `lst_c_recent` also need at least 3 valid scenes (Step 3 rule; no hexagon has 1 or 2). |
| F25 | 2 | QA_PIXEL bit meanings needed checking. | USGS Collection 2 QA page and the STAC bitfield metadata agree: bit 0 fill, 1 dilated cloud, 2 cirrus, 3 cloud, 4 shadow, 5 snow, 6 clear, 7 water. | Mask drops bits 0 to 5 and 7. |

## Social vulnerability

| ID | Step | What | Evidence | How handled |
|---|---|---|---|---|
| F26 | 2 | `TotChild` is labeled children under 5. It matches children under 18. | Citywide it is 16.9 percent of the population. Boston's under-5 share is about 5 percent and its under-18 share is about 17 percent. | Stored as `children_n_u18` and `children_share_u18` with a note. Rule in PROJECT_RULES.md. |
| F27 | 2 | `LEP` (limited English) looks too high. | Citywide it is 38.7 percent, about twice the usual share for Boston. It may count everyone who speaks another language at home. | Dropped from the master table in Step 3. |
| F28 | 2 | The social vulnerability data is old. | ACS 2008-2012 on 2010 census tracts. | Used as is. The report must say how old it is. |
| F29 | 2 | Some people cannot be placed in a hexagon. | Tracts with people but no residential land. With Residential only (Step 2): 5,726 people in 5 tracts. With Residential plus Mixed Use (Step 3): 1,996 people in 4 tracts, mostly South Boston tract 060700 (1,893). | Left out on purpose. The count is reported (0.3 percent of 617,603). |
| F30 | 2 | Many hexagons have no residential land. | 194 hexagons with Residential only. 185 after adding Mixed Use. 9 hexagons gained residents (AA-17, AB-17, AB-18, J-30, L-8, P-11, S-21, W-3, Y-4). 71 of the 553 analysis hexagons still have none. | `flag_no_residential`. Population 0 and missing shares. |

## Context layers

| ID | Step | What | Evidence | How handled |
|---|---|---|---|---|
| F31 | 2 | The priority zone layer and the environmental justice layer have invalid geometry. | Geometry validity check failed on both layers. | Repaired with `make_valid` before the overlay. |
| F32 | 2 | City Land Audit has records with a city agency in care and custody but a non-city owner. | 11 records (BPS 6, MOH 2, PMD 1, PWD 1, BPD 1). Possibly leased. | Dropped, because the owner is not the city. Rule in PROJECT_RULES.md. |
| F33 | 2 | The open space layer includes water. | 32 hexagons would have an open space share above 1 of their land. | Capped at 1. Context only. Kept separate from city land. |
| F34 | 2 | Small neighborhoods almost disappear at the hexagon scale. | Chinatown is a separate area in the boundary file but is the largest overlap for only 2 hexagons. Leather District is never the largest overlap. | Reported. See the Step 3 Chinatown check (F41). |

## Logan Airport area (Step 3)

| ID | Step | What | Evidence | How handled |
|---|---|---|---|---|
| F35 | 3 | The Massport owner name is spelled with uneven spacing. | Some rows read "MASSACHUSETTS  PORT AUTHORITY" (two spaces). 178 rows in total. | Spacing normalized before matching. |
| F36 | 3 | One parcel ID can have several polygons in Parcels 2025. | ID 0104126000 has a 1.3 acre polygon and a 1,992 acre airfield polygon. | The airport is the connected group of Massport parcels holding the large polygon, not a single ID. |
| F37 | 3 | Massport also owns port and waterfront land that is not the airport. | East Boston Marginal Street waterfront (56 acres) plus South Boston (Conley Terminal), Charlestown and downtown rows. | Only East Boston parcels in the airfield group are used (57 parcels, 2,014 acres). |
| F38 | 3 | Airport parcels reach over water at the shore. | For some shoreline hexagons the airport area is larger than the hexagon's land, so `airport_share` is capped at 1. | Checked: using the full hexagon area as the denominator gives the same 34 airport hexagons. |
| F39 | 3 | Ranks are computed over all hexagons with data, not just the analysis set. | `heat_rank_2019` and `lst_rank_recent` include airport and Harbor Islands hexagons that are later left out. | Kept for Step 3. Step 4 re-ranks inside the analysis set (F49). |

## EDA (Step 3)

| ID | Step | What | Evidence | How handled |
|---|---|---|---|---|
| F40 | 3 | Nearby hexagons are very alike, so simple p-values overstate significance. | Global Moran's I: heat rank 0.87, canopy 2024 0.73, Landsat rank 0.67, canopy change 0.27 (all pseudo p = 0.001). | Correlations are read as sizes of association. LISA uses permutation tests, and false discovery rate counts are reported. |
| F41 | 3 | Chinatown is a separate area in the neighborhood file but covers only parts of a few hexagons. | Chinatown is 76 acres. It is the largest overlap for 2 hexagons: X-11 (58 percent of the hexagon inside) and X-12 (44 percent). It also covers 21 percent of W-11 (assigned to Bay Village) and 6 percent of Y-11 (assigned to Downtown). | The focus comparison uses the 2 assigned hexagons. Results for Chinatown rest on 2 hexagons and are labeled that way. |
| F42 | 3 | Local canopy change clusters do not hold up. | 73 loss cluster and 44 gain cluster hexagons at p < 0.05. None stay significant after a false discovery rate correction. | No claim of change hot spots. The protect list needs its own rule. |
| F43 | 3 | The heat index rank agrees less with the satellite than the air temperature rank does. | Spearman with `lst_rank_recent`: 0.59 for `heat_rank_2019`, 0.71 for `heat_rank_2019_air`. | Step 4: air temperature is the main measure. The heat index is a sensitivity scenario (F50). |
| F44 | 3 | Some hexagons are hot in 2019 but cool from space. | 23 hexagons with heat rank above 0.7 and Landsat rank below 0.4. 15 are partial. Median land share 0.41 against 1.00 overall. Mostly East Boston, Dorchester and South Boston Waterfront shorelines. | Kept. Step 4: a low satellite rank on a shoreline hexagon counts as `unclear_shoreline` (F47). |
| F45 | 3 | The afternoon heat index links weakly to canopy compared with morning and evening. | Spearman with canopy 2024: morning -0.79, afternoon -0.45, evening -0.73. The afternoon values sit in a narrow band (middle half from 95.7 to 96.9 F). | Noted. `heat_rank_2019` averages the three period ranks. Step 4 adds `hot_at_3pm` (top 20 percent of 3 pm air temperature) as a reason label only. |
| F46 | 3 | Leaving out the airport splits East Boston in the neighbor network. | Queen contiguity on the 553 hexagons has 3 connected parts: mainland (509) and two East Boston pieces (37 and 7). No hexagon is without neighbors. | Moran's I and LISA run on all 553. Noted in the EDA report. |

## Scoring (Step 4)

| ID | Step | What | Evidence | How handled |
|---|---|---|---|---|
| F47 | 4 | The Landsat heat band is coarse and blurs shorelines. | The thermal band is collected at 100 m and delivered resampled to 30 m. A shore pixel mixes water and land, which cools it. 101 analysis hexagons get `unclear_shoreline`; 5 of them are on the plant list. | A satellite rank under 0.4 on a partial hexagon or one with at least 1 percent water is `unclear_shoreline` (plant Tier 2), not `not_confirmed`. |
| F48 | 4 | The spec says "contains water" without a size. | 179 analysis hexagons have any water in the 2024 land cover, 88 have at least 1 percent. With the 89 partial hexagons, 149 count as shoreline. | Set `shoreline_water_min = 0.01` in `src/rules.py`. Kept at 1 percent after review: the label only stops us from wrongly calling a hot place cool, so a low bar is safe. It never adds or removes a hexagon from a list; it only moves a low satellite reading from Tier 3 to Tier 2. |
| F49 | 4 | The old all-hexagon ranks keep the same order but shift the scale. | Spearman 0.9998 (heat) and 0.9999 (Landsat) between old and new ranks. 92 left-out hexagons with heat data, many of them hot airport hexagons, sit in the old ranking. A new heat rank of 0.80 equals an old rank of 0.75. With old ranks the plant list drops 14 hexagons (Jaccard 0.79). | Ranks are now computed inside the analysis set. Old ranks are kept as `*_all` columns and tested as a scenario. |
| F50 | 4 | The heat index changes the plant list more than any cutoff does. | Heat index instead of air temperature: 9 added (7 in East Boston), 10 dropped, Jaccard 0.75. | Air temperature is the main measure (Step 3 decision). The heat index is a sensitivity scenario. |
| F51 | 4 | Three plant hexagons are not confirmed by the satellite and are not on the shore. | AA-10 (South Boston Waterfront), Y-9 and Y-10 (Downtown). Satellite ranks 0.29 to 0.37. Not partial, water under 1 percent. Dense downtown blocks. | Kept on the plant list as Tier 3 with `field_check = True`. Heat Watch measured air at street level from a car. Landsat sees roofs and ground from above. Tall downtown buildings can make the two disagree. This is a hypothesis, not a finding. |
| F52 | 4 | The protect list depends on its cutoffs more than the plant list does. | Jaccard 0.54 for a -1.5 point loss cutoff and 0.63 for the 75th percentile leafy cutoff. Under the first rule (stability 0.8 or higher), core needed all 4 protect scenarios: 13 core, 22 borderline. | Core rule changed after review: core = kept in all of that list's scenarios but at most one. Protect: 28 core, 7 borderline. Plant: 52 core, 14 borderline (unchanged). The 7 borderline protect hexagons sit near both cutoffs (32 to 35 percent canopy, losses of 1.0 to 1.5 points). |
| F53 | 4 | The plant list does not lean toward lower income areas or the five heat focus neighborhoods. | Median low income share 17.8 percent on the plant list against 21.6 percent for all analysis hexagons. 23 percent of plant hexagons are in the focus neighborhoods against 35 percent overall. 13 of 66 plant hexagons have no residents. | Equity fields stay context only, by rule. Reported in `tab_s4_validation`. |
| F54 | 4 | No protect hexagon is in the Urban Forest Plan priority zone. | 0 of 35, against 18 percent of analysis hexagons. The zone targets low canopy areas and the protect list needs leafy ones. | Expected. Noted so the comparison is not read as a gap. |
| F55 | 4 | The plant reasons are close to the 30 word limit. | The longest reason has 29 words (heat, canopy, satellite, "also hot at 3 pm" and "no residents"). | Short fixed phrases. `check_lists` fails loudly if a reason reaches 30 words. |

## Dashboard (Step 5)

| ID | Step | What | Evidence | How handled |
|---|---|---|---|---|
| F56 | 5 | The dashboard map files are simplified copies of the shapes. | Hexagons simplified by 10 ft, neighborhoods and the priority zone by 15 ft, coordinates rounded to about 1 m. All 682 IDs kept. For analysis hexagons the area changes by at most 0.99 percent (median 0.07 percent). The largest edge shift is 61 ft (W-6, a thin piece of the outline), median 1.9 ft. Files total about 400 KB. | Display only. No number in the app is computed from these shapes. All values come from `hex_scored.csv` and `hex_master.csv`. |

## Final report (Step 6)

| ID | Step | What | Evidence | How handled |
|---|---|---|---|---|
| F57 | 6 | The Step 3 heat map and heat clusters use the heat index rank over all hexagons, not the final rank that the plant list uses. | Final rank (air temperature, ranked inside the 553 analysis hexagons): Moran's I 0.917 against 0.869 for the Step 3 rank. Hot spots 141 against 128, and 112 are hot spots in both. 62 of 66 plant hexagons sit in a final hot spot. | Added a final rank map and cluster map (`src/report_figures.py`, `tab_s6_heat_moran`, `tab_s6_heat_lisa`). The report uses them. The Step 3 versions are kept for comparison. |
| F58 | 6 | F52 gives the borderline protect losses as 1.0 to 1.5 points. That is the band between the two loss cutoffs, not the observed range. | The 7 borderline hexagons lost 1.07 to 1.47 points, with 2019 cover of 32.1 to 34.6 percent (`protect_list.csv`). | The report says 1.1 to 1.5 points. `src/check_report.py` compares this claim with `protect_list.csv`. |
| F59 | 6 | The income chart (`fig_c7_box_by_lowinc_quintile`) uses the Step 3 heat index rank over all hexagons, not the final rank that the lists use. | Median heat rank of the highest low income group: 0.55 on the Step 3 rank, 0.66 on the final rank. Of its 97 hexagons, 76 sit below the 0.80 plant cutoff and 12 are on the plant list (`tab_s6_income_quintiles.csv`). | Rebuilt the chart with the final rank and marked the plant cutoff (`fig_s6_box_by_lowinc_quintile_final.png`). The Step 3 chart stays for reference. `src/check_report.py` checks the new numbers. |
