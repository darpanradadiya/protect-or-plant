"""Overview: headline numbers, three story points and a map of both lists."""

import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

import dash_common as dc  # noqa: E402

HARBOR = ["South Boston", "South Boston Waterfront", "Charlestown", "East Boston"]

df = dc.load_hexes()
out, cut = dc.baseline()
a = df[df["in_analysis"]]
protect = a[out.loc[a.index, "list"] == "protect"]
plant = a[out.loc[a.index, "list"] == "plant"]

st.title("Protect or Plant")
st.markdown("#### Where should Boston protect the trees it has, and where should it plant more?")
st.markdown(
    f"{dc.HEX_WORDS} {len(a)} of them have enough data to screen. Each screened hexagon is checked for two things. "
    "**Protect:** leafy places that lost trees from 2019 to 2024. **Plant:** hot places with few trees. "
    "Every listed hexagon comes with a one-sentence reason."
)

c = st.columns(5)
c[0].metric("Hexagons screened", f"{len(a)}",
            help=f"Of {len(df)}. The rest are tiny slivers, Logan Airport, the Harbor Islands, mostly water, "
                 "or have no 2019 heat data.")
c[1].metric("Protect list", f"{len(protect)}", help="Leafy hexagons that lost tree cover from 2019 to 2024.")
c[2].metric("Plant list", f"{len(plant)}", help="Hot hexagons with few trees.")
residents = protect["svi_pop_n"].fillna(0).sum() + plant["svi_pop_n"].fillna(0).sum()
c[3].metric("Residents in listed hexagons", f"{residents:,.0f}",
            help="People living in protect or plant hexagons, spread by residential land area.")
c[4].metric("Plant list inside the priority zone", f"{plant['in_priority_zone'].mean():.0%}",
            help=f"Share of plant hexagons at least half inside the Urban Forest Plan priority zone. "
                 f"For all screened hexagons it is {a['in_priority_zone'].mean():.0%}.")

st.subheader("Three things the data shows")
s = st.columns(3)

# 1. income, canopy and heat (hexagons with residents)
res = a[a["svi_lowinc_share"].notna()].copy()
res["q"] = pd.qcut(res["svi_lowinc_share"], 5, labels=False)
lo, hi = res[res["q"] == 0], res[res["q"] == 4]
with s[0].container(border=True):
    st.markdown("**Lower income areas have less canopy and more heat**")
    st.markdown(
        f"Split the hexagons with residents into five groups by low income share. In the group with the lowest "
        f"share, the typical hexagon has {lo['canopy_pct_2024'].median():.0f}% tree cover and is "
        f"{dc.heat_words(lo['heat_rank_air_a'].median())}. In the group with the highest share, it has "
        f"{hi['canopy_pct_2024'].median():.0f}% tree cover and is {dc.heat_words(hi['heat_rank_air_a'].median())}."
    )

# 2. heat around the harbor
hot = a[a["heat_rank_air_a"] >= dc.BASELINE.plant_heat_min]
with s[1].container(border=True):
    st.markdown("**Heat clusters around the harbor**")
    st.markdown(
        f"{hot['neighborhood'].isin(HARBOR).sum()} of the {len(hot)} hottest hexagons, and "
        f"{plant['neighborhood'].isin(HARBOR).sum()} of the {len(plant)} plant hexagons, sit in four harbor "
        "neighborhoods: South Boston, the South Boston Waterfront, Charlestown and East Boston."
    )

# 3. outside the priority zone
outside = plant[~plant["in_priority_zone"]]
with s[2].container(border=True):
    st.markdown("**Many hot, bare places sit outside the city's priority zones**")
    st.markdown(
        f"{len(outside)} of the {len(plant)} plant hexagons are less than half inside the Urban Forest Plan "
        f"priority zone. Most are on the waterfront: {outside['neighborhood'].value_counts().head(3).index[0]}, "
        f"{outside['neighborhood'].value_counts().head(3).index[1]} and "
        f"{outside['neighborhood'].value_counts().head(3).index[2]} lead. These are new places to look."
    )

st.subheader("Both lists")
st.markdown("Green = protect. Red and orange = plant. Darker colors are the first tier. Plant Tier 3 hexagons are "
            "white with an orange edge. The Map explorer page can also show the priority zone outline.")
dc.lists_map(df, out, height=640, key="overview_map")
dc.tier_legend_note()
st.markdown("Use the menu on the left to explore the map, read each list, test the rules or look up one hexagon.")
dc.screening_note()
