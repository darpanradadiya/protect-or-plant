title: Protect or Plant: Step 15 review (the Alonzo et al. (2021) fix and final packaging)
subtitle: ALY6980 Capstone, Fall 2026. Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen.
output: reports/pdf/step15_review.pdf
---

# 1. Summary

Step 15 fixes the Alonzo et al. (2021) lines in the group report and rebuilds the final package. No data, rule, list, app or pipeline code changed. The analysis set is still 553 of 682 hexagons, with 35 on the protect list and 66 on the plant list.

- **Report fix.** Report page 4 now follows the paper's abstract: "Forest patches cooled the air at every time of day. More spread-out canopy cooled before dawn and in the evening." It no longer says street trees (Figure 1).
- **Report checks.** `check_report.py` passes: **4,591 body words**, 511 sentences averaging 9.4 words, none over the limit, 25 references matched both ways, 448 numbers and 115 claims matched. XeLaTeX: 0 errors, 0 overfull boxes, **34 pages**, as before.
- **Other text.** The only other Alonzo et al. (2021) claim is in the slide 4 notes and the speaker script. It matches the abstract, so the deck, notes, script, Q&A and dashboard are unchanged.
- **Commit.** The fix is commit 1f2826d, pushed to main with no trailer. The live app passed its smoke check at both screen sizes.
- **Package.** Both 14.3 zips were rebuilt from 1f2826d: **172.0 MB** (full) and **103.0 MB** (no raw data). Fresh copies of each passed all **36 app tests**. Both carry the fixed report and the current PROJECT_RULES.md.
- **Cleanup.** `submissions/Archive.zip` (348.5 MB of old copies) is in the Trash.
- **Search.** The ten search terms over all of `submissions/` found **0 hits outside raw data values**. All 246 hits are owner first names in the city's raw property file, in three copies of that file.

# 2. Decisions needed

## Decision 1. Report wording next to the proposal wording

- The proposal check bans any 8-word run shared with the group report. The proposal's two Alonzo sentences could not be copied into the report as they are.
- The report says "cooled the air at every time of day" where the proposal says "at all times of day". Its second sentence drops "the air". The meaning is the same in both.
- **Option A:** keep the two wordings as they are. **Option B:** make them identical. That breaks the overlap check.
- **Recommendation:** Option A. Both match the abstract, and both checks pass.

## Decision 2. Still open

- Nothing is open from Steps 13 and 14. The zips now carry the current rules file, and the old archive is gone.
- 14.2 still needs its recording. `Archive.zip` can be restored from the Trash until the Trash is emptied.

# 3. Checks run and results

| Check | Result |
|---|---|
| Alonzo abstract | Read again from the Crossref record for DOI 10.1088/1748-9326/ac12f2. All canopy cooled at every time: 0.5°C before dawn, 1.8°C in the afternoon, 1.7°C in the evening. Patches cooled at all times of day. More distributed canopy cooled before dawn and in the evening. The abstract never says street trees |
| Report checks | `check_report.py` passes. 4,591 body words (4,589 before), 511 sentences, mean 9.4 words, none too long. 0 em dashes. 25 references, all cited. Number scan: 448 numbers, 0 unmatched. Claims: 115 checked, 0 mismatches |
| Report compile | XeLaTeX, two passes. 0 errors, 0 overfull boxes. 34 pages, as before. Title, authors and subject unchanged |
| Proposal overlap | `check_proposal.py` still passes against the new report. No 8-word run shared |
| Text search for claims | Deck builder (slides and notes), speaker script, Q&A prep, every app page, README, PROJECT_RULES.md and the 15.2 markdown. Searched for Alonzo, street trees, spread-out, clumped, patches, before dawn and cooling words. Only slide 4's notes cite Alonzo, and they match the abstract |
| Presentation checks | Not rerun, since the deck, notes, script and Q&A did not change |
| Pre-push | 0 secret patterns in the diff. 0 files from `data/raw` or `submissions/`. Largest tracked file 10.1 MB (the deck). `.git` is 237 MB |
| Live app | `live_smoke.py --wait 900` after the push: pass at 1366x768 (7.7 s) and 1920x1080 (8.4 s), all three pages |
| Package build | `build_package.py` from 1f2826d, with no uncommitted tracked changes. Full zip 172,043,040 bytes. NoRawData zip 103,034,207 bytes |
| Fresh copies | Both zips unzipped into new empty folders. PROJECT_RULES.md matches the repo, with the commit-rule line. The report source has the new lines and not the old ones. The report PDF matches the repo byte for byte. HOW_TO_RUN.md names commit 1f2826d |
| App tests | `pytest tests/test_app.py` in each fresh copy: 36 passed in each |
| UPLOAD | `build_handouts.py upload` refreshed every UPLOAD folder. The 14.3 zip and report PDF in UPLOAD match the new builds byte for byte |
| Text search for terms | The brief's ten terms over 720 files in `submissions/`, plus every member of 12 zips. 95 PDFs, 4 decks and 3 Word files were read. 0 hits outside raw data values |

@pagebreak

# 4. Figures

@figure reports/figures/step15/report_alonzo_before_after.png | Figure 1. The report's Alonzo et al. (2021) paragraph before and after. Yellow marks the changed words. The page layout did not move. | width=0.95

# 5. Key tables

## Table 1. Old and new wording

| Where | Old | New |
|---|---|---|
| Report, Section 3, page 4 | Large clumped patches cooled at all times. Spread-out street trees mattered most before dawn and in the evening. | Forest patches cooled the air at every time of day. More spread-out canopy cooled before dawn and in the evening. |
| Proposal, Gap 2 (Step 14, for comparison) | Alonzo et al. (2021) found street trees cooled most before dawn and in the evening. | Alonzo et al. (2021) found forest patches cooled the air at all times of day. More spread-out canopy cooled the air before dawn and in the evening. |
| Deck, slide 4 notes and speaker script (unchanged) | Canopy cooled the air before dawn, in the afternoon and in the evening. The biggest effect came in the afternoon, about 1.8°C. | No change. The abstract gives 1.8°C in the afternoon, the largest of the three times |

## Table 2. Search hits by location

| Location | Hits | What they are |
|---|---|---|
| 14.3 unzipped full folder, `code/data/raw/boston/fy2026-property-assessment-data_rev.csv` | 82 | Owner first names such as Claude and Claudette |
| The same file inside the full zip | 82 | The same names |
| The same file inside the UPLOAD copy of the full zip | 82 | The same names |
| Everything else in `submissions/` | 0 | |

The NoRawData zip has no raw folder, so it has no hits. The fourth deck is a PowerPoint lock file next to the 14.2 deck. It exists while the deck is open in PowerPoint and is not uploaded.

## Table 3. Package and upload sizes

| File | Size |
|---|---|
| ProjectGroup2_Protect_or_Plant_Final_Deliverable.zip | 172.0 MB (169.5 MB at Step 13) |
| ProjectGroup2_Protect_or_Plant_Final_Deliverable_NoRawData.zip | 103.0 MB (100.5 MB at Step 13) |
| ProjectGroup2_Protect_or_Plant_Final_Report.pdf | 5.1 MB |
| 14.2 deck and deck PDF | 10.1 MB and 8.3 MB, unchanged |
| 15.1 proposal PDF | 807 KB, unchanged |
| 15.2 reflection and peer evaluations | 68 KB and 67 KB, unchanged |

The zips grew by about 2.5 MB, mostly the Step 13 and 14 review PDFs and figures added since the last build.

# 6. New findings log rows

None. Step 15 changed report wording and packaging only.

# 7. Rule changes and PROJECT_RULES.md changes

- No rule changed. PROJECT_RULES.md is unchanged. The zips now carry its current copy.

# 8. Files created or changed

Not tracked (in `submissions/`):

- `14.3_Final_Sponsor_Deliverable/`: both zips and both unzipped folders rebuilt from 1f2826d. README.md now names that commit.
- Every UPLOAD folder refreshed. `SUBMISSION_CHECKLIST.md` and `.pdf` rebuilt.
- `Archive.zip`: moved to the Trash.

Tracked:

@files c5ac32b HEAD
