title: Protect or Plant: Step 9 review (final presentation)
subtitle: ALY6980 Capstone, Fall 2026. A Boston tree canopy and heat screening tool at the hexagon level.
output: reports/pdf/step9_review.pdf
---

# 1. Summary

Step 9 builds the final presentation. It also brings back the tree cover change layer and finishes the report update. No data, rule or list changed. The analysis set is still 553 of 682 hexagons, with 35 on the protect list and 66 on the plant list.

- **Part A, dashboard.** Explore now has six map layers. The new one, Tree cover change, shows the change from 2019 to 2024 in brown to green, with the legend "brown = lost cover, green = gained" (Figure 1). Test screenshots are no longer tracked. They now go to `reports/figures/test_runs/`, which git ignores. The 27 screenshots that the Step 8 review PDF uses stay tracked. Git history was not rewritten. All 32 app tests and 21 browser tests pass. No page scrolls at any of the five screen sizes. The live app passed its smoke test after the push.
- **Part B, report.** Items 1 to 4 were already done before this step (commit dc3b9d3). The executive summary already named the four plant areas. The advice already started site visits in the 47 Tier 1 hexagons. The income figure already used the final heat rank. The Section 8 equity paragraph was already rewritten from our own data. Only item 5 needed edits: four places now describe six layers, the live link and the new test count (Section 9). The report check passes with 115 claims and 0 mismatches. The PDF has 34 pages, 0 errors and 0 overfull boxes.
- **Part C, presentation.** `presentation/protect_or_plant_presentation.pptx` has 35 slides: 19 main slides, a Backup divider and 15 backup slides. Planned time is 18:00, with a 3-minute live demo on slide 16. Every main slide has speaker notes with a target time. The notes read in about 16:11 at 135 words a minute, and the demo clicks fill the rest. The speaker script and 12 Q&A answers are in `presentation/`. A PDF copy of the deck, without notes, is `presentation/protect_or_plant_presentation.pdf`.
- **Checks.** `src/check_presentation.py` passes with 0 failures. It checked 62 number claims against the outputs, found 0 unmatched numbers, and matched 66 citations to the 14 references the deck cites. Every slide was rendered and checked by eye (Figures 6 to 11).
- **Live demo rehearsal.** `tests/e2e/demo_shots.py` ran the demo script on the live app at 1366x768 and passed. The first load took 8.7 seconds.

## Part B: the two income passages, in full

Section 6.1, the income sentences:

Canopy and heat also follow income, but the groups overlap a lot (Figure 5 in the report). I split the 482 hexagons with residents into five equal groups. Group 1 has the smallest low income share, and group 5 the largest. Median cover drops from 34.6 percent (group 1) to 21.2 percent (group 5). The median final heat rank rises from 0.24 to 0.66. The rank correlation of canopy with low income share is only -0.24. For heat it is 0.33.

Section 8, the equity paragraph. The paragraph before it says the plant list follows heat to the harbor. Its median low income share is 17.8 percent, against 21.6 percent overall.

This is not a flaw in the rules. It is what the 2019 heat data shows. But it matters for how planners use the list. Housing history shaped where heat falls in US cities (Hoffman et al., 2020). In Boston, lower income hexagons do run hotter than average (Figure 5 in the report). The highest low income group has a median heat rank of 0.66. The median for all hexagons is 0.50. Yet most of that group sits below the plant cutoff of 0.80. Of its 97 hexagons, 76 fall below it. Only 12 are on the plant list. So a strict heat cutoff can skip hot, lower income places. That is why I kept equity fields as context and added the equity lens. Planners should read the plant list next to the priority zones. The zones already weigh equity. The plant list adds where heat still holds today.

## Slide plan

| # | Slide title | Time |
|---|---|---|
| 1 | Protect or Plant: A Screening Tool for Boston's Tree Canopy and Heat | 0:30 |
| 2 | Boston is getting hotter, and the heat is uneven | 0:50 |
| 3 | Two jobs: protect the trees we have, and plant where cover is thin | 0:50 |
| 4 | Each audience finds its answer on one dashboard page | 0:45 |
| 5 | 553 of Boston's 682 hexagons had data good enough to screen | 0:50 |
| 6 | I checked the data before trusting it | 1:00 |
| 7 | Six steps turn open city data into two short lists | 1:00 |
| 8 | Tree cover and heat mirror each other across Boston | 0:50 |
| 9 | Heat clusters around the harbor | 0:50 |
| 10 | Lower income areas have less shade and more heat | 1:00 |
| 11 | Two plain rules decide each list | 1:00 |
| 12 | 35 places to protect in the leafy south, 66 to plant by the harbor | 0:50 |
| 13 | Most plant list hexagons are still hot from space | 1:00 |
| 14 | The plant list holds up; the protect list is less stable | 0:50 |
| 15 | The tool agrees with the city's priority zones and adds 40 new places | 1:00 |
| 16 | Live demo: where to look first, and why | 3:00 |
| 17 | Six limits shape how planners should read the lists | 0:50 |
| 18 | Start site visits where the flags are strongest | 0:50 |
| 19 | Thank you. Questions? | 0:15 |
| 20 to 35 | Backup: top 10 tables, data issues, ranks, Moran's I, 8 demo screenshots, references | |

@pagebreak

# 2. Decisions needed

## Decision 1. Heat and canopy colors on slides 8 and 9

Your Step 9 rule says green and red only mean the two lists. Your figure rule says greens for canopy and oranges to reds for heat. The two rules meet on slide 8 (tree cover in greens, heat in reds) and slide 9 (hot spots in red, cool spots in blue). See Figure 6.

- **Option A (recommended):** keep the report colors. The same colors are in the report and on the dashboard layers the audience sees in the demo. Each map has its own title and legend in plain words. List slides use the deeper list colors with text labels.
- **Option B:** recolor heat and canopy on the slides only, for example purple for heat and gray for canopy. The slides would then not match the report or the dashboard.

## Decision 2. Speaking time

The notes hold about 16:11 of speech at 135 words a minute, for 18:00 planned (Table 1). The 3-minute demo has 141 seconds of words. The rest of the demo is clicks and waiting.

- **Option A (recommended):** keep the notes. Pauses, slide changes and questions during the demo fill the gap. Rehearse once with a timer. If the run ends under 17 minutes, slow down on slides 10 and 15.
- **Option B:** add about 250 words to the notes.

## Decision 3. Words on main slides

Your rule says at most about 30 words. Seven main slides carry 31 to 35 words (Table 2). The check allows up to 35. List numbers do not count.

- **Option A (recommended):** accept up to 35. Each of these slides shows one short list or table, and every item is needed for the talk.
- **Option B:** cut them to 30. Some rule wording on slide 11 would shorten, and slide 7 would lose its step details.

## Decision 4. Check the deck in PowerPoint before class

The renders come from macOS Quick Look, not PowerPoint. PowerPoint is installed on this Mac, but I did not drive it, since that needs your permission for app control. Quick Look drew all 35 slides with no overflow or overlap. Small font and spacing differences are still possible in PowerPoint.

- **Option A (recommended):** open the .pptx in PowerPoint once and page through it. Present from the .pptx, so the speaker notes show in presenter view. Keep the PDF on a USB stick as a backup.
- **Option B:** present from the PDF. It has no speaker notes.

@pagebreak

# 3. Checks run and results

| Check | Result |
|---|---|
| AppTest (`tests/test_app.py`) | 32 of 32 pass in 9.4 seconds, rerun after all Step 9 changes. A new test checks the Tree cover change layer: its color range of -4 to +4 points, the brown to green colors, the hexagon count and the legend text |
| Browser tour (`tests/e2e`) | 21 of 21 pass in 406 seconds. Each screen size checks 22 page states, one more than in Step 8, and runs 13 groups of actions, including all 6 map layers (Table 3) |
| No page scroll | 0 of 110 states scroll, up, down or sideways (22 states x 5 sizes) |
| Console errors | 0 at every size |
| axe-core 4.14.1 and keyboard | 0 violations in 12 runs. 137 tab stops. Every control was reached and every stop showed a focus ring |
| Speed | First load 2.6 seconds warm. A layer change takes 0.16 seconds (Table 4) |
| Live smoke test (`tests/e2e/live_smoke.py`) | Pass at 1366x768 (7.3 s first load) and 1920x1080 (10.5 s). Each size showed 3 pages, 553, 35 and 66, no page scroll and no app console errors. It now passes only when the live layer list matches the local one, all six layers. The 4 other console errors came from the Streamlit Cloud page, not the app |
| Live demo rehearsal (`tests/e2e/demo_shots.py`) | Pass on the live app at 1366x768. Every click in the demo script did what the script says. With the hot cutoff at 85 percent, the plant list has 53 hexagons. Reset brings it back to 66 (Table 5) |
| Report checks (`src/check_report.py`) | Pass. 115 claims, 0 mismatches. 447 numbers scanned, 0 unmatched. 0 long sentences, 0 dashes, 0 bold terms in paragraphs. Every figure and table is referenced. All 25 references are cited. Two new claims check the layer count and the app test count against the code |
| Report build (XeLaTeX) | 34 pages, 0 errors, 0 overfull boxes |
| Presentation checks (`src/check_presentation.py`) | Pass, 0 failures (Table 6) |
| Slide renders | 35 of 35 slides rendered with Quick Look at 2000 px wide and checked by eye. No overflow, no overlap, no cut-off text |
| Before the push | No secrets, nothing in `data/raw`, and no file over 50 MB. The largest new file is the deck, at 9.4 MB |

@pagebreak

# 4. Figures

## Part A: the new layer

@figure reports/figures/step9/layer_tree_cover_change_1366x768.png | The Tree cover change layer at 1366x768. Brown hexagons lost cover from 2019 to 2024, green ones gained. The legend sits above the map in plain words. The page does not scroll. | width=0.9
@figure reports/figures/step9/layer_tree_cover_change_1920x1080.png | The same layer at 1920x1080. Losses cluster in the leafy south, where the protect list sits. | width=0.8
@figure reports/figures/step9/live_explore_1920x1080.png | The live app at 1920x1080 after the push. The layer bar shows all six layers. | width=0.8

## Part B: refreshed report figures

@figure report/figures/step8_app_explore.png | Report Figure 11, retaken: the Explore page, now with six layers in the layer bar. | width=0.8
@figure report/figures/step8_app_card.png | Report Figure 12, retaken: the Selected hexagon tab for X-13. | width=0.8

@pagebreak

## Part C: every slide

@figure reports/figures/step9/slides_01_06.png | Slides 1 to 6. The title slide has a QR code for the live app. Slide 4 maps each audience to one dashboard page. Slide 6 lists five data checks. | width=0.95
@figure reports/figures/step9/slides_07_12.png | Slides 7 to 12. Slide 7 is a native flowchart, not a picture. Slides 8 and 9 use the report's heat and canopy colors (Decision 1). | width=0.95
@figure reports/figures/step9/slides_13_18.png | Slides 13 to 18. Slide 16 is the live demo, with a screenshot and a QR code as a fallback if the app is slow. | width=0.95
@figure reports/figures/step9/slides_19_24.png | Slides 19 to 24. Backup starts at slide 20, with the top 10 tables, data issues and how ranks work. | width=0.95
@figure reports/figures/step9/slides_25_30.png | Slides 25 to 30. Moran's I, then the demo screenshots in demo order. | width=0.95
@figure reports/figures/step9/slides_31_35.png | Slides 31 to 35. The last demo screenshots and the 14 references in APA 7 style. | width=0.95

## Part C: slide versions of the figures

All nine are new versions of report figures, made larger and simpler for slides by `src/slide_figures.py`. They have no titles, since the slide title says the point, and they use 16 to 18 point Arial.

@figure presentation/figures/slide_analysis_set.png | Slide 5: the 553 screened hexagons in gray, with Logan Airport and the Harbor Islands labeled as left out. | width=0.6
@figure presentation/figures/slide_canopy_map.png | Slide 8, left: tree cover in 2024, one green ramp. | width=0.45
@figure presentation/figures/slide_heat_map.png | Slide 8, right: the final heat rank, one red ramp. | width=0.45
@figure presentation/figures/slide_lisa.png | Slide 9: hot spots (141) and cool spots (166). The one hexagon of a mixed type shows as no cluster. | width=0.6
@figure presentation/figures/slide_income.png | Slide 10: median tree cover and heat rank by low income group, as bars instead of boxes. Group 5 is dark to draw the eye. | width=0.8
@figure presentation/figures/slide_lists_map.png | Slide 12: both lists by tier, with text labels in the legend. | width=0.6
@figure presentation/figures/slide_satellite.png | Slide 13: the satellite check scatter, with the still hot and mixed lines labeled. | width=0.6
@figure presentation/figures/slide_sensitivity.png | Slide 14: how much each scenario's list overlaps the official one. | width=0.7
@figure presentation/figures/slide_priority.png | Slide 15: the share of plant list hexagons and of all hexagons in three city priority measures. | width=0.7

@figure reports/figures/step9/demo_steps.png | The eight demo screenshots from the live app, in demo order: Explore, Heat layer, Tree cover change layer, the X-13 row click, the Protect list tab, the P-28 card, the Rules lab at 85 percent, and About. They are the backup slides 26 to 33. | width=0.95

@pagebreak

# 5. Key tables

## Timing

@table reports/tables/step9_timing.csv | Main slides: target time and words in the notes. The estimate assumes 135 words a minute | cols=slide,title,target_s,note_words,estimated_s

## Words on each slide

@table reports/tables/step9_slides.csv | Body words on each slide (titles, sources and slide numbers not counted) | cols=slide,kind,title,body_words | rows=20

## Browser tour and speed

@table reports/tables/step9_tour.csv | Browser tour by screen size, after adding the sixth layer

@table reports/tables/step9_speed.csv | Time per action, local app at 1366x768 | decimals=2

## Live demo rehearsal

| Step | What the script says | What the live app did |
|---|---|---|
| 1 | Explore opens with the key numbers | 553 screened, 35 protect, 66 plant, 89,021 people |
| 2 | Switch to Heat, then Tree cover change | Both layers drew |
| 3 | Click the X-13 row in the plant list | X-13 outlined on the map, full reason under the list |
| 4 | Open the Protect list tab, then click P-28 on the map | The Selected hexagon tab opened on P-28, Protect A |
| 5 | Rules lab: hot cutoff to 85 percent, then Reset | 53 plant hexagons, 13 dropped, none added. Reset gave 66 |
| 6 | Open About | About loaded |

Table 5. The demo rehearsal on the live app, 2026-12-08.

## Presentation checks

| Check | Result |
|---|---|
| Slides | 35: 19 main, 1 divider, 15 backup |
| Dashes | 0 em dashes in slides, notes, script or Q&A. En dashes only in reference page ranges |
| Font and sizes | Arial throughout. Main slide body text 20 pt or larger, backup 14 pt or larger, source lines and slide numbers 12 pt |
| Titles | Main slide titles have 4 to 15 words, except the title, demo and closing slides |
| Body words | Every main slide at 35 or fewer (Table 2, Decision 3) |
| Source lines | On every main slide that uses data or a citation |
| Speaker notes | On every main slide, starting with the target time. Every sentence has 14 words or fewer |
| Timing | 18:00 planned, demo 3:00, notes within the allowed range for every slide |
| Script and Q&A | The script starts with the reminder to open the app 10 minutes early. 12 Q&A answers. Every sentence has 14 words or fewer |
| Numbers | 62 claims match the outputs and the report. 0 numbers without a source |
| Hexagon IDs | X-13 is first on the plant list and P-28 first on the protect list. AA-10, Y-9 and Y-10 carry the field check flag |
| Citations | 66 citations, all matching the 14 references on the reference slides. No new sources |
| Layout | Every shape inside the slide, every picture at 150 dpi or more, no text overflow, no overlap |

Table 6. What `src/check_presentation.py` checks.

# 6. New findings log rows

None. Step 9 found no new data issues, and the findings log is for data issues only. Two tool issues came up, listed here for the record.

| Tool issue | Evidence | How handled |
|---|---|---|
| Quick Look hangs on speaker notes written by python-pptx | Any slide with a notes page hung qlmanage, even a one-slide test deck. The same slides without notes rendered normally | The render copies drop the notes. The real deck keeps them |
| Quick Look draws automatic list numbers in Times, left of the margin | Seen in the first renders of slides 6, 18 and 24 | List numbers are now plain text runs in Arial |

# 7. Rule changes and PROJECT_RULES.md changes

No scoring rule changed. PROJECT_RULES.md gains a Presentation section and one line in the Dashboard section: "Test screenshots go to reports/figures/test_runs/ (not tracked). Copy one to a tracked folder only when a report or review PDF uses it."

@include PROJECT_RULES.md#Presentation (Step 9)

# 8. Files created or changed

Since the Step 8 report update (commit ca07d6c). The 32 removed files are the per-size test screenshots that are no longer tracked.

@files ca07d6c d3bc8ff

@pagebreak

# 9. Report edits for the new dashboard

| Place in the report | Before | After |
|---|---|---|
| Executive summary | "It has three pages: Explore, Rules lab and About." | Adds "The Explore map has six layers." |
| Table 1, objective 4 | "Three pages that each fit one screen, 30 app tests and 21 browser tests, a live link and public code" | "Live at https://protect-or-plant.streamlit.app. Three pages that each fit one screen, six map layers, 32 app tests, 21 browser tests and public code" |
| Section 7, layers | "Layers are the lists, tree cover, heat, satellite heat and low income." | "The map shows one of six layers at a time. They show the lists, tree cover, cover change, heat, satellite heat and low income. Tree cover change, from 2019 to 2024, is the protect list's key input." |
| Section 7, tests | "There are 30 app tests and 21 browser tests." | "There are 32 app tests and 21 browser tests." |
| Section 7, screenshots | Figures 11 and 12 showed five layers | Retaken with six layers (Figures 4 and 5 above). Figure 13 was unchanged |
| Table 8 (LEAP personas), consumers | "Where to send crews" | "Where to look first" |
| Method flowchart, Appendix D | Already said three pages and named the app and browser tests | No change needed |

# 10. Decisions taken (2026-12-08)

You accepted all four recommendations in Section 2.

| Decision | Choice | What changed |
|---|---|---|
| 1. Heat and canopy colors on slides 8 and 9 | Option A: keep the report colors | Nothing in the deck. PROJECT_RULES.md now says heat and tree cover figures keep the plot_style colors |
| 2. Speaking time | Option A: keep the notes | Nothing. Rehearse once with a timer. If the run ends under 17 minutes, slow down on slides 10 and 15 |
| 3. Words on main slides | Option A: up to 35 | Nothing in the deck. PROJECT_RULES.md now gives the 35-word limit |
| 4. Check in PowerPoint | Option A: page through the .pptx once, present from it | You will check the deck in PowerPoint before class. The PDF is the backup |

## Live check after the push

`tests/e2e/live_smoke.py` passed after the Step 9 push (commit 1e5a703). The app was live with the six layers 9 seconds after the check started. It passed at 1366x768 (8.0 s first load) and 1920x1080 (7.3 s), with all three pages.
