title: Protect or Plant: Step 13 review (final hand-in files)
subtitle: ALY6980 Capstone, Fall 2026. Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen.
output: reports/pdf/step13_review.pdf
---

# 1. Summary

Step 13 builds every file we upload. No data, rule, list, app or pipeline code changed. The analysis set is still 553 of 682 hexagons, with 35 on the protect list and 66 on the plant list.

- **Upload folders.** Each of the four course folders has an UPLOAD subfolder with exactly the files to upload (Table 1). A one-page checklist sits in `submissions/` (Figure 1).
- **Clean text.** The brief's ten search terms were run over every file in `submissions/`, including the text inside every PDF, Word file, deck (with notes) and zip. **0 hits remain outside raw data values.** The old copies held 113 hits in 27 files (Table 2). The only remaining matches are owner first names in the city's raw property file, which we never edit.
- **15.1 proposal.** "Protect or Plant, Phase 2: From Screening Lists to Decisions on the Ground". **2,738 body words**, 12 pages, 25 references, and **no 8-word run shared with the group report** (Figure 2). Seven sources are new, and each was checked on its official page (Table 3).
- **15.2 peer evaluations.** One survey for each teammate: five statements, all "Strongly agree", and a short comment on each member's role (Figure 3).
- **14.3 package.** Both zips were rebuilt from commit f62d05a. A fresh copy of each passes all 36 app tests (Table 4).
- **Ship.** Three commits carry the rules file, the builders and the file properties. Two more add the checklist layout and this review. Nothing in `submissions/` is tracked.

# 2. Decisions needed

## Decision 1. The old archive in submissions/

- `submissions/Archive.zip` (348.5 MB) was made by hand on December 8. It holds older copies of all four folders, and those copies still contain the old text.
- **Option A:** move it to the Trash. **Option B:** move it outside `submissions/`. **Option C:** keep it.
- **Recommendation:** Option A. Every file in it has a newer copy, and nobody can upload an old copy by mistake.

## Decision 2. Who uploads the group files

- 14.2 and 14.3 are group work, so one member uploads each.
- **Recommendation:** Darpan uploads both, since the UPLOAD folders sit on his machine. Tell the group before the deadline.

## Decision 3. Still open

- 14.2 still needs the 20-minute recording. Page through the deck once in PowerPoint first.
- The Windows launcher is still untested.

# 3. Checks run and results

| Check | Result |
|---|---|
| Text search | 705 files in `submissions/` plus every member of 12 zips. 95 PDFs, 3 decks with 42 slides and 42 notes pages each, and 3 Word files were read. 0 hits outside raw data values. `Archive.zip` was searched on its own (Decision 1) |
| Deck PDF | It has no text layer, since each page is an image rendered from the deck. The deck itself, slides and notes, was searched instead |
| Raw data matches | 82 matches in `fy2026-property-assessment-data_rev.csv`, all inside property owner names. They are city data, so they stay. The light zip has none |
| Report | `check_report.py` passes: 115 claims and 448 numbers, 0 mismatches. 34 pages, 0 overfull boxes |
| Proposal | `check_proposal.py` passes: 2,738 body words, 255 sentences averaging 10.2 words, none over the limit. 0 dashes. 25 references, every one cited and every citation listed. 12 pages, 0 overfull boxes |
| Reflection | 965 words of text. The longest sentence has 14 words. Rebuilt to Word and PDF |
| Peer evaluations | Three surveys, five statements each. Comments state each member's part of the work and add no other details |
| Presentation | `check_presentation.py` passes: 62 claims, 0 mismatches. The rebuild changed only the deck's file properties |
| Zips | Both open with no errors. 347 files with 30 raw files, and 317 files with none. No git metadata. The Mac launcher keeps its run permission |
| Fresh copy | Each zip, unzipped in an empty folder, passes all 36 tests in `tests/test_app.py` |
| Report in the zip | Byte for byte the same as the new report, and the same as the report in 14.3 UPLOAD |
| Names | Group files name all four members in order. The proposal, reflection and peer evaluations name only Darpan Radadiya as author |
| File properties | Report, proposal, deck, Word files and PDFs carry their title and authors. The deck no longer shows the template's defaults |
| Before the push | No secrets, nothing in `data/raw`, nothing in `submissions/`, no file over 50 MB. The repository is 229 MB on disk |

@pagebreak

# 4. Figures

@figure reports/figures/step13/submission_checklist.png | The submission checklist. One row per assignment, with the exact files, who uploads them and what is still to do. | width=1.0

@figure reports/figures/step13/proposal_pages.png | All 12 pages of the 15.1 proposal. Darpan's name alone is on the title page. Figure 2 inside is the Phase 2 timeline. | width=1.0

@figure reports/figures/step13/peer_evaluations_pages.png | The peer evaluations, one page per teammate. Each page has the five statements, the ratings and a short comment. | width=0.9

# 5. Key tables

## Table 1. What each UPLOAD folder holds

| Assignment | Files | Size | Who uploads |
|---|---|---|---|
| 14.2 Final Presentation to Sponsor | ProjectGroup2_Protect_or_Plant_Final_Presentation.pptx | 10.1 MB | One group member |
| | ProjectGroup2_Protect_or_Plant_Final_Presentation.pdf | 8.3 MB | |
| 14.3 Final Sponsor Deliverable | ProjectGroup2_Protect_or_Plant_Final_Deliverable.zip | 169.5 MB | One group member |
| | ProjectGroup2_Protect_or_Plant_Final_Report.pdf | 5.1 MB | |
| 15.1 Individual Project Proposal | Darpan_Radadiya_Individual_Project_Proposal.pdf | 807 KB | Darpan Radadiya |
| 15.2 Reflection and Peer Evaluations | Darpan_Radadiya_Individual_Reflection.pdf | 68 KB | Darpan Radadiya |
| | Darpan_Radadiya_Peer_Evaluations.pdf | 67 KB | |

The light zip (100.5 MB) stays one folder above UPLOAD, as a backup if Canvas rejects the full zip.

## Table 2. Search hits in the old copies, and what changed

| Where | Old hits | What changed |
|---|---|---|
| Report (tex and PDF), Appendix D | 2 per file | The tools sentence and its comment were removed |
| Reflection (md, Word, PDF) | 4 per file | One sentence removed. The paragraph now says a script checked 115 report numbers |
| The old local rules file in the package | 5 | Left out. The package ships PROJECT_RULES.md instead |
| Review PDFs and specs for Steps 1 to 10 | 76 | Rebuilt. They name PROJECT_RULES.md and drop a few side notes |
| Findings log | 6 | Each "Rule in ..." now points to PROJECT_RULES.md |
| Project plan and rubric map (specs and PDFs) | 4 | Point to PROJECT_RULES.md |
| Two slide scripts | 2 | Docstrings say "normal user permissions" |
| .gitignore in the package | 2 | Git metadata is now left out of both zips |

Counts come from one copy of each file in `Archive.zip`, 113 hits in 27 files. Empty hidden folders made by an editor tool were also removed from `submissions/`.

## Table 3. New sources in the proposal, each checked on its official page

| Source | What it adds |
|---|---|
| Boston Maps (2026). BPRD trees. Analyze Boston | Park and street trees, with empty sites and planned plantings |
| Hook and Hulley (2022). ECOSTRESS land surface temperature, 70 m. NASA LP DAAC | Night and day surface heat from the space station |
| National Integrated Heat Health Information System (2026). NOAA 2027 heat mapping call. Heat.gov | A new street-level air heat campaign. Applications close January 15, 2027 |
| Agency for Toxic Substances and Disease Registry (2024). CDC/ATSDR Social Vulnerability Index | Four themes of vulnerability, for the equity view only |
| American Forests (n.d.). Tree Equity Score methods | An outside equity reference to compare with |
| Nielsen (2000). Why you only need to test with 5 users | The size of each usability test round |
| Radadiya, Kim, Zhang and Chen (2026). Our group report | The pilot the proposal builds on |

## Table 4. The two zips

| Zip | Size | Files | Unzipped | Raw data | Fresh copy tests |
|---|---|---|---|---|---|
| ProjectGroup2_Protect_or_Plant_Final_Deliverable.zip | 169.5 MB | 347 | 265.8 MB | 30 files | 36 passed |
| ProjectGroup2_Protect_or_Plant_Final_Deliverable_NoRawData.zip | 100.5 MB | 317 | 119.8 MB | None | 36 passed |

Both come from commit f62d05a. The commits after it change only the checklist layout and add this review.

# 6. New findings log rows

None. Step 13 changed text and packaging only.

# 7. Rule changes and PROJECT_RULES.md changes

- No scoring rule changed.
- PROJECT_RULES.md is new and tracked. It holds every project rule, and it ships in the package. The local rules file is no longer tracked.
- Project: individual deliverables (15.1 proposal, 15.2 reflection and peer evaluations) list only Darpan Radadiya and say "I".
- Sponsor package: each course folder has an UPLOAD subfolder. The package leaves out git metadata.
- Presentation: `build_handouts.py 15.2` also builds the peer evaluations. `build_handouts.py upload` fills the UPLOAD folders and writes the checklist.
- Sponsor package: the 15.1 proposal builds with XeLaTeX from its working folder, and `check_proposal.py` must pass. The report, proposal and deck carry their title and authors in the file properties.

# 8. Files created or changed

@files 8c1aa05 221b29e
