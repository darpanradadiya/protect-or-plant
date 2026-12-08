title: Protect or Plant: Step 10 review (submission folders, part 1)
subtitle: ALY6980 Capstone, Fall 2026. Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen.
output: reports/pdf/step10_review.pdf
---

# 1. Summary

Step 10 prepares the course hand-ins. No data, rule or list changed. The analysis set is still 553 of 682 hexagons, with 35 on the protect list and 66 on the plant list.

- **Part A, folders.** `submissions/` holds four folders, one per assignment: 14.2 and 14.3 (group), 15.1 and 15.2 (individual). Each has a README that says what goes in it and what is missing. Git ignores the whole folder.
- **Part B, group names and report fixes.** The report title page now reads "Prepared by: Project Group 2" with all four names. The report speaks as "we" throughout. The AI line is unchanged. The About page and the README name the group and all four members. The app footer names no author, so it did not change. A full proofread found 20 problems. All are fixed (Table 1). The report check passes with 115 claims and 0 mismatches. The PDF has 34 pages, 0 errors and 0 overfull boxes.
- **Part C, offline dashboard.** A new Street map switch sits under the Explore map. Without internet, the app turns it off by itself and shows a plain map with the same hexagons and tier labels (Figures 2 and 3). The label font is served by the app itself. Two launchers, `Run_Dashboard_Mac.command` and `Run_Dashboard_Windows.bat`, set up and start the app.
- **Part C, sponsor package.** `ProjectGroup2_Protect_or_Plant_Final_Deliverable.zip` is **149.2 MB**. It unzips to 242.3 MB in 322 files (Table 2). A fresh unzipped copy passed every check: launcher, app tests, offline run and a pipeline rerun (Table 4).
- **Part D, theme samples.** Two themes, four sample slides each, side by side in `submissions/14.2_Final_Presentation_to_Sponsor/theme_samples.pdf` (Figures 5 to 9). **The theme choice is yours.**
- **Part E, push and live check.** Three commits were pushed: 04c3da3, e51dc46 and this review. The live app passed its smoke test at 1366x768 and 1920x1080. On the live app, the plain map loads its font from the app with status 200.

# 2. Decisions needed

## Decision 1. Which theme for the final deck

- **Option A, Light.** White slides, dark gray text, a slim gray accent under each action title. It matches the report and the dashboard, which use the same white space and the same neutral gray accent.
- **Option B, Bold.** A dark slate band behind each title, and dark title and section slides. Section breaks stand out more from the back of a room. It adds one new color, the slate, which the report and dashboard do not use.
- Both keep 16:9, Arial, action titles, body text of 20 pt or more, and green and red only for the two lists (Figures 5 to 9).
- **Recommendation:** Option A. The rubric scores consistency of visual language, and A looks like the report and the dashboard. If you prefer B, its big section number could also be added to A's divider.

## Decision 2. The Tier B legend wording

- The map legend and Figure 7 call Protect B "lost tree cover 2019 to 2024 only". Strictly, Tier B hexagons did not lose 1 point or more from 2014 to 2019. Some lost a little.
- **Option A:** keep the short wording. **Option B:** change it to "lost cover 2019 to 2024, little or none before" in the app legend and the figure.
- **Recommendation:** Option B, at the deck rebuild, so the app, the figure and the slides change together. The report text is already exact: "Tier A holds 15 that lost at least 1 point in both periods."

## Decision 3. Words to fix in the deck at the rebuild

- The current deck still names only Darpan Radadiya and says "I". The rebuild in the chosen theme will name Project Group 2 and say "we".
- Slide 13 calls AA-10, Y-9 and Y-10 "downtown". AA-10 sits in the South Boston Waterfront. The report now says "dense blocks near downtown". **Recommendation:** use the same words in the deck.

## Decision 4. Team roles in the project plan

- The plan's "Team roles" section is left blank on purpose. Each member should write their own role. **Recommendation:** fill it in before upload, then rebuild the plan PDF and the package (the command is in the plan).

# 3. Checks run and results

| Check | Result |
|---|---|
| Report checks (`src/check_report.py`) | Pass. 115 claims, 0 mismatches. 448 numbers scanned, 0 unmatched. 0 long sentences, 0 dashes, 0 bold terms in paragraphs. The test counts now read 36 app tests and 23 browser tests |
| Report build (XeLaTeX, two runs) | 34 pages, 0 errors, 0 overfull boxes |
| AppTest (`tests/test_app.py`) | 36 of 36 pass in about 10 seconds. New tests cover the street map switch, the offline plain map, the glyph and sprite files, and the static URL on Streamlit Cloud |
| Browser tests (`tests/e2e`) | 23 of 23 pass, including the new offline test at 1366x768 and 1920x1080 (Table 3) |
| Offline test | Every outside request blocked, in the browser and on the server. The map is plain, the switch is off and disabled, the tier labels load from the app (status 200), a map click opens X-13, and all three pages fit. 0 outside requests, 0 console errors |
| Live smoke test | Pass at 1366x768 (7.5 s first load) and 1920x1080 (7.7 s). It now waits for the Street map switch. At 1366x768 it turns the street map off: the style is plain and the font loads with status 200 |
| Presentation checks (`src/check_presentation.py`) | Still pass after the report edits: 62 claims, 0 mismatches |
| Package from a fresh unzip | All pass (Table 4) |
| Before each push | No secrets, nothing in `data/raw`, nothing in `submissions/`, no file over 50 MB. GitHub reports the repository at about 129 MB |

## A bug found by the live check, and fixed

The first live check failed. The plain map asked for `app/static/glyphs/Open Sans Regular/0-255.pbf`. Locally that worked. On Streamlit Cloud it returned 404, while other static files returned 200. The space in the folder name was the cause. The font file now sits at `app/static/glyphs/0-255.pbf`, and the font name moves to the URL query string, which the server ignores. A second fix keeps the `/~/+/` path prefix that Streamlit Cloud uses. After the fix, the live check passed.

@pagebreak

# 4. Figures

@figure reports/figures/step10/report_title_page.png | The report title page now names Project Group 2 and all four members, in the agreed order. | width=0.55

@figure reports/figures/step10/offline_explore_1366x768.png | The Explore page in the offline browser test, every outside request blocked. The map is plain, with no streets, but keeps the tier labels. The Street map switch is off and grayed out, and the legend says "Plain map". | width=0.95

@figure reports/figures/step10/launcher_offline.png | The dashboard started by the Mac launcher from a fresh unzipped package, on its second run with the network blocked. No install step ran. Same plain map and numbers: 553, 35 and 66. | width=0.95

@figure reports/figures/step10/launcher_online.png | The same launcher on its first run, online. It installed the packages, started the app, and the street map loaded. | width=0.95

@figure reports/figures/step10/theme_overview.png | Overview of the two themes. Theme A on the left, Theme B on the right. One row per sample slide. | width=1.0

@figure reports/figures/step10/theme_pair_1.png | Title slide. Both show Project Group 2, the four names, the course, the sponsor, December 2026 and a QR code to the live app. | width=1.0

@figure reports/figures/step10/theme_pair_2.png | Section divider, Part 2 of 4. The current part is marked by a thicker bar and bold text, not by color alone. | width=1.0

@figure reports/figures/step10/theme_pair_3.png | Chart slide with the lists map. Action title, the report's map colors, and two callouts in the list colors. | width=1.0

@figure reports/figures/step10/theme_pair_4.png | Number slide for the satellite check. Big numbers with tier labels in words. | width=1.0

@pagebreak

# 5. Key tables

## Table 1. Report fixes

| # | Where | Problem | Fix |
|---|---|---|---|
| 1 | Title page and whole report | Single author, "I", "my proposal" | "Prepared by: Project Group 2" and four names. 64 spots now say "we" or "our". The AI line is unchanged |
| 2 | Figure 7 caption | Said Tier 3 is "white with an orange edge" | "white with orange hatching", as drawn |
| 3 | Executive summary, Sections 6 and 8 | Tier A "also lost cover" from 2014 to 2019 | "lost at least 1 point" in both periods, the actual rule |
| 4 | Table 9 | Q-29 showed -1.0 (true -0.98, Tier B). H-28 showed -0.0 | Change columns use two decimals, with no minus zero |
| 5 | Section 4 | A 19.4 point gap next to Section 9's 2.1 point maximum | The 19.4 gap is now placed on a Harbor Islands piece, outside the analysis set |
| 6 | Section 6.1 | "The older heat index rank" | "The heat index rank over all hexagons" |
| 7 | Section 4 | One "average" heat field | Two "average" heat fields are really 3 pm readings (F08) |
| 8 | Sections 5 and 7 | "rules lab" | "Rules lab", the page name |
| 9 | Executive summary | "Stayed in all scenarios but one", right after "10 scenarios" | "At least 5 of 6" plant scenarios and "at least 3 of 4" protect scenarios |
| 10 | Table 1 | "Still hot in 2024 and 2025 data" | "Combined 2024 and 2025 data" |
| 11 | Appendix C | Step column not explained | "The Step column gives the project step that found the issue." |
| 12 | Section 10 | "Their questions" had no clear subject | "Planners' questions" |
| 13 | Section 6.1, Figure 5 | Text said "group 1 to 5", the figure says Q1 to Q5 | Text uses Q1 to Q5 |
| 14 | Section 5 | "Final heat rank" used before it was named | Named where it is defined |
| 15 | Sections 4 and 6, Figure 10 | "heat hours layer" | "heat event hours layer", as in Table 7 and Figure 10 |
| 16 | Section 7 | Figure 13 referenced before Figure 12 | Now referenced in the Rules lab paragraph, in order |
| 17 | Section 7 | "opens its card in the side panel" | "opens the hexagon's card in the Selected hexagon tab" |
| 18 | Executive summary and Section 8 | "dense downtown blocks", but AA-10 is in the South Boston Waterfront | "dense blocks near downtown" (4 places) |
| 19 | Appendix A | Satellite labels for protect hexagons unexplained | "Satellite labels use the plant list terms." |
| 20 | Table 10 | Residents "None" read like missing data | "0" |
| 21 | Table 6 | One plant scenario sat below the protect rows | Plant rows first, then protect rows |
| 22 | Table 1 and Section 7 | Old test counts | 36 app tests and 23 browser tests, plus one sentence on the offline map |

Rows 2 to 21 are the 20 proofreading fixes. Row 1 is the group wording, and row 22 follows the new tests.

## Table 2. Package contents and sizes

| Item | Size | What it is |
|---|---|---|
| `HOW_TO_RUN.md` | 4 KB | What is inside, open the report, run the dashboard, rerun the pipeline, run the tests, links |
| `Run_Dashboard_Mac.command`, `Run_Dashboard_Windows.bat` | 2 KB each | One-click launchers |
| `Protect_or_Plant_Final_Report.pdf` | 5.1 MB | The final report |
| `Project_Plan_and_Timeline.pdf` | 0.1 MB | Goals, step plan with git dates, 14 key decisions, Team roles (to fill) |
| `Rubric_Map.pdf` | 0.1 MB | One page: evidence for each of the six criteria |
| `docs/` | 24.2 MB | Data log, findings log, data dictionary, field map, 5 review PDFs (Steps 1 to 9; there is no Step 7 PDF) |
| `code/` without raw data | 66.9 MB | Code at commit e51dc46, tests, report source, reports, processed and interim data |
| `code/data/raw` | 146.0 MB | The 30 raw files the pipeline reads, plus the data dictionaries |
| Whole folder | 242.3 MB | 322 files |
| Zip | 149.2 MB | Raw data is 69.0 MB of it once compressed |

## Raw data: what is included

The full `data/raw` is 1,437.8 MB in 33 files. Most of it is two city canopy zips (1.0 GB and 265 MB). The pipeline reads only five files inside them. So the package holds slim copies with those five files, under the same names. The three loose hexagon files next to those zips are copies of zip members, so they are left out. Every other raw file goes in. The largest included files are the FY2026 property assessment (80.2 MB), Parcels 2025 (26.4 MB) and the slim 2019 to 2024 canopy zip (20.1 MB). The total, 146.0 MB, is under the 500 MB limit, so the raw files are included rather than only the download scripts. Without them the zip would be about 80 MB.

## Table 3. Offline browser test (`reports/tables/step8_offline.json`)

| Size | Map style | Font requests | Outside requests | Console errors | Map click | Pages that fit |
|---|---|---|---|---|---|---|
| 1366x768 | plain | all 200 | 0 | 0 | X-13 opened | 3 of 3 |
| 1920x1080 | plain | all 200 | 0 | 0 | X-13 opened | 3 of 3 |

## Table 4. The package, tested from a fresh unzip

| Step in HOW_TO_RUN.md | Result |
|---|---|
| Unzip | Launcher keeps its executable bit. `.streamlit/config.toml` is present |
| Mac launcher, first run, online | Created `code/.venv_app`, installed `app/requirements.txt`, started the app. Healthy after 20 seconds (pip had a warm cache; a first install on a new machine takes longer). Explore showed 553, 35 and 66 with the street map, and no page errors |
| App tests in the launcher environment | After `pip install pytest`: 36 of 36 pass in 10.5 seconds |
| Mac launcher, second run, network blocked | No install step. Healthy after 2 seconds. Plain map, switch disabled, 553 and 66, 0 outside requests, 0 page errors |
| Pipeline rerun from the slim raw data | `build_master.py` (16 s) and `build_lists.py` (4 s) rebuilt `hex_master.csv` and `hex_scored.csv`. Both match the originals exactly: same 682 rows and columns, numeric difference 0. The same held with `data/interim` deleted first |
| Windows launcher | Not tested: no Windows machine here. It is kept short, with plain `cmd` commands and Windows line endings |
| macOS Gatekeeper | Not tested by double-click from a download. `HOW_TO_RUN.md` explains right-click, Open |

# 6. New findings log rows

None. The report fixes are wording and table format, not data issues. The glyph 404 on Streamlit Cloud is an app issue, so it is recorded here (Section 3), as agreed in Step 8.

# 7. Rule changes and CLAUDE.md changes

No scoring rule changed. CLAUDE.md changes:

- Project: Project Group 2 and the four names, always in this order. Group deliverables name all four and say "we". Individual deliverables (15.1, 15.2) name only Darpan Radadiya, and only the reflection says "I".
- Report: it calls the earlier submission "our project proposal" and speaks as "we", except the AI line.
- Dashboard: the plain map mode (Street map switch, automatic plain map offline, one empty data source, local font from `app/static`, the `/~/+/` prefix on Streamlit Cloud, `POP_BASEMAP`), and the two launchers.
- New section, Sponsor package: `submissions/` is never committed. `src/build_package.py` builds the 14.3 package from the current commit. `package/` holds `HOW_TO_RUN.md` and the plan and rubric specs. `src/theme_samples.py` builds the two theme samples.

# 8. Files created or changed

@files d3bc8ff
