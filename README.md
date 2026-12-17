# Protect or Plant

A screening tool for Boston's tree canopy and summer heat. Boston is split into 682 hexagons. A hexagon is a 62-acre tile. The tool makes two lists:

- **Protect list.** Leafy hexagons that recently lost tree cover.
- **Plant list.** Hot hexagons with few trees, checked against satellite heat data from 2024 and 2025.

Every listed hexagon comes with a one-sentence reason. This is a screening tool, not a final decision.

ALY6980 capstone, Fall 2026. Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang and Kuan-Yu Chen. Sponsor: Prof. Roy Wada.

## Run the dashboard locally

The quickest way is a launcher. Double-click `Run_Dashboard_Mac.command` on a Mac or `Run_Dashboard_Windows.bat` on Windows. It sets up the dashboard packages in `.venv_app` and opens the app in your browser. The first run needs internet and takes a few minutes. After that the dashboard also runs offline. If macOS blocks the launcher, right-click it, choose Open, then Open again. The Windows launcher has not been tested on a Windows machine.

By hand, you need Python 3.11 or newer. From the project folder:

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

```bash
.venv/bin/streamlit run app/app.py
```

Streamlit prints a local address (usually http://localhost:8501). Open it in a browser. The app reads only small files that are tracked in git:

- `data/processed/hex_scored.csv` and `data/processed/hex_master.csv` (hexagon values)
- `data/app/*.geojson` (hexagon, neighborhood and priority zone outlines in EPSG:4326)
- `data/DATA_LOG.csv` (download dates on the How it works page)

The maps use the free CARTO street map. No API key or token is needed. The **Background map** control above the map switches between Streets and Plain. With no internet the app finds that the street map cannot load, picks Plain and turns Streets off. The plain map draws the same areas and neighborhood names with no streets. Its label font is served by the app itself from `app/static` (built by `src/build_glyphs.py`). Set `POP_BASEMAP=plain` or `POP_BASEMAP=street` to skip the internet check.

To run only the dashboard, the short list in `app/requirements.txt` is enough.

### Pages

The app is written for a first-time visitor with no background in trees, heat or data. On screen a hexagon is an "area", and the tiers are five plain priority groups. Every visible word lives in `app/labels.py`. `docs/naming_guide.md` lists the old and new names.

The app has three pages in the top bar. Each one fits the window with no page scroll on screens from 1280x720 to 2560x1440. Long lists scroll inside their own panel. Below 1024 px wide the layout stacks and the page scrolls down.

1. **Map.** It asks: where should Boston plant new trees, and where should it save the trees it has? Up front: Show (Both, Plant trees, Save trees), Choose a neighborhood, Clear filters and three key numbers. A smaller row above the map holds Color the map by (six layers), Background map and the city's tree priority zones. The map key lists the five priority groups with counts: Plant trees: top priority, likely and check on site, and Save trees: top priority and watch. Click a name to show only that group. The side panel has three tabs: Plant trees, Save trees and Area details. Click an area on the map or a list row to read why it was picked, in full sentences, and what to do next. Each list downloads as a CSV file. Sorting by the share of residents with low income never changes who is listed.
2. **What if?** Four sliders, one per rule, each with a live plain sentence. A map and two lists show which areas would join or leave. The lists are rebuilt with the same code as the main lists. The main lists never change here.
3. **How it works.** What an area is, the data and its dates, the two rules, the satellite check and the limits, one tab each, plus a glossary that links the plain names to the report's terms.

**Start here** opens a three-step guide on the first visit and from its button. Filters stay set when you move between pages.

### Tests

Fast app tests (Streamlit AppTest, about 15 seconds). Every page loads, and every filter, layer, tab, toggle, slider, download, the guide and Clear filters are used with their results checked. `tests/test_labels.py` fails if any internal term (hexagon, tier, percentile and others) shows outside the glossary, or if the text reads above grade 8 on the Flesch-Kincaid scale:

```bash
.venv/bin/python -m pytest tests/test_app.py tests/test_labels.py
```

Browser tests (Playwright, a few minutes). They start the app on a local port and check, at 1280x720, 1366x768, 1440x900, 1920x1080 and 2560x1440, that no page scrolls, panels stay inside the window, every control works, a map click or a row click opens Area details, and the console has no errors. An offline test blocks every outside request and checks that the plain map and all three pages still work. They also run axe-core accessibility checks (WCAG 2.2 AA), a keyboard test, a speed test and five first-visit tasks with click limits (`tests/e2e/test_tasks.py`). Screenshots go to `reports/figures/test_runs/e2e` and results to `reports/tables/step8_*.json`. Git does not track `reports/figures/test_runs`, since each run saves the screenshots again. Copy a screenshot that the report or a review PDF needs into a tracked folder first. Install the browser once first:

```bash
.venv/bin/python -m playwright install chromium
```

```bash
.venv/bin/python -m pytest tests/e2e
```

Live check after a push (needs internet). It waits up to 15 minutes for Streamlit Cloud to redeploy, then opens all three pages at 1366x768 and 1920x1080. It also switches the background map to Plain once and back. Screenshots go to `reports/figures/test_runs/live`:

```bash
.venv/bin/python -I tests/e2e/live_smoke.py --wait 900
```

If the live app shows an error right after a push, Streamlit Cloud may still hold the old code in memory. Close every tab of the app and wait a few minutes. If the error stays, choose Reboot app under Manage app on Streamlit Cloud.

Run everything with `.venv/bin/python -m pytest tests`.

## Deploy on Streamlit Community Cloud

- Live app: https://protect-or-plant.streamlit.app
- Code: https://github.com/darpanradadiya/protect-or-plant

The repository is already set up for Community Cloud:

- Community Cloud looks for a requirements file next to the entry file first, then at the repository root. So it installs the short list in `app/requirements.txt`, not the full pipeline list.
- The theme and settings live in `.streamlit/config.toml` at the repository root. That is where Community Cloud reads them.
- The app runs from the repository root and uses relative paths, so no change is needed.
- No secrets or API keys are needed.

Deploy steps (about two minutes):

1. Go to https://share.streamlit.io and sign in with GitHub.
2. Click **Create app** in the upper right.
3. When asked "Do you already have an app?", click **Yup, I have an app**.
4. Repository: `darpanradadiya/protect-or-plant`. Branch: `main`. Main file path: `app/app.py`.
5. Optional: in **App URL**, pick a short name, for example `protect-or-plant`.
6. Click **Advanced settings**. Set **Python version** to 3.12, the version the project was built and tested with. Leave **Secrets** empty. Click **Save**.
7. Click **Deploy**. The first build takes a few minutes.

The Python version cannot be changed after deploying. To change it, delete the app and deploy it again. A push to `main` updates the live app.

## Rebuild the data

Raw data is not in git. The scripts download it again and log every download in `data/DATA_LOG.csv`. Run from the project folder, in this order:

| Step | Script | What it does |
|---|---|---|
| 1 | `src/download_boston.py`, `src/download_landsat.py`, `src/inventory.py` | Download the city data and Landsat scenes. List every file. |
| 2 and 3 | `src/build_master.py` | Build the master hexagon table in `data/processed`. |
| 3 | `src/eda.py` | Exploratory figures and tables. |
| 4 | `src/build_lists.py` | Protect list, plant list, satellite check and sensitivity test. |
| 5 | `src/build_app_data.py` | Small map files for the dashboard. |
| 6 | `src/report_figures.py`, `src/report_tables.py`, `src/check_report.py` | Final report figures and tables, then the report checks. |
| 8 | `tests/e2e`, `src/step8_review_figures.py` | Dashboard screenshots at five screen sizes, then the before and after images for the Step 8 review. |

All cutoffs live in `src/rules.py`. The list builder is `build_lists(df, rules)` in `src/scoring.py`.

## Final report

The final report is `report/protect_or_plant_report.pdf`. Its source is `report/protect_or_plant_report.tex`. To rebuild it (needs XeLaTeX and the Times New Roman font):

```bash
.venv/bin/python -I src/report_tables.py
```

```bash
cd report && xelatex protect_or_plant_report.tex && xelatex protect_or_plant_report.tex
```

Then check the text, references and numbers:

```bash
.venv/bin/python -I src/check_report.py
```

## Presentation

The final presentation is `presentation/protect_or_plant_presentation.pptx`, the presenter deck. It runs 20 minutes in four parts of about 5 minutes: The question, Data and method, Results, and Demo and advice. It has 24 main slides, with an agenda and a divider before each part and a 3-minute live demo on slide 21, then two reference slides. `presentation/protect_or_plant_presentation_with_backup.pptx` is the full deck: the same 24 main slides, a Backup divider and 17 backup slides, for questions. Any group member can present any part. Speaker notes are in the deck and in `presentation/speaker_script.md`, written for about 130 words a minute, with demo actions timed in brackets. Likely questions and answers are in `presentation/qa_prep.md`. `presentation/protect_or_plant_presentation.pdf` is the same deck as a PDF, without notes.

Do not edit the deck by hand. Change `src/build_presentation.py`, then rebuild in this order:

```bash
.venv/bin/python -I src/slide_figures.py
```

```bash
.venv/bin/python -I tests/e2e/demo_shots.py
```

```bash
.venv/bin/python -I src/build_presentation.py
```

```bash
.venv/bin/python -I src/check_presentation.py
```

```bash
.venv/bin/python -I src/render_slides.py
```

`demo_shots.py` rehearses the demo on the live app and saves a screenshot of each step. `build_presentation.py` writes both decks and the script, which follows the presenter deck. `check_presentation.py` checks the presenter deck (add `--with-backup` for the full deck): words, font sizes, timing by slide and by part, the agenda and dividers, numbers, citations and layout. `render_slides.py` draws every slide of the presenter deck with macOS Quick Look, to check by eye, and writes the PDF. It runs on a Mac only. Open the deck in PowerPoint or Keynote once before you present, since Quick Look is not PowerPoint.

`src/build_handouts.py 14.2` fills the presentation hand-in folder in `submissions/` (not tracked): the presenter deck, its PDF, the full deck with backup slides, the speaker script as Word and PDF, the Q&A as PDF, and a README.

## Sponsor package

`src/build_package.py` builds the course hand-in package in `submissions/14.3_Final_Sponsor_Deliverable/` (not tracked). It holds the report, the presentation PDF, the code at the current commit, the data, the docs, a project plan, a rubric map and the two launchers. `package/HOW_TO_RUN.md` is its guide. Commit first, then run:

```bash
.venv/bin/python -I src/build_package.py
```

## Review PDFs

Each step has a review PDF in `reports/pdf`, built from a short spec with reportlab (no LaTeX needed):

```bash
.venv/bin/python -I src/make_pdf_report.py reports/pdf/specs/step5.md
```

## Project rules

`PROJECT_RULES.md` lists every rule we followed: data, scoring, dashboard, report, presentation and package. Each rule was decided in a step review. All cutoffs also live in `src/rules.py`.

## Data and licenses

City of Boston data from Analyze Boston (mostly the Open Data Commons PDDL). The tree canopy and Heat Watch hexagon files list no license on the portal. Their data dictionary says there are no restrictions on use and no warranty. Landsat Collection 2 data is public domain (USGS), read through Microsoft Planetary Computer. See `data/DATA_LOG.csv` for each file.
