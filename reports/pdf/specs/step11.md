title: Protect or Plant: Step 11 review (final presentation, package refresh, reflection draft)
subtitle: ALY6980 Capstone, Fall 2026. Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen.
output: reports/pdf/step11_review.pdf
---

# 1. Summary

Step 11 finishes the 14.2 presentation, refreshes the 14.3 package and drafts the 15.2 reflection. No data, rule or list changed. The analysis set is still 553 of 682 hexagons, with 35 on the protect list and 66 on the plant list. 15.1 waits for its brief.

- **Deck.** Rebuilt in Theme A. **42 slides: 24 main slides and 18 after the talk** (a Backup divider and 17 backup slides). Slide 2 is a new agenda. A divider opens each of the four parts. No presenter names appear on the dividers or in the script.
- **Timing.** 20:00 planned, in four parts of 5:00. The notes hold 2,498 spoken words at 130 words a minute, plus 44 seconds of timed demo actions. The estimate is **19:57**: Part 1 5:05, Part 2 4:46, Part 3 5:13, Part 4 4:53 (Table 1). Every slide lands within 15 percent of its target.
- **Script.** Rewritten in Darpan's voice with "we". Every sentence is under 15 words. Each part ends with a one-sentence transition. The demo follows the current dashboard, including the Street map switch, with a backup plan.
- **Fixes.** 9 wording fixes and 13 layout fixes, all listed in Tables 3 and 4. The Tier B legend now matches the rule exactly, in the app, the report figure and the deck.
- **14.2 folder.** Five final files and a README (Table 5). The theme samples moved to `submissions/_working`.
- **14.3 package.** Rebuilt from commit a835685. It now holds the final deck PDF. **The zip is 166.1 MB.** Since the app legend changed, the fresh-copy launcher test ran again, and it passed.
- **15.2 draft.** About 850 words of text plus **4 [FILL IN] placeholders** (Table 7). Facts come only from the review PDFs, the findings log, the git history and the report.

# 2. Decisions needed

## Decision 1. Fill in the four reflection placeholders

- The reflection must not invent meetings, teammate actions or leadership moments. So four places are left for you (Table 7).
- **Option A:** fill them in your own words, then rebuild the Word and PDF copies (`src/build_handouts.py 15.2`). **Option B:** cut the placeholders and submit the text as it is. It already has about 850 words, inside the 800 to 1,000 range.
- **Recommendation:** Option A. Keep each filled placeholder to about 40 words, so the total stays at 1,000 words or fewer.

## Decision 2. Peer evaluations

- They need the Canvas peer evaluation template, which is not in the project. One survey each is needed for Hyun Jin Kim, Jierong Zhang and Kuan-Yu Chen.
- **Recommendation:** download the template from Canvas into the 15.2 folder. Then I can help lay out the three surveys.

## Decision 3. Team roles and the old package copy

- The "Team roles" section of the project plan is still blank, on purpose. Each member should write their own role. Then rebuild the plan PDF and the package.
- A second unzipped copy of the old package ("... Final_Deliverable 2", 242 MB, from the Step 10 build) sat in the 14.3 folder. It now sits in `submissions/_working/old_package_copy_2026-12-08`. **Recommendation:** delete it once you have checked it is not needed.

## Decision 4. Before class

- The renders come from macOS Quick Look, not PowerPoint. **Recommendation:** page through the .pptx once in PowerPoint, in presenter view, and present from the .pptx. Keep the PDF as a backup.
- Part 3 runs 13 seconds over and Part 2 runs 14 seconds under. Both are well inside the 15 percent band. **Recommendation:** keep them as they are.

# 3. Checks run and results

| Check | Result |
|---|---|
| Presentation checks (`src/check_presentation.py`) | Pass. 42 slides, 24 main. Total 19:57 against 20:00. Parts start at 0:00, 5:00, 10:00 and 15:00. Agenda, four dividers and three transitions found. 62 claims, 0 mismatches. 0 unmatched numbers. 74 citations, 15 references, all matched. No dashes, no first person "I", no member names outside the title slide. Fonts 20 pt or more. At most 35 words on a main slide. No overlaps or overflow |
| Render review by eye | Every slide rendered and checked. The first render showed 10 layout problems, and the second showed 3 more. All 13 are fixed (Table 4) |
| AppTest (`tests/test_app.py`) | 36 of 36 pass, after the legend change and again before the commit |
| Browser tests (`tests/e2e`) | 23 of 23 pass after the legend change |
| Report checks and build | `check_report.py` passes: 115 claims, 448 numbers. 34 pages, 0 errors, 0 overfull boxes, with the new lists map |
| Live smoke test after the legend push | Pass at 1366x768 (8.7 s) and 1920x1080 (7.9 s). It now also checks that the live legend shows the new Tier B words |
| Demo rehearsal on the live app (`tests/e2e/demo_shots.py`) | Pass. First load 8.8 s. The Street map switch turns off and on. Rules lab at 85 percent keeps 53 plant hexagons |
| 14.3 package, fresh copy | Pass (Table 6) |
| Handouts | The speaker script (10 pages), Q&A (2 pages) and reflection (2 pages) were rendered and checked by eye |
| Reflection text | About 850 words plus 4 placeholders. 87 sentences, the longest 14 words. No em dashes. No teammate names |
| Before the push | No secrets, nothing in `data/raw`, nothing in `submissions/`, no file over 50 MB. Local pack size 134.8 MB |

@pagebreak

# 4. Figures

@figure reports/figures/step11/slides_01_06.png | Slides 1 to 6. The title slide names Project Group 2 and all four members in order. The agenda shows the four parts. The Part 1 divider marks the current part with a thicker bar and bold text, not color alone. | width=1.0

@figure reports/figures/step11/slides_07_12.png | Slides 7 to 12. Slide 9 now reads "We checked the data before trusting it". The Part 2 divider opens the method. | width=1.0

@figure reports/figures/step11/slides_13_18.png | Slides 13 to 18. The income chart labels groups Q1 to Q5. Slide 16 states the exact Tier A and B rules. Slide 17 is a number slide; its Tier 3 card says "Near downtown". | width=1.0

@figure reports/figures/step11/slides_19_24.png | Slides 19 to 24. The demo slide shows the current dashboard, with the Street map switch. The code link on slide 24 breaks at the slash. | width=1.0

@figure reports/figures/step11/slides_25_30.png | Slides 25 to 30, the first backup slides. Both top 10 tables now stay inside the right margin. | width=1.0

@figure reports/figures/step11/slides_31_36.png | Slides 31 to 36. Bullets now line up with the margin. Slide 35 is the new plain map screenshot from the demo. | width=1.0

@figure reports/figures/step11/slides_37_42.png | Slides 37 to 42. The rest of the demo screenshots, then the references on two slides. | width=1.0

@figure reports/figures/step11/demo_steps.png | The demo steps on the live app, as rehearsed by `demo_shots.py`. | width=1.0

@pagebreak

# 5. Key tables

## Table 1. Timing by part

| Part | Slides | Starts at | Target | Speech | Demo actions | Estimate |
|---|---|---|---|---|---|---|
| 1. The question | 1 to 7 | 0:00 | 5:00 | 660 words | 0:00 | 5:05 |
| 2. Data and method | 8 to 13 | 5:00 | 5:00 | 618 words | 0:00 | 4:46 |
| 3. Results | 14 to 19 | 10:00 | 5:00 | 678 words | 0:00 | 5:13 |
| 4. Demo and advice | 20 to 24 | 15:00 | 5:00 | 542 words | 0:44 | 4:53 |
| Total | 1 to 24 | | 20:00 | 2,498 words | 0:44 | 19:57 |

The estimate is words divided by 130 a minute, plus the timed demo actions. Part 1's extra time goes to the problem and why it matters to the sponsor (slides 4 and 5), not to new text slides.

## Table 2. Timing by slide

| Slide | Part | Kind | Title | Starts at | Target | Words | Actions | Estimate |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | title | Protect or Plant | 0:00 | 30 s | 65 | 0 s | 30 s |
| 2 | 1 | agenda | Four parts, about 5 minutes each, ending with a live demo | 0:30 | 20 s | 45 | 0 s | 21 s |
| 3 | 1 | part | The question | 0:50 | 10 s | 20 | 0 s | 9 s |
| 4 | 1 | main | Boston is getting hotter, and the heat is uneven | 1:00 | 80 s | 173 | 0 s | 80 s |
| 5 | 1 | main | Two jobs: protect trees, and plant where cover is thin | 2:20 | 70 s | 153 | 0 s | 71 s |
| 6 | 1 | main | Each audience finds its answer on one dashboard page | 3:30 | 40 s | 87 | 0 s | 40 s |
| 7 | 1 | main | 553 of 682 hexagons had data good enough to screen | 4:10 | 50 s | 117 | 0 s | 54 s |
| 8 | 2 | part | Data and method | 5:00 | 10 s | 19 | 0 s | 9 s |
| 9 | 2 | main | We checked the data before trusting it | 5:10 | 65 s | 135 | 0 s | 62 s |
| 10 | 2 | main | Six steps turn open city data into two short lists | 6:15 | 65 s | 127 | 0 s | 59 s |
| 11 | 2 | main | Tree cover and heat mirror each other across Boston | 7:20 | 50 s | 103 | 0 s | 48 s |
| 12 | 2 | main | Heat clusters around the harbor | 8:10 | 50 s | 105 | 0 s | 48 s |
| 13 | 2 | main | Lower income areas have less shade and more heat | 9:00 | 60 s | 129 | 0 s | 60 s |
| 14 | 3 | part | Results | 10:00 | 10 s | 22 | 0 s | 10 s |
| 15 | 3 | main | Two plain rules decide each list | 10:10 | 60 s | 139 | 0 s | 64 s |
| 16 | 3 | main | Protect 35 places in the leafy south, plant 66 by the harbor | 11:10 | 50 s | 119 | 0 s | 55 s |
| 17 | 3 | main | 47 of 66 plant hexagons are still hot from space | 12:00 | 60 s | 121 | 0 s | 56 s |
| 18 | 3 | main | The plant list holds up; the protect list is less stable | 13:00 | 55 s | 123 | 0 s | 57 s |
| 19 | 3 | main | The tool agrees with priority zones and adds 40 new places | 13:55 | 65 s | 154 | 0 s | 71 s |
| 20 | 4 | part | Demo and advice | 15:00 | 10 s | 20 | 0 s | 9 s |
| 21 | 4 | main | Live demo: where to look first, and why | 15:10 | 180 s | 276 | 44 s | 171 s |
| 22 | 4 | main | Six limits shape how planners should read the lists | 18:10 | 45 s | 105 | 0 s | 48 s |
| 23 | 4 | main | Start site visits where the flags are strongest | 18:55 | 50 s | 110 | 0 s | 51 s |
| 24 | 4 | main | Thank you. Questions? | 19:45 | 15 s | 31 | 0 s | 14 s |

Each estimate is within 15 percent of its target. Source: `reports/tables/step11_timing.csv`.

## Table 3. Wording fixes (proofread of every slide, note and answer)

| # | Where | Before | After |
|---|---|---|---|
| 1 | Whole deck, notes, script and Q&A | "I", "my", "me": 17 times in the script and 7 in the Q&A | "We" and "our" everywhere. Only "Moran's I" remains |
| 2 | Slide 9 title (was slide 6) | "I checked the data before trusting it" | "We checked the data before trusting it" |
| 3 | Slide 17 card and notes, Q&A 11 (was slide 13) | "dense downtown blocks", "three downtown hexagons" | "dense blocks near downtown", "three hexagons near downtown". AA-10 is in the South Boston Waterfront |
| 4 | Slide 16, app legend, About page, report Figure 7 | Tier B "lost tree cover 2019 to 2024 only" | "lost at least 1 point from 2019 to 2024, but not also from 2014 to 2019" |
| 5 | Demo notes (P-28) and Q&A 6 | Tier A "also lost cover from 2014 to 2019" | "lost at least 1 point" in both periods, the actual rule |
| 6 | Slide 13 notes | "Group 1" to "group 5" | "Q1" to "Q5", as on the chart |
| 7 | Slide 17 notes | "My hypothesis is street level versus rooftop" | "Our hypothesis is street level versus rooftop", kept as a hypothesis |
| 8 | Script header | Darpan's name, 19 main slides, 18 minutes | Project Group 2, 24 main slides, 20 minutes, any member can present any part |
| 9 | README, PROJECT_RULES.md, HOW_TO_RUN, demo notes | Street map switch "under the map" | "above the map", where it is |

## Table 4. Layout fixes after the render review

| # | Slide | Problem | Fix |
|---|---|---|---|
| 1 | 1 | Author box ran into the QR caption | Narrower author box, caption moved right |
| 2 | 1 | Content sat high on the slide | Moved down 0.3 inch |
| 3 | 2 | Agenda text overflowed, then left a large empty space | Four columns with a big part number, the name and one line each |
| 4 | Content slides | Two-line source lines overflowed their box | Taller source box, anchored to the bottom |
| 5 | 16 | 36 words, over the 35-word cap | "Tiers from the satellite check" |
| 6 | 6 | First table row drawn bold, though it is not a header | No header style on tables without a header |
| 7 | 5, 7, 16, 19 | One word wrapped onto a second title line | Shorter titles, each measured to fit one line |
| 8 | 24 | Code link broke at a hyphen | Broken at the slash: "github.com/darpanradadiya" then "/protect-or-plant" |
| 9 | References | Three slides of six | Two slides of up to eight, as in the Step 9 deck |
| 10 | 21 and backup | Old demo screenshots | Nine new screenshots from the live app |
| 11 | 7, 31 | Quick Look drew bullets left of the margin | Typed bullets with a tab and a 0.5 inch hanging indent |
| 12 | 26, 27, 29 | Quick Look drew tables past the right margin | Tables 3 percent narrower |
| 13 | 34 | Title wrapped onto two lines | "The tree cover change layer shows where trees were lost" |

## Table 5. Folder contents

| Folder | File | What it is |
|---|---|---|
| 14.2 | ProjectGroup2_Protect_or_Plant_Final_Presentation.pptx | The deck with speaker notes (10.1 MB) |
| 14.2 | ProjectGroup2_Protect_or_Plant_Final_Presentation.pdf | The deck as a PDF, no notes (8.3 MB) |
| 14.2 | ProjectGroup2_Speaker_Script.docx and .pdf | Four parts with times, slide targets and a running clock |
| 14.2 | ProjectGroup2_QA_Prep.pdf | Twelve likely questions with short answers |
| 14.2 | README.md | What each file is. The recording MP4 comes later |
| 14.3 | ProjectGroup2_Protect_or_Plant_Final_Deliverable.zip | 166.1 MB. Unzips to 261.6 MB in 346 files |
| 14.3 | ProjectGroup2_Protect_or_Plant_Final_Deliverable/ | The unzipped package, for checking |
| 14.3 | README.md | Build commit, size and test results |
| 15.2 | Darpan_Radadiya_Individual_Reflection.md, .docx, .pdf | The reflection draft |
| 15.2 | README.md | Status, and the peer evaluations still to do |
| _working | theme_samples.pptx and .pdf, old_package_copy_2026-12-08/ | Moved out of the course folders |

## Table 6. The package, tested from a fresh unzip

| Step in HOW_TO_RUN.md | Result |
|---|---|
| Unzip | 346 files. The final deck PDF sits at the top, next to the report |
| Mac launcher, first run, online | Installed `app/requirements.txt` into `code/.venv_app` and started the app. Healthy after 18 seconds (warm pip cache). 553 screened and 66 plant hexagons, street map, the new Tier B legend words, no page errors |
| App tests in the launcher environment | 36 of 36 pass in 10.0 seconds |
| Mac launcher, second run, network blocked | No install step. Healthy after 2 seconds. Plain map, Street map switch off and disabled, the new legend words, no page errors |
| Windows launcher | Not tested: no Windows machine here |

## Table 7. Placeholders in the reflection

| # | Section | Placeholder |
|---|---|---|
| 1 | What I contributed | [FILL IN: how our group split the work, how often we met, and which parts I owned.] |
| 2 | What I learned | [FILL IN: one moment that was hard for me, and how I handled it.] |
| 3 | What I learned | [FILL IN: one piece of sponsor feedback, and what we changed because of it.] |
| 4 | What I learned | [FILL IN: how I will use these skills in my next course or job.] |

# 6. New findings log rows

None. Step 11 changed wording, slides and packaging only. No new data issue was found.

# 7. Rule changes and PROJECT_RULES.md changes

- No scoring rule changed.
- PROJECT_RULES.md, Presentation: 20:00 in four parts of 5:00, 24 main slides with an agenda and dividers, demo on slide 21, 17 backup slides. No presenter names outside the title slide. Notes at 130 words a minute, with timed actions and a transition at the end of each part. Nine demo screenshots. Bullets and list numbers do not count toward the 35-word cap. The Quick Look bullet and table workarounds. The handouts builder.
- PROJECT_RULES.md, Dashboard: the Street map switch sits above the Explore map.
- PROJECT_RULES.md, Final report: the report reads report/figures, a tracked copy. Copy a changed figure there before recompiling.
- PROJECT_RULES.md, Sponsor package: Theme A is in use and the samples moved to `submissions/_working`. The final deck PDF sits at the package root.

# 8. Files created or changed

@files 4bf38e1 63ab374
