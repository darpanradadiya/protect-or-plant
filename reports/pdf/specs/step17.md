title: Protect or Plant: Step 17 review (proposal, reflection, slide reading lines, package refresh)
subtitle: ALY6980 Capstone, Fall 2026. Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen. Parts A and B (15.1 and 15.2) are individual work by Darpan Radadiya.
output: reports/pdf/step17_review.pdf
---

# 1. Summary

Step 17 strengthens the individual proposal and reflection, adds plain reading lines and a new demo to the slides, and refreshes the sponsor package. The report and its figures stay exactly as submitted. The slides got only small text changes and new dashboard screenshots: no design, layout, theme or naming changes. The app code did not change.

- **15.1 proposal.** A new Literature Review (**584 words**, 630 with its headings) and an Annotated Bibliography of **five articles**, each verified against Crossref (Obermeyer et al. also via PubMed). Annotations run **142 to 150 words**. Purpose, scope (feasibility, dependencies, the NOAA fallback) and methods (a table of established practices) are stronger. Body: **3,600 words** (3,444 without citations), or **4,341** with the annotated bibliography. **16 pages**, 0 errors, 0 overfull boxes. A Word copy also built cleanly (652 KB).
- **15.2 reflection.** No peer template folder exists, so the peer evaluations stay the standard version. The reflection keeps the four equal parts and adds the dashboard redesign: internal terms **90 to 0**, reason reading grade **8.5 to 3.5**, usability score **26 to 40 of 50**, five first-visit tasks in a click or two. **1,094 body words**, reading grade 4.4.
- **14.2 slides.** 19 slides changed on screen and 10 in their notes (Section 4). Every dashboard screenshot is new, taken from the live app. Old page names are gone. Seven results slides have a plain reading line at 18 pt or more and at most 45 words. The demo now runs the five first-visit tasks. `src/check_presentation.py` passes: **20:04 estimated** against 20:00 planned.
- **14.3 package.** Rebuilt from commit ca6ab24. The full zip is **184.7 MB** and the NoRawData zip is **115.7 MB**. Both fresh copies pass all **57 app and wording tests**. The Mac launcher ran online, then with all outside network blocked. Both runs worked.
- **Uploads.** Five files changed since the earlier uploads and need uploading again (Table 8). The report PDF and the peer evaluations are unchanged.
- **Term search.** The brief's ten search terms over 1,966 files in `submissions/`, including every member of 12 zips, found **0 hits outside raw data values**. All 246 hits are owner first names in the city's raw property file, in three copies of that file (Table 7).

# 2. Decisions needed

## Decision 1. The report's test counts no longer match the app

The submitted report says the dashboard has 36 app tests and 23 browser tests. After Step 16 there are 44 and 32. `src/check_report.py` now checks 115 claims and finds exactly these 2 mismatches.

- **Option A:** leave the report as submitted. The counts describe the app at submission.
- **Option B:** edit the report and submit it again.
- **Recommendation:** Option A. The brief froze the report. Every other claim still matches its output. The project plan and rubric map in the package now give the new counts.

## Decision 2. The slide 16 map legend keeps its short codes

The legend inside the slide 16 figure still reads Protect A (15) to Plant 3 (3). The panel beside it now gives each tier's plain meaning at 20 pt, such as "A: lost trees in both periods".

- **Option A:** keep the figure and explain the tiers in the panel (done).
- **Option B:** redraw the figure with long legend labels.
- **Recommendation:** Option A. The brief allows no design changes. Long labels would shrink the legend or cover the map.

## Decision 3. Which 14.3 files to upload again

- **Option A:** upload only the new full zip. The report PDF is byte for byte the same as before.
- **Option B:** upload both files again.
- **Recommendation:** Option A, if Canvas keeps the earlier report upload. If Canvas replaces the whole submission, upload both.

## Decision 4. The fifth annotated article

Our bibliography had four of the studies the Literature Review leans on: Alonzo et al. (2021), Hoffman et al. (2020), Saisana et al. (2005) and Ziter et al. (2019).

- **Option A:** Obermeyer et al. (2019), on a biased health algorithm.
- **Option B:** Gebru et al. (2021), on datasheets for datasets.
- **Recommendation:** Option A (done). The equity view is the riskiest new part of Phase 2, and this study shows how a proxy can hide bias. Gebru et al. stay cited in the Literature Review.

# 3. Checks run and results

| Check | Result |
|---|---|
| Proposal checker (`check_proposal.py`) | All checks pass. 0 dashes, 335 sentences, mean 10.3 words, none over 14 (15 with a citation). 25 references, all cited both ways. No 8-word run shared with the group report |
| Annotated bibliography | 5 entries, each citation identical to its reference. 143, 150, 146, 146 and 142 words. No dashes, no long sentences, no overlap with the report |
| Crossref | All five DOIs resolve to the cited title, authors, year, volume, issue and pages. Obermeyer et al. (2019) also matched in PubMed |
| Proposal build | XeLaTeX, two passes: 0 errors, 0 overfull, 0 underfull, 0 undefined references. 16 pages (title page and 15 numbered). Title and author in the file properties |
| Proposal Word copy | `make_docx.py` (pandoc, then python-docx): 8 tables, 3 images, page breaks before the summary, references and annotated bibliography. No leftover LaTeX |
| Reflection | 1,094 body words (under about 1,100). 0 long sentences, 0 dashes, grade 4.4. Word and PDF rebuilt (3 pages) |
| Deck checker (`check_presentation.py`) | PASS. 42 slides (24 main). 58 claims, 0 mismatches. 0 unmatched numbers. 74 citations, all in the references. Reading lines 18 pt or more. Words on slides with a reading line: at most 44 |
| Timing | Planned 20:00, estimated 20:04 (2,509 spoken words at 130 a minute, plus 44 s of demo actions). Parts: 5:07, 4:51, 5:11, 4:55. Every slide within 15 percent of its target (Table 1) |
| Slide renders | All 42 slides rendered and checked by eye. 19 differ from the submitted deck, all on purpose (Section 4) |
| Demo rehearsal (`tests/e2e/demo_shots.py`, live app, 1366x768) | Passed. First load 10.6 s. Clicks per task: 2, 2, 2, 1, 1. The stricter heat rule (85 out of 100) keeps 53 plant areas, so 13 leave |
| Report checker (`check_report.py`) | 115 claims checked, 2 mismatches: the frozen report's test counts (Decision 1). The report and its figures are unchanged |
| Fresh full zip | 393 files, 30 raw files, no git metadata, launcher keeps its run permission. 57 of 57 app and wording tests pass |
| Fresh NoRawData zip | 363 files, 0 raw files. Its guide says it is the lighter copy. 57 of 57 tests pass |
| Mac launcher, first run, online | Installed `app/requirements.txt` into `code/.venv_app`. The test shell then refused its port, so we started it again from a normal shell. No install that time. Healthy after 1 s. Street map, 66 plant and 35 save areas, 553 of 682 checked, the five priority names, no page errors |
| Mac launcher, network blocked | Started under a macOS profile that blocks every outside connection except localhost (the tile host failed under it). Healthy after 1 s, map ready in 4.3 s. Plain map, Background map set to Plain and locked, the same counts and names, 0 outside requests, no page errors (Figure 20) |
| Windows launcher | Not tested: no Windows machine here |
| Term search | 1,966 files, counting every member of 12 zips. 106 PDFs (text and properties), 3 decks (slides and notes) and 4 Word files read. 0 hits outside raw data values (Table 7) |
| Before push | No secrets, nothing from `data/raw`, no file over 50 MB. The repository's git folder is 278 MB on disk: 135 MB packed and 143 MB loose |

@pagebreak

# 4. Figures

Each figure puts the submitted slide on the left and the new one on the right.

## Results slides with a reading line

@figure reports/figures/step17/slide_11_before_after.png | Slide 11. The maps are a little shorter to make room for the reading line: darker green means more trees, darker red means hotter. | width=0.98

@figure reports/figures/step17/slide_12_before_after.png | Slide 12. New line under the cluster map: red marks hot places with hot neighbors, forming one harbor belt. | width=0.98

@figure reports/figures/step17/slide_13_before_after.png | Slide 13. The line says what each bar is: one income group, from Q1 (fewest low income residents) to Q5 (most). | width=0.98

@figure reports/figures/step17/slide_16_before_after.png | Slide 16. The side panel now gives each tier's plain meaning at 20 pt. The figure and its legend are unchanged (Decision 2). | width=0.98

@figure reports/figures/step17/slide_17_before_after.png | Slide 17. The tier legend gains a plain line: still hot means hotter than 6 in 10 hexagons from space. | width=0.98

@figure reports/figures/step17/slide_18_before_after.png | Slide 18. New line on how to read the bars: overlap is the share of places both lists hold, and shorter bars moved more places. | width=0.98

@figure reports/figures/step17/slide_19_before_after.png | Slide 19. New line on what the bars compare: red is the plant list, gray is all screened hexagons. | width=0.98

@figure reports/figures/step17/slide_28_before_after.png | Slide 28 (backup). The scatter's axes, shaded zone and dashed lines are explained at 20 pt beside the chart. | width=0.98

## Page names and the demo

@figure reports/figures/step17/slide_06_before_after.png | Slide 6. The audience table uses the new page names: Map, What if? and How it works. | width=0.98

@figure reports/figures/step17/slide_21_before_after.png | Slide 21. The demo slide shows the new Map page. The notes now walk through the five first-visit tasks. | width=0.98

@figure reports/figures/step17/slide_32_before_after.png | Slide 32 (backup). The Map page with the question, the key and both lists. | width=0.98

@figure reports/figures/step17/slide_33_before_after.png | Slide 33 (backup). The Start here guide. | width=0.98

@figure reports/figures/step17/slide_34_before_after.png | Slide 34 (backup). Task 1: three Tier 1 plant hexagons in Dorchester. | width=0.98

@figure reports/figures/step17/slide_35_before_after.png | Slide 35 (backup). Task 2: area details explain why X-13 is listed. | width=0.98

@figure reports/figures/step17/slide_36_before_after.png | Slide 36 (backup). Task 3: tree change from 2019 to 2024. | width=0.98

@figure reports/figures/step17/slide_37_before_after.png | Slide 37 (backup). Task 4: the key explains Save trees: watch (Tier B). | width=0.98

@figure reports/figures/step17/slide_38_before_after.png | Slide 38 (backup). Task 5: a stricter heat rule drops 13 hexagons. | width=0.98

@figure reports/figures/step17/slide_39_before_after.png | Slide 39 (backup). The plain background map. | width=0.98

@figure reports/figures/step17/slide_40_before_after.png | Slide 40 (backup). The How it works page. | width=0.98

@figure reports/figures/step17/launcher_offline_1366x768.png | The fresh package copy, started by the Mac launcher with all outside network blocked. The map is plain, Background map is locked on Plain, and the lists are complete. | width=0.9

@pagebreak

# 5. Key tables

## Table 1. Timing of the 24 main slides

@table reports/tables/step11_timing.csv | Planned and estimated time per slide (seconds). The demo's estimate adds 44 s of actions to its speech | cols=slide,part,title,start_s,target_s,spoken_words,action_s,estimated_s

## Table 2. Planned and estimated time by part

| Part | Planned | Estimated |
|---|---|---|
| 1 The question | 5:00 | 5:07 |
| 2 Data and method | 5:00 | 4:51 |
| 3 Results | 5:00 | 5:11 |
| 4 Demo and advice | 5:00 | 4:55 |
| Total | 20:00 | 20:04 |

## Table 3. Slides that changed

| Slide | On screen | In the notes |
|---|---|---|
| 6 | Page names in the audience table | Yes |
| 11, 12, 13 | Reading line (18 pt) | Yes: shows, means, why it matters |
| 15 | No | Yes |
| 16 | Plain tier meanings in the side panel | Yes |
| 17, 18, 19 | Reading line (18 pt) | Yes: shows, means, why it matters |
| 21 | New Map page screenshot | Yes: the five first-visit tasks, about 35 s each |
| 28 (backup) | Axis and shading explained at 20 pt | No |
| 32 to 40 (backup) | New live-app screenshots and titles | No |

## Table 4. The five annotated articles

| Article | Why it is in the bibliography |
|---|---|
| Alonzo et al. (2021), Environmental Research Letters | Cooling by time of day and canopy layout: night heat must join the evidence |
| Hoffman et al. (2020), Climate | Redlined areas run hotter in 94 percent of 108 urban areas: supports the equity view |
| Obermeyer et al. (2019), Science | A cost proxy hid bias in a health algorithm: show each equity measure, not one score |
| Saisana et al. (2005), Journal of the Royal Statistical Society A | Uncertainty and sensitivity analysis for composite rankings: test the equity weights |
| Ziter et al. (2019), PNAS | Cooling peaks at block scale above 40 percent canopy: sets the scale for field checks |

## Table 5. Proposal word and page counts

| Measure | Value |
|---|---|
| Body words (Executive Summary to the end of Section 9) | 3,600 |
| Body words without citations | 3,444 |
| Annotated bibliography words (with its intro) | 741 |
| Body plus annotated bibliography | 4,341 |
| Literature Review words (without and with headings) | 584 and 630 |
| Executive Summary words | 341 |
| References | 25 |
| Pages | 16 |

## Table 6. Package zips

| File | Zip size | Unzipped | Files |
|---|---|---|---|
| ProjectGroup2_Protect_or_Plant_Final_Deliverable.zip | 184.7 MB | 282.8 MB | 393 |
| ProjectGroup2_Protect_or_Plant_Final_Deliverable_NoRawData.zip | 115.7 MB | 136.9 MB | 363 |

## Table 7. Term search over submissions

| Where | Files | Hits |
|---|---|---|
| Everything outside raw data | 1,963 | 0 |
| The city's raw property file (owner first names), three copies | 3 | 246 |
| Wider net: four more terms, all files | 1,966 | 610, all of them hexagon IDs (one map column shares its two letters with a term) |

The search reads PDF text with Ghostscript and decodes each PDF's properties. An earlier pass also matched the raw bytes of compressed PDF streams. It found 711 matches of one short term, all random bytes. So the final pass reads only text and properties.

## Table 8. Upload files, changed since the earlier uploads

| Assignment | File | Status |
|---|---|---|
| 14.2 | ProjectGroup2_Protect_or_Plant_Final_Presentation.pptx (9.0 MB) | Changed: upload again |
| 14.2 | ProjectGroup2_Protect_or_Plant_Final_Presentation.pdf (8.2 MB) | Changed: upload again |
| 14.3 | ProjectGroup2_Protect_or_Plant_Final_Deliverable.zip (184.7 MB) | Changed: upload again |
| 14.3 | ProjectGroup2_Protect_or_Plant_Final_Report.pdf (5.1 MB) | Unchanged |
| 15.1 | Darpan_Radadiya_Individual_Project_Proposal.pdf (821 KB) | Changed: upload again |
| 15.2 | Darpan_Radadiya_Individual_Reflection.pdf (69 KB) | Changed: upload again |
| 15.2 | Darpan_Radadiya_Peer_Evaluations.pdf (67 KB) | Unchanged |

@pagebreak

@include reports/pdf/specs/step17_extracts.md

# 6. New findings log rows

None. No data changed in this step.

# 7. Rule changes and PROJECT_RULES.md changes

The same changes went into PROJECT_RULES.md and the local rules file.

- Notes on a results slide say what it shows, what it means and why it matters to the sponsor.
- A results slide with a plain reading line (a shape named Explain, 18 pt or more) may hold up to 45 words. Others keep the 35-word cap. `src/check_presentation.py` checks both.
- `tests/e2e/demo_shots.py` rehearses the slide 21 demo (the five first-visit tasks) on the live app and saves 9 screenshots.
- The demo says once that the app calls each hexagon an area and gives each tier a plain name. The slides keep hexagon and tier.
- The 15.1 rule adds the annotated bibliography checks and the Word build (`make_docx.py`).

# 8. Files created or changed

Course folders under `submissions/` are not tracked. Changed there: the 15.1 proposal (source, PDF, Word copy, `check_proposal.py`, `make_docx.py`, README), the 15.2 reflection (markdown, Word, PDF, README), the 14.2 folder (deck, PDF, speaker script, Q&A), both 14.3 zips and folders, every UPLOAD folder, `SUBMISSION_CHECKLIST.md` and `.pdf`, and the new `UPLOADED_BEFORE.json`.

@files ae94e6c
