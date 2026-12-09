title: Protect or Plant: Step 8 review (dashboard redesign)
subtitle: ALY6980 Capstone, Fall 2026. A Boston tree canopy and heat screening tool at the hexagon level.
output: reports/pdf/step8_review.pdf
---

# 1. Summary

Step 8 rebuilds the dashboard into three pages that each fit one screen. No data, rule or list changed. Only the app and its tests changed.

- **Pages:** seven pages became three, in a top bar: **Explore**, **Rules lab** and **About**. Explore holds the map, one filter bar, four key numbers and a side panel with the Plant list, Protect list and Selected hexagon tabs.
- **Screen fit:** no page scrolls at 1280x720, 1366x768, 1440x900, 1920x1080 or 2560x1440. The old pages were 1.2 to 4.1 screens tall. Long lists scroll inside their own panel. Below 1024 px wide the layout stacks and says so.
- **Same lists:** 553 hexagons screened, 35 on the protect list and 66 on the plant list, from the same `build_lists` call and `src/rules.py` cutoffs.
- **Tests:** 30 AppTest tests and 21 browser tests pass (51 in all). The browser tests cover five screen sizes, every control, map and row clicks, console errors, axe-core accessibility, keyboard reach and speed.
- **Accessibility:** 0 violations in 12 axe-core 4.14.1 runs (WCAG 2.0 and 2.1 rules, levels A and AA) on 3 pages and 3 extra states, at 1366x768 and 1920x1080. Two serious issues were found and fixed first: caption text at 3.1 to 1 contrast, and a text-only scroll panel with no keyboard access. The keyboard test reached every control, each with a visible focus ring.
- **Speed (local, 1366x768):** A first load takes 2.5 seconds (3.2 on a fresh server). A filter change takes 0.5 seconds, a layer change 0.2, a page switch 1.3 and a Rules lab slider move 0.1.
- **Live app:** passed the smoke test at 1366x768 and 1920x1080 on 2026-12-08 ([protect-or-plant.streamlit.app](https://protect-or-plant.streamlit.app)). All three pages load, show 553, 35 and 66, and fit the window with no scroll. The app logged no console errors. A first load took 7.5 to 8.0 seconds. Two fixes after the first push were needed (Section 6).
- **Research:** `reports/dashboard_research.md`, 14 sources, with the audit, design rules and wireframes. The research summary below sums it up.

## Research summary

The full note is `reports/dashboard_research.md`.

- **Audit.** Every old page scrolled: from 1.20 screens (Map explorer at 1920x1080) to 4.05 screens (About at 1280x720). The same map appeared on five pages, the screening note on every page, and filters reset on a page change.
- **Principles used.** A dashboard shows what matters on one screen (Few, 2004). A first-time user should know what the page is for in about five seconds. Hierarchy: title, one instruction line, key numbers, then the map. Progressive disclosure: details open on a click, not on the page. One shared filter bar with plain labels.
- **Comparable tools.** Tree Equity Score, the NYC Heat Vulnerability Index and Boston's own map pages all lead with one large map, a short legend and a side panel for the selected place.
- **WCAG 2.1 AA.** Text contrast of at least 4.5 to 1, no meaning by color alone, keyboard reach for every control, a visible focus ring, labels for every input.
- **Streamlit 1.68.** No upgrade was needed. Top navigation, stretch heights, tab control from code, click events on maps and tables, and filters that persist across pages all exist in the installed version.

### Design rules

1. One screen per page. Long content scrolls inside its own panel.
2. Scale with the window: window units for heights, a base font that grows with the window, and a map that fills its box.
3. Say what the page is and what to do in one or two lines. A How to use button opens a 3-step guide.
4. One map, one filter bar, and one place for each thing.
5. Plain labels with units, and a tooltip on every control.
6. Legends next to the map in plain words, with text labels for every tier.
7. Calm colors: a gray accent, and list colors only for the lists.
8. Filters persist across tabs and pages, with one Reset button.
9. Same data, same rules, same reasons.
10. Below 1024 px wide, stack and say so.

### What merged and what went

- Overview, Map explorer, Plant list, Protect list and Hexagon lookup merged into **Explore**. The hexagon card is now the Selected hexagon tab.
- Removed: the three Overview story cards (report findings, and one used the older heat index rank), the tree cover change layer (your layer list has five layers), and the repeated rule paragraphs and screening boxes.
- Kept: CSV downloads, the equity lens (off by default), field check flags, the Source code link (now in the footer), and the priority zone outline as one switch.

@pagebreak

# 2. Decisions needed

## Decision 1. The report now describes the old app

The report still describes the old app in six places:

- the executive summary ("seven pages, including a rules lab and a hexagon lookup")
- the objectives table (Table 1: "Seven pages, 25 automated tests", and "The public link goes live at deployment", though it is live now)
- the method flowchart box ("seven pages")
- Section 7, with its text and three screenshots of the old Overview, Rules lab and Hexagon lookup
- the LEAP persona table in Section 11, which names old pages such as Overview, map explorer and hexagon lookup
- the resident sentence before that table ("the lookup page")

The report check now flags 2 of 113 claims: "seven" pages (now 3) and 25 dashboard tests (now 30). You asked me not to change the report in this step, so I left it.

- **Option A:** update all six places in the next step, with new screenshots and the test count. Then rerun the report checks.
- **Option B:** keep the report on the old app and add a note that the app was redesigned after it was written.
- **Recommendation:** Option A, together with the presentation, so both show the same app.

## Decision 2. The priority zone outline switch

Your layer list had five layers. I also kept the priority zone outline as one switch on the map, off by default. It is drawn as an outline, so it works on top of any layer.

- **Options:** keep the switch, or remove it.
- **Recommendation:** keep it. The report advises reading the plant list next to the priority zones, and this is the only place the app shows them on the map.

## Decision 3. Removed content

The tree cover change layer and the three Overview story cards are gone. One story card used the older heat index rank. Change values are still in the hexagon card and the protect list table.

- **Options:** leave them out, or add the change layer back as a sixth layer.
- **Recommendation:** leave them out. Five layers keep the switch on one line at 1280 px.

## Decision 4. A small page script for the map fit

Plotly cannot auto-fit a map that holds choropleth traces. The app runs a short script of its own (st.html with JavaScript allowed) that fits each map to Boston at its real size. Without it, the map would need one fixed zoom, and Boston would look small on large screens.

- **Options:** keep the script, or use one fixed zoom.
- **Recommendation:** keep the script. It holds no user input, and every browser test passes with it.

## Decision 5. App issues and the findings log

The eight app issues in Section 6 are not in `reports/findings_log.md`. The log holds data issues, and the report checks its row count (59).

- **Options:** keep the log for data issues only, or add the app issues when the report is next updated.
- **Recommendation:** keep it for data issues only. This review PDF records the app issues.

## Decision 6. What to do after a push

Streamlit Cloud can hold old code in memory after a push (Section 6). The app now reloads its shared module. The page scripts update once no one has the app open.

- **Option A:** after each push, close the app, wait a few minutes, then run the live check. If it still shows an error, choose Reboot app under Manage app on Streamlit Cloud.
- **Option B:** reboot the app after every push, whether or not it shows an error.
- **Recommendation:** Option A. Only you can reboot it, and most pushes will not need it.

@pagebreak

# 3. Checks run and results

| Check | Result |
|---|---|
| AppTest (`tests/test_app.py`) | 30 of 30 pass in about 9 seconds. Every page loads through the top bar. Every filter, layer, tab, toggle, slider, download, the dialog and Reset are used, and their results checked |
| Browser tour (`tests/e2e/test_e2e.py`) | 5 of 5 screen sizes pass. Each checks 21 page states for fit and runs 13 groups of actions (Section 5) |
| No page scroll | 0 of 105 states scroll, up, down or sideways (21 states x 5 sizes) |
| Panels inside the window, no overlap | 105 of 105 states pass |
| Nothing cut off in the Explore side panel | 65 of 65 Explore states pass (13 per size). After a row click, the full reason and the Full card button are inside the panel |
| Map click opens the Selected hexagon tab | Pass at every size. The map keeps its zoom |
| List row click outlines the map | Pass at every size, and the full reason shows under the list |
| Console errors | 0 at every size |
| Narrow windows (900x800 and 600x900) | Stacked, no sideways scroll, no overlaps, the note shows |
| axe-core 4.14.1, WCAG 2.0 and 2.1 A and AA | 0 violations in 12 runs (3 pages and 3 states, 2 sizes) |
| Keyboard | Every control reached by Tab, every stop has a visible focus ring, no invisible stops |
| Speed | All actions well under the limits (Section 5) |
| Data and rules unchanged | `src/rules.py`, `src/scoring.py` and `data/` untouched. The only new file in `src/` builds this PDF's figures and tables. The app shows 553, 35 and 66, as before |
| Live app (`tests/e2e/live_smoke.py`) | Pass at 1366x768 and 1920x1080: 3 pages each, numbers match, no page scroll, panels fit, no app console errors. Streamlit Cloud's own calls logged 3 to 4 errors (a 403 and 404s for a visitor who is not signed in, and its status widget). First load 7.5 to 8.0 seconds |
| Report checks (`src/check_report.py`) | 2 of 113 claims now flagged, both about the old app (Decision 1). The report itself is unchanged |

**Issues fixed during testing.** axe found two serious issues on the first run: Streamlit draws captions at 60 percent opacity (3.1 to 1 contrast), and the hexagon card was a scroll panel with no keyboard access. Both are fixed. The first narrow-window test passed while the layout overlapped, because it compared only two boxes. The test now checks every box, and the layout is fixed. Last, my screenshot review found the side panel cut off at 1280x720. After a row click, the Full card button sat below the panel edge. The tables now shrink to fit, and the tour fails if this happens again. After the push, the live app stopped with an error, then served old code for a while, and a platform badge covered the Source code link (Section 6). All three are fixed.

@pagebreak

# 4. Figures

## Before and after

@figure reports/figures/step8_compare/before_after_main_1280x720.png | 1280x720. Left: the first screen of the old Overview, which ran 2.65 screens tall. Right: the whole new Explore page. Notice the map, both lists and the key numbers all on one screen. | width=1.0
@figure reports/figures/step8_compare/before_after_main_1920x1080.png | 1920x1080. The same comparison on a large screen. The old page still scrolled (1.57 screens). The new page fills the window, and text and map grow with it. | width=1.0
@figure reports/figures/step8_compare/before_all_pages_1280x720.png | Before, 1280x720: the first screen of each of the seven old pages. Most content sat below the fold. | width=0.95
@figure reports/figures/step8_compare/after_all_pages_1280x720.png | After, 1280x720: the three new pages. Each is the whole page. | width=0.95
@figure reports/figures/step8_compare/before_all_pages_1920x1080.png | Before, 1920x1080: the first screen of each old page. | width=0.95
@figure reports/figures/step8_compare/after_all_pages_1920x1080.png | After, 1920x1080: the three new pages. | width=0.95

@pagebreak

## Live app

@figure reports/figures/step8_live/explore_1366x768.png | The live app on Streamlit Cloud at 1366x768, just after it loaded. Same page as the local one. For a few seconds the platform badge in the bottom right corner opens wide and covers the Source code link. | width=0.8
@figure reports/figures/step8_live/explore_1920x1080.png | The live app at 1920x1080, also just after it loaded. | width=0.8
@figure reports/figures/step8_live/rules_1920x1080.png | The live Rules lab at 1920x1080, a few seconds later. The badge has shrunk, and the footer keeps the Source code link clear of it. | width=0.8
@figure reports/figures/step8_live/about_1366x768.png | The live About page at 1366x768. | width=0.8

@pagebreak

## Every page at every size

@figure reports/figures/step8_after/explore_1280x720.png | Explore at 1280x720. The whole page, with no scroll. | width=0.8
@figure reports/figures/step8_after/explore_1366x768.png | Explore at 1366x768. The whole page, with no scroll. | width=0.8
@figure reports/figures/step8_after/explore_1440x900.png | Explore at 1440x900. The whole page, with no scroll. | width=0.8
@figure reports/figures/step8_after/explore_1920x1080.png | Explore at 1920x1080. The whole page, with no scroll. | width=0.8
@figure reports/figures/step8_after/explore_2560x1440.png | Explore at 2560x1440. The whole page, with no scroll. | width=0.8
@pagebreak
@figure reports/figures/step8_after/rules_1280x720.png | Rules lab at 1280x720. The whole page, with no scroll. | width=0.8
@figure reports/figures/step8_after/rules_1366x768.png | Rules lab at 1366x768. The whole page, with no scroll. | width=0.8
@figure reports/figures/step8_after/rules_1440x900.png | Rules lab at 1440x900. The whole page, with no scroll. | width=0.8
@figure reports/figures/step8_after/rules_1920x1080.png | Rules lab at 1920x1080. The whole page, with no scroll. | width=0.8
@figure reports/figures/step8_after/rules_2560x1440.png | Rules lab at 2560x1440. The whole page, with no scroll. | width=0.8
@pagebreak
@figure reports/figures/step8_after/about_1280x720.png | About at 1280x720. The whole page, with no scroll. | width=0.8
@figure reports/figures/step8_after/about_1366x768.png | About at 1366x768. The whole page, with no scroll. | width=0.8
@figure reports/figures/step8_after/about_1440x900.png | About at 1440x900. The whole page, with no scroll. | width=0.8
@figure reports/figures/step8_after/about_1920x1080.png | About at 1920x1080. The whole page, with no scroll. | width=0.8
@figure reports/figures/step8_after/about_2560x1440.png | About at 2560x1440. The whole page, with no scroll. | width=0.8
@pagebreak

## States

@figure reports/figures/step8_after/explore_selected_1366x768.png | A map click on X-13 opens the Selected hexagon tab. The hexagon gets a black outline and the map keeps its zoom. | width=0.9
@figure reports/figures/step8_after/explore_rowclick_1366x768.png | A list row click outlines that hexagon on the map and shows its full reason under the table, with a Full card button. | width=0.9
@figure reports/figures/step8_after/dialog_1366x768.png | The How to use guide: three steps in a dialog. | width=0.9
@figure reports/figures/step8_after/rules_changed_1366x768.png | The Rules lab after moving the heat cutoff to 90 percent, switching to the heat index and showing the protect list. Added, kept and dropped hexagons have their own legend entries. | width=0.9
@figure reports/figures/step8_after/about_issues_1366x768.png | About, Data issues tab. The full findings log scrolls inside its table. | width=0.9
@figure reports/figures/step8_after/explore_900x800_narrow.png | A 900 px wide window, top of the page. The layout stacks, the page scrolls down only, and the header says so. | width=0.55
@figure reports/figures/step8_after/explore_900x800_narrow_map.png | The same window scrolled to the map and the list below it. | width=0.55
@figure reports/figures/step8_after/rules_600x900_narrow.png | The Rules lab in a 600 px wide window: sliders first, then the change map and the tables. | width=0.45

@pagebreak

# 5. Key tables

## Old page heights (before)

Measured on the old app before the redesign. One screen is the window height. Every page scrolled.

@table reports/tables/step8_before_heights.csv | Old app: page height in screens | decimals=2

## Browser tour (after)

Each size runs the same tour. A state is checked for fit after every action: the page must not move on a scroll attempt, and every panel must be inside the window, not collapsed and not overlapping another.

@table reports/tables/step8_tour.csv | New app: browser tour by screen size

## Speed (after)

Local server, Chromium, 1366x768. Each time runs from the action until the page is settled: no running indicator and the map drawn. Test limits: warm first load under 5 seconds, a filter change under 3 seconds, a cold first load under 15 seconds.

@table reports/tables/step8_speed.csv | New app: time per action | decimals=2

## Accessibility (after)

axe-core 4.14.1 with the WCAG 2.0 and 2.1 A and AA rules.

@table reports/tables/step8_axe.csv | New app: axe-core violations by page and screen


# 6. New findings log rows

None. Step 8 changed only the app, so it found no new data issues. Eight app issues came up while building. They are not added to `reports/findings_log.md` for two reasons. The log holds data issues. And `src/check_report.py` checks the report's count of 59 rows, so a new row would change the report, which must not change in this step.

| App issue | Evidence | How handled |
|---|---|---|
| Plotly does not auto-fit a map that holds choropleth traces | The plotly.js 4.3 build in Streamlit 1.68 returns no fit bounds for `choroplethmap`. The map opened on a world view. | The figure starts on Boston, and a short script calls MapLibre's `fitBounds` once the map has its real size. |
| Streamlit tables do not wrap text | Reasons were cut off at the column edge. | A row click shows the full reason under the table. The Selected hexagon tab shows it too. |
| Streamlit draws a zero-size copy of each button with a tooltip | Two `button` elements per tooltip button in the page. | The copy is hidden (display none) on screens wider than a phone, so the keyboard never lands on it. Tests use the visible one. |
| Streamlit gives a stretch table a 25rem minimum height | At 1280x720 the plant list hint was cut off. After a row click, the full reason and the Full card button were below the panel edge. The tests passed, because they checked panel boxes only. | CSS lets the two list tables shrink to fill what is left. The tour now fails if the side panel content is cut off, and checks that the Full card button is inside the panel. |
| After the push, the live app stopped with `AttributeError` at `dc.inject_css()` | Streamlit Cloud ran the new `app.py` with the old `dash_common` module still in memory. The live smoke test caught it. | `app.py` reloads `dash_common` when the file is newer than the loaded copy. A new AppTest test loads a stale copy and checks the fix. Without the fix, the test hits the same error. |
| After the fix, the live app still ran the first push's `app.py` | The error showed the new source line over the old code: the caret marked 13 characters, the length of `dc.inject_css`. Streamlit keeps compiled scripts until its file watcher sees a change or no session is connected. My live check kept a page open the whole time. | After two minutes with no page open, the live app served the new code. The live check now closes its browser between tries and waits 60 seconds. README and PROJECT_RULES.md say what to do if this happens again. |
| Streamlit Cloud's badge covered the Source code link | The fixed badge in the bottom right corner (about 120 px) sat over the link in the live screenshots. | The footer keeps that corner free. For a few seconds after the first load, the badge opens wider and still covers it. That is the platform's own behavior. |
| Opening a page by its own URL logs two 404s | Streamlit first asks `/rules/_stcore/health`, then `/_stcore/health`. | Harmless. The browser tests ignore these two paths only. A normal visit through the top bar logs no error. |

# 7. Rule changes and PROJECT_RULES.md changes

No scoring rule changed. `src/rules.py`, `src/scoring.py` and every data file are untouched.

PROJECT_RULES.md now has a "Dashboard (Step 5, redesigned in Step 8)" section with the three pages, "no page scroll on supported screens", the filter, label, legend and no-repeat rules, and the test commands, including the live check:

@include PROJECT_RULES.md#Dashboard (Step 5, redesigned in Step 8)

# 8. Files created or changed

Compared with the last Step 6 commit (dc3b9d3). The list includes every screenshot.

@files dc3b9d3 ca07d6c

@pagebreak

# 9. Report update after review (2026-12-08)

You chose Option A for Decision 1: update the report now. This section lists what changed. The data, rules, lists and every other section stay the same.

| Place in the report | Before | After |
|---|---|---|
| Executive summary | "It has seven pages, including a rules lab and a hexagon lookup." | "It has three pages: Explore, Rules lab and About." |
| Table 1, objective 4 | "Seven pages, 25 automated tests, public code on GitHub". "The public link goes live at deployment" | "Three pages that each fit one screen, 30 app tests and 21 browser tests, a live link and public code" |
| Method flowchart, box 6 | "seven pages, same rule code" | "three pages, same rule code" |
| Section 7 | Seven pages, a link placeholder, three old screenshots, 25 tests | Rewritten: the live link, three pages, Explore and its layers and filters, the hexagon card, the Rules lab, 30 app and 21 browser tests. Three new screenshots (Figures 11 to 13) |
| Section 10 | "After deployment, I would also gather planner feedback" | "The dashboard is now live. Next, I would gather planner feedback on it." |
| Section 11, residents | "the lookup page explains any hexagon" | "the Selected hexagon tab explains any hexagon" |
| Table 8 (LEAP personas) | Overview, map explorer, hexagon lookup, About the data | Explore key numbers and map, Explore lists and hexagon cards, the About page |
| Appendix D | "The tests run with pytest." | The app and browser tests run with pytest. The tools list adds Playwright and axe-core |

"Every page calls the lists a screening step" in Table 1 stays. The footer on every page still says so.

## New report figures

The screenshots are 1440x900. That size suits a report page: large text and a taller shape. The Rules lab one is new: the browser tour now saves it right after the heat slider moves to 90 percent.

@figure report/figures/step8_app_explore.png | Report Figure 11: the Explore page. | width=0.8
@figure report/figures/step8_app_card.png | Report Figure 12: the Selected hexagon tab for X-13. | width=0.8
@figure report/figures/step8_app_rules.png | Report Figure 13: the Rules lab with the heat cutoff at 90 percent. 26 plant hexagons drop out, each white with a dark edge. | width=0.8

## Checks

| Check | Result |
|---|---|
| `src/check_report.py` | Pass. 114 claims, 0 mismatches. 0 long sentences, 0 dashes, 0 bold terms in paragraphs, every figure and table referenced, citations match. Number scan: 445 numbers, 0 unmatched |
| Report claims changed in `check_report.py` | "Dashboard pages" now expects three. "Dashboard tests" became "Dashboard app tests" (30). New: "Dashboard browser tests" (21, from `pytest --collect-only tests/e2e`) |
| XeLaTeX | Compiles twice with no warnings. 34 pages (was 35) |
| Browser tests | 21 of 21 pass after the new screenshot step |
| AppTest | No app change, so not rerun. 30 of 30 passed last |

## Files

- changed: `report/protect_or_plant_report.tex`, `report/protect_or_plant_report.pdf`, `src/check_report.py`, `tests/e2e/test_e2e.py`, `reports/tables/step6_report_checks.json`, `reports/tables/tab_s6_number_claims.csv`, the browser test screenshots and results
- added: `report/figures/step8_app_explore.png`, `report/figures/step8_app_card.png`, `report/figures/step8_app_rules.png`, `reports/figures/step8_after/rules_slider_*.png`
- removed from `report/figures` (still in `reports/figures`): `step5_app_overview.png`, `step5_app_rules.png`, `step5_app_lookup.png`
