# Step 3 EDA report

Generated on 2026-12-07 from `src/eda.py`. Inputs: `data/processed/hex_master.gpkg` (rebuilt in Step 3).

## Scope

- **553 of 682 hexagons are in the analysis** (`in_analysis = True`). All numbers below use these 553 only.
- 129 are left out: tiny land slivers (65), Logan Airport (34), Harbor Islands (51), no Heat Watch data (37), mostly water (5). Many have more than one reason. The full breakdown is in `reports/step2_cleaning_report.md` ("Step 3 changes and the analysis set").
- 89 partial hexagons (10 to 50 percent land) stay in. 71 analysis hexagons have no residential land, so their social vulnerability shares are missing. Equity results use the 482 hexagons with residents.
- Ranks (`heat_rank_2019`, `lst_rank_recent`) were computed over all hexagons with data, before the exclusions. See decision 1.

## Step 3 data changes in brief

- Airport: 34 hexagons where Logan Airport covers at least half the land. The airport area is 57 Massport parcels in East Boston (2,014 acres), not a drawn box. Port land such as Conley Terminal and the Marginal Street waterfront is left out. List: AD-6, AD-7, AD-8, AE-5, AE-6, AE-7, AE-8, AF-6, AF-7, AF-8, AF-9, AG-5, AG-6, AG-7, AG-8, AG-9, AG-10, AH-5, AH-6, AH-8, AH-9, AH-10, AH-11, AH-12, AI-5, AI-8, AI-9, AI-10, AJ-5, AJ-9, AJ-10, AK-8, AK-9, AK-10.
- Mixed Use added to the residential weight: hexagons with no residential land went from 194 to 185, and unplaced people went from 5,726 (5 tracts) to 1,996 (4 tracts). Most of the remaining 1,996 live in one South Boston tract (1,893).
- `heat_rank_2019_air` added. LEP dropped. TotChild stored as `children_share_u18`. Priority zone yes/no cutoff is now 0.5. Landsat ranks need 3 or more scenes.
- Every data issue so far is in `reports/findings_log.md`.

## Top findings

1. **Less canopy goes with more heat, but mostly in the morning and evening.** Canopy 2024 and `heat_rank_2019` have a Spearman correlation of -0.74. By time of day, canopy correlates -0.79 with the morning heat index, -0.73 with the evening, and only -0.45 with the 3 pm afternoon peak. Impervious cover tracks heat even more closely (+0.76). Source: `fig_c3_spearman_heatmap.png`, `fig_c3_scatter_canopy2019_vs_heat_pm.png`, `tab_c3_canopy_vs_heat_by_time`.

2. **Heat and canopy are strongly clustered in space.** Global Moran's I is 0.87 for `heat_rank_2019`, 0.73 for canopy 2024, 0.67 for `lst_rank_recent` and 0.27 for canopy change 2019-2024. All four have a pseudo p-value of 0.001 (999 permutations, the smallest possible). Source: `tab_c4_morans_i`.

3. **There is one large hot zone and one large cool zone.** Local Moran's I finds 128 hot spot hexagons (104 after a false discovery rate correction) around the harbor: East Boston (23), South Boston (22), Charlestown (17), the South Boston Waterfront (13), Dorchester (11), and the Back Bay, South End and Downtown (7 each). It finds 133 cool spots (99 after correction), mostly in West Roxbury (43), Jamaica Plain (32), Brighton (18) and Hyde Park (17). Only 1 hexagon is a hot outlier. Source: `fig_c4_lisa_heat_rank_2019.png`, `tab_c4_lisa_counts`.

4. **Most hexagons gained a little canopy from 2019 to 2024, but losses repeat in some places.** With a dead zone of 0.5 points: 268 gained, 156 steady, 129 lost. The analysis set gained 1,014 acres and lost 899 acres of canopy, a net gain of 115 acres. 82 percent of hexagons changed by less than 2 points. 58 hexagons lost more than 0.5 points in both periods, each measured by its own change field. Source: `fig_c6_canopy_change_histogram.png`, `tab_c6_canopy_change_counts`.

5. **Canopy loss clusters are weak.** 73 hexagons form loss clusters at p < 0.05, mostly in Dorchester (24), Hyde Park (18) and Mattapan (14), plus a smaller group in Brighton and Allston (9). None of these clusters survive a false discovery rate correction. Canopy change is also unrelated to canopy level (rho 0.01) and to heat (rho 0.07). So the protect list needs its own rule and cannot borrow the plant list logic. Source: `fig_c4_lisa_canopy_change_1924.png`, `fig_c2_map_canopy_change_1924.png`, `tab_c3_spearman`.

6. **The satellite mostly agrees with Heat Watch, and agrees more with air temperature.** `heat_rank_2019` and `lst_rank_recent` correlate at 0.59. The air temperature version (`heat_rank_2019_air`) correlates at 0.71. 23 hexagons are hot in 2019 (rank above 0.7) but cool from space (rank below 0.4). They are mostly waterfront pieces: 15 are partial, with a median land share of 0.41 against 1.00 overall. Source: `fig_c3_scatter_heat_rank_vs_lst_rank.png`, `fig_c3_scatter_canopy2024_vs_lst.png`, `tab_c3_spearman`.

7. **The hottest places change with the time of day.** Each period's hottest 20 percent holds 111 hexagons. Only 58 are in the top 20 percent at all three times, and 178 are in it at least once. The morning and evening lists overlap most (84). The afternoon list is the most different: 40 hexagons are hot only at 3 pm. Source: `tab_c5_top20_pairwise`, `tab_c5_top20_pattern`.

8. **Lower income areas have less canopy and more heat. The people of color share shows no steady pattern.** From the lowest to the highest low income quintile, median canopy falls from 34.6 to 21.2 percent and median heat rank rises from 0.35 to 0.55. Across people of color quintiles, median canopy moves between 19 and 29 percent with no trend. Source: `fig_c7_box_by_lowinc_quintile.png`, `fig_c7_box_by_poc_quintile.png`, `tab_c7_quintile_medians`.

9. **The five heat focus neighborhoods have less canopy and rank hotter, but their afternoon air is about the same.** Chinatown, Dorchester, East Boston, Mattapan and Roxbury together have 23.7 percent canopy against 30.5 percent in the rest of the city (land weighted, 2024). Their mean heat rank is 0.53 against 0.45, and Landsat is about 0.7 C warmer (37.1 against 36.4 C). The mean afternoon heat index is almost the same (96.4 against 96.3 F). Chinatown stands out: 5.1 percent canopy and a mean heat rank of 0.97. Source: `tab_c7_focus_vs_rest`, `tab_c7_neighborhood_summary`.

10. **The hot and low canopy corner holds 65 hexagons.** In the 5x5 table, 65 hexagons are in both the hottest fifth and the least canopy fifth (under 13 percent canopy). Most are in East Boston (14), South Boston (12), the South Boston Waterfront (11) and Charlestown (8). 16 of them have no residents. Their median satellite rank is 0.77, so most are still hot in 2024-2025. Only 22 of them are in the Urban Forest Plan priority zone. Source: `fig_c8_heat_by_canopy_quintile.png`, `tab_c8_heat_by_canopy_quintile`.

## A note on p-values

Nearby hexagons are alike (finding 2). That means the 553 hexagons are not 553 independent observations. The simple p-values from Spearman tests (all far below 0.001 here) look much stronger than they are. Read the correlations as sizes of association, not as proof. The LISA maps use permutation tests, and the false discovery rate counts show which local clusters hold up.

## Spatial autocorrelation (C4)

Queen contiguity, row standardized, 999 permutations, seed 42. No analysis hexagon is without neighbors (no islands). Each has 1 to 6 neighbors (mean 5.2). The network has 3 connected parts: the mainland (509 hexagons) and two pieces of East Boston (37 and 7), which the airport splits apart.

| variable | Moran's I | expected I | z (simulated) | pseudo p |
|---|---|---|---|---|
| Canopy 2024 (% of land) | 0.725 | -0.002 | 26.7 | 0.001 |
| Canopy change 2019-2024 (points) | 0.267 | -0.002 | 10.2 | 0.001 |
| Heat rank 2019 (heat index) | 0.869 | -0.002 | 32.5 | 0.001 |
| Surface temperature rank 2024-25 | 0.672 | -0.002 | 24.0 | 0.001 |

## Step 4 inputs (C8)

Heat rank 2019 quintile (rows, H5 hottest) by canopy 2024 quintile (columns, C1 least canopy). Hexagon counts, 553 analysis hexagons.

| heat quintile | C1 (0.0-13.0%) | C2 (13.1-21.2%) | C3 (21.3-28.8%) | C4 (28.9-38.9%) | C5 (38.9-96.4%) | total |
|---|---|---|---|---|---|---|
| H5 (0.73-1.00) | **65** | 30 | 10 | 6 | 0 | 111 |
| H4 (0.54-0.73) | 30 | 42 | 26 | 11 | 1 | 110 |
| H3 (0.40-0.54) | 6 | 26 | 40 | 34 | 5 | 111 |
| H2 (0.25-0.40) | 4 | 9 | 25 | 44 | 28 | 110 |
| H1 (0.02-0.24) | 6 | 3 | 10 | 15 | 77 | 111 |
| total | 111 | 110 | 111 | 110 | 111 | 553 |

Percentiles, 553 analysis hexagons:

| percentile | canopy 2024 (% of land) | canopy change 2019-2024 (points) |
|---|---|---|
| 10 | 7.4 | -1.40 |
| 20 | 13.0 | -0.70 |
| 25 | 15.5 | -0.42 |
| 33 | 18.4 | -0.08 |
| 50 | 24.7 | +0.46 |
| 67 | 31.6 | +1.07 |
| 75 | 36.0 | +1.37 |
| 80 | 38.9 | +1.62 |
| 90 | 50.2 | +2.35 |

## Decisions needed for Step 4

1. **Re-rank inside the analysis set?** `heat_rank_2019` and `lst_rank_recent` were ranked over all hexagons with data, including the airport and Harbor Islands. Re-ranking over the 553 would make 0 to 1 mean "coolest to hottest analysis hexagon".
2. **Heat index or air temperature for the main heat rank?** The air temperature version agrees better with the satellite (0.71 against 0.59) and with canopy (-0.78 against -0.74). The heat index is the published product name.
3. **Combined rank or peak period?** The afternoon list differs most from the others (finding 7). Keep the mean of the three ranks, or add an afternoon flag?
4. **Dead zone for canopy change.** 0.5 points gives 129 losing hexagons. 1.0 point gives 87. Which one?
5. **Protect list rule.** "Leafy" cutoff (for example, the 67th percentile, 31.6 percent, or the 75th, 36.0 percent). "Recent loss" cutoff (for example, below -0.5 points, or the 20th percentile, -0.70). Should loss in both periods (58 hexagons) count as a stronger reason?
6. **Plant list rule.** The H5 by C1 corner gives 65 hexagons. Use quintiles, or other cutoffs (for example, heat rank above 0.8 and canopy below 15 percent)?
7. **Hexagons with no residents on the plant list.** 16 of the 65 corner hexagons have no residential land. Keep them, flag them, or drop them?
8. **Waterfront mismatch.** 23 hexagons are hot in 2019 but cool from space, mostly partial waterfront pieces. How should the satellite check treat them?

## Files

Figures (`reports/figures/`, PNG, 300 dpi):

- C2 maps: `fig_c2_map_canopy_pct_2024.png`, `fig_c2_map_canopy_change_1924.png`, `fig_c2_map_heat_pm_2019.png`, `fig_c2_map_lst_recent.png`, `fig_c2_map_lowinc_share.png`, `fig_c2_map_priority_zone_over_canopy.png`
- C3: `fig_c3_scatter_canopy2019_vs_heat_pm.png`, `fig_c3_scatter_canopy2024_vs_lst.png`, `fig_c3_scatter_heat_rank_vs_lst_rank.png`, `fig_c3_spearman_heatmap.png`
- C4: `fig_c4_lisa_heat_rank_2019.png`, `fig_c4_lisa_canopy_change_1924.png`
- C6: `fig_c6_canopy_change_histogram.png`
- C7: `fig_c7_box_by_lowinc_quintile.png`, `fig_c7_box_by_poc_quintile.png`
- C8: `fig_c8_heat_by_canopy_quintile.png`

Tables (`reports/tables/`, CSV plus LaTeX with booktabs; tables with 7 or more columns use `\resizebox`, so load the `graphicx` package):

- `tab_c1_summary`, `tab_c3_spearman`, `tab_c3_canopy_vs_heat_by_time`, `tab_c4_morans_i`, `tab_c4_lisa_counts`, `tab_c5_top20_pairwise`, `tab_c5_top20_pattern`, `tab_c6_canopy_change_counts`, `tab_c7_quintile_medians`, `tab_c7_focus_vs_rest`, `tab_c7_neighborhood_summary`, `tab_c8_heat_by_canopy_quintile`, `tab_c8_percentiles`
- `eda_results.json` holds every number used above.

Colors: greens for canopy, oranges and reds for heat, brown to blue-green for canopy change, purples for social vulnerability. All palettes are colorblind safe. The LISA cluster colors were checked with a colorblind simulation (every pair at least 10 apart in OKLab units). The palettes live in `src/plot_style.py` for reuse in the dashboard.
