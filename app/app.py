"""Protect or Plant: a Streamlit dashboard for Boston's tree canopy and heat.

Run from the project folder:  streamlit run app/app.py
Three pages in the top bar: Explore (map and lists), Rules lab and About.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP = Path(__file__).resolve().parent
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

import dash_common as dc  # noqa: E402

st.set_page_config(page_title="Protect or Plant", page_icon=":material/park:", layout="wide",
                   initial_sidebar_state="collapsed")

PAGES = [
    st.Page("views/explore.py", title="Explore", icon=":material/map:", default=True),
    st.Page("views/rules_lab.py", title="Rules lab", icon=":material/tune:", url_path="rules"),
    st.Page("views/about.py", title="About", icon=":material/info:", url_path="about"),
]

nav = st.navigation(PAGES, position="top")
dc.inject_css()
nav.run()
