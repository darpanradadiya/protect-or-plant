title: Protect or Plant: Step 5 review (Streamlit dashboard)
subtitle: ALY6980 Capstone, Fall 2026. A Boston tree canopy and heat screening tool at the hexagon level.
output: reports/pdf/step5_review.pdf
---

# 1. Summary

Step 5 adds a Streamlit dashboard for a city planner in urban forestry and for community members. It shows the Step 4 lists, explains every hexagon in plain words and lets people test the cutoffs. A hexagon is a 62-acre tile. Boston has 682 of them. 553 are screened.

- **Run it:** `.venv/bin/streamlit run app/app.py` from the project folder, then open the address it prints (usually http://localhost:8501).
- **7 pages:** Overview, Map explorer, Protect list, Plant list, Rules lab, Hexagon lookup and About the data.
- **Same numbers as Step 4:** 553 screened, protect 35 (Tier A 15, B 20), plant 66 (Tier 1 47, Tier 2 16, Tier 3 3). The Rules lab calls `build_lists` from `src/scoring.py` on every slider move.
- **Tests:** 24 of 24 pass (Streamlit AppTest). Every page loads on its own and through the app menu. A Rules lab slider at 90 shrinks the plant list, and the reset button brings back 35 and 66.
- **Screenshots:** all 7 pages were captured from the running app with Playwright (Section 4). A real click on the lookup map opened the right card.
- **Small and tracked:** the app reads `hex_scored.csv` (388 KB), `hex_master.csv` (2.0 MB) and three map files in `data/app` (400 KB in all). No API keys or tokens. The basemap is free CARTO tiles.
- **Not deployed.** `app/requirements.txt` holds the six packages the app needs for Streamlit Community Cloud.
- **No rule changed.** `src/scoring.py` gained only explanation helpers. A rerun of `src/build_lists.py` left every Step 4 output unchanged.

# 2. Decisions needed

**No decisions are open.** You settled all four in review. The table records them.

| # | Decision | Your choice | What changed |
|---|---|---|---|
| 1 | When to deploy | Today, after the GitHub setup | Nothing deployed by me. The deploy clicks are in the README. |
| 2 | Plant Tier 3 color on the app maps | Keep white with an orange edge | The legend now shows a white hexagon with an orange edge. A legend-only marker shares a legend group with the map shapes, so a click still hides or shows them (Figure 1). Other outlined groups got the same fix. |
| 3 | Equity lens default | Off | Already off. No change needed. |
| 4 | Accent color | Neutral (commit 834258b) | Sliders, filter chips, radio buttons and tabs use `UI_ACCENT` from `src/plot_style.py` (#4d4d4d). The lookup status box is blue, because green means protect. |

**Other fixes after review.**

- Overview: two metric labels were cut off. They now read "Residents covered" and "Plant list in priority zone". A browser check found no cut-off metric label on any page at 1440 px.
- Hexagon lookup: "Net tree cover lost" showed 0.00 acres for hexagons that gained cover. It is now the signed net change. X-13 shows +0.3 acres (Figure 6). P-28 shows a loss.


# 3. Checks run and results

## Dashboard tests (`tests/test_app.py`, 24 of 24 pass)

| Test | What it checks | Result |
|---|---|---|
| All seven pages exist | The 7 page files are in `app/views` | Pass |
| Page loads (7 tests) | Each page runs on its own with no error and has a title | Pass |
| Page loads through the menu (7 tests) | Each page runs from `app/app.py` after a page switch | Pass |
| Overview headline numbers | 553 screened, 35 protect, 66 plant | Pass |
| Rules lab slider | Heat cutoff 90 gives fewer than 66 plant hexagons. Loss cutoff 2.0 gives fewer than 35 protect hexagons. Reset gives 66 and 35 again | Pass |
| Equity lens | Same hexagons, re-sorted by low income share, with the "not part of the rule" note | Pass |
| Hexagon lookup | AA-10 opens as Plant Tier 3 with "Field check suggested" | Pass |
| Map explorer | All 6 layers draw. Picking Dorchester and the zone outline shows fewer than 553 hexagons | Pass |
| List filters | Protect Tier A alone shows 15 rows. "Only places with residents" keeps only hexagons with residents | Pass |
| Theme accent | `.streamlit/config.toml` uses `UI_ACCENT` from `src/plot_style.py`, which is not a list color | Pass |
| Signed net change | X-13 shows a gain (+) in acres and P-28 a loss (-) | Pass |
| Legend marker | Plant Tier 3 has one legend-only marker with the orange edge, and its map shapes are hidden from the legend | Pass |

Run with `.venv/bin/python -m pytest tests` (about 19 seconds).

## Other checks

- **Lean requirements.** All 7 pages ran with geopandas, shapely, pyproj, rasterio, scipy, statsmodels, libpysal, esda and the other pipeline-only packages blocked. 0 errors. The app needs only streamlit, plotly, pandas, numpy, matplotlib and requests.
- **Step 4 outputs unchanged.** `src/build_lists.py` rerun after the `src/scoring.py` additions: protect 35, plant 66, core 28 and 52. Git shows no changed file in `data/processed` or `reports`.
- **Real browser.** The app ran locally (`streamlit run`) and Playwright opened all 7 pages in Chromium at 1440 px wide. Every page rendered, and every map loaded its tiles.
- **Map click.** Three clicks on the lookup map opened T-26 (Mattapan), M-20 (Jamaica Plain) and Y-13 (South Boston). The clicked hexagon gets a black outline (Figure 7). Rerun after the legend fix: same result.
- **Map files.** All 682 hexagon IDs are in `data/app/hexagons_4326.geojson`. For screened hexagons the simplified area is within 0.99 percent of the true area (F56).
- **Plain words.** Reasons and cards use phrases such as "hotter than 9 in 10 hexagons". No raw ranks are shown. The lookup card gives one line per rule with its cutoff and a Yes or No.
- **Note on the sandbox.** The local server could not open a port inside the coding sandbox, so it ran outside it for the screenshots. This does not affect the app.

@pagebreak

# 4. Figures

All figures are screenshots of the running app at 1440 px wide.

@figure reports/figures/step5_app_overview.png | Overview. Five headline numbers, three findings computed live from the data, and both lists on one map. Notice the plant cluster around the harbor and the protect cluster in the leafy south. The legend shows Tier 3 as a white hexagon with an orange edge. | width=0.78
@figure reports/figures/step5_app_map.png | Map explorer, tree cover 2024 layer. One layer at a time, with a neighborhood filter that zooms the map and an optional priority zone outline. | width=0.78
@figure reports/figures/step5_app_protect.png | Protect list. Reasons wrap so they can be read in full. Filters for tier, stability and neighborhood, and a CSV download of the filtered table. | width=0.78
@figure reports/figures/step5_app_plant.png | Plant list. Adds the satellite check, residents and field check columns. Filter chips use the neutral gray accent, so red and orange appear only on the map. | width=0.78
@figure reports/figures/step5_app_rules.png | Rules lab at the baseline. Both lists show "same as baseline" and an overlap of 1.00. Moving a slider redraws the map with kept, added and dropped hexagons. | width=0.78
@figure reports/figures/step5_app_lookup.png | Hexagon lookup for X-13, the top of the plant list. Each rule gets one line with its cutoff and a Yes or No, then the satellite result per year. | width=0.78
@figure reports/figures/step5_app_lookup_click.png | The same page after a click on the map. Y-13 opened: hot, but tree cover of 15.9 percent is above the 13.0 percent cutoff, so it is not listed. | width=0.78
@figure reports/figures/step5_app_about.png | About the data. Sources with data dates, download dates and licenses from the data log, the rules in plain words, and the main data issues with findings log IDs. | width=0.78

@pagebreak

# 5. Key tables

## Pages and the user questions they answer

| Page | Question it answers | Main parts |
|---|---|---|
| Overview | What did the tool find? | 5 numbers, 3 findings, map of both lists |
| Map explorer | Where are canopy, heat and income high or low? | 6 layers, neighborhood filter, priority zone outline |
| Protect list | Which leafy places are losing trees? | Table, filters, stability, CSV download, map |
| Plant list | Which hot, bare places need trees first? | Table, satellite check, residents, field check, equity lens, CSV, map |
| Rules lab | What if the cutoffs were different? | 4 sliders, heat measure switch, overlap with the baseline, change map, reset |
| Hexagon lookup | Why is this place on a list or not? | Card with every rule check, satellite per year, key values, context |
| About the data | Where does the data come from, and how far can I trust it? | Sources, dates, licenses, rules in plain words, main data issues |

## Files the app reads

| File | Size | What it holds |
|---|---|---|
| `data/processed/hex_scored.csv` | 388 KB | Every `build_lists` input, the lists, reasons, tiers and stability |
| `data/processed/hex_master.csv` | 2.0 MB | A few extra context columns (temperatures by time of day, social shares) |
| `data/app/hexagons_4326.geojson` | 224 KB | Hexagon outlines, simplified, display only |
| `data/app/neighborhoods_4326.geojson` | 76 KB | 26 neighborhood outlines |
| `data/app/priority_zone_4326.geojson` | 100 KB | Urban Forest Plan priority zone outline |
| `data/DATA_LOG.csv`, `reports/findings_log.md` | small | Sources, licenses and data issues on the About page |

## Rules lab controls (all from `src/rules.py`)

| Control | Range | Baseline | Rule field |
|---|---|---|---|
| Plant: hot cutoff (percent of hexagons) | 60 to 95 | 80 | `plant_heat_min` |
| Plant: few trees cutoff (barest percent) | 5 to 40 | 20 | `plant_canopy_pctile` |
| Plant: heat measure | Air or heat index | Air | `heat_measure` |
| Protect: leafy cutoff (percentile) | 50 to 90 | 67 | `protect_leafy_pctile` |
| Protect: loss cutoff (points) | 0.25 to 3.0 | 1.0 | `protect_loss_max` |

# 6. Findings log rows

@findings 5

# 7. Rule changes and CLAUDE.md changes

No scoring rule changed. `src/rules.py` is untouched in Step 5. `src/plot_style.py` gained `UI_ACCENT`, the neutral dashboard accent. CLAUDE.md gained a short Dashboard section:

@include CLAUDE.md#Dashboard (Step 5)

@pagebreak

# 8. Files created or changed

Compared with commit d735c9b (the PDF builder and catch-up PDF). This covers the Step 5 commit (26a65f3), the accent color change (834258b) and the final review fixes. This PDF is updated in the same commit.

@files d735c9b
