title: Protect or Plant: Step 16 review (dashboard rebuild for first-time visitors)
subtitle: ALY6980 Capstone, Fall 2026. Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen.
output: reports/pdf/step16_review.pdf
---

# 1. Summary

Step 16 rebuilds the dashboard so a first-time visitor understands it within seconds. The main user is a Boston resident or city staff member with no background in trees, heat or data. The second is a planner who wants the lists fast. Only the app's words, layout and interaction changed. `src/scoring.py`, `src/rules.py` and every data file are byte for byte the same. The lists are unchanged: **66 plant** (47, 16 and 3 by priority) and **35 save** (15 and 20), from **553 of 682** checked areas.

- **Research first.** We read 15 sources on plain language, civic map tools, dashboard usability, map legends and accessibility (Table 1). The notes and the audit of the old app are in `reports/dashboard_research_v2.md`.
- **One naming system.** `app/labels.py` now holds every visible word. `docs/naming_guide.md` lists 46 old and new names for the report and slides. Hexagon became "area". The five tiers became plain priority names, such as "Plant trees: top priority" and "Save trees: watch".
- **Three pages.** Map, What if? and How it works replace Explore, Rules lab and About. The Map page opens with the question: "Where should Boston plant new trees, and where should it save the trees it has?"
- **No codes on screen.** Jargon on screen fell from **90** hits to **0** outside the glossary. The map prints no letters or numbers. Fill, shade and outline tell the five groups apart.
- **Reasons in full sentences.** All 101 reasons are plain sentences, never cut off. For example: "This area was hotter than 9 in 10 Boston areas in July 2019."
- **Reading level.** The reasons fell from Flesch-Kincaid grade **8.5** to **3.5**. All screen text went from **3.4** to **2.8**, and all text in `labels.py` reads at **2.7**. The target was 8 or below.
- **Five first-visit tasks.** All 5 passed within their click limits, with **8 clicks and 1 typed entry** in all.
- **Usability.** Nielsen's 10 heuristics: **26 of 50** before, **40 of 50** after.
- **Tests.** 44 app tests, 13 word tests and 32 browser tests pass, including axe-core with 0 issues at WCAG 2.2 AA, the keyboard test, the offline test and no page scroll at five screen sizes.
- **Live check.** After the push of e432833, `live_smoke.py` passed at 1366x768 and 1920x1080 on https://protect-or-plant.streamlit.app. All three pages fit, the key shows the five names with the right counts, and the plain map works.

# 2. Decisions needed

## Decision 1. Should the report and slides use the new names?

- The app now says "area" and five plain priority names. The report and deck still say hexagon and tier.
- **Option A:** use the plain names everywhere. **Option B:** keep the report's terms and add the naming table as an appendix. **Option C:** the report keeps hexagon and tier in its methods, says the plain name once, and uses plain names in results. The slides use the app's names throughout.
- **Recommendation:** Option C. The methods need precise terms. The slides and the live demo should match the screen. The app's glossary already links the two sets of names (Table 3).

## Decision 2. Rebuild the demo for the new app

- `tests/e2e/demo_shots.py` and the 9 demo screenshots on slide 21 still show the Step 8 app. The slide notes name Explore, Rules lab and the Street map switch.
- **Option A:** rebuild the demo script around the five first-visit tasks (Table 6). **Option B:** keep the old demo order with new names.
- **Recommendation:** Option A. Each task takes 1 to 3 clicks, so the 3-minute demo can show all five.

## Decision 3. Package text

- `package/HOW_TO_RUN.md` still mentions the Street map switch and tier labels. The brief said to leave the 14.3 package for the next step, so it is unchanged.
- **Recommendation:** update it when the package is rebuilt. The README already describes the new app.

# 3. Checks run and results

| Check | Result |
|---|---|
| Data and rules unchanged | `git diff a7da73b` on `src/scoring.py`, `src/rules.py` and `data/`: empty. The app still shows 66 and 35 areas, with groups of 47, 16, 3, 15 and 20 |
| App tests | `pytest tests/test_app.py`: 44 passed (AppTest). Every page, control, layer, tab, download, the guide, Clear filters and the What if? sliders |
| Word tests | `pytest tests/test_labels.py`: 13 passed. 0 internal terms outside the glossary on every page, tab, layer, hover and reason. Grade 2.7 for `labels.py` and 3.5 for the reasons. No sentence over 22 words |
| Browser tour | Five sizes from 1280x720 to 2560x1440: 15 actions and 29 states each. In every state the page is exactly the window size, so nothing scrolls. 0 console errors |
| Narrow windows | 900x800 and 600x900, on Map and What if?: the layout stacks, scrolls down only and says so |
| Offline | 1366x768 and 1920x1080 with every outside request blocked: plain map with neighborhood names, Streets turned off, map click works, all three pages fit. 0 outside requests |
| axe-core 4.14.1 | WCAG 2.2 AA tags, 8 page states at 1366x768 and 1920x1080: 0 issues at any level |
| Keyboard | 157 tab stops from the top of the Map page. All 14 required controls and the 3 page links reached. Every stop is visible and shows a focus ring |
| Speed (local) | First load 3.5 s cold and 2.6 s warm. Filter 0.44 s. Layer 0.26 s. Page switch 1.7 s. What if? slider 0.18 s |
| Five first-visit tasks | 5 of 5 within their click limits (Table 6) |
| Intermittent failures | Run 1: the map zoom check failed once at 1920x1080. The map was briefly rebuilt at its unfitted zoom, and the old fitted mark hid it from the test. The fit script now drops that mark until the map is refitted, and the test reads a steady zoom. Run 2: the keyboard test met a help icon at 0 px while the page was still drawing. It now waits for the whole page. Run 3: 32 of 32 passed |
| Screen audit | `tests/e2e/screen_audit.py` took the before and after screenshots and saved the text. `src/screen_text_stats.py` scored both the same way |
| Pre-push | 0 secrets in the diff (the only matches are README lines saying no API key is needed). 0 files from `data/raw` or `submissions/`. Largest new file 0.7 MB. Largest tracked file 9.6 MB (the deck). `.git` is 244 MB. Commit e432833, no trailer |
| Live check | `live_smoke.py --wait 900` after the push: the new version was live after 10 s. Pass at 1366x768 (9.6 s) and 1920x1080 (9.5 s). All three pages fit the window. Key numbers 66 and 35. The five legend names and counts match. Plain map glyphs load (200). 0 app console errors. 4 others come from the Streamlit Cloud page wrapper, as before |

@pagebreak

# 4. Figures

All screenshots come from `tests/e2e/screen_audit.py` on a local server. Before is commit a7da73b. After is the Step 16 app with the Start here guide closed.

## Map page (before: Explore)

@figure reports/figures/step16/before_explore_1280x720.png | Before, 1280x720. Codes everywhere: "Hexagons screened", Tiers, Plant 1 to Protect B, letters on the map, and reasons cut off in the list. | width=0.95

@figure reports/figures/step16/after_map_1280x720.png | After, 1280x720. The question leads. Two main controls up front. The map key names the five groups with counts. No codes on the map. | width=0.95

@figure reports/figures/step16/before_explore_1920x1080.png | Before, 1920x1080. | width=0.95

@figure reports/figures/step16/after_map_1920x1080.png | After, 1920x1080. The same layout with more room for the map. | width=0.95

@figure reports/figures/step16/before_explore_details_1280x720.png | Before: Selected hexagon X-13. A code name (Plant 1), "Core, kept in 6 of 6 tests", rule checks in percent of hexagons, then a long scroll of measures. | width=0.95

@figure reports/figures/step16/after_map_details_1280x720.png | After: Area details for South Boston X-13. The neighborhood leads, the ID is small. Why, What to do next and Key facts with units. | width=0.95

@pagebreak

## What if? page (before: Rules lab)

@figure reports/figures/step16/before_rules_1280x720.png | Before, 1280x720. Slider labels used percentiles and "official". | width=0.95

@figure reports/figures/step16/after_whatif_1280x720.png | After, 1280x720. Each slider asks a question and gives a live plain answer. Would join and Would leave list each area with a reason. At this size the left panel scrolls inside itself to reach the last slider and Back to the main rules. | width=0.95

@figure reports/figures/step16/before_rules_1920x1080.png | Before, 1920x1080. | width=0.95

@figure reports/figures/step16/after_whatif_1920x1080.png | After, 1920x1080. | width=0.95

@pagebreak

## How it works page (before: About)

@figure reports/figures/step16/before_about_1280x720.png | Before, 1280x720. Five tabs of dense text with hexagon and tier terms. | width=0.95

@figure reports/figures/step16/after_howitworks_1280x720.png | After, 1280x720. Five plain steps and a glossary. Tab 1 shows a small honeycomb picture of what an area is. | width=0.95

@figure reports/figures/step16/before_about_1920x1080.png | Before, 1920x1080. | width=0.95

@figure reports/figures/step16/after_howitworks_1920x1080.png | After, 1920x1080. | width=0.95

@pagebreak

## First-visit tasks (after, 1366x768)

@figure reports/figures/step16/after_task_1_1366x768.png | Task 1: Dorchester picked and Plant trees: top priority clicked in the map key. The list shows X-16, W-16 and Y-20. Other groups fade but keep their Dorchester counts. | width=0.95

@figure reports/figures/step16/after_task_2_1366x768.png | Task 2: one click on a red area opens Area details with the full reason and what to do next. | width=0.95

@figure reports/figures/step16/after_task_3_1366x768.png | Task 3: Color the map by, Trees gained or lost (2019 to 2024). Brown lost trees, green gained trees, with a plain key. | width=0.95

@figure reports/figures/step16/after_task_4_1366x768.png | Task 4: one click on Save trees: watch shows its meaning under the key and only those 20 areas. | width=0.95

@figure reports/figures/step16/after_task_5_1366x768.png | Task 5: the heat slider moved to 88 out of 100. Would leave the list: 19 areas, each with a plain reason. | width=0.95

@figure reports/figures/step16/after_start_here_1366x768.png | The Start here guide: three steps, the five priority names with their meanings, and a Start exploring button. It opens by itself on the first visit only. | width=0.95


# 5. Key tables

## Table 1. Research summary

We read 15 sources. Full notes and links are in `reports/dashboard_research_v2.md`.

| Topic | Sources | What we took |
|---|---|---|
| Plain language | Digital.gov plain language guide; GOV.UK clear language and A to Z; Home Office readability; Microsoft readability statistics | Use the reader's words. Never give a common word a private meaning. Grade 8 or below, reading age 9 where we can. Split long sentences |
| Civic map tools | Tree Equity Score; Boston Heat Map Explorer; NYC Heat Vulnerability Index | Name the map unit plainly. Ordered priority words, not codes. "Higher than most neighborhoods" style comparisons. Lead with a task |
| Usability | Nielsen's 10 heuristics; Few (2006); NN/g onboarding articles; IBM Carbon status indicators | Speak the users' language. Recognition over recall. One screen. A brief, optional guide that reopens. Never color alone |
| Legends and color | ColorBrewer; Datawrapper choropleth and color guides | One hue family per list, darker for more urgent. Legend beside the map with plain names |
| Accessibility | WCAG 2.2 and the ARIA naming guide; UF/IFAS projected materials and the W3C event checklist | Targets of 24 px, keyboard reach, 4.5:1 contrast, short accessible names. Sans-serif text that survives zoom on a projector |

The Climate Ready Boston Map Explorer could not be read (403 and 404). Its replacement, the Boston Heat Map Explorer, uses the Heat Resilience Solutions model. We cite it for design only and never mix it with our street heat data.

## Table 2. Final naming table

From `docs/naming_guide.md`. Every visible word now comes from `app/labels.py`.

@include docs/naming_guide.md#Old name, new name and meaning

## Table 3. Where we changed the suggested names, and why

Every name the brief suggested is used as written, except the first two rows below. The other rows name things the brief left open.

@include docs/naming_guide.md#Where we changed the suggested names, and why

## Table 4. What moved or was removed

| Item | Before | After |
|---|---|---|
| Tier filter (5 chips) | A separate row of pills | Merged into the map key. A click on a group name filters to it |
| Letters 1, 2, 3, A, B on the map | Printed on every listed hexagon | Removed. Fill, shade and outline tell groups apart. The key and hover give the names |
| Key numbers | Four, in their own row | Three, in the filter row: Areas to plant trees, Areas to save trees, People living in these areas. "553 of 682 areas checked" is a small caption with a tooltip |
| Map layer choice | A wide segmented control | Color the map by, a dropdown in a smaller row above the map |
| Street map switch | A toggle | Background map: Streets or Plain, in the same small row |
| Selected hexagon tab | A code title and a long table of measures | Area details: Why, What to do next, Key facts and a Find an area picker |
| Social shares in the card (older adults, children, disability, heat hours layer) | Shown | Removed. Income and the priority zone stay as context |
| Findings log table on About | A full table with F-codes | Five plain data issues and a link to the full log on GitHub |
| License column in the sources table | One column per source | Four plain license lines under the table |
| List columns | Hexagon, Tier (1, 2, 3, A, B) and a reason cut off at the panel edge | Neighborhood, Area and Priority, in short rows that never cut off. The full reason opens in Area details |
| How to use button | Top right | Start here, in the same place on every page. Opens by itself on the first visit only |

## Table 5. Reading level

Flesch-Kincaid grade, from `src/readability.py`. The target is 8 or below. Screen text is every unique line on all pages and tabs, from `src/screen_text_stats.py`.

| Text | Before | After |
|---|---|---|
| Reasons for the 101 listed areas | 8.5 (one sentence each, 22 words on average) | 3.5 (560 short sentences) |
| Screen text, all lines | 3.4 (1,991 words) | 2.8 (1,728 words) |
| Screen text, lines of 6 or more words | 3.8 | 3.2 |
| Map page (before: Explore) | 2.5 | 2.3 |
| What if? (before: Rules lab) | 2.5 | 1.1 |
| How it works (before: About) | 4.2 | 3.5 |
| All 339 strings in `labels.py`, templates filled | No word file before | 2.7 |
| The 168 longer strings in `labels.py` | No word file before | 3.1 |

The old screen text already read at a low grade, because most of it was short labels. Its problems were the codes and the reasons. The grade formula does not see jargon: "hexagon" is a 3-syllable word like "tomorrow". That is why the jargon scan is a separate test.

## Table 6. Five first-visit tasks

Run by `tests/e2e/test_tasks.py` at 1366x768 on a return visit (guide closed). The test counts every mouse click and every typed entry. Each task starts from a fresh Map page.

| Task | Steps | Clicks (limit) | Time | What the visitor sees |
|---|---|---|---|---|
| 1. Find the top-priority places to plant trees in Dorchester. | Click Choose a neighborhood. Type Dorchester. Click Plant trees: top priority in the map key | 2 + 1 typed (4) | 5.4 s | The Plant trees (3) tab lists X-16, W-16 and Y-20. The map shows only them |
| 2. Find out why one area is flagged. | Click a red area on the map (X-13) | 1 (2) | 2.3 s | Area details for South Boston X-13: "This area was hotter than 9 in 10 Boston areas in July 2019." |
| 3. See where Boston lost trees from 2019 to 2024. | Click Color the map by. Pick Trees gained or lost (2019 to 2024) | 2 (3) | 3.2 s | Brown where trees were lost, green where they were gained, with a plain key |
| 4. Find what "Save trees: watch" means. | Click Save trees: watch in the map key | 1 (2) | 2.1 s | Under the key: "Lost trees recently, from 2019 to 2024." |
| 5. Make the heat rule stricter and see which areas would leave the list. | Click What if? in the top bar. Click the heat slider to the right | 2 (3) | 4.2 s | "Hot means hotter than 88 out of 100 Boston areas." Would leave the list: 19 areas, each with a reason |

All 5 passed. In all: 8 clicks and 1 typed entry. No task needed the guide or the How it works page.

## Table 7. Nielsen's 10 heuristics, before and after

Scored 1 (poor) to 5 (strong) by walking each page as a first-time visitor.

| Heuristic | Before | After | What changed |
|---|---|---|---|
| 1 Visibility of system status | 3 | 4 | The key says when one group is shown. Counts follow every filter. Each What if? slider has a live sentence |
| 2 Match with the real world | 1 | 4 | No codes on screen. "Hotter than 9 in 10 Boston areas." Area IDs and points still need a line of help |
| 3 User control and freedom | 3 | 4 | Clear filters. A second click on a group undoes it. Back to the main rules. The guide closes and reopens |
| 4 Consistency and standards | 2 | 4 | One word file. The same five names on the map, key, lists, details and CSV |
| 5 Error prevention | 3 | 4 | What if? says up front that the main lists do not change. Streets turns off with no internet |
| 6 Recognition rather than recall | 2 | 4 | Names and counts in the key. Hover gives the priority name and a one-line reason |
| 7 Flexibility and efficiency | 3 | 4 | One click on the key filters map and lists. A row click opens details. CSV with plain headers |
| 8 Aesthetic and minimalist design | 3 | 4 | Three numbers, not four. Two main controls up front. Tier filter merged into the key |
| 9 Recognize and recover from errors | 3 | 4 | Empty lists say so. An area on neither list shows each rule check with a plain yes or no |
| 10 Help and documentation | 3 | 4 | A three-step guide on the first visit. A tooltip on every control. How it works and a glossary |
| Total (out of 50) | 26 | 40 | |

## Table 8. Jargon on screen

Hits on unique screen lines of all three pages, with every tab open and one area picked. The glossary is the one place allowed to use the report's terms, to link them to the plain names.

| Term | Before | After, outside the glossary | After, in the glossary |
|---|---|---|---|
| hexagon | 50 | 0 | 1 |
| tier | 14 | 0 | 5 |
| screened | 10 | 0 | 0 |
| official | 6 | 0 | 0 |
| Plant 1 | 2 | 0 | 0 |
| lens | 2 | 0 | 0 |
| percentile | 1 | 0 | 0 |
| rank | 1 | 0 | 0 |
| Protect A, Protect B, Plant 2, Plant 3 | 1 each | 0 | 0 |
| analysis set, LISA, Moran | 0 | 0 | 0 |
| Total | 90 | 0 | 6 |

`tests/test_labels.py` checks more states than this table: every map coloring, the What if? page with sliders moved, every hover, all 101 reasons and areas on neither list. It finds 0 hits outside the glossary.

# 6. New findings log rows

None. Step 16 changed the app's words, layout and interaction only. No data issue was found.

# 7. Rule changes and PROJECT_RULES.md changes

The Dashboard section of PROJECT_RULES.md was rewritten for Step 16. No data or scoring rule changed.

- Audience: a first-time Boston resident or city staff member first, a planner second.
- Pages: Map, What if? and How it works, from `app/views/map_page.py`, `what_if.py` and `how_it_works.py`.
- `app/labels.py` is the single source of visible words. `docs/naming_guide.md` lists old and new names.
- Internal terms appear only in the glossary. Reading level grade 8 or below. Both are tested.
- Reasons in full plain sentences. `rule_checks` mirrors `build_lists` for the checks and What if? reasons.
- Map page layout: Show, neighborhood and Clear filters up front. Layer, Background map and priority zones in a smaller row. The key filters by group. No codes on the map.
- Start here opens on the first visit only, using a browser cookie.
- Background map (Streets or Plain) replaces the Street map switch. Offline still turns Streets off.
- Tests: `tests/test_labels.py` and `tests/e2e/test_tasks.py` are new. `tests/e2e/demo_shots.py` waits for the deck step.

# 8. Files created or changed

Commit e432833 holds the app, tests, docs, figures and tables. The spec, this PDF and the live check results follow in a second commit.

@files a7da73b e432833
