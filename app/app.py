"""Protect or Plant: a Streamlit dashboard for Boston's tree canopy and heat.

Run from the project folder:  streamlit run app/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP = Path(__file__).resolve().parent
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

from dash_common import REPO_URL  # noqa: E402

st.set_page_config(page_title="Protect or Plant", page_icon=":material/park:", layout="wide")

PAGES = [
    st.Page("views/overview.py", title="Overview", icon=":material/home:", default=True),
    st.Page("views/map_explorer.py", title="Map explorer", icon=":material/map:", url_path="map"),
    st.Page("views/protect_list.py", title="Protect list", icon=":material/shield:", url_path="protect"),
    st.Page("views/plant_list.py", title="Plant list", icon=":material/park:", url_path="plant"),
    st.Page("views/rules_lab.py", title="Rules lab", icon=":material/tune:", url_path="rules"),
    st.Page("views/hexagon_lookup.py", title="Hexagon lookup", icon=":material/search:", url_path="lookup"),
    st.Page("views/about.py", title="About the data", icon=":material/info:", url_path="about"),
]

nav = st.navigation(PAGES)
with st.sidebar:
    st.markdown("**Protect or Plant**  \nBoston tree canopy and heat, screened tile by tile.")
    st.caption("A screening tool, not a final decision. ALY6980 capstone, Fall 2026.")
    st.caption(f":material/code: [Source code]({REPO_URL})")
nav.run()
