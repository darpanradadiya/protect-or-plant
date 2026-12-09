"""About: how the lists are made, the rules, sources and dates, data issues and limits. One tab each."""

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


dc.header("About")
excl = df["exclusion_reason"].str.split(";").explode().replace("", pd.NA).dropna().value_counts()
excl_words = {"tiny": "less than a tenth of the tile is land", "water": "all water", "airport": "Logan Airport",
              "harbor_islands": "Harbor Islands", "heat_missing": "no heat reading"}
n_in = int(df["in_analysis"].sum())

with st.container(key="pp_body"):
    with st.container(key="about_box"):
        t_how, t_rules, t_src, t_issues, t_limits = st.tabs(
            ["How it works", "Rules", "Sources and dates", "Data issues", "Limits"], key="about_tab", height="stretch")

with t_how:
    st.markdown(
        f"**What this is.** A screening tool for Boston's trees and heat. It points to places worth a closer look. "
        f"{dc.HEX_WORDS} Tiles cut by the shore or the city edge are smaller.\n\n"
        f"**Two lists.** The *protect list* holds leafy places that recently lost tree cover: keep the trees they "
        f"still have. The *plant list* holds hot places with few trees: candidates for new trees.\n\n"
        f"**Which hexagons are screened.** {n_in} of {len(df)} hexagons. The rest are left out for at least one of "
        "these reasons: " + "; ".join(f"{excl_words.get(k, k)} ({v})" for k, v in excl.items()) + ". Clipped edge "
        "tiles with enough land stay in.\n\n"
        "**Heat.** For each time of day (6 am, 3 pm, 7 pm) the screened hexagons are ranked from coolest to hottest. "
        "The three ranks are averaged and ranked again. *Hotter than 8 in 10 hexagons* means hotter than 80% of "
        "screened hexagons. The main measure is air temperature. The heat index is a test only.\n\n"
        "**Satellite check.** Is a plant hexagon still hot from space in the summers of 2024 and 2025? This sets the "
        "plant tiers. A hexagon needs at least 3 clear summer scenes.\n\n"
        "**How stable the lists are.** One rule at a time was changed and the lists rebuilt. A hexagon is *core* "
        "when it stays on its list in every test but at most one. Otherwise it is *borderline*.\n\n"
        "**Reading the map.** Tier letters and numbers are printed on the hexagons, so color is never the only cue. "
        "Gray hexagons are not screened. Hover for a summary, click for the full card.")
    st.caption(f"Built by {dc.GROUP} ({', '.join(dc.AUTHORS)}) for the ALY6980 capstone, Fall 2026. "
               "Sponsor: Prof. Roy Wada.")

with t_rules:
    st.markdown(
        f"**Protect list.** Tree cover in 2019 of at least {cut['leafy_canopy_2019_pct']:.1f}% (the leafiest "
        f"{100 * (1 - R.protect_leafy_pctile):.0f}% of screened hexagons), and a loss of at least "
        f"{abs(R.protect_loss_max):g} point from 2019 to 2024. Smaller changes are treated as noise.\n"
        f"- Tier A also lost at least {abs(R.protect_prior_loss_max):g} point from 2014 to 2019, so the loss repeats. "
        "Tier A comes first, then the largest loss.\n"
        "- Tier B lost at least 1 point from 2019 to 2024, but not also from 2014 to 2019.\n\n"
        f"**Plant list.** Hotter than {100 * R.plant_heat_min:.0f}% of screened hexagons, and tree cover in 2024 of "
        f"{cut['low_canopy_2024_pct']:.1f}% or less (the barest {100 * R.plant_canopy_pctile:.0f}%).\n"
        f"- Tier 1: still hot from space (warmer than {100 * R.sat_hot_min:.0f}% of hexagons in 2024 and 2025).\n"
        f"- Tier 2: middling ({100 * R.sat_mixed_min:.0f}% to {100 * R.sat_hot_min:.0f}%), or cooler but on the "
        "shore or a clipped tile, where the satellite picture is blurry.\n"
        "- Tier 3: cooler from space and inland, so not confirmed.\n"
        "- Within a tier, places where people live come first, then the hottest and barest.\n\n"
        "**What never enters a rule.** Income, race, age, priority zones and the heat hours layer are shown for "
        "context only. They never decide who is on a list.\n\n"
        "**Field check.** Three plant hexagons (" + ", ".join(sorted(dc.FIELD_CHECK)) + ") are hot on the street "
        "but not from space. They are flagged for a visit. The street versus rooftop explanation is an idea to "
        "test, not a finding.\n\n"
        "Try other cutoffs on the Rules lab page. The official lists do not change there.")

with t_src:
    st.markdown("**Sources and data dates.** Download dates and licenses come from the project data log.")
    st.table(source_table(), hide_index=True)
    st.markdown(
        "Two heat products exist for July 2019. This tool uses only the Heat Watch campaign. The heat hours layer "
        "in the priority zone data comes from a separate model and is never mixed in.\n\n"
        "**Licenses and credits**\n"
        "- City of Boston open data on Analyze Boston: Open Data Commons Public Domain Dedication and License (PDDL).\n"
        "- Tree canopy and Heat Watch hexagon files: no license is listed on the data portal. The data dictionary "
        "says there are no restrictions on use and no warranty (City of Boston and University of Vermont).\n"
        "- Landsat Collection 2: public domain (USGS), read through Microsoft Planetary Computer.\n"
        "- Basemap: CARTO Positron tiles with OpenStreetMap data (no API key).")

with t_issues:
    st.markdown("**Main data issues and how they were handled.** IDs point to rows in the full findings log below.")
    st.table(pd.DataFrame(TOP_ISSUES, columns=["Findings log", "Issue and how it was handled"]), hide_index=True)
    f = dc.findings()
    st.markdown(f"**Full findings log ({len(f)} rows).** Scroll inside the table to read more.")
    st.dataframe(f, hide_index=True, width="stretch", height=360, key="findings_table")

with t_limits:
    st.markdown(
        "**A screening tool, not a final decision.** A listed hexagon is a place to look first. Every place still "
        "needs a site visit, local knowledge and community input before any work is planned.\n\n"
        "- **One summer of street heat.** The street heat comes from one volunteer campaign in July 2019. Other "
        "summers may look different.\n"
        "- **Satellite heat is ground heat.** It measures roofs and pavement, not the air people breathe, and it is "
        "blurry at the shore.\n"
        "- **Old social data.** Residents and income come from census estimates for 2008 to 2012. They are context "
        "only.\n"
        "- **Big tiles.** Each hexagon is 62 acres, so one hot block or one lost grove can be averaged away.\n"
        "- **Rules are choices.** Cutoffs such as 80% and 1 point are judgment calls. The Rules lab shows how the "
        "lists move when they change.\n"
        "- **Equity is not scored.** Lower income places run a little hotter, but most sit below the plant cutoff. "
        "A strict cutoff can skip them, so use the equity lens and the priority zones alongside the lists.")
    st.link_button("Read the code and the full report on GitHub", dc.REPO_URL, icon=":material/code:")

dc.footer()
