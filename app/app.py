"""Protect or Plant: a Streamlit dashboard for Boston's tree canopy and heat.

Run from the project folder:  streamlit run app/app.py
Three pages in the top bar: Map (the map and both lists), What if? (try other rules) and How it works.
Every visible word comes from app/labels.py.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import streamlit as st

APP = Path(__file__).resolve().parent
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

import labels as L  # noqa: E402
import dash_common as dc  # noqa: E402

# Streamlit Cloud can keep older copies of these modules in memory after a push, while this file is new.
# Reload one when its file on disk is newer than the loaded copy. The views get the same module objects.
def _stale(mod) -> bool:
    return getattr(mod, "LOADED_MTIME", None) != Path(mod.__file__).stat().st_mtime


if _stale(L):
    L = importlib.reload(L)
    dc = importlib.reload(dc)  # dash_common reads labels when it loads
elif _stale(dc):
    dc = importlib.reload(dc)

st.set_page_config(page_title=L.APP_NAME, page_icon=":material/park:", layout="wide",
                   initial_sidebar_state="collapsed")

PAGES = [
    st.Page("views/map_page.py", title=L.PAGE_MAP, icon=":material/map:", default=True),
    st.Page("views/what_if.py", title=L.PAGE_WHATIF, icon=":material/tune:", url_path="what-if"),
    st.Page("views/how_it_works.py", title=L.PAGE_HOW, icon=":material/info:", url_path="how-it-works"),
]

nav = st.navigation(PAGES, position="top")
dc.inject_css()
nav.run()
