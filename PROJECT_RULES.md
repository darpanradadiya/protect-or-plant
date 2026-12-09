# Protect or Plant: project rules

These are the rules the team followed in every step. Each rule was decided in a step review and then written here.

## Project
- ALY6980 Capstone, Fall 2026. Prof. Roy Wada acts as the sponsor. Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen (always this order).
- Group deliverables (report, dashboard, README, presentation, 14.3 package) name all four and say "we". Individual deliverables (15.1 proposal, 15.2 reflection and peer evaluations) list only Darpan Radadiya as author and say "I". The reflection names teammates only in its work split (Step 12).
- Team roles (Step 12, four equal parts): Darpan Radadiya code and dashboard (pipeline, app, tests, deployment). Hyun Jin Kim exploratory data analysis. Jierong Zhang data sourcing and quality (data log, findings log, data dictionary). Kuan-Yu Chen report and presentation.
- A screening tool for Boston tree canopy and heat at the hexagon level (682 hexagons).
- Output 1: a protect list. Leafy hexagons that recently lost canopy.
- Output 2: a plant list. Hot hexagons with low canopy.
- Satellite check: are plant list hexagons still hot in recent summers (Landsat 2024 and 2025)?
- Final products: a clean Python codebase, a Streamlit dashboard, and figures and tables for a LaTeX report and a presentation.
- This is a screening tool, not a prediction model. Every flagged hexagon needs a reason a planner can read in one sentence.

## Data rules from earlier EDA
- Hexagon heat values of 0 are missing data, not real readings.
- Rank-normalize heat before combining morning, afternoon and evening.
- Small clipped edge hexagons distort area-based metrics. Flag them.
- Two different July 2019 heat products exist. Our hexagon heat comes from the volunteer Heat Watch car campaign. The Heat Resilience Solutions model is a separate product. Never mix them.
- Use residential land area as the denominator when spreading population across hexagons.
- Open space and city-controlled land are different. Keep them separate.
- Never edit files in data/raw. Write derived data to data/interim or data/processed.
- Log every download in data/DATA_LOG.csv.
- Use the hexagon files from the canopy zips (HEX19_Land_Tree_Metrics, HEX19_Heat, HEX24_Land_Tree_Metrics). The ArcGIS Hub copies are a check only.
- Treat all hexagon area values as square feet, even though the data dictionary says acres. Add acre columns (divide by 43,560) for display.
- Use each period's own change fields. Never compute canopy change across the two assessments (2014-2019 and 2019-2024).
- heat_rank_2019 uses the heat index. heat_rank_2019_air (same method, air temperature) is a sensitivity test only.
- Do not use the LEP field. Store TotChild as children_share_u18: the dictionary says under 5, but the 17 percent share matches under 18.
- Residential weight = Residential plus Mixed Use land (ParcelsFY24_LandUse, LU_General). People in tracts with no such land stay unplaced. Report the count.
- Priority zone layers keep their overlap share. The yes/no cutoff is 0.5. They are for comparison only, never a score input.
- Landsat: lst_rank_recent and lst_c_recent need at least 3 valid scenes (n_scenes), otherwise missing.
- special_area = airport, harbor_islands or blank. Airport = at least half of the hexagon's land is Logan Airport, built from Massachusetts Port Authority parcels in East Boston (the connected group holding the airfield parcel). Port land such as Conley Terminal is not airport. Harbor Islands = neighborhood is Harbor Islands.
- Parcels 2025 and the FY2026 Property Assessment are used only to build the airport area.
- City land: drop City Land Audit records whose owner is not the city, even when a city agency has care and custody.
- exclusion_reason lists every reason a hexagon is left out (tiny, water, airport, harbor_islands, heat_missing), joined by semicolons. in_analysis is True when it is blank. flag_partial hexagons stay in.
- All EDA, scoring and lists use in_analysis hexagons only. Always report how many.
- Keep reports/findings_log.md up to date: one row per data issue (what, evidence, how handled).

## Scoring rules (Step 4)
- All cutoffs live in src/rules.py (one dataclass with defaults). The list builder is the pure function build_lists(df, rules) in src/scoring.py: fast, no side effects.
- Ranks are computed inside the analysis set. Heat: rank each time of day within the analysis set, take the mean, then rank that mean again (0.8 = hotter than 80 percent of analysis hexagons). Landsat: rank within each scene, take the median, then rank again; the same per year for 2024 and 2025. The old all-hexagon ranks are kept for reference only.
- Main heat measure: air temperature. The heat index version is a sensitivity scenario.
- Keep the combined rank across the three times of day. hot_at_3pm (top 20 percent of 3 pm air temperature) is a reason label only, never a rule input.
- Canopy change dead zone: 1.0 point.
- Equity fields (social vulnerability, priority zones, pz_heat_hours) are context only. They never enter a rule.
- Protect list: 2019 canopy (2019-2024 file) at or above the 67th percentile, and canopy change 2019-2024 of -1.0 point or less. Tier A also changed -1.0 point or less in 2014-2019 (its own field). Order: Tier A first, then points lost, largest first.
- The Tier A cutoff stays at -1.0 in every sensitivity scenario. Tiers set order, not membership, and the 1 point noise reason applies to both periods.
- Plant list: heat rank 0.80 or higher, and canopy 2024 at or below the 20th percentile. Tiers come from the satellite check. Hexagons with no residents stay, but sort last within each tier. Then order by need = mean of heat rank and (1 minus canopy percentile).
- Satellite check: satellite rank 0.6 or higher = still_hot; 0.4 to under 0.6 = mixed; under 0.4 = unclear_shoreline if partial or at least 1 percent water, otherwise not_confirmed. Plant Tier 1 = still_hot, Tier 2 = mixed or unclear_shoreline, Tier 3 = not_confirmed.
- "Contains water" = at least 1 percent water. The shoreline label only stops us from wrongly calling a hot place cool.
- Sensitivity: change one rule at a time. Stability = share of that list's scenarios that keep the hexagon. Core = kept in all of that list's scenarios but at most one (5 of 6 for plant, 3 of 4 for protect). Otherwise borderline.
- field_check = True for AA-10, Y-9 and Y-10 (FIELD_CHECK in src/rules.py). It is a flag, never a rule input. The street level versus rooftop explanation is a hypothesis, not a finding.
- Every listed hexagon gets a plain-language reason under 30 words, in everyday words (for example "hotter than 9 in 10 hexagons"), never raw ranks.

## Dashboard (Step 5, redesigned in Step 8)
- app/app.py runs three pages from app/views/ in the top bar: Explore (default), Rules lab and About. No sidebar. Shared data, words, map, legend, layout CSS, header, footer and filter helpers live in app/dash_common.py.
- Colors come from src/plot_style.py and cutoffs from src/rules.py. The app never copies them. The Rules lab calls build_lists.
- Maps use Plotly with the free CARTO basemap. No API keys or tokens. Plotly cannot auto-fit a map that holds choropleth traces, so FIT_JS in dash_common fits each map to Boston once it has a size.
- Plain map mode (Step 10): the Street map switch above the Explore map (under Priority zone outline) turns the CARTO map off. With no internet the app turns it off by itself and disables it. The plain style has no tiles, keeps one empty data source (MapLibre rejects a style without one) and loads its label font from app/static (Streamlit static serving, built by src/build_glyphs.py). Static URLs keep the /~/+/ prefix on Streamlit Cloud. POP_BASEMAP=plain or street skips the internet check (tests use it).
- Run_Dashboard_Mac.command and Run_Dashboard_Windows.bat start the app from the project folder or the sponsor package (project in ./code). They install app/requirements.txt into .venv_app on the first run, which needs internet. The Windows launcher is untested.
- The app accent (sliders, chips, tabs) is plot_style.UI_ACCENT, a neutral gray. Never a list color. tests/test_app.py checks .streamlit/config.toml against it.
- The app reads only tracked files: data/processed/hex_scored.csv, hex_master.csv and data/app/*.geojson (simplified, display only, built by src/build_app_data.py).
- app/requirements.txt is the lean list for Streamlit Community Cloud. The live app is https://protect-or-plant.streamlit.app. A push to main redeploys it.
- No page scroll on supported screens (1280x720 to 2560x1440), up, down or sideways. Long content scrolls inside fixed-height panels. Sizes use window units and rem, never fixed pixel layouts. Below 1024 px wide the layout stacks, scrolls down only, and says so.
- The top of each page says in one or two plain lines what it is and what to do. How to use opens a 3-step st.dialog.
- Explore has one shared filter bar (neighborhood, list, tier, Reset). Filters persist across tabs and pages (persist_state="session"). A map click opens the Selected hexagon tab. A list row click outlines the hexagon on the map.
- Every control has a label and a tooltip. Every number has a unit. Legends sit next to the map in plain words. Tiers carry text labels on the map and in legends, never color alone.
- No repeated content: the screening note appears once (the footer), data dates once (About, Sources and dates).
- Keep: CSV downloads, the equity lens (off by default, re-sorts only), field check flags and the Source code link.
- Test screenshots go to reports/figures/test_runs/ (not tracked). Copy one to a tracked folder only when a report or review PDF uses it.
- Tests: `.venv/bin/python -m pytest tests/test_app.py` (AppTest) must pass after any change to app/ or src/scoring.py. `.venv/bin/python -m pytest tests/e2e` (Playwright at five screen sizes, axe-core, keyboard and speed) must pass after any change to the app layout. Chromium needs `.venv/bin/python -m playwright install chromium` once. After a push to main, `.venv/bin/python -I tests/e2e/live_smoke.py --wait 900` checks the live app at 1366x768 and 1920x1080. Keep no page of the live app open while it redeploys: Streamlit drops old compiled scripts only when no session is connected. app.py reloads dash_common when its file is newer. If an error stays, reboot the app on Streamlit Community Cloud (Manage app, Reboot app).

## Final report (Step 6)
- report/protect_or_plant_report.tex is compiled with XeLaTeX to report/protect_or_plant_report.pdf. Keep the Draft 3 preamble styles. Only add to them.
- List values in report tables come from src/report_tables.py (report/tables/*.tex). Never retype them in the .tex file.
- The report reads figures from report/figures, a tracked copy. After a figure changes in reports/figures, copy it there before recompiling.
- src/check_report.py must pass after any edit to the report: no em dashes, sentences of 14 words or fewer (15 with a citation), no bold terms in paragraphs, every figure and table referenced, citations and references matching, and every key number matching its output.
- Cite only Draft 3 references, the annotated bibliography and datasets in data/DATA_LOG.csv. List any new source for approval instead of adding it.
- Approved and verified on 2026-12-08: Anselin (1995), Benjamini and Hochberg (1995), the Planetary Computer Zenodo record (Microsoft Open Source et al., 2022) and the USGS Landsat 8-9 Collection 2 Level-2 DOI. Dataset publishers and years come from the Analyze Boston CKAN record (package_show).
- The report calls the earlier submission "our project proposal", never "Draft 3". The report speaks as "we".

## Presentation (Step 9)
- presentation/protect_or_plant_presentation.pptx is built by src/build_presentation.py (python-pptx, 16:9, Arial). Never edit the .pptx by hand. Edit the script and rebuild.
- 20:00 in four parts of 5:00: The question, Data and method, Results, Demo and advice (Step 11). 24 main slides: title, agenda on slide 2, a Theme A divider before each part ("Part 2 of 4"), and a 3-minute live demo on slide 21. Then a Backup divider and 17 backup slides.
- No presenter names on the dividers or in the script. Any member can present any part. Names appear only on the title slide.
- Notes: about 130 words a minute, Darpan's voice with "we", sentences under 15 words. Notes start with "Target time: m:ss. Starts at m:ss." Actions sit in [brackets] on their own lines, and demo actions end with (N s), counted apart from speech. Each part ends with [Transition] and a "Next, Part N" sentence. Every slide must land within 15 percent of its target.
- Slide figures come from src/slide_figures.py (presentation/figures/slide_*.png). tests/e2e/demo_shots.py rehearses the demo on the live app and saves the 9 demo screenshots (demo_1 to demo_9, including the Street map switch).
- speaker_script.md is built from the slide notes. qa_prep.md is written by hand.
- src/check_presentation.py must pass after any change to the deck, notes, script or Q&A. It checks dashes, fonts, sizes, word counts, sentence length, timing, numbers, citations and layout.
- src/render_slides.py renders every slide with macOS Quick Look and writes the deck PDF. Look at the renders after every rebuild. Quick Look hangs on python-pptx notes, so the render copies drop them.
- Green and red mean the two lists. Heat and tree cover figures keep the report's plot_style colors, so the slides match the report and the dashboard (decided 2026-12-08).
- Main slide body text: at most 35 words, list numbers and bullets not counted (decided 2026-12-08).
- Quick Look draws native bullets left of the text box and tables about 3 percent wider than their columns. The build types the bullet with a tab (0.5 in hanging indent) and shrinks tables by TABLE_SCALE.
- src/render_slides.py also writes thumbnail sheets to reports/figures/step11 for the review PDF.
- src/build_handouts.py 14.2 fills submissions/14.2_Final_Presentation_to_Sponsor (deck and PDF copies, speaker script docx and pdf, Q&A pdf, README). src/build_handouts.py 15.2 turns the reflection and peer evaluation markdown into docx and pdf. src/build_handouts.py upload copies the final files into each UPLOAD folder and writes submissions/SUBMISSION_CHECKLIST.md and .pdf.
- Present from the .pptx, so the notes show in presenter view. Page through it once in PowerPoint before class, since the renders come from Quick Look. Keep the PDF as a backup.
- Cite only the report's references.

## Sponsor package (Step 10)
- submissions/ holds the four course folders (14.2, 14.3, 15.1, 15.2). Each has an UPLOAD subfolder with exactly the files to upload. It is gitignored. Never commit it.
- The 15.1 proposal source sits in submissions/15.1_Individual_Project_Proposal/working. Compile it with XeLaTeX (two passes). Its check_proposal.py must pass: no dashes, sentences of 14 words or fewer (15 with a citation), citations matching both ways, at least 2,000 body words and no 8-word run shared with the group report.
- The report, proposal and deck carry their title and authors in the file properties.
- src/build_package.py builds the 14.3 package and zip from the current commit: git archive (without presentation/, review PDFs and git metadata such as .gitignore) plus data/interim, data/processed and the raw files the pipeline reads. The final deck PDF sits at the package root. The two canopy zips become slim zips with the same member paths. Commit first, then build.
- src/theme_samples.py builds two theme samples (A light with a slim accent, B bold with a dark title band). The group picked Theme A (light, slim gray accent bar, thin footer; decided 2026-12-08), and the deck uses it. The samples now sit in submissions/_working.
- package/ holds HOW_TO_RUN.md and the specs for the project plan and rubric map PDFs (src/make_pdf_report.py). The plan's Team roles table was filled in Step 12.
- build_package.py also builds ProjectGroup2_Protect_or_Plant_Final_Deliverable_NoRawData.zip: the same folder without code/data/raw, in case Canvas rejects the full zip for size. Its HOW_TO_RUN.md (LIGHT_HOW in the script) says the download scripts rebuild the raw data.

## Conventions
- Python 3.11 or newer, virtual env in .venv, dependencies in requirements.txt.
- Reusable code in src/. Scripts have clear names. Fix random seeds.
- Commits: no co-author trailers (decided 2026-12-09). Never rewrite git history.
- All prose (README, reports): plain language, short sentences, no em dashes.
- Work one step at a time. End each step with a short summary of what changed.

## Review PDF (every step)
- Keep the markdown reports, figures and tables. Also build one PDF per step with src/make_pdf_report.py (reportlab, no LaTeX needed) from a short spec in reports/pdf/specs/.
- Save it as reports/pdf/stepN_review.pdf. Keep it under 20 MB. Embed images at about 150 dpi.
- Sections, in order: 1 Summary with key numbers. 2 Decisions needed, each with options, a recommendation and evidence (numbers and figure references). 3 Checks run and results. 4 Every new figure with a one or two line caption on what to notice. 5 Key tables (shorten long tables and say how many rows were cut). 6 New findings log rows. 7 Rule changes and PROJECT_RULES.md changes. 8 Files created or changed.
