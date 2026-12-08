"""About the data: sources, the rules in plain words, the main data issues and licenses."""

import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

import dash_common as dc  # noqa: E402

df = dc.load_hexes()
out, cut = dc.baseline()
R = dc.BASELINE
log = dc.data_log()
FINDINGS = dc.ROOT / "reports" / "findings_log.md"

# (what it is, what we use it for, when the data is from, text that finds its rows in data/DATA_LOG.csv)
SOURCES = [
    ("Heat Watch hexagon heat (City of Boston)", "Air temperature and heat index at 6 am, 3 pm and 7 pm, measured "
     "by volunteers driving sensors through the city", "July 2019", "HEX Mean Heat Index July 2019 (Heat Watch)"),
    ("Tree canopy change assessment 2014-2019 (City of Boston and University of Vermont)",
     "Tree cover in 2014 and 2019 and the change between them", "2014 and 2019",
     "HEX Tree Canopy Change Metrics 2014-2019 (with land cover)"),
    ("Tree canopy change assessment 2019-2024 (City of Boston and University of Vermont)",
     "Tree cover in 2019 and 2024, the change, land cover, land use and open space", "2019 and 2024",
     "HEX Tree Canopy Change Metrics 2019-2024 (with land cover)"),
    ("Landsat 8 and 9 surface temperature (USGS)", "Six clear summer scenes, read through Microsoft Planetary "
     "Computer", "June to August 2024 and 2025", "Landsat C2 L2"),
    ("Climate Ready Boston social vulnerability", "Residents, low income share and other social context",
     "Census survey 2008 to 2012", "Climate Ready Boston Social Vulnerability"),
    ("Urban Forest Plan priority zones", "Comparison only, never a rule input", "Urban Forest Plan layers",
     "Urban Forest Plan"),
    ("City Land Audit", "Land the city owns. Context only", "Current file", "City Land Audit"),
    ("Neighborhood boundaries", "Neighborhood names and outlines", "Current file", "Boston Neighborhood Boundaries"),
    ("Parcels 2025 and Property Assessment FY2026", "Only to find the Logan Airport area", "2025 and FY2026",
     "Parcels (2025)|Property Assessment FY2026"),
]

# Curated from reports/findings_log.md (IDs point to the full row there).
TOP_ISSUES = [
    ("F07", "Area values are square feet, even though the data dictionary says acres. We convert to acres for "
            "display."),
    ("F12", "The two canopy assessments measured 2019 a little differently. So we never compute change across "
            "them. Each period uses its own change field."),
    ("F19, F20", "A heat value of 0 means no reading. The Heat Watch drive did not reach the Harbor Islands. These "
                 "hexagons are left out."),
    ("F28, F29", "The social data is old (2008 to 2012). About 2,000 people live in tracts with no homes on the "
                 "land use map, so they cannot be placed on a hexagon."),
    ("F44, F47", "The satellite heat picture is blurry at the shore, where water cools a pixel. Shoreline hexagons "
                 "that look cool from space are called unclear, not cool."),
    ("F50", "Using the heat index instead of air temperature changes the plant list more than any cutoff does."),
    ("F51", "Three downtown and waterfront plant hexagons are hot on the street but not from space. They are "
            "flagged for a field check."),
    ("F52", "The protect list moves more than the plant list when its cutoffs change. Many hexagons lost between "
            "1 and 1.5 points."),
    ("F53", "The plant list does not lean toward lower income areas. It leans toward the waterfront."),
]


def source_table() -> pd.DataFrame:
    rows = []
    for name, use, when, pattern in SOURCES:
        hit = log[log["dataset"].map(lambda name: any(part in name for part in pattern.split("|")))]
        licenses = sorted({lic.split(". Accessed")[0].split(" Data dictionary says: ")[-1] for lic in hit["license"]})
        rows.append({"Source": name, "What we use it for": use, "Data from": when,
                     "Downloaded": ", ".join(sorted(hit["download_date"].astype(str).unique())),
                     "License": dc.cap("; ".join(licenses))})
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def findings() -> pd.DataFrame:
    rows = []
    for line in FINDINGS.read_text(encoding="utf-8").splitlines():
        if re.match(r"^\| F\d+ ", line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            rows.append(cells[:5])
    return pd.DataFrame(rows, columns=["ID", "Step", "What", "Evidence", "How handled"])


st.title("About the data")
st.info("**This is a screening tool, not a final decision.** It points to places worth a closer look. Every "
        "listed hexagon still needs a site visit, local knowledge and community input before any work is planned.",
        icon=":material/info:")
st.markdown(f"{dc.HEX_WORDS} Tiles cut by the shore or the city edge are smaller.")

st.header("Sources")
st.table(source_table(), hide_index=True)
st.caption("Download dates and licenses come from data/DATA_LOG.csv. Two heat products exist for July 2019. "
           "This tool uses only the Heat Watch campaign. The heat hours layer in the priority zone data comes from a "
           "separate model and is never mixed in.")

st.header("How the lists are made")
excl = df["exclusion_reason"].str.split(";").explode().replace("", pd.NA).dropna().value_counts()
excl_words = {"tiny": "less than a tenth of the tile is land", "water": "all water", "airport": "Logan Airport",
              "harbor_islands": "Harbor Islands", "heat_missing": "no heat reading"}
n_in = int(df["in_analysis"].sum())
st.markdown(
    f"**1. Which hexagons are screened.** {n_in} of {len(df)} hexagons are screened. The rest are left out for at "
    "least one of these reasons: " + "; ".join(f"{excl_words.get(k, k)} ({v})" for k, v in excl.items()) + ". "
    "Clipped edge tiles with enough land stay in."
)
st.markdown(
    "**2. Heat.** For each time of day (6 am, 3 pm, 7 pm) we rank the screened hexagons from coolest to hottest. "
    "We average the three ranks and rank that average again. *Hotter than 8 in 10 hexagons* means hotter than 80 "
    "percent of screened hexagons. The main measure is air temperature. The heat index is a test."
)
st.markdown(
    f"**3. Protect list.** Tree cover in 2019 of at least {cut['leafy_canopy_2019_pct']:.1f}% (the leafiest "
    f"{100 * (1 - R.protect_leafy_pctile):.0f} percent) **and** a loss of at least {abs(R.protect_loss_max):g} "
    f"point from 2019 to 2024. Smaller changes are treated as noise. Tier A also lost at least "
    f"{abs(R.protect_prior_loss_max):g} point from 2014 to 2019."
)
st.markdown(
    f"**4. Plant list.** Hotter than {100 * R.plant_heat_min:.0f} percent of screened hexagons **and** tree cover in "
    f"2024 of {cut['low_canopy_2024_pct']:.1f}% or less (the barest {100 * R.plant_canopy_pctile:.0f} percent)."
)
st.markdown(
    f"**5. Satellite check.** Is a plant hexagon still hot from space in 2024 and 2025? Warmer than "
    f"{100 * R.sat_hot_min:.0f} percent of hexagons = still hot (Tier 1). Between {100 * R.sat_mixed_min:.0f} and "
    f"{100 * R.sat_hot_min:.0f} percent = middling (Tier 2). Cooler, but on the shore or a clipped tile = unclear "
    "(Tier 2). Cooler and inland = not confirmed (Tier 3). A hexagon needs at least 3 clear scenes."
)
st.markdown(
    "**6. What never enters a rule.** Income, race, age, priority zones and the heat hours layer are shown for "
    "context only. They never decide who is on a list."
)
st.markdown(
    "**7. How stable the lists are.** We changed one rule at a time and rebuilt the lists. A hexagon is *core* when "
    "it stays on its list in every test but at most one. Otherwise it is *borderline*."
)

st.header("Main data issues")
st.table(pd.DataFrame(TOP_ISSUES, columns=["Findings log", "Issue and how we handled it"]), hide_index=True)
f = findings()
with st.expander(f"Full findings log ({len(f)} rows)"):
    st.dataframe(f, hide_index=True, width="stretch", height=420)

st.header("Licenses and credits")
st.markdown(
    "- City of Boston open data on Analyze Boston: Open Data Commons Public Domain Dedication and License (PDDL).\n"
    "- Tree canopy and Heat Watch hexagon files: no license is listed on the data portal. The data dictionary says "
    "there are no restrictions on use and no warranty (City of Boston and University of Vermont).\n"
    "- Landsat Collection 2: public domain (USGS), read through Microsoft Planetary Computer.\n"
    "- Basemap: CARTO Positron tiles with OpenStreetMap data (no API key).\n"
    "- Built by Darpan Radadiya for the ALY6980 capstone, Fall 2026. Sponsor: Prof. Roy Wada."
)
dc.screening_note()
