# Step 4: protect list, plant list and satellite check

Status: done, 2026-12-07. All numbers use the 553 analysis hexagons (of 682), unless a line says otherwise.

## What this step does

- It builds two lists from simple rules.
- The **protect list** holds leafy hexagons that recently lost canopy.
- The **plant list** holds hot hexagons with little canopy.
- A **satellite check** asks if each hexagon is still hot in 2024 and 2025 Landsat data. It sets the plant tiers.
- A **sensitivity test** changes one rule at a time and checks how much each list moves.
- Every listed hexagon gets a one-sentence reason in everyday words.

This is a screening tool, not a prediction model. Equity fields and priority zones are shown for comparison only. They never enter a rule.

## How to run

```
.venv/bin/python -I src/build_lists.py
```

- It reads `data/processed/hex_master.gpkg` and `data/interim/landsat_by_scene.csv`. Both come from `src/build_master.py`.
- It runs in about 3 seconds.
- Every cutoff lives in `src/rules.py` (the `Rules` dataclass).
- The list builder is `build_lists(df, rules)` in `src/scoring.py`. It is pure: no file reads or writes, and it does not change its input. One call takes about 6 ms, so the dashboard can call it on every slider move.
- `hex_scored.csv` holds every column `build_lists` needs. The runner checks that `build_lists` on the saved file gives the same lists. So the dashboard does not need the per-scene Landsat file.

## Ranks

All ranks are now computed inside the 553 analysis hexagons. A rank of 0.8 means "hotter than 80 percent of analysis hexagons".

| Rank | How it is built |
|---|---|
| `heat_rank_air_a` (main) | Rank 6 am, 3 pm and 7 pm air temperature, take the mean, rank the mean again |
| `heat_rank_hi_a` | The same with the heat index (sensitivity scenario) |
| `lst_rank_recent_a` | Rank each Landsat scene, take the median over scenes (at least 3), rank again |
| `lst_rank_2024_a`, `lst_rank_2025_a` | The same within each year |

The old all-hexagon ranks are kept as `*_all` columns for reference.

The order of hexagons barely changes (Spearman 0.9998 for heat, 0.9999 for Landsat). The scale does change. The 92 left-out hexagons with heat data include many hot airport hexagons. They push analysis hexagons down in the old ranks. A new rank of 0.80 equals an old rank of about 0.75.

The heat rank and the satellite rank agree well (Spearman 0.71).

## Baseline rules

| Rule | Cutoff | Value in data |
|---|---|---|
| Leafy (protect) | 2019 canopy (2019-2024 file) at or above the 67th percentile | 31.5% canopy |
| Recent loss (protect) | Canopy change 2019-2024 of -1.0 point or less | 87 analysis hexagons |
| Tier A (protect) | Also -1.0 point or less in 2014-2019 (own field) | |
| Hot (plant) | Heat rank 0.80 or higher | 111 analysis hexagons |
| Low canopy (plant) | Canopy 2024 at or below the 20th percentile | 13.0% canopy |
| Still hot (satellite) | Satellite rank 0.6 or higher | |
| Mixed (satellite) | Satellite rank 0.4 to under 0.6 | |
| Shoreline | Partial hexagon, or at least 1% water in the 2024 land cover | 149 analysis hexagons |
| Hot at 3 pm (label only) | Top 20% of 3 pm air temperature | 91.9 F or more |

## List sizes

| List | Tier | Hexagons |
|---|---|---|
| Protect | A: lost cover in both periods | 15 |
| Protect | B: lost cover 2019-2024 only | 20 |
| Protect | Total | **35** |
| Plant | 1: still hot | 47 |
| Plant | 2: mixed (11) or unclear at shoreline (5) | 16 |
| Plant | 3: not confirmed | 3 |
| Plant | Total | **66** |

- The lists share no hexagons.
- Plant: 13 hexagons have no residents. They sort last within their tier. 50 of 66 are also hot at 3 pm.
- Protect: 2 hexagons have no residents. None is hot at 3 pm.

Source: `tab_s4_by_neighborhood`, `fig_s4_lists_map.png`.

### Protect list

- The protect list sits in the leafy south: Hyde Park 17, Mattapan 8, West Roxbury 5, Brighton 2, Dorchester 2 and Jamaica Plain 1.
- Together these hexagons lost 33.9 acres of canopy (net) from 2019 to 2024. The median loss is 1.6 points.
- They are cool places: median heat rank 0.22.

Top 10 (`tab_s4_top10_protect`):

| # | Hexagon | Neighborhood | Tier | Reason |
|---|---|---|---|---|
| 1 | P-28 | Hyde Park | A | 34% tree cover in 2019, lost 3.0 points (1.9 acres) by 2024, and also lost cover from 2014 to 2019. |
| 2 | M-29 | Hyde Park | A | 35% tree cover in 2019, lost 2.8 points (1.7 acres) by 2024, and also lost cover from 2014 to 2019. |
| 3 | Q-27 | Mattapan | A | 36% tree cover in 2019, lost 2.6 points (1.6 acres) by 2024, and also lost cover from 2014 to 2019. |
| 4 | Q-26 | Mattapan | A | 47% tree cover in 2019, lost 2.2 points (1.4 acres) by 2024, and also lost cover from 2014 to 2019. |
| 5 | N-28 | Hyde Park | A | 37% tree cover in 2019, lost 1.9 points (1.2 acres) by 2024, and also lost cover from 2014 to 2019. |
| 6 | O-32 | Hyde Park | A | 40% tree cover in 2019, lost 1.6 points (0.6 acres) by 2024, and also lost cover from 2014 to 2019. |
| 7 | N-32 | Hyde Park | A | 35% tree cover in 2019, lost 1.5 points (0.9 acres) by 2024, and also lost cover from 2014 to 2019. |
| 8 | M-33 | Hyde Park | A | 33% tree cover in 2019, lost 1.4 points (0.8 acres) by 2024, and also lost cover from 2014 to 2019. |
| 9 | P-22 | Jamaica Plain | A | 60% tree cover in 2019, lost 1.3 points (0.8 acres) by 2024, and also lost cover from 2014 to 2019. |
| 10 | R-24 | Mattapan | A | 37% tree cover in 2019, lost 1.2 points (0.8 acres) by 2024, and also lost cover from 2014 to 2019. |

Points are the change in the canopy share of land. Acres are the net canopy change.

### Plant list

- The plant list sits in the dense, hot core and along the harbor: South Boston 12, South Boston Waterfront 12, Charlestown 9, East Boston 8, Allston 5 and Downtown 5. Ten other neighborhoods have 1 to 4 each.
- Median canopy 2024 is 7.2%. Median heat rank is 0.92.

Top 10 (`tab_s4_top10_plant`). Each one is Tier 1 and core:

| # | Hexagon | Neighborhood | Reason |
|---|---|---|---|
| 1 | X-13 | South Boston | Hotter than 9 in 10 hexagons in July 2019, only 3% tree cover, and still hot in 2024 and 2025 satellite data; also hot at 3 pm. |
| 2 | X-11 | Chinatown | Same pattern, only 5% tree cover. |
| 3 | X-15 | South Boston | Same pattern, only 3% tree cover. |
| 4 | U-3 | Charlestown | Same pattern, only 3% tree cover. |
| 5 | AB-12 | South Boston Waterfront | Same pattern, only 7% tree cover. |
| 6 | Y-12 | South Boston Waterfront | Same pattern, only 7% tree cover. |
| 7 | AA-12 | South Boston Waterfront | Same pattern, only 3% tree cover. |
| 8 | Z-11 | South Boston Waterfront | Same pattern, only 7% tree cover. |
| 9 | W-14 | South Boston | Same pattern, only 5% tree cover. |
| 10 | AA-13 | South Boston Waterfront | Same pattern, only 5% tree cover. |

The full sentences are in `plant_list.csv` and the LaTeX table.

## Reasons

- Every listed hexagon has a reason. Each one is under 30 words; the longest is 29.
- Heat is said as "hotter than k in 10 hexagons", never as a raw rank. Canopy is a whole percent. Loss is in points and acres.
- "also hot at 3 pm" and "no residents" are added when they apply.
- Satellite wording:

| Status | Wording |
|---|---|
| still_hot, both years | still hot in 2024 and 2025 satellite data |
| still_hot, not both years | still hot in 2024-2025 satellite data overall |
| mixed | only middling in 2024-2025 satellite data |
| unclear_shoreline | unclear in satellite data at the shoreline |
| not_confirmed | not confirmed hot in 2024-2025 satellite data |

- Tier B protect reasons drop the "also lost cover" clause.
- The plant reasons are close to the 30 word limit. A longer satellite phrase would break the check, which fails loudly.

## Satellite check

The status is computed for all analysis hexagons.

| Group | Still hot | Mixed | Unclear at shoreline | Not confirmed |
|---|---|---|---|---|
| All analysis hexagons (553) | 222 | 110 | 101 | 120 |
| Hot in 2019, heat rank 0.8+ (111) | 78 | 18 | 12 | 3 |
| Plant list (66) | 47 | 11 | 5 | 3 |

- Of the 47 still hot plant hexagons, 45 are still hot in both years. The other two are AC-13 (2024 rank 0.58) and X-9 (2025 rank 0.49).
- Only 3 plant hexagons are not confirmed: AA-10 (South Boston Waterfront), Y-9 and Y-10 (Downtown). None is partial or near water. These are dense downtown blocks. A likely cause is tall buildings: the satellite sees shaded streets and roofs, while the 2019 car traverse measured air at street level. They stay on the list as Tier 3 and need a field check.
- Shoreline caution: the Landsat heat band is collected at 100 m and resampled to 30 m. A 100 m pixel on the shore mixes water and land, which cools the reading. That is why a low satellite rank on a shoreline hexagon counts as "unclear", not "not confirmed".
- The protect list is mostly cool from space (22 not confirmed, 8 shoreline, 4 mixed, 1 still hot), as expected for leafy hexagons.

Source: `fig_s4_satellite_check.png`.

## Sensitivity test

One rule changed at a time from the baseline. Jaccard = hexagons on both lists divided by hexagons on either list.

| Scenario | List | Size (baseline) | Jaccard | Added | Dropped |
|---|---|---|---|---|---|
| Heat index instead of air temperature | plant | 65 (66) | 0.75 | 9 | 10 |
| Plant heat cutoff 0.75 | plant | 75 (66) | 0.88 | 9 | 0 |
| Plant heat cutoff 0.85 | plant | 53 (66) | 0.80 | 0 | 13 |
| Plant canopy cutoff 15th percentile | plant | 53 (66) | 0.80 | 0 | 13 |
| Plant canopy cutoff 25th percentile | plant | 77 (66) | 0.86 | 11 | 0 |
| Ranks over all hexagons (old ranks) | plant | 52 (66) | 0.79 | 0 | 14 |
| Protect leafy cutoff 60th percentile | protect | 43 (35) | 0.81 | 8 | 0 |
| Protect leafy cutoff 75th percentile | protect | 22 (35) | 0.63 | 0 | 13 |
| Protect loss cutoff -0.5 points | protect | 49 (35) | 0.71 | 14 | 0 |
| Protect loss cutoff -1.5 points | protect | 19 (35) | 0.54 | 0 | 16 |

- The plant list is fairly stable. Every plant scenario has a Jaccard of 0.75 or more.
- The heat index scenario moves the plant list the most. It adds 7 East Boston hexagons and drops hexagons in Dorchester, Allston and Charlestown.
- The old ranks scenario only drops hexagons. They sit just above the line (new rank 0.81 to 0.86, old rank 0.75 to 0.80).
- The protect list is less stable. The loss cutoff matters most: many hexagons lost between 1.0 and 1.5 points.
- The sensitivity scenarios for one list never change the other list.
- Hexagon ids added and dropped are in `tab_s4_sensitivity.csv`.

### Stability

Stability = share of that list's scenarios that keep the hexagon. Core = 0.8 or higher.

| List | Scenarios | Core | Borderline |
|---|---|---|---|
| Plant | 6 | 52 (38 kept in 6 of 6, 14 in 5 of 6) | 14 (6 in 4 of 6, 8 in 3 of 6) |
| Protect | 4 | 13 (kept in 4 of 4) | 22 (15 in 3 of 4, 7 in 2 of 4) |

- With 4 protect scenarios, core needs all 4, because 3 of 4 is 0.75.
- The top of the protect list is mostly borderline (7 of the top 10). These hexagons sit near a cutoff. Most have 33 to 37% canopy, just above the leafy line, so the 75th percentile scenario drops them. Others lost less than 1.5 points, so the -1.5 scenario drops them.

Source: `fig_s4_sensitivity_jaccard.png`, `fig_s4_stability_map.png`.

## Validation and profile

| Measure | All analysis hexagons | Protect list | Plant list |
|---|---|---|---|
| Hexagons | 553 | 35 | 66 |
| In Urban Forest Plan priority zone | 102 (18%) | 0 (0%) | 26 (39%) |
| In the five heat focus neighborhoods | 191 (35%) | 10 (29%) | 15 (23%) |
| In heat event hours layer (comparison only) | 148 (27%) | 1 (3%) | 47 (71%) |
| Hexagons with residents | 482 | 33 | 53 |
| Residents | 613,705 | 28,004 | 61,017 |
| Median low income share, hexagons | 21.6% | 19.6% | 17.8% |
| Low income share, all residents | 28.2% | 22.0% | 26.8% |

- **Priority zone.** Plant hexagons are about twice as likely to sit in the Urban Forest Plan priority zone as analysis hexagons overall (39% against 18%). No protect hexagon is in the zone. That is expected, since the zone targets low canopy areas.
- **New places.** 40 plant hexagons are outside the zone: South Boston Waterfront 12, Charlestown 9, South Boston 7, East Boston 6, Dorchester 3, North End 2 and Allston 1. 26 are Tier 1. 12 have no residents. See `tab_s4_plant_outside_zone`.
- **Focus neighborhoods.** The plant list leans less toward the five heat focus neighborhoods (Chinatown, Dorchester, East Boston, Mattapan, Roxbury) than the city does: 23% against 35%. The hottest 2019 air sits in South Boston, the Waterfront and Charlestown. Mattapan has 8 protect hexagons but no plant hexagons.
- **Equity profile.** The median plant hexagon has a lower low income share than the city median (17.8% against 21.6%). Pooled over residents, the plant list is close to the city (26.8% against 28.2%). The lists follow heat and canopy, not income, because equity fields never enter a rule.
- **Heat event hours.** 71% of plant hexagons sit in the 2022 heat event hours layer, against 27% overall. That layer is a different heat product (the Heat Resilience model), so this is an outside check, not a score input.

Source: `tab_s4_validation`, `fig_s4_priority_zone.png`.

## Checks that fail loudly

`check_lists` stops the run if any of these fail. All 12 passed:

1. The protect and plant lists share no hexagons.
2. Every listed hexagon is in_analysis.
3. Every listed hexagon has a reason.
4. Every reason is under 30 words.
5. No reason quotes a raw rank.
6. Unlisted hexagons have no reason.
7. Protect tiers are A or B.
8. Plant tiers are 1, 2 or 3.
9. Protect order runs 1 to 35 with no gaps.
10. Plant order runs 1 to 66 with no gaps.
11. Satellite status is set for analysis hexagons only.
12. `build_lists` on `hex_scored.csv` alone gives the same lists.

## Outputs

Code:

- `src/rules.py`: every cutoff, plus the 10 sensitivity scenarios.
- `src/scoring.py`: `prepare`, `build_lists`, `check_lists`, `sensitivity`.
- `src/build_lists.py`: the runner.

Data (`data/processed/`):

- `hex_scored.csv` and `hex_scored_4326.geojson`: all 682 hexagons with ranks, list, tier, order, reason, stability and satellite status.
- `hex_scored_columns.csv`: what each column means.
- `protect_list.csv` and `plant_list.csv`: one row per listed hexagon, in list order.

Figures (`reports/figures/`):

- `fig_s4_lists_map.png`
- `fig_s4_satellite_check.png`
- `fig_s4_sensitivity_jaccard.png`
- `fig_s4_stability_map.png`
- `fig_s4_priority_zone.png`

Tables (`reports/tables/`, CSV plus LaTeX):

- `tab_s4_by_neighborhood`
- `tab_s4_sensitivity`
- `tab_s4_validation`
- `tab_s4_plant_outside_zone`
- `tab_s4_top10_protect`
- `tab_s4_top10_plant`
- `step4_results.json`

All LaTeX tables compile with booktabs and graphicx, with no overfull boxes.

## Decisions for you

1. **"Contains water" for the shoreline label.** The spec did not set a size. I used at least 1% of the 2024 land cover area (88 hexagons; 179 have any water). With partial hexagons, 149 analysis hexagons count as shoreline. The setting is `shoreline_water_min` in `src/rules.py`.
2. **Protect core needs 4 of 4.** With 0.8 as the cutoff and 4 scenarios, 3 of 4 counts as borderline. A 0.75 cutoff would make 28 protect hexagons core instead of 13. The plant cutoff is not affected (5 of 6 = 0.83).
3. **Tier A cutoff stays fixed.** In the loss cutoff scenarios only the 2019-2024 cutoff moves. The 2014-2019 cutoff for Tier A stays at -1.0.
4. **hot_at_3pm follows the heat measure.** In the heat index scenario the label uses the 3 pm heat index. It never changes list membership.
5. **Old ranks scenario.** Only the heat and satellite ranks switch to the old ranks. Canopy percentiles stay inside the analysis set, because there were no old canopy percentiles.
6. **Three Tier 3 downtown hexagons.** Keep them, or flag them for a field check in the dashboard?

## Limits

- The rules are screening rules. A hexagon on a list is a place to look first, not a finding.
- 2019 heat comes from one July day of car traverses.
- The Landsat thermal band is coarse (100 m), so shorelines and narrow features blur.
- Canopy change uses each assessment's own fields. The two periods are never differenced.
