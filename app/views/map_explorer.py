"""Map explorer: one layer at a time, neighborhood filter, priority zone outline."""

import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

import numpy as np  # noqa: E402
import streamlit as st  # noqa: E402

import dash_common as dc  # noqa: E402

df = dc.load_hexes()
out, cut = dc.baseline()

LAYERS = {
    "Tree cover 2024": "Share of land under tree canopy in 2024.",
    "Tree cover change 2019 to 2024": "Change in tree cover, in percentage points. Brown = loss, green = gain.",
    "Heat in July 2019": "From the July 2019 Heat Watch campaign: volunteers drove sensors through the city at "
                         "6 am, 3 pm and 7 pm. 100 = hotter than every other hexagon (air temperature).",
    "Heat from space 2024-2025": "Ground surface heat from six clear summer Landsat satellite scenes in 2024 and 2025.",
    "Low income share": "Share of residents with low income (Climate Ready Boston, 2008 to 2012 census data). "
                        "Context only. It is never part of a rule.",
    "Protect and plant lists": "The two lists with the baseline rules.",
}

st.title("Map explorer")
c1, c2, c3 = st.columns([2, 3, 1.4])
layer = c1.selectbox("Layer", list(LAYERS), key="explorer_layer")
names = sorted(df.loc[df["in_analysis"], "neighborhood"].unique())
picked = c2.multiselect("Neighborhoods", names, key="explorer_nbs", placeholder="All neighborhoods")
zone = c3.toggle("Priority zone outline", key="explorer_zone",
                 help="The Urban Forest Plan priority zone. Comparison only, never a rule input.")
st.caption(LAYERS[layer])

view = df[df["neighborhood"].isin(picked)] if picked else df
hover = dc.hover_text(view, out.loc[view.index])
center, zoom = dc.fit_view(view.index, 660, legend_px=40) if picked else (None, None)
fig = dc.new_map(660, center=center, zoom=zoom, legend_px=40)
dc.add_excluded(fig, view, hover)
ia = view["in_analysis"]
if layer == "Tree cover 2024":
    dc.add_numeric(fig, view, view["canopy_pct_2024"], "canopy", "Tree cover<br>2024", hover, 0, 70, "%")
elif layer == "Tree cover change 2019 to 2024":
    v = float(np.nanquantile(df.loc[df["in_analysis"], "canopy_chg_pts_1924"].abs(), 0.98))
    dc.add_numeric(fig, view, view["canopy_chg_pts_1924"], "change", "Change<br>(points)", hover, -v, v)
elif layer == "Heat in July 2019":
    dc.add_numeric(fig, view, 100 * view["heat_rank_air_a"], "heat", "Hotter than<br>% of hexagons", hover, 0, 100)
elif layer == "Heat from space 2024-2025":
    dc.add_numeric(fig, view, 100 * view["lst_rank_recent_a"], "heat", "Warmer than<br>% of hexagons", hover, 0, 100)
elif layer == "Low income share":
    dc.add_numeric(fig, view, 100 * view["svi_lowinc_share"], "equity", "Low income<br>share", hover, 0,
                   float(np.ceil(100 * df["svi_lowinc_share"].quantile(0.98) / 10) * 10), "%")
else:
    o = out.loc[view.index]
    other = view.index[ia & (o["list"] == "")]
    dc.add_category(fig, other, "#ffffff", "Other screened hexagons", hover, line_color="#c8c8c8", line_width=0.5,
                    opacity=0.35)
    dc.add_lists(fig, o, hover)
dc.add_outlines(fig, neighborhoods=True, zone=zone)
dc.show_map(fig, key="explorer_map")
dc.tier_legend_note()

a = view[ia]
o = out.loc[a.index]
m = st.columns(4)
m[0].metric("Screened hexagons shown", f"{len(a)}")
m[1].metric("Median tree cover 2024", dc.pct(a["canopy_pct_2024"].median()))
m[2].metric("On the protect list", f"{(o['list'] == 'protect').sum()}")
m[3].metric("On the plant list", f"{(o['list'] == 'plant').sum()}")
dc.screening_note()
