# Protect or Plant

## Project
- ALY6980 Capstone, Fall 2026. Prof. Roy Wada acts as the sponsor. Author: Darpan Radadiya.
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

## Conventions
- Python 3.11 or newer, virtual env in .venv, dependencies in requirements.txt.
- Reusable code in src/. Scripts have clear names. Fix random seeds.
- Any prose you write (README, reports): plain language, short sentences, no em dashes.
- Work one step at a time. At the end of each step, stop and write a summary I can paste into my planning chat.
