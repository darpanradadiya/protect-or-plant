title: Protect or Plant: Rubric Map
subtitle: ALY6980 Capstone, Fall 2026. Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen. Where to find the evidence for each criterion. Paths are inside this package.
output: package/Rubric_Map.pdf
---

| Criterion | What we did | Where the evidence is |
|---|---|---|
| Data preparation | 59 data issues found and handled, each with evidence. 553 of 682 hexagons kept, with every exclusion reason recorded. Area units, zero heat values and two separate heat products sorted out. | Report Section 4 and Appendix C (Table 11). `docs/findings_log.md`, `docs/hex_master_dictionary.md`, `docs/field_map.md`, `docs/DATA_LOG.csv`. Code: `code/src/clean_hex.py`, `code/src/build_master.py`. |
| Concept clarity | One business question and two plain rules: protect leafy hexagons that lost cover, plant hot hexagons with little cover. Every listed hexagon has a reason of at most 29 words. | Report Executive Summary, Section 2 (Table 1), Section 5 (Table 3, Figure 1). Dashboard How it works page. |
| Choice of visualization | Maps for where, box plots for income groups, a scatter for canopy against surface heat, bars for the sensitivity test. Tiers carry text labels, never color alone. | Report Figures 2 to 10. Dashboard Map page with a key of five plain priority names. |
| Consistency of visual language | One color module shared by the report, the dashboard and the slides. Green means protect, red and orange mean plant. Colorblind-safe palettes. | `code/src/plot_style.py`. Report Figures 7, 11 to 13. Live dashboard. |
| Performance of the analytic tool | Live app, each page fits one screen. First load about 3 seconds locally and 8 on the live app. Filter changes take under half a second. The What if? page rebuilds both lists with the official code. Runs offline after setup. 44 app tests, 13 wording tests and 32 browser tests pass. | https://protect-or-plant.streamlit.app. Report Section 7 (Figures 11 to 13). `HOW_TO_RUN.md`, launchers, `code/tests/`. Sensitivity test: Report Section 6 (Table 6, Figure 9). |
| Planning | Work ran in 17 numbered steps. Most ended with a review PDF that listed decisions, options and evidence. All cutoffs in one rules file. | `Project_Plan_and_Timeline.pdf`. `docs/review_pdfs/`. Git history on GitHub. `code/PROJECT_RULES.md`, `code/src/rules.py`. |
