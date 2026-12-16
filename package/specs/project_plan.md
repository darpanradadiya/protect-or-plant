title: Protect or Plant: Project Plan and Timeline
subtitle: ALY6980 Capstone, Fall 2026. Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen. Sponsor: Prof. Roy Wada.
output: package/Project_Plan_and_Timeline.pdf
---

# 1. Goals

Our business question: where should Boston protect the tree canopy it has, and where should it plant first to cool hot places?

- **Protect list.** Leafy hexagons that recently lost tree cover. Result: 35 hexagons in two tiers.
- **Plant list.** Hot hexagons with little tree cover. Result: 66 hexagons in three tiers.
- **Satellite check.** Are plant hexagons still hot in 2024 and 2025? Result: 47 of 66 are.
- **Dashboard.** A public app for residents and planners, no code needed: https://protect-or-plant.streamlit.app.
- **Report and presentation.** A LaTeX report and a sponsor presentation built from the same outputs.

This is a screening tool, not a prediction model. Every flagged hexagon has a reason a planner can read in one sentence. We screen 553 of Boston's 682 hexagons. The rest are tiny, water, airport, Harbor Islands or missing heat data.

# 2. Step plan and timeline

We worked one step at a time. Most steps ended with a commit and a review PDF of open decisions, each with options, a recommendation and evidence.

| Step | What we did | Main output | Done | Commits |
|---|---|---|---|---|
| 1 | Setup, downloads, raw data inventory | `data/DATA_LOG.csv`, inventory report | 2026-12-07 | 5909343 |
| 2 | Cleaning and the master hexagon table | `data/processed/hex_master.csv` | 2026-12-07 | a52494e |
| 3 | Data decisions, findings log, EDA | Findings log, EDA figures | 2026-12-07 | 6eb167b |
| 4 | Lists, satellite check, sensitivity test | `data/processed/hex_scored.csv` | 2026-12-07 | 8ad223c, 89a59e7, d735c9b |
| 5 | First dashboard and its tests | `app/`, `tests/test_app.py` | 2026-12-07 | 26a65f3, 834258b, 83caf83, 317b10a |
| 6 | Final report | `report/protect_or_plant_report.pdf` | 2026-12-08 | e274dbb, d6d3180, 4d51480, dc3b9d3 |
| 7 | No separate commit or review PDF | None | None | None |
| 8 | Dashboard redesign: three pages, no page scroll | Live app, browser tests | 2026-12-08 | cd6a608 to ca07d6c (5 commits) |
| 9 | Final presentation and report update | `presentation/` | 2026-12-08 | 3c8659c, 1e5a703, d3bc8ff |
| 10 | Group names, proofread, offline map, launchers | Sponsor package | 2026-12-08 | 04c3da3, e51dc46, 4bf38e1 |
| 11 | Final 20-minute deck, handouts, package refresh | Deck, script, Q&A | 2026-12-08 | 03cf9b7, b9b17c0, a835685, 63ab374 |
| 12 | Team roles, light backup zip | This plan, both zips | 2026-12-08 | 38e7e13, 4a8a85b, 8c1aa05 |
| 13 | Rules file, final hand-in files | `PROJECT_RULES.md`, upload folders | 2026-12-09 | d6a870d, 2ac65f6, 221b29e |
| 14 | Individual proposals (not group work) | None | 2026-12-10 | 6164f32 |
| 15 | Report source fix, package rebuild | Both zips | 2026-12-10 | 1f2826d, 130dca1 |
| 16 | Dashboard rebuilt for first-time visitors | Live app, naming guide | 2026-12-16 | e432833 |
| 17 | Slide reading lines, new demo, package refresh | Deck, script, Q&A, both zips | 2026-12-16 | This step |

Dates and commits come from git, which starts on 7 December 2026. So they show when each step was committed, not the whole semester. Earlier work, such as our project proposal, is not in git.

# 3. Key decisions and how we made them

Each decision below was raised in a step review with options and evidence. The choice was then written into our project rules (`PROJECT_RULES.md`) and, for data issues, into the findings log.

| Step | Decision | Choice | How we decided |
|---|---|---|---|
| 2 | Hexagon area unit | Square feet, not acres | Read as square feet, the land adds up to 30,840 acres, which matches Boston |
| 2 | Heat values of 0 | Missing, not real readings | 37 hexagons are 0 in all six heat fields at once |
| 3 | Residential weight for population | Residential plus Mixed Use land | Unplaced people fell from 5,726 to 1,996 |
| 3 | Airport area | Massport parcels in East Boston | Only the connected airfield parcels count; port land such as Conley Terminal stays out |
| 4 | Where to rank heat | Inside the 553 analysis hexagons | Ranks then compare only hexagons we screen |
| 4 | Main heat measure | Air temperature | It agreed better with satellite heat: 0.71 against 0.59 for the heat index |
| 4 | Heat summary | One combined rank of three times of day | Our project proposal planned a 0 to 3 count; a rank keeps more detail |
| 4 | Equity fields | Context only, never a rule input | Keeps each reason about canopy and heat; the income data is from 2008 to 2012 |
| 4 | Stable core | Kept in all scenarios but at most one | A 0.8 stability cutoff left 13 core protect hexagons; this rule gives 28 |
| 4 | Three hexagons not confirmed from space | Keep them, with a field check flag | Street level air and rooftop views can differ; a hypothesis to test |
| 5 | App accent color | Neutral gray | Green and red mean the two lists, so controls use neither |
| 8 | Dashboard layout | Three pages, each fits one screen | Redesign goals: no page scroll and no repeated content |
| 9 | Slide colors | Same as the report and dashboard | One visual language across all three products |
| 10 | Offline use | Plain map mode and one-click launchers | The sponsor package must run without internet after setup |
| 16 | Dashboard audience | A first-time Boston resident first, then planners | Plain names took internal terms on screen from 90 to 0 |

# 4. Team roles

We split the project into four equal parts, one for each member.

| Member | Role | Main contributions |
|---|---|---|
| Darpan Radadiya | Code and dashboard | Data pipeline, Streamlit app, tests, deployment |
| Hyun Jin Kim | Exploratory data analysis | Patterns, heat clusters, equity findings |
| Jierong Zhang | Data sourcing and quality | Data log, findings log, data dictionary |
| Kuan-Yu Chen | Report and presentation | Writing, slides, sources |

# 5. How we kept the work checkable

- Every number in the report is checked against the outputs by `src/check_report.py` (115 claims). All matched when we submitted the report. Since then only the dashboard test counts have grown.
- The dashboard has 44 app tests, 13 wording tests and 32 browser tests. They cover five screen sizes, accessibility, keyboard use, speed, offline use and five first-visit tasks. A smoke test checks the live app after every push.
- All cutoffs live in one file, `src/rules.py`. The dashboard's What if? page uses the same code as the official lists.
- The findings log records 59 data issues, each with evidence and how we handled it.
