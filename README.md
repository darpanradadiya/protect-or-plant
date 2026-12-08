# Protect or Plant

A screening tool for Boston's tree canopy and summer heat. Boston is split into 682 hexagons. A hexagon is a 62-acre tile. The tool makes two lists:

- **Protect list.** Leafy hexagons that recently lost tree cover.
- **Plant list.** Hot hexagons with few trees, checked against satellite heat data from 2024 and 2025.

Every listed hexagon comes with a one-sentence reason. This is a screening tool, not a final decision.

ALY6980 capstone, Fall 2026. Author: Darpan Radadiya. Sponsor: Prof. Roy Wada.

## Run the dashboard locally

You need Python 3.11 or newer. From the project folder:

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
- `data/DATA_LOG.csv` and `reports/findings_log.md` (shown on the About page)

The maps use free CARTO tiles. No API key or token is needed.

To run only the dashboard, the short list in `app/requirements.txt` is enough.

### Pages

1. **Overview.** Headline numbers, three findings and a map of both lists.
2. **Map explorer.** One layer at a time, a neighborhood filter and the priority zone outline.
3. **Protect list.** Table with tier, reason, stability and acres lost. Filters and CSV download.
4. **Plant list.** The same, plus the satellite check, residents and field check flags, and an equity lens that only re-sorts the table.
5. **Rules lab.** Sliders for the cutoffs. The lists are rebuilt with the same code as the official lists.
6. **Hexagon lookup.** Pick a hexagon or click the map to see why it is or is not on each list.
7. **About the data.** Sources, dates, licenses, the rules in plain words and the main data issues.

### Tests

```bash
.venv/bin/python -m pytest tests
```

The tests load every page with Streamlit's AppTest, move a Rules lab slider and check that the list size changes.

## Deploy on Streamlit Community Cloud

- Live app: (add the link after deploying)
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

## Review PDFs

Each step has a review PDF in `reports/pdf`, built from a short spec with reportlab (no LaTeX needed):

```bash
.venv/bin/python -I src/make_pdf_report.py reports/pdf/specs/step5.md
```

## Data and licenses

City of Boston data from Analyze Boston (mostly the Open Data Commons PDDL). The tree canopy and Heat Watch hexagon files list no license on the portal. Their data dictionary says there are no restrictions on use and no warranty. Landsat Collection 2 data is public domain (USGS), read through Microsoft Planetary Computer. See `data/DATA_LOG.csv` for each file.
