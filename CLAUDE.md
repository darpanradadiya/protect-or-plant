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

## Conventions
- Python 3.11 or newer, virtual env in .venv, dependencies in requirements.txt.
- Reusable code in src/. Scripts have clear names. Fix random seeds.
- Any prose you write (README, reports): plain language, short sentences, no em dashes.
- Work one step at a time. At the end of each step, stop and write a summary I can paste into my planning chat.
