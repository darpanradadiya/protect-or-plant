title: Protect or Plant: Steps 1 to 4 review (catch-up)
subtitle: ALY6980 Capstone, Fall 2026. A Boston tree canopy and heat screening tool at the hexagon level.
output: reports/pdf/steps1to4_review.pdf
---

# 1. Summary

This catch-up PDF covers Steps 1 to 4, including the Step 4 review fixes. A hexagon is a 62-acre tile (25 hectares). Boston has 682 of them. 553 are in the analysis set.

## Step 1: setup, downloads and inventory

- 28 files logged in `data/DATA_LOG.csv` (1,431.7 MB). Nothing in `data/raw` was edited.
- All five hexagon files share the same 682 IDs. The ArcGIS Hub copies hold exactly the same values as the canopy zip files (largest difference 0). They are a check only.
- 16 candidate Landsat scenes were screened (cloud cover under 10 percent, June 15 to August 31). 6 were kept, each with at least 95 percent clear pixels over Boston: 2024-06-25, 2024-07-03, 2024-07-19, 2025-07-22, 2025-08-23 and 2025-08-31.
- 184 hexagons are under half the full size and 57 are under 10 percent. They are clipped at the city edge or shoreline.

## Step 2: cleaning and the master table

- One master table: 682 hexagons, 154 columns, saved as GeoPackage (EPSG:2249), CSV and GeoJSON (EPSG:4326).
- Full hexagon area: 2,690,977.6 sq ft = 61.78 acres = 25.00 hectares. Area fields are treated as square feet, with acre columns added.
- 22 build checks stop the run if any fails. All pass.

## Step 3: data decisions and EDA

- 553 hexagons are in the analysis. 129 are left out: tiny slivers (65), Logan Airport (34), Harbor Islands (51), no Heat Watch data (37) and mostly water (5). Many have more than one reason.
- Heat and canopy are strongly clustered (Moran's I 0.87 for heat, 0.73 for canopy 2024).
- One hot zone sits around the harbor (128 hot spot hexagons). One cool zone sits in the southwest (133 cool spots).
- The air temperature rank agrees with the satellite better than the heat index rank does (Spearman 0.71 against 0.59).
- From the lowest to the highest low income quintile, median canopy falls from 34.6 to 21.2 percent and median heat rank rises from 0.35 to 0.55.

## Step 4: lists, satellite check and sensitivity

| List | Tiers | Total |
|---|---|---|
| Protect | A 15, B 20 | **35** |
| Plant | 1 (still hot) 47, 2 (mixed or shoreline) 16, 3 (not confirmed) 3 | **66** |

- Ranks are now computed inside the 553 analysis hexagons. Air temperature is the main heat measure.
- Satellite check: of the 111 hexagons hot in 2019, 78 are still hot in 2024-2025. On the plant list, 47 are still hot (45 in both years).
- Sensitivity, Jaccard overlap with the baseline: plant 0.75 to 0.88, protect 0.54 to 0.81.
- Core (kept in all scenarios but at most one): plant 52 of 66, protect 28 of 35.
- 39 percent of plant hexagons sit in the Urban Forest Plan priority zone, against 18 percent of all analysis hexagons. 40 plant hexagons are outside the zone.
- The plant list leans toward the waterfront, not toward lower income areas: median low income share 17.8 percent against 21.6 percent citywide.
- `field_check` is set for AA-10, Y-9 and Y-10.

# 2. Decisions needed

**No decisions are open from Steps 1 to 4.** Every question raised so far was settled in review. The table records them for reference.

| Step | Decision | Options | Choice | Evidence |
|---|---|---|---|---|
| 2 | Zero heat values | Treat as readings, or as missing | Missing | 37 hexagons are 0 in all six heat fields at once (F19) |
| 3 | Residential weight | Residential only, or plus Mixed Use | Plus Mixed Use | Unplaced people fell from 5,726 to 1,996 (F29, F30) |
| 3 | Airport area | Drawn box, or Massport parcels | 57 Massport parcels in East Boston | 34 airport hexagons; port land kept out (F37, F38) |
| 3 | Priority zone yes/no | Any overlap, or half covered | Half (0.5) | Comparison only, never a score input |
| 4 | Where to rank | All hexagons, or the analysis set | Analysis set | A new rank of 0.80 equals about 0.75 on the old scale (F49) |
| 4 | Main heat measure | Heat index, or air temperature | Air temperature | Spearman with satellite 0.71 against 0.59 (F43, F50) |
| 4 | Afternoon heat | Rule input, or label | Label only (hot_at_3pm) | Afternoon band is narrow (F45) |
| 4 | Canopy change dead zone | 0.5 or 1.0 point | 1.0 point | Most change is under 2 points (Figure 13) |
| 4 | Equity fields | Rule input, or context | Context only | Kept out of every rule |
| 4 | "Contains water" (review) | Any water, 1 percent, more | 1 percent | The label only stops us from wrongly calling a hot place cool (F48) |
| 4 | Core rule (review) | Stability 0.8, or all but one | All scenarios but at most one | Protect core 28 instead of 13 (F52) |
| 4 | Tier A cutoff in scenarios (review) | Move with the loss cutoff, or fixed | Fixed at -1.0 | Tiers set order, not membership |
| 4 | Three not confirmed downtown hexagons (review) | Drop, or keep with a flag | Keep, `field_check = True` | Street level air versus rooftop view; a hypothesis (F51) |

# 3. Checks run and results

## Step 2 build checks (22, all pass)

- Row count is 682. `hex_id` is unique and never missing. CRS is EPSG:2249. All geometries are valid.
- All 8 rank columns and all 15 share columns are between 0 and 1. `land_share` is between 0 and 1.01.
- No negative areas (68 columns) or population counts. Every column has a dictionary entry.
- Hexagons without residential land have population 0. `flag_tiny` and `flag_partial` never overlap.
- `flag_heat_missing` matches missing heat ranks. No LEP column.
- `special_area`, `exclusion_reason` and `in_analysis` follow their rules. Analysis hexagons have heat and are not tiny or special.
- Landsat ranks are missing exactly when there are fewer than 3 scenes. Priority zone yes/no columns use 0.5.

## Step 3

- The EDA runs end to end from `src/eda.py` with seed 42 and 999 permutations.
- All LaTeX tables compile with booktabs and graphicx.
- After the Step 4 helper change, a rerun gave byte-identical Step 3 outputs.

## Step 4 (13 checks, all pass)

1. The protect and plant lists share no hexagons.
2. Every listed hexagon is in the analysis set.
3. Every listed hexagon has a reason, under 30 words (longest 29), with no raw ranks.
4. Unlisted hexagons have no reason.
5. Tiers are A or B (protect) and 1, 2 or 3 (plant). List order runs 1 to N with no gaps.
6. Satellite status is set for analysis hexagons only.
7. `build_lists` on `hex_scored.csv` alone gives the same lists.
8. `field_check` is set for exactly AA-10, Y-9 and Y-10, all on the plant list.

Step 4 LaTeX tables compile with no overfull boxes.

@pagebreak

# 4. Figures

## Step 3 maps

@figure reports/figures/fig_c2_map_canopy_pct_2024.png | Canopy 2024. Notice the leafy southwest (West Roxbury, Jamaica Plain, Hyde Park) and the bare harbor and core.
@figure reports/figures/fig_c2_map_heat_pm_2019.png | Heat index at 3 pm, July 2019 (Heat Watch). The afternoon values sit in a narrow band (middle half 95.7 to 96.9 F), so small color steps mean small differences.
@figure reports/figures/fig_c2_map_canopy_change_1924.png | Canopy change 2019 to 2024 in points. Most hexagons changed by under 2 points (82 percent). Gains and losses are scattered.
@figure reports/figures/fig_c2_map_lst_recent.png | Satellite surface temperature 2024-2025. It follows the broad 2019 heat pattern (Spearman 0.71 with the air temperature rank).
@figure reports/figures/fig_c2_map_lowinc_share.png | Low income share. Hatched hexagons have no residential land (71 analysis hexagons), so the share is missing there.
@figure reports/figures/fig_c2_map_priority_zone_over_canopy.png | The Urban Forest Plan priority zone over canopy 2024. 102 analysis hexagons are at least half inside it, mostly low canopy areas.

## Step 3 relationships

@figure reports/figures/fig_c3_spearman_heatmap.png | Spearman correlations. Impervious cover tracks heat most closely (+0.76). Canopy change is unrelated to canopy level (0.01) and heat (0.07).
@figure reports/figures/fig_c3_scatter_canopy2019_vs_heat_pm.png | Canopy against the 3 pm heat index. The afternoon link is the weakest of the three times of day (F45).
@figure reports/figures/fig_c3_scatter_canopy2024_vs_lst.png | Canopy 2024 against satellite surface temperature. More canopy goes with a cooler surface.
@figure reports/figures/fig_c3_scatter_heat_rank_vs_lst_rank.png | Heat Watch 2019 rank against satellite rank. 23 hexagons are hot in 2019 but cool from space, mostly partial waterfront tiles (F44).

## Step 3 spatial patterns and equity

@figure reports/figures/fig_c4_lisa_heat_rank_2019.png | Local clusters of heat. One hot zone around the harbor (128 hexagons, 104 after the false discovery rate correction) and one cool zone in the southwest (133).
@figure reports/figures/fig_c4_lisa_canopy_change_1924.png | Local clusters of canopy change. Loss clusters in Dorchester, Hyde Park and Mattapan do not survive the false discovery rate correction (F42).
@figure reports/figures/fig_c6_canopy_change_histogram.png | Canopy change 2019 to 2024 centers near zero. With a 0.5 point dead zone: 268 gained, 156 steady, 129 lost.
@figure reports/figures/fig_c7_box_by_lowinc_quintile.png | Canopy and heat by low income quintile. Median canopy falls from 34.6 to 21.2 percent and median heat rank rises from 0.35 to 0.55.
@figure reports/figures/fig_c7_box_by_poc_quintile.png | Canopy and heat by people of color quintile. Canopy moves between 19 and 29 percent with no steady trend.
@figure reports/figures/fig_c8_heat_by_canopy_quintile.png | Heat quintile by canopy quintile. The hot and bare corner holds 65 hexagons; only 22 are in the priority zone.

## Step 4

@figure reports/figures/fig_s4_lists_map.png | Both lists. Protect hexagons sit in the leafy south (Hyde Park, Mattapan, West Roxbury). Plant hexagons sit around the harbor (South Boston, the Waterfront, Charlestown, East Boston).
@figure reports/figures/fig_s4_satellite_check.png | Satellite check. Most plant hexagons stay near the top of the satellite ranks. The three hollow circles are the field check hexagons.
@figure reports/figures/fig_s4_sensitivity_jaccard.png | Sensitivity. The plant list holds up better than the protect list. The protect loss cutoff moves the list most (Jaccard 0.54 at -1.5 points).
@figure reports/figures/fig_s4_stability_map.png | Core and borderline. Borderline plant hexagons sit at the edges of the harbor cluster. The 7 borderline protect hexagons sit near both protect cutoffs.
@figure reports/figures/fig_s4_priority_zone.png | Where the lists fall. Plant hexagons are twice as likely as the city to sit in the priority zone (39 against 18 percent) but less likely to sit in the five focus neighborhoods (23 against 35 percent).

@pagebreak

# 5. Key tables

@table reports/tables/tab_c1_summary.csv | Summary of key variables, 553 analysis hexagons (Step 3) | decimals=1
@table reports/tables/tab_c7_focus_vs_rest.csv | Heat focus neighborhoods compared with the rest of the city (Step 3) | decimals=1 | cols=area,hexagons,canopy_2024,heat_rank,lst_c,heat_index_pm_f,lowinc_share
@table reports/tables/tab_c8_percentiles.csv | Percentiles of canopy 2024 and canopy change 2019 to 2024 (Step 3)
@table reports/tables/tab_s4_by_neighborhood.csv | Protect and plant hexagons by neighborhood and tier (Step 4) | rows=15
@table reports/tables/tab_s4_sensitivity.csv | Sensitivity test, one rule changed at a time (Step 4) | cols=scenario,list_changed,baseline_size,scenario_size,jaccard,n_added,n_dropped
@table reports/tables/tab_s4_validation.csv | Validation and profile of the two lists (Step 4)
@table reports/tables/tab_s4_top10_protect.csv | Top 10 of the protect list (Step 4)
@table reports/tables/tab_s4_top10_plant.csv | Top 10 of the plant list (Step 4)
@table reports/tables/tab_s4_plant_outside_zone.csv | Plant hexagons outside the Urban Forest Plan priority zone (Step 4) | rows=12

@pagebreak

# 6. Findings log rows

All rows so far, by step.

## Steps 1 and 2

@findings 1-2

## Step 3

@findings 3

## Step 4

@findings 4

@pagebreak

# 7. Rule changes and PROJECT_RULES.md

Step 3 added the data rules from `heat_rank_2019_air` on. Step 4 added the scoring rules. The Step 4 review added the core rule, the fixed Tier A cutoff, the 1 percent water note, the field check and the review PDF rule. PROJECT_RULES.md as it stands now:

@include PROJECT_RULES.md

@pagebreak

# 8. Files created or changed

## Step 1 (commit 5909343)

@files EMPTY 5909343

## Step 2 (commit a52494e)

@files 5909343 a52494e

## Step 3 (commit 6eb167b)

@files a52494e 6eb167b

## Step 4 and its review fixes (commits 8ad223c and 89a59e7)

@files 6eb167b 89a59e7

## Since the last commit (this PDF)

@files 89a59e7 d735c9b
