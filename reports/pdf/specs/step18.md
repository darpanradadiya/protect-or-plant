title: Protect or Plant: Step 18 review (presenter deck and presentation day files)
subtitle: ALY6980 Capstone, Fall 2026. Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen.
output: reports/pdf/step18_review.pdf
---

# 1. Summary

Step 18 makes a clean presenter deck and puts the presentation files where they are easy to find. No slide content or design changed. Only the deck's length, two note lines and one script line changed.

- **Presenter deck.** **26 slides**: the 24 main slides (title to "Thank you. Questions?"), then the two reference slides at 25 and 26. Planned **20:00**, estimated **20:04**. Notes on every slide. File size **2.6 MB**, down from 9.0 MB. The PDF has **26 pages** (5.0 MB).
- **Dropped from it: 16 slides.** The Backup divider, both top 10 tables, the satellite scatter, key data issues, every rank, Moran's I and the nine demo screenshots.
- **Full deck kept.** **42 slides**, the same as the Step 17 deck in every slide's text and notes. It sits outside UPLOAD as `ProjectGroup2_Protect_or_Plant_Presentation_WithBackup.pptx`, for questions.
- **Notes and script.** The demo fallback now reads: if the app is slow, talk through the screenshot on the demo slide. The script now says slides 25 and 26 list the references. No note or script line points to a backup slide. The Q&A names no slide numbers, so only its PDF was rebuilt.
- **Checks.** `src/check_presentation.py` passes on both decks. A new check fails any note or script line that points to a missing slide or, in the presenter deck, to a backup slide. All 26 slides were rendered and checked by eye.
- **Files.** The 14.2 folder and its UPLOAD hold the new deck names. The Desktop folder "Presentation Day" holds the presenter deck, its PDF, the script PDF and the Q&A PDF.
- **Term search.** The brief's ten search terms over **1,973 files** in `submissions/`, including every member of 12 zips, found **0 hits outside raw data values**. All 246 hits are owner first names in the city's raw property file, in three copies of that file (Table 6). The four Desktop copies are byte for byte the same as files in the search.

# 2. Decisions needed

## Decision 1. The satellite scatter backup slide

The brief listed the backup slides to drop but did not name the satellite scatter (full deck slide 28). It also said to drop every other backup slide.

- **Option A:** drop it from the presenter deck (done). It stays in the full deck.
- **Option B:** keep it after slide 24 as a third extra slide.
- **Recommendation:** Option A. The brief keeps only the two reference slides. Slide 17 already shows the satellite result.

## Decision 2. The old deck files in the 14.2 folder

The Step 17 files `ProjectGroup2_Protect_or_Plant_Final_Presentation.pptx` and `.pdf` were moved to `submissions/_working`, not deleted. The new names replace them in UPLOAD.

- **Option A:** keep them in `_working` until the new deck is uploaded, then delete them.
- **Option B:** delete them now.
- **Recommendation:** Option A. The full deck file holds the same slides, so the old copies are only a safety net.

## Decision 3. The deck PDF inside the 14.3 package

The 14.3 package was built in Step 17. Its `Protect_or_Plant_Final_Presentation.pdf` is the 42-slide full deck.

- **Option A:** leave the package as built. The full deck PDF holds the same 24 main slides plus the backups.
- **Option B:** rebuild the package so its PDF is the 26-slide presenter deck.
- **Recommendation:** Option A. The brief did not ask for a package rebuild. `package/HOW_TO_RUN.md` now describes the presenter deck, ready for any later rebuild.

# 3. Checks run and results

| Check | Result |
|---|---|
| Deck checker, presenter deck | PASS. 26 slides (24 main, 2 reference). No Backup divider. 58 claims, 0 mismatches. 0 unmatched numbers. 60 citations, 15 references, cited and listed match |
| Deck checker, full deck (`--with-backup`) | PASS. 42 slides (24 main, a Backup divider, 17 backup). 58 claims, 0 mismatches. 74 citations, the same 15 references |
| Slide pointers (new check) | 0 note or script lines point past slide 26. 0 mention backup slides in the presenter deck or the script. The check catches the old fallback line (slides 32 to 40) when tested on it |
| Timing | Planned 20:00, estimated 20:04. Parts: 5:07, 4:51, 5:11, 4:55. Every slide within 15 percent of its target. Unchanged from Step 17 |
| Same slides as Step 17 | Slides 1 to 24: every shape, position, text and picture identical to the full deck. Notes differ only on slide 21 (the fallback line). Reference slides differ only in their slide number and notes |
| Full deck against the Step 17 commit | All 42 slides: same text and notes |
| Renders | 26 Quick Look renders (2000 by 1129 pixels), each checked by eye: no overlap, no cut text, slide numbers 2 to 26 in place |
| Handouts | Script PDF (10 pages) and Word copy: the new references line and fallback line present, 0 backup mentions, no slide number above 26. Q&A PDF: 3 pages, no slide numbers |
| Desktop copies | 4 files in "Presentation Day", each byte for byte the same as its 14.2 copy (SHA-256) |
| Upload checklist | 14.2 lists the two new files as changed, in place of the old names. Files to upload again: 6 |
| Term search | 0 hits outside raw data in 1,973 files (109 PDFs, 5 decks, 5 Word files, 12 zips). 246 hits, all owner names in three copies of the raw property file |

@pagebreak

# 4. Figures

@figure reports/figures/step18/presenter_deck_26_slides.png | The presenter deck, all 26 slides. The talk ends at slide 24, and slides 25 and 26 list the references. No backup slides follow. | width=1.0

# 5. Key tables

## Table 1. The two decks

| | Presenter deck | Full deck |
|---|---|---|
| File in 14.2 | ProjectGroup2_Protect_or_Plant_Presentation.pptx | ProjectGroup2_Protect_or_Plant_Presentation_WithBackup.pptx |
| Uploaded | Yes, with its PDF | No |
| Slides | 26: 24 main, 2 reference | 42: 24 main, a divider, 17 backup |
| Size | 2.6 MB (PDF 5.0 MB) | 9.0 MB |
| Notes | Every slide | Every slide |
| Demo fallback | Talk through the screenshot on the demo slide | Wait 20 seconds, then the backup screenshots on slides 32 to 40 |

## Table 2. Slides left out of the presenter deck

| Full deck slide | Slide |
|---|---|
| 25 | Backup divider |
| 26 | All ten top plant hexagons are Tier 1 and core |
| 27 | All ten top protect hexagons are Tier A |
| 28 | Most plant hexagons are still hot in the satellite data |
| 29 | Key data issues and how we handled them |
| 30 | Every rank is a share of the 553 screened hexagons |
| 31 | Moran's I asks whether neighbors are alike |
| 32 to 40 | Nine demo screenshots, in demo order |

## Table 3. Note and script lines that changed

| Where | Before | After |
|---|---|---|
| Slide 21 notes and script | If the app is slow: wait no more than 20 seconds. Say that free apps can be slow to wake. Then switch to the backup screenshots on slides 32 to 40. | If the app is slow, talk through the screenshot on the demo slide. |
| Slides 25 and 26 notes | Backup. APA 7 references for the slides. | APA 7 references for the slides. Use them for questions about sources. |
| Script, first page | Backup slides start at slide 25. | Slides 25 and 26 list the references. |

## Table 4. Timing of the 24 main slides

@table reports/tables/step11_timing.csv | Planned and estimated time per slide (seconds). The demo's estimate adds 44 s of actions to its speech | cols=slide,part,title,start_s,target_s,spoken_words,action_s,estimated_s

## Table 5. Where the files are

| Folder | Files |
|---|---|
| 14.2 UPLOAD | ProjectGroup2_Protect_or_Plant_Presentation.pptx (2.6 MB), ProjectGroup2_Protect_or_Plant_Presentation.pdf (5.0 MB) |
| 14.2 folder | The same two files, ProjectGroup2_Protect_or_Plant_Presentation_WithBackup.pptx (9.0 MB), ProjectGroup2_Speaker_Script.docx and .pdf, ProjectGroup2_QA_Prep.pdf, README.md |
| Desktop, Presentation Day | The presenter deck, its PDF, the script PDF and the Q&A PDF |
| submissions/_working | The old Step 17 Final_Presentation deck and PDF (Decision 2) |

## Table 6. Term search over submissions

| Where | Files | Hits |
|---|---|---|
| Everything outside raw data | 1,970 | 0 |
| The city's raw property file (owner first names), three copies | 3 | 246 |
| Wider net: four more terms, all files | 1,973 | 610, all of them hexagon IDs (one map column shares its two letters with a term) |

The search reads PDF text with Ghostscript and decodes each PDF's properties. Word and PowerPoint files are read as their XML parts, notes and properties included. Both new decks also show 0 hits.

# 6. New findings log rows

None. No data changed in this step.

# 7. Rule changes and PROJECT_RULES.md changes

The same changes went into PROJECT_RULES.md and the local rules file.

- Two decks. The presenter deck (`presentation/protect_or_plant_presentation.pptx`) holds the 24 main slides and the two reference slides. The full deck (`protect_or_plant_presentation_with_backup.pptx`) adds the Backup divider and 17 backup slides. Both keep the notes on every slide.
- The speaker script follows the presenter deck's slide numbers. The Q&A names no slide numbers.
- `src/check_presentation.py` checks the presenter deck by default and the full deck with `--with-backup`. It fails any line that points to a missing slide or to a backup slide in the presenter deck.
- `src/build_handouts.py 14.2` writes the new file names. The presenter deck and its PDF go to UPLOAD. The full deck stays outside it. Four files also go to "Presentation Day" on the Desktop.

# 8. Files created or changed

Course folders under `submissions/` are not tracked. Changed there: the 14.2 folder (new deck names, the full deck, script, Q&A, README), its UPLOAD folder, `SUBMISSION_CHECKLIST.md` and `.pdf`. The old 14.2 deck files moved to `submissions/_working`. Outside the project: the Desktop folder "Presentation Day".

@files ef6b46d
