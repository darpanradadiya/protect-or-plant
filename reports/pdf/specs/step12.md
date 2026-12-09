title: Protect or Plant: Step 12 review (reflection text, team roles, backup package)
subtitle: ALY6980 Capstone, Fall 2026. Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen.
output: reports/pdf/step12_review.pdf
---

# 1. Summary

Step 12 fills the reflection placeholders and the team roles, and adds a lighter backup package. No data, rule, list, app or pipeline code changed. The analysis set is still 553 of 682 hexagons, with 35 on the protect list and 66 on the plant list.

- **15.2 reflection.** The four placeholders now hold Darpan's own text, inserted as written (Table 1). Six edits smoothed seven nearby sentences, so they match the new work split (Table 2). **The reflection has 974 words of text, or 994 with the title and headings.** No placeholder remains. Every sentence has 14 words or fewer, and there are no em dashes. The Word and PDF copies were rebuilt.
- **14.3 team roles.** The project plan's Team roles table is filled in, one equal part per member (Figure 1). The plan PDF was rebuilt, and so was the package.
- **Two zips.** The full zip is **168.6 MB**. The new backup without raw data is **99.6 MB** (Table 3). Its guide says the two download scripts rebuild the raw data.
- **Ship.** One commit with the plan, the package builder and PROJECT_RULES.md, then this review. Nothing in `submissions/` is tracked. No app change, so no live check.

# 2. Decisions needed

## Decision 1. Which zip to upload

- **Option A:** the full zip (168.6 MB). It holds the exact raw files we used, so anyone can rerun the pipeline offline.
- **Option B:** the light zip (99.6 MB). The dashboard and its tests still run. Rerunning the pipeline needs internet and about 1.4 GB of downloads, and the city may have posted newer files by then.
- **Recommendation:** Option A. Keep B only in case Canvas rejects A for size.

## Decision 2. Steps 11 and 12 in the project plan

- The plan's step table ends at Step 10. Steps 11 and 12 (final deck, handouts, reflection, roles, backup zip) are not listed.
- **Option A:** add two rows and rebuild the plan and both zips (a few minutes). **Option B:** leave the plan as it is.
- **Recommendation:** Option A, so the plan matches the git history at upload.

## Decision 3. Still open from earlier steps

- The peer evaluations need the Canvas template. One survey each is needed for Hyun Jin Kim, Jierong Zhang and Kuan-Yu Chen.
- 15.1 waits for its brief.
- The old package copy in `submissions/_working/old_package_copy_2026-12-08` (242 MB) can be deleted.

# 3. Checks run and results

| Check | Result |
|---|---|
| Reflection placeholders | 0 "[FILL IN]" left |
| Reflection word count | 974 words of text, 994 with the title and headings (Word counts words between spaces). Target 800 to 1,000 |
| Reflection sentences | 101 sentences, the longest 14 words. 0 em dashes or en dashes |
| Reflection voice | "I" for Darpan's own work and lessons. "We" and "our" for group work, 26 times. Teammates are named only in the work split |
| Reflection files | `src/build_handouts.py 15.2` rebuilt the .docx and the .pdf (2 pages). The PDF was rendered and read by eye |
| Project plan | Rebuilt, 2 pages. The copy inside the full zip shows the Team roles table (Figure 1) |
| Full zip | Opens with no errors. 348 files, 30 raw files, processed data present, launcher keeps its run permission |
| Light zip | Opens with no errors. 318 files, 0 raw files, processed data present, launcher keeps its run permission. Its guide says it is the lighter copy and gives both download commands |
| App and pipeline code | Unchanged since commit a835685, whose fresh-copy launcher test passed in Step 11. So a quick check was enough |
| Before the push | No secrets, nothing in `data/raw`, nothing in `submissions/`, no file over 50 MB |

@pagebreak

# 4. Figures

@figure reports/figures/step12/plan_team_roles.png | Page 2 of the project plan, taken from inside the full zip. Section 4 now shows the four roles and main contributions. | width=0.8

# 5. Key tables

## Table 1. Text inserted in the reflection, as written

| # | Placeholder | Inserted text |
|---|---|---|
| 1 | Work split (What I contributed) | We split the project into four equal parts, one for each member. I owned the code and the dashboard. Hyun Jin Kim led the exploratory data analysis. Jierong Zhang led data sourcing and quality checks. Kuan-Yu Chen led the report and the slides. |
| 2 | Hard moment (What I learned) | The hard part for me was choosing when the data disagreed. I first ranked heat with the heat index. The satellite data agreed more with air temperature, 0.71 against 0.59. So I switched, and kept the heat index as a test. |
| 3 | Feedback (What I learned) | Feedback on an earlier presentation said our data had errors. It also said our results were too thin. So we checked every field and found the area unit error. We also added the satellite check and the rule test. |
| 4 | Next steps (What I learned) | As a team, we learned to communicate early and split work clearly. I will use that in my next job. I will also check data before I trust it. And I will build tools that explain their results in plain words. |

## Table 2. Sentences smoothed around the inserts (no new facts)

| # | Section | Before | After | Why |
|---|---|---|---|---|
| 1 | What I contributed | "I also turned our work into the LaTeX report and the slide deck." | Removed | Kuan-Yu Chen led the report and the slides |
| 2 | What I contributed | "Before ranking anything, I checked the data." | "... we checked the data." | Jierong Zhang led the quality checks |
| 3 | What I contributed | "I logged 59 data issues, each with evidence and a fix." | "We logged 59 data issues ..." | Jierong Zhang led the findings log |
| 4 | What I contributed | "For example, I kept air temperature as the main heat measure. It agreed better with the satellite data than the heat index, 0.71 against 0.59." | Removed | The hard moment insert tells the same story with the same numbers |
| 5 | Approach and plan | "I planned the work in small steps." | "We planned the work in small steps." | The plan covered all four parts |
| 6 | Visualization choices | "So I aimed every choice at a quick and correct reading." | "So we aimed every choice ..." | The section covers the slides and analysis figures too |

## Table 3. The two zips

| Zip | Size | Files | Unzipped | Raw data | Use |
|---|---|---|---|---|---|
| ProjectGroup2_Protect_or_Plant_Final_Deliverable.zip | 168.6 MB | 348 | 264.7 MB | 30 files, 146 MB | Upload this one |
| ProjectGroup2_Protect_or_Plant_Final_Deliverable_NoRawData.zip | 99.6 MB | 318 | 118.8 MB | None. The download scripts rebuild it | Backup if Canvas rejects the full zip |

Both come from commit 38e7e13. The full zip grew by 2.5 MB since Step 11, because it now holds the Step 11 review PDF.

## Table 4. Team roles in the project plan

| Member | Role | Main contributions |
|---|---|---|
| Darpan Radadiya | Code and dashboard | Data pipeline, Streamlit app, tests, deployment |
| Hyun Jin Kim | Exploratory data analysis | Patterns, heat clusters, equity findings |
| Jierong Zhang | Data sourcing and quality | Data log, findings log, data dictionary |
| Kuan-Yu Chen | Report and presentation | Writing, slides, sources |

# 6. New findings log rows

None. Step 12 changed text and packaging only.

# 7. Rule changes and PROJECT_RULES.md changes

- No scoring rule changed.
- PROJECT_RULES.md, Project: individual deliverables list only Darpan Radadiya as author. The reflection names teammates only in its work split. A new line records the four team roles.
- PROJECT_RULES.md, Sponsor package: the plan's Team roles table is filled in. `build_package.py` also builds the no-raw-data zip, and its guide text lives in `LIGHT_HOW` in the script.

# 8. Files created or changed

@files 63ab374 4a8a85b
