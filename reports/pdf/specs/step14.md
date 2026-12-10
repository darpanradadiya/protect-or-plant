title: Protect or Plant: Step 14 review (four fixes to the 15.1 proposal)
subtitle: ALY6980 Capstone, Fall 2026. Individual Project Proposal by Darpan Radadiya.
output: reports/pdf/step14_review.pdf
---

# 1. Summary

Step 14 makes four wording fixes to the 15.1 individual proposal. No data, rule, list, app, report or pipeline code changed. The analysis set is still 553 of 682 hexagons, with 35 on the protect list and 66 on the plant list.

- **Fix 1.** The executive summary now says "Three plant hexagons near downtown", as Gap 5 and the group report do. The later "three downtown hexagons" line got the same change.
- **Fix 2.** The Alonzo et al. (2021) line now follows the paper's abstract in two short sentences. Forest patches cooled the air at all times of day. More spread-out canopy cooled it before dawn and in the evening (Decision 1).
- **Fix 3.** The field and map review now covers the borderline protect hexagons as well as Tier A. **The union is 18 hexagons:** 15 Tier A plus 7 borderline, minus 4 that are both (Table 2). Gap 4, Table 1, Objective 4, Table 2, Section 5, Section 8 and Table 7 all use 18.
- **Fix 4.** Both the group report and the earlier project proposal name the rent risk. The sentence stays, and now names the group report with its citation.
- **Checks.** `check_proposal.py` passes: **2,805 body words**, 260 sentences averaging 10.2 words, none over the limit, 0 dashes, 25 references matched both ways and **no 8-word run shared with the group report**. XeLaTeX: 0 errors, 0 overfull boxes, **12 pages**.
- **Upload.** The new PDF is in the 15.1 UPLOAD folder, and the checklist was rebuilt. The other UPLOAD folders were refreshed with unchanged files.

# 2. Decisions needed

## Decision 1. "Street trees" in the Alonzo et al. (2021) line

- The abstract never says "street trees". It splits canopy over unpaved ground into narrow distributed strips and clumped patches. Canopy over paving is a separate class.
- Its words for the second finding are "more distributed canopy cooled in predawn and evening".
- **Option A:** keep "More spread-out canopy", as now. **Option B:** add "like street trees" after it.
- **Recommendation:** Option A. It says only what the abstract says.

## Decision 2. The same wording in the group report

- Report line 156 says spread-out street trees mattered most before dawn and in the evening. Our project proposal had the same sentence.
- **Option A:** leave the report as it is. **Option B:** reword it to match the abstract. That means a recompile, `check_report.py`, a new 14.3 zip and a new report PDF in UPLOAD.
- **Recommendation:** Option A. The abstract links distributed trees to easier planting spaces, so the gloss is close. The report is otherwise final.

## Decision 3. Still open from Step 13

- The 14.3 zips come from commit f62d05a, so their PROJECT_RULES.md lacks the newer commit-rule line. Rebuild only if wanted.
- `submissions/Archive.zip` (348.5 MB) still holds old copies. 14.2 still needs its recording.

# 3. Checks run and results

| Check | Result |
|---|---|
| Union count | From `data/processed/hex_scored.csv`: 15 Tier A and 7 borderline protect hexagons, 4 in both, so 18 in all. Borderline labels exist only for listed hexagons |
| Gap 4 facts | The 7 borderline hexagons each stayed in 2 of 4 protect scenarios and lost 1.1 to 1.5 points. The protect scenarios add 8 or 14 hexagons, or drop 13 or 16 |
| Alonzo abstract | Read from the Crossref record for DOI 10.1088/1748-9326/ac12f2. Patches cooled at all times of day, and distributed canopy before dawn and in the evening |
| Rent risk | Group report, Section 11 (Ethics): planners should watch whether new trees push up local rents. The earlier project proposal says the same in its social responsibility section |
| Proposal checks | `check_proposal.py` passes. 2,805 body words (2,738 before), 260 sentences, mean 10.2 words, longest within the limit. 0 em dashes, en dashes or triple hyphens. 25 references, all cited, every citation listed. No 8-word run shared with the group report |
| Compile | XeLaTeX, two passes. 0 errors, 0 overfull boxes, 0 underfull boxes. 12 pages, as before |
| Page fit | The first build ran to 13 pages, with Table 7 alone on page 10. Table 7 now says "resolved", as in the row above it, and the table fits on page 9 again |
| File properties | Title, author (Darpan Radadiya) and subject unchanged |
| Text search | The brief's ten search terms over the new PDF text: 0 hits |
| UPLOAD | The 15.1 UPLOAD copy matches the new PDF byte for byte. The checklist PDF is one landscape page |

@pagebreak

# 4. Figures

@figure reports/figures/step14/proposal_fixes_1_2_4.png | Fixes 1, 2 and 4 in the new proposal PDF. Yellow marks the changed words. | width=0.95

@figure reports/figures/step14/proposal_fix_3.png | Fix 3 in every place it appears. Each one now says 18 hexagons, or names the borderline ones. | width=0.82

# 5. Key tables

## Table 1. Old and new wording

| Fix | Old | New |
|---|---|---|
| 1. Executive summary | Three downtown plant hexagons were hot at street level but not from space. | Three plant hexagons near downtown were hot at street level but not from space. |
| 1. Executive summary | Each of the three downtown hexagons should get a clear field answer. | Each of the three hexagons near downtown should get a clear field answer. |
| 2. Gap 2 | Alonzo et al. (2021) found street trees cooled most before dawn and in the evening. | Alonzo et al. (2021) found forest patches cooled the air at all times of day. More spread-out canopy cooled the air before dawn and in the evening. |
| 3. Gap 4 | Several listed hexagons lost barely more than one point of cover. | Seven of its 35 hexagons are borderline, kept in only two of four scenarios. Each lost just 1.1 to 1.5 points of cover. (Later:) Four of the seven borderline hexagons are also Tier A. |
| 3. Table 1 | 28 of 35 core. / Field and map review of the 15 Tier A hexagons | 28 of 35 core and 7 borderline. / Field and map review of 18 hexagons: all 15 Tier A plus 3 borderline Tier B |
| 3. Objective 4 | Check the flags on the ground, starting with the disputed and Tier A hexagons. | Check flags on the ground, starting with the disputed, Tier A and borderline hexagons. |
| 3. Table 2 | All 15 Tier A losses are confirmed or rejected | All 18 Tier A or borderline protect losses are confirmed or rejected |
| 3. Section 5 | Second, the 15 Tier A protect hexagons get a loss review. | Second, 18 protect hexagons get a loss review. They are all 15 Tier A hexagons plus 3 borderline ones in Tier B. The other 4 borderline hexagons are already Tier A, so each counts once. |
| 3. Section 8 | Fourth, the disputed hexagons and the Tier A losses have field answers. | Fourth, the disputed hexagons and 18 Tier A or borderline losses have field answers. |
| 3. Table 7 | 15 of 15 Tier A losses confirmed or rejected, with likely causes | 18 of 18 Tier A or borderline losses resolved, with likely causes |
| 4. Ethics | The pilot named this risk but could not measure it. | Our group report named this risk but could not measure it (Radadiya et al., 2026). |

## Table 2. The seven borderline protect hexagons

| Hexagon | Tier | 2019 cover | Lost by 2024 | Scenarios kept |
|---|---|---|---|---|
| M-33 | A | 33% | 1.4 points | 2 of 4 |
| N-30 | A | 32% | 1.1 points | 2 of 4 |
| N-32 | A | 35% | 1.5 points | 2 of 4 |
| O-29 | A | 33% | 1.1 points | 2 of 4 |
| L-35 | B | 33% | 1.1 points | 2 of 4 |
| Q-29 | B | 33% | 1.1 points | 2 of 4 |
| U-27 | B | 34% | 1.4 points | 2 of 4 |

The review set is the 15 Tier A hexagons plus L-35, Q-29 and U-27: 18 in all. Both strict protect scenarios (75th percentile leafiness and a 1.5 point loss) drop all seven.

# 6. New findings log rows

None. Step 14 changed proposal wording only.

# 7. Rule changes and PROJECT_RULES.md changes

- No rule changed. PROJECT_RULES.md is unchanged.

# 8. Files created or changed

Not tracked (in `submissions/`):

- `15.1_Individual_Project_Proposal/working/Darpan_Radadiya_Individual_Project_Proposal.tex` and its PDF: the four fixes.
- `15.1_Individual_Project_Proposal/Darpan_Radadiya_Individual_Project_Proposal.pdf` and its UPLOAD copy: the new PDF.
- `SUBMISSION_CHECKLIST.md` and `.pdf`: rebuilt. All UPLOAD folders: refreshed.

Tracked:

@files cc37ac9 6164f32
