title: Protect or Plant: Step 6 review (final report in LaTeX)
subtitle: ALY6980 Capstone, Fall 2026. A Boston tree canopy and heat screening tool at the hexagon level.
output: reports/pdf/step6_review.pdf
---

# 1. Summary

Step 6 writes the final report in LaTeX. It reuses the Draft 3 text where it fits and updates it with the real results. The satellite check is now a finished result, not a plan.

**Update after approval (2026-12-08):** Step 6 is approved. Section 9 lists the changes made after approval, and Section 10 the review fixes. Their counts replace the ones below.

- **Report:** `report/protect_or_plant_report.pdf`, 35 pages, 5.2 MB. Source: `report/protect_or_plant_report.tex`, compiled with XeLaTeX in Times New Roman, with the Draft 3 preamble.
- **Length:** 4,420 body words from the executive summary to the conclusion (4,373 without citations). The executive summary has 372 words and fits on one page.
- **Body:** 13 figures (12 data figures and the method flowchart) and 8 tables. Appendices hold the full protect list (35 rows), the full plant list (66 rows), a condensed findings log (56 rows) and the run order.
- **Style:** 496 sentences, 9.3 words on average. None is over 14 words without citations, or over 15 with them. No em dashes, and no bold or italic terms in paragraphs.
- **Sources:** 21 references, all cited, and every citation has a reference. Every source is from the Draft 3 list, the annotated bibliography or the data log.
- **Numbers:** 104 key claims match their output field. A scan of 430 numbers in the text found none without a source. One range was wrong and is fixed (Section 3).
- **New figures:** the final heat rank map and its cluster map (Figures 1 and 2). Moran's I is 0.917 for the final rank, against 0.869 for the Step 3 rank.
- **GitHub:** the Step 6 work is committed locally in two commits and not pushed yet (Decision 1). The repository is public: https://github.com/darpanradadiya/protect-or-plant.
- **Deploy:** not deployed. You click Deploy. The seven clicks are in the README and in the summary for the planning chat.

# 2. Decisions needed

## Decision 1. When to push the report to the public repository

The repository is public, and TurnItIn compares submissions with web sources. A public copy of the report could show up as a match to my own report.

- **Option A:** push the code, figures and review PDF now, and keep `report/` local until after grading. The report sits in its own last commit, so this is one command.
- **Option B:** push everything now.
- **Option C:** never publish the report. Keep it out of git.
- **Recommendation:** Option A. The dashboard and code can go live today without the report.

## Decision 2. Draft 3 or Draft 2

The Draft 3 file (`ALY_6980_Project_outline_3_Report_Darpan_Radadiya.pdf`) calls itself "Project Proposal Draft 2: Early Prose" on its title page and in its header. The report calls it Draft 3 in five places, as you did.

- **Options:** keep "Draft 3", change to "Draft 2", or say "my proposal".
- **Recommendation:** keep "Draft 3" if that is the name the course used for that submission.

## Decision 3. The AI assistance line

Appendix D ends with "Claude (Anthropic) assisted with code and drafting." A LaTeX comment marks it: `% AI-USE NOTE: check the next sentence against the course AI policy before submitting.`

- **Options:** keep the line, expand it with what was assisted, or move it to an acknowledgment.
- **Recommendation:** check the course policy, then keep or expand it.

## Decision 4. Publisher names for the data log datasets

Five data sets from the data log had no author in Draft 3. I cited them as City of Boston (n.d.-a to n.d.-e), with the Analyze Boston package page as the URL. They are neighborhood boundaries, the City Land Audit, Climate Ready Boston social vulnerability, Parcels 2025 and the Urban Forest Plan layers. I dropped Boston Maps (2024) Parcels 2024, because the project used Parcels 2025.

- **Options:** keep City of Boston, or use the publisher shown on each Analyze Boston page.
- **Recommendation:** check the five pages before you submit. It takes about five minutes.

## Decision 5. New sources (listed, not added)

The report names two methods without a citation. You asked me to list new sources instead of adding them.

| Source | Why it would help | Where it would go |
|---|---|---|
| Anselin (1995), the paper that introduced local Moran's I (Geographical Analysis, 27(2)) | The heat cluster maps use local Moran's I | Section 6.1, Figure 4 |
| Benjamini and Hochberg (1995), the false discovery rate (Journal of the Royal Statistical Society, Series B, 57(1)) | The cluster counts after correction use it | Section 6.1 |
| Microsoft Planetary Computer | The Landsat scenes were read through it (data log license notes) | Section 4, Table 2 |

**Recommendation:** add the first two if the course expects method citations. Please verify the details before adding them.

## Decision 6. Additions to the Draft 3 preamble

I kept every Draft 3 style and only added four things.

- `longtable` for the appendix lists, and `xurl` so long reference URLs can break.
- `\captionsetup{font=bf}`, because the Draft 3 captions are bold.
- A table of contents on page 2. Draft 3 had none.

**Recommendation:** keep all four. The table of contents helps with a 35-page report.

## Decision 7. Figure count

You asked for about 10 to 12 figures. The body has 13: 12 data figures and the method flowchart. Figure 10 (priority zone bars) shows the same numbers as Table 7.

- **Options:** keep all 13, or drop Figure 10.
- **Recommendation:** keep all 13. The bars make the equity point faster than the table.

# 3. Checks run and results

| Check | Result |
|---|---|
| XeLaTeX compile (two passes) | 0 errors, 0 warnings, 0 overfull and 0 underfull boxes |
| Body word count | 4,420 words (target 4,000 to 5,000) |
| Em dashes and triple hyphens | 0 in the report and in the generated tables |
| Sentences over the limit (body and appendix prose) | 0 of 496. 20 were rewritten during drafting |
| Bold or italic terms in body paragraphs | 0 |
| Figures and tables referenced in the text | 25 of 25 labels referenced. No reference without a label |
| Citations and references | 21 of 21 references cited. 0 citations without a reference |
| Number scan | 430 numbers. 0 without an output value or a listed reason |
| Key claims against outputs | 104 of 104 match (`tab_s6_number_claims.csv`) |
| Dashboard tests | 24 of 24 pass. The `src/eda.py` change did not affect the app |
| Step 3 outputs after the `src/eda.py` change | Rerun gave the same figures and tables |

All text checks run with `.venv/bin/python -I src/check_report.py`. It exits with an error if any check fails.

**How sentences are counted.** A sentence fails if it has more than 14 words once parenthetical citations are removed, or more than 15 words with them. Tables and captions are left out, as you asked.

**Mismatch found and fixed.** I first wrote that the 7 borderline protect hexagons lost "1.0 to 1.5 points", taken from findings log F52. The list file shows 1.07 to 1.47. The report now says 1.1 to 1.5. F52 describes the band between the two cutoffs, so F58 records the difference.

**Non-output numbers allowed by the scan.** Cited facts from Draft 3 and the bibliography (for example 10 days over 90°F, 909 and 920 acres, 70,000 readings, 94 percent of 108 areas), years, section and step numbers, and the three times of day.

**Not checked automatically.** Wording of non-numeric claims, such as which neighborhoods hold the hot spots. I checked these by hand against `step6_results.json` and the list files.

@pagebreak

# 4. Figures

@figure reports/figures/fig_s6_map_heat_rank_final.png | Final heat rank, the measure the plant list uses (air temperature, ranked inside the 553 analysis hexagons). Notice the hottest band along the harbor, from Charlestown and East Boston to South Boston. | width=0.6
@figure reports/figures/fig_s6_lisa_heat_rank_final.png | Heat clusters for the final rank. 141 hot spots and 166 cool spots, 248 of the 308 clusters still significant after the false discovery rate correction. 62 of the 66 plant hexagons sit in a hot spot. | width=0.8
@figure reports/figures/step6_report_flowchart.png | The report's method flowchart, drawn in TikZ to match the Draft 3 style. It now shows six finished steps, with the satellite check before the rule test. | width=0.8

@pagebreak

# 5. Key tables

## Report sections and word counts

| Section | Words |
|---|---|
| Executive summary | 372 |
| 1. Introduction | 240 |
| 2. Business question and objectives | 172 |
| 3. Background research | 349 |
| 4. Data | 482 |
| 5. Method | 410 |
| 6. Results | 1,054 |
| 7. The dashboard | 326 |
| 8. Discussion | 289 |
| 9. Limitations | 236 |
| 10. Recommendations and next steps | 159 |
| 11. Data governance, ethics and audiences | 227 |
| 12. Conclusion | 104 |
| Total | 4,420 |

## Figures and tables in the report body

| Item | Content | Source file |
|---|---|---|
| Figure 1 | Method flowchart | TikZ in the report |
| Figures 2 to 6 | Canopy map, final heat map, heat clusters, income gradient, canopy against surface heat | `fig_c2`, `fig_s6` (2), `fig_c7`, `fig_c3` |
| Figures 7 to 10 | Lists map, satellite check, sensitivity overlap, priority zone bars | `fig_s4_*` |
| Figures 11 to 13 | Dashboard: Overview, Rules lab, Hexagon lookup | `step5_app_*` |
| Tables 1 to 3 | Objectives and results, data sources, rules in plain words | Written in the report |
| Tables 4 to 7 | Top 10 protect, top 10 plant, sensitivity, who the lists reach | `src/report_tables.py` |
| Table 8 | LEAP personas and dashboard pages | Written in the report |

## Heat rank spatial statistics (`tab_s6_heat_moran`, `tab_s6_heat_lisa`)

| Measure | Final rank (air, analysis set) | Step 3 rank (heat index, all) |
|---|---|---|
| Global Moran's I | 0.917 (z 33.8) | 0.869 (z 32.5) |
| Hot spots (after correction) | 141 (120) | 128 (104) |
| Cool spots (after correction) | 166 (127) | 133 (99) |
| Outliers | 1 cool outlier | 1 hot outlier |
| Not significant | 245 | 291 |

Hot spots in both versions: 112. Queen neighbors on 553 hexagons, 999 permutations, seed 42.

## Key claims checked (first 20 of 104 rows; 84 rows cut, all match)

| Claim | Report | Output | Source |
|---|---|---|---|
| Hexagons in the analysis | 553 | 553 | step4_results.json n_analysis |
| Hexagons left out | 129 | 129 | n_total minus n_analysis |
| Protect list size | 35 | 35 | step4_results.json sizes |
| Plant list size | 66 | 66 | step4_results.json sizes |
| Plant Tier 1, 2, 3 | 47, 16, 3 | 47, 16, 3 | step4_results.json sizes |
| Plant still hot in both years | 45 | 45 | plant_list.csv |
| Hexagons hot in 2019 and still hot | 78 of 111 | 78 of 111 | step4_results.json satellite |
| Protect core and borderline | 28 and 7 | 28 and 7 | step4_results.json stability |
| Plant core and borderline | 52 and 14 | 52 and 14 | step4_results.json stability |
| Plant overlap range | 0.75 to 0.88 | 0.75 to 0.88 | tab_s4_sensitivity.csv |
| Protect overlap range | 0.54 to 0.81 | 0.54 to 0.81 | tab_s4_sensitivity.csv |
| Heat index swap, added in East Boston | 7 of 9 | 7 of 9 | tab_s4_sensitivity.csv, hex_scored.csv |
| Plant in priority zone | 26 (39%) | 26 (39%) | step4_results.json profile |
| Plant median low income share | 17.8% | 17.8% | step4_results.json profile |
| All hexagons median low income share | 21.6% | 21.6% | step4_results.json profile |
| Plant hexagons in final hot spots | 62 | 62 | step6_results.json |
| Median canopy, low income group 1 and 5 | 34.6% and 21.2% | 34.6% and 21.2% | eda_results.json c7 |
| Canopy against surface temperature | -0.59 | -0.59 | eda_results.json c3 |
| Field check satellite ranks | 0.29 to 0.37 | 0.29 to 0.37 | plant_list.csv |
| Dashboard tests | 24 | 24 | pytest collect, tests/test_app.py |

# 6. Findings log rows

@findings 6

# 7. Rule changes and CLAUDE.md changes

No scoring rule changed. `src/rules.py` and `src/scoring.py` are untouched. `src/eda.py` gained a `lisa_map` helper, split out of the Step 3 cluster code so the final rank map uses the same drawing. CLAUDE.md gained a short Final report section:

@include CLAUDE.md#Final report (Step 6)

@pagebreak

# 8. Files created or changed

| File | Change |
|---|---|
| `report/protect_or_plant_report.tex` and `.pdf` | New. The final report (35 pages) |
| `report/tables/*.tex` | New. Seven tables built from the outputs by `src/report_tables.py` |
| `report/figures/*.png` | New. Copies of the 12 figures the report uses |
| `report/neu_logo.jpeg` | New. Title page logo |
| `report/source/` | New, kept out of git. Draft 3 PDF, bibliography PDF and logo |
| `src/report_figures.py` | New. Final heat rank map, cluster map, Moran's I and `step6_results.json` |
| `src/report_tables.py` | New. Report tables from the list files and Step 4 tables |
| `src/check_report.py` | New. Style, reference and number checks, writes `step6_report_checks.json` |
| `src/eda.py` | Changed. `lisa_map` helper split out. Step 3 outputs unchanged |
| `reports/figures/fig_s6_*.png`, `step6_report_flowchart.png` | New figures |
| `reports/tables/tab_s6_*`, `step6_results.json`, `step6_report_checks.json` | New tables and results |
| `reports/findings_log.md` | Two Step 6 rows (F57, F58) and a new status line |
| `README.md` | Step 6 scripts and how to rebuild the report |
| `CLAUDE.md` | Final report section |
| `.gitignore` | LaTeX build files and `report/source/` |
| `reports/pdf/specs/step6.md`, `reports/pdf/step6_review.pdf` | This review |

@pagebreak

# 9. Changes after approval (2026-12-08)

Step 6 was approved with seven decisions. This section lists what changed. The counts here replace the ones in Section 1.

| Decision | What changed |
|---|---|
| 1. Links | The repository link is now in Section 7 and Appendix D. Section 7 adds: "The code, outputs and this report are public in my repository." The app sidebar has a small "Source code" link, with a new test. The app is not deployed yet, so the live link stays a placeholder and the live Playwright check has not run. |
| 2. Draft name | All six visible "Draft 3" mentions now say "my proposal" or "my project proposal". Two preamble comments changed too. |
| 3. AI line | Unchanged. The LaTeX comment stays. |
| 4. Publishers | The five City of Boston (n.d.-a to n.d.-e) references now use the CKAN publisher and year (table below). |
| 5. New sources | Four references added after checking them on Crossref, DataCite and the official pages (table below). |
| 6 and 7 | The four preamble additions and all 13 figures stay. |

## Publisher changes (Analyze Boston CKAN, package_show)

The year is the year of the version I downloaded: the modified date, or the release date if there is none.

| Dataset | Before | After | CKAN fields |
|---|---|---|---|
| Boston neighborhood boundaries | City of Boston (n.d.-a) | Boston Maps (2026) | publisher Boston Maps; modified 2026-10-15; released 2023-05-18 |
| City land audit (public) | City of Boston (n.d.-b) | Boston Maps (2024) | publisher Boston Maps; modified 2024-11-14; released 2023-03-09 |
| Climate Ready Boston social vulnerability | City of Boston (n.d.-c) | Boston Maps (2017) | publisher Boston Maps; released and modified 2017-09-21 |
| Parcels (2025) | City of Boston (n.d.-d) | Boston Maps (2025) | publisher Boston Maps; released and modified 2025-09-04 |
| Boston Urban Forest Plan | City of Boston (n.d.-e) | City of Boston Department of Innovation and Technology (2025) | publisher Department of Innovation and Technology; released 2025-07-24; no modified date. Its organization and contact are Parks and Recreation |

## New references and where they are cited

| Reference (APA) | Verified with | Cited in |
|---|---|---|
| Anselin, L. (1995). Local indicators of spatial association: LISA. Geographical Analysis, 27(2), 93-115. https://doi.org/10.1111/j.1538-4632.1995.tb00338.x | Crossref. The original title has an em dash before LISA; a colon replaces it | Section 6.1, the cluster map paragraph (Figure 4) |
| Benjamini, Y., & Hochberg, Y. (1995). Controlling the false discovery rate: A practical and powerful approach to multiple testing. Journal of the Royal Statistical Society Series B: Statistical Methodology, 57(1), 289-300. https://doi.org/10.1111/j.2517-6161.1995.tb02031.x | Crossref. The journal name is the one Crossref gives | Section 6.1, the false discovery rate sentence |
| Microsoft Open Source, McFarland, M., Emanuele, R., Morris, D., & Augspurger, T. (2022). microsoft/PlanetaryComputer: October 2022 (Version 2022.10.28) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.7261897 | The citation on the Planetary Computer About page, and DataCite | Section 4, Table 2 (satellite heat row) |
| Earth Resources Observation and Science Center. (2020). Landsat 8-9 Operational Land Imager / Thermal Infrared Sensor Level-2, Collection 2 [Data set]. U.S. Geological Survey. https://doi.org/10.5066/P9OGBGM6 | DataCite (registered by USGS), and doi.org sends it to the USGS page. The usgs.gov pages timed out (504) during the check | Section 4, Table 2 (satellite heat row) |

## Other fixes found while checking

- Appendix C had 56 rows, but the findings log has 58. F57 and F58 came after the table was built. I rebuilt it with `src/report_tables.py`, and the text now says 58 issues.
- The report now says 25 dashboard tests (Table 1 and Section 7), after the new sidebar test.
- `src/check_report.py` now reads a group author listed first (the Zenodo record), accepts "&" in two-author citations, and allows the years 1995 and 2017.
- The long Zenodo title caused one overfull box. A line break is now allowed after its slash.
- The older Boston Maps (2021) HEX mean heat index reference was not changed. The CKAN API has no record with that name, and the page asks for a browser check. Please open its link once before you submit.

## Checks after the changes

| Check | Result |
|---|---|
| Compile (XeLaTeX, two passes) | 0 errors, 0 warnings, 0 overfull or underfull boxes, 35 pages |
| Body words | 4,432 (4,380 without citations); executive summary 372 |
| Sentences | 496, none over 14 words (15 with a citation) |
| Dashes, bold or italic in paragraphs | none |
| Figure and table labels | 25, all referenced |
| References | 25, all cited; no citation without a reference |
| Number scan | 433 numbers, 0 without a source |
| Key claims | 104 of 104 match |
| Dashboard tests | 25 passed |

## Files changed after approval

| File | Change |
|---|---|
| `report/protect_or_plant_report.tex` and `.pdf` | Proposal wording, publishers, four new references, repository link |
| `report/tables/appendix_findings.tex` | Rebuilt with 58 rows |
| `app/app.py`, `app/dash_common.py` | "Source code" link in the sidebar (`REPO_URL`) |
| `tests/test_app.py` | New test for the sidebar link |
| `src/check_report.py` | Group authors, "&" citations, new years, new counts |
| `reports/tables/step6_report_checks.json`, `tab_s6_number_claims.csv` | Rerun |
| `CLAUDE.md` | Approved sources and the "my proposal" wording |
| `reports/pdf/specs/step6.md`, `reports/pdf/step6_review.pdf` | This section |

@pagebreak

# 10. Review fixes (2026-12-08)

Five fixes from the report review. Every style rule and check from Step 6 still applies and passes.

| Fix | What changed |
|---|---|
| 1. Plant list areas | The executive summary names all four areas with the Section 6.2 counts: South Boston 12, South Boston Waterfront 12, Charlestown 9, East Boston 8. |
| 2. Advice | The summary now says the tool flags places to look, not places to plant, so site visits start at the 47 Tier 1 plant hexagons. |
| 3. Income chart | Rebuilt with the final heat rank (air temperature, analysis set). The Step 3 chart stays in `reports/figures` for reference. Section 6.1 has the new numbers. No pipeline step number is left in the body. |
| 4. Equity paragraph | Section 8 now argues from our own data. Hoffman et al. (2020) is cited only for housing history shaping where heat falls. |
| 5. Claims check | Nine new claims for the income numbers, plus checks that the rebuilt chart repeats the canopy medians and group size. A new check fails if a pipeline step number appears in the body. |

@figure reports/figures/fig_s6_box_by_lowinc_quintile_final.png | The rebuilt income chart (Figure 5 in the report). The median final heat rank climbs from 0.24 in group 1 to 0.66 in group 5, but most of group 5 sits below the dashed plant cutoff of 0.80. | width=0.95

## Final heat rank by low income group (`tab_s6_income_quintiles`)

| Group | Low income share | Hexagons | Median canopy 2024 (%) | Median final heat rank | At or above 0.80 | Below 0.80 | On plant list |
|---|---|---|---|---|---|---|---|
| Q1 | 0-11% | 97 | 34.6 | 0.24 | 15 | 82 | 11 |
| Q2 | 11-17% | 96 | 24.6 | 0.45 | 24 | 72 | 15 |
| Q3 | 17-26% | 96 | 27.4 | 0.46 | 22 | 74 | 9 |
| Q4 | 26-35% | 96 | 25.0 | 0.58 | 16 | 80 | 6 |
| Q5 | 35-68% | 97 | 21.2 | 0.66 | 21 | 76 | 12 |

The median final heat rank over all 553 analysis hexagons is 0.50. The rank correlation of the final heat rank with low income share is 0.33. With the Step 3 rank it was 0.25, and group 5's median was 0.55.

## New Section 6.1 income sentences

Canopy and heat also follow income, but the groups overlap a lot (Figure 5). I split the 482 hexagons with residents into five equal groups. Group 1 has the smallest low income share, and group 5 the largest. Median cover drops from 34.6 percent (group 1) to 21.2 percent (group 5). The median final heat rank rises from 0.24 to 0.66. The rank correlation of canopy with low income share is only -0.24. For heat it is 0.33.

## New Section 8 equity paragraph (second paragraph)

This is not a flaw in the rules. It is what the 2019 heat data shows. But it matters for how planners use the list. Housing history shaped where heat falls in US cities (Hoffman et al., 2020). In Boston, lower income hexagons do run hotter than average (Figure 5). The highest low income group has a median heat rank of 0.66. The median for all hexagons is 0.50. Yet most of that group sits below the plant cutoff of 0.80. Of its 97 hexagons, 76 fall below it. Only 12 are on the plant list. So a strict heat cutoff can skip hot, lower income places. That is why I kept equity fields as context and added the equity lens. Planners should read the plant list next to the priority zones. The zones already weigh equity. The plant list adds where heat still holds today.

## New findings log row

| ID | What | Evidence | How handled |
|---|---|---|---|
| F59 | The income chart uses the Step 3 heat index rank over all hexagons, not the final rank that the lists use | Group 5 median: 0.55 on the Step 3 rank, 0.66 on the final rank. Of its 97 hexagons, 76 sit below 0.80 and 12 are on the plant list | Rebuilt the chart with the final rank and marked the cutoff. The Step 3 chart stays for reference. The claims check covers the new numbers |

## Checks after the fixes

| Check | Result |
|---|---|
| Compile (XeLaTeX, two passes) | 0 errors, 0 warnings, 0 overfull or underfull boxes, 35 pages |
| Body words | 4,503 (4,448 without citations); executive summary 394, still one page |
| Sentences | 503, none over 14 words (15 with a citation) |
| Dashes, bold or italic in paragraphs | none |
| Pipeline step numbers in the body | none (new check) |
| Figure and table labels | 25, all referenced |
| References | 25, all cited; no citation without a reference |
| Number scan | 441 numbers, 0 without a source |
| Key claims | 113 of 113 match |
| Old income figure | Redrawn from the refactored code, pixel for pixel the same as the Step 3 file |
| Dashboard tests | 25 passed |

## Files changed in the review fixes

| File | Change |
|---|---|
| `report/protect_or_plant_report.tex` and `.pdf` | Summary areas and advice, Section 6.1 income text, Figure 5, Section 8 equity paragraph, 59 findings |
| `report/figures/fig_s6_box_by_lowinc_quintile_final.png` | New report figure. The old copy in `report/figures` is removed |
| `report/tables/appendix_findings.tex` | Rebuilt with 59 rows |
| `src/eda.py` | Box plot helper `quintile_boxes` split out of `c7_equity`. Step 3 output unchanged |
| `src/report_figures.py` | Income chart on the final heat rank, `tab_s6_income_quintiles`, `income` block in `step6_results.json` |
| `src/check_report.py` | Income claims, findings count 59, pipeline step number check |
| `reports/figures/fig_s6_box_by_lowinc_quintile_final.png` | New figure |
| `reports/tables/tab_s6_income_quintiles.csv` (`.tex`), `step6_results.json`, `step6_report_checks.json`, `tab_s6_number_claims.csv` | New or rerun |
| `reports/findings_log.md` | F59 |
| `reports/pdf/specs/step6.md`, `reports/pdf/step6_review.pdf` | This section |
