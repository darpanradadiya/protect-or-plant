# Protect or Plant: how to run

A screening tool for Boston tree canopy and heat at the hexagon level.

- Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen.
- ALY6980 Capstone, Fall 2026. Sponsor: Prof. Roy Wada.
- Live dashboard: https://protect-or-plant.streamlit.app
- Source code: https://github.com/darpanradadiya/protect-or-plant
- This package was built from commit {commit} on {date}.

## What is inside

| Item | What it is |
|---|---|
| `Protect_or_Plant_Final_Report.pdf` | The final report. |
| `Protect_or_Plant_Final_Presentation.pdf` | The final presentation slides (20 minutes, 24 main slides and two reference slides). |
| `Run_Dashboard_Mac.command` | Starts the dashboard on a Mac. |
| `Run_Dashboard_Windows.bat` | Starts the dashboard on Windows. |
| `Project_Plan_and_Timeline.pdf` | Goals, step plan, dates, key decisions and team roles. |
| `Rubric_Map.pdf` | One page: where to find the evidence for each grading criterion. |
| `docs/` | Data log, findings log, data dictionary, field map, naming guide and the review PDFs for the group steps. |
| `code/` | The whole project: code, tests, report source, processed data and the raw files the pipeline reads ({raw_mb} MB). `code/PROJECT_RULES.md` lists every rule we followed. |

## 1. Open the report

Open `Protect_or_Plant_Final_Report.pdf`. Its source is `code/report/protect_or_plant_report.tex`.

## 2. Run the dashboard

You need Python 3.11 or newer. Get it from https://www.python.org/downloads/ if you do not have it. On Windows, tick "Add python.exe to PATH" during setup.

- Mac: double-click `Run_Dashboard_Mac.command`. If macOS says it cannot be opened, right-click the file, choose Open, then Open again. You can also run `bash Run_Dashboard_Mac.command` in Terminal.
- Windows: double-click `Run_Dashboard_Windows.bat`. If Windows warns about the file, choose More info, then Run anyway. We could not test this launcher on a Windows machine.

The first run needs internet. It installs the dashboard packages into `code/.venv_app`, which takes a few minutes. After that the dashboard runs offline too. Your browser opens at http://localhost:8501. To stop the dashboard, close the terminal window or press Control-C in it.

Without internet the map is plain. It shows the same areas, colors and priority names, but no streets or place names. The Background map control above the map switches to Plain by itself, and Streets turns grey. Everything else works as before.

### What you see

The dashboard has three pages in the top bar:

- Map (the default page): where to plant new trees and where to save the trees Boston has. Click any area for its reason and key facts.
- What if?: move a rule and see which areas would join or leave each list. The main lists never change.
- How it works: five plain steps on the data, the two rules and the limits, plus a glossary.

A short Start here guide opens on the first visit. The Start here button opens it again.

The dashboard uses plain names for first-time visitors. It calls each hexagon an area. The tiers become five priority groups: Plant trees: top priority, likely and check on site (plant Tiers 1, 2 and 3), and Save trees: top priority and watch (protect Tiers A and B). The report and slides keep hexagon and tier. `docs/naming_guide.md` lists every old and new name.

To start it by hand instead, run these from the package folder:

```bash
cd code
python3 -m venv .venv_app
.venv_app/bin/python -m pip install -r app/requirements.txt
.venv_app/bin/python -m streamlit run app/app.py
```

On Windows, use `.venv_app\Scripts\python.exe` in place of `.venv_app/bin/python`.

## 3. Rerun the pipeline

The pipeline needs more packages than the dashboard. From the package folder:

```bash
cd code
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Then run the scripts in this order. Each one reads the output of the one before.

```bash
.venv/bin/python -I src/build_master.py
.venv/bin/python -I src/eda.py
.venv/bin/python -I src/build_lists.py
.venv/bin/python -I src/build_app_data.py
.venv/bin/python -I src/report_figures.py
.venv/bin/python -I src/report_tables.py
.venv/bin/python -I src/check_report.py
```

The raw files are in `code/data/raw`, so you can skip the download scripts. The two canopy zips there are slim copies. They hold only the five files the pipeline reads, under the same names. The full city zips are 1.3 GB. To fetch every raw file again, run `src/download_boston.py` and `src/download_landsat.py` first (internet needed). Every download is listed in `docs/DATA_LOG.csv`. Never edit files in `data/raw`.

Table 12 of the report lists the same order. To rebuild the report PDF you also need XeLaTeX: see `code/README.md`.

## 4. Run the tests

Dashboard tests take about 10 seconds. With only the dashboard environment, add pytest first:

```bash
cd code
.venv_app/bin/python -m pip install pytest
.venv_app/bin/python -m pytest tests/test_app.py
```

The pipeline environment from step 3 already has pytest: run `.venv/bin/python -m pytest tests/test_app.py`.

Browser tests (a few minutes) need the full `requirements.txt` and a one-time browser download:

```bash
.venv/bin/python -m playwright install chromium
.venv/bin/python -m pytest tests/e2e
```

They open the app at five screen sizes, run accessibility, keyboard and speed checks, and test the plain map with the internet blocked.

## 5. Links

- Live dashboard: https://protect-or-plant.streamlit.app
- Source code and history: https://github.com/darpanradadiya/protect-or-plant
