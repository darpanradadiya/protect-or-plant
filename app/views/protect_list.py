"""Protect list: leafy hexagons that recently lost tree cover."""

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
p = df[out["list"] == "protect"].copy()
p["order"] = out.loc[p.index, "order"].astype(int)
p = p.sort_values("order")

st.title("Protect list")
st.markdown(
    f"**Leafy hexagons that recently lost tree cover.** A hexagon is on this list when its tree cover in 2019 was "
    f"at least {cut['leafy_canopy_2019_pct']:.1f}% (the leafiest {100 * (1 - R.protect_leafy_pctile):.0f} percent "
    f"of screened hexagons) and it lost at least {abs(R.protect_loss_max):g} point of tree cover from 2019 to 2024. "
    f"**Tier A** hexagons also lost at least {abs(R.protect_prior_loss_max):g} point from 2014 to 2019, so the loss "
    "repeats. They come first. Within a tier, the biggest loss comes first."
)

f1, f2, f3 = st.columns([1, 1, 2])
tiers = f1.multiselect("Tier", ["A", "B"], default=["A", "B"], key="protect_tiers")
stab = f2.multiselect("Stability", ["core", "borderline"], default=["core", "borderline"], key="protect_stab",
                      help="Core = stays on the list in all of our rule tests but at most one.")
nbs = f3.multiselect("Neighborhoods", sorted(p["neighborhood"].unique()), key="protect_nbs",
                     placeholder="All neighborhoods")
v = p[p["tier"].isin(tiers) & p["stability_label"].isin(stab)]
if nbs:
    v = v[v["neighborhood"].isin(nbs)]

table = pd.DataFrame({
    "#": v["order"],
    "Hexagon": v.index,
    "Tier": v["tier"],
    "Neighborhood": v["neighborhood"],
    "Why it is listed": v["reason"],
    "Stability": [dc.stability_words(lbl, k, n) for lbl, k, n in zip(v["stability_label"], v["n_kept"],
                                                                        v["n_scenarios"])],
    "Acres lost": v["acres_lost"].round(2),
    "Tree cover 2019 (%)": v["canopy_pct_2019_1924"].round(1),
    "Change 2019-2024 (points)": v["canopy_chg_pts_1924"].round(2),
    "Heat in July 2019": [dc.cap(dc.heat_words(x)).replace(" in July 2019", "") for x in v["heat_rank_air_a"]],
    "In priority zone": v["in_priority_zone"].map({True: "Yes", False: "No"}),
    "City-owned land (%)": (100 * v["city_land_share"]).round(1),
})
st.markdown(f"Showing **{len(table)}** of {len(p)} protect hexagons.")
st.dataframe(table, hide_index=True, width="stretch", height=min(66 * len(table) + 40, 720), row_height=66,
             column_config={"Why it is listed": st.column_config.TextColumn(width="large"),
                            "Acres lost": st.column_config.NumberColumn(format="%.2f"),
                            "#": st.column_config.NumberColumn(width="small"),
                            "Hexagon": st.column_config.TextColumn(pinned=True)})
st.download_button("Download this table (CSV)", table.to_csv(index=False).encode("utf-8"),
                   file_name="protect_list.csv", mime="text/csv", key="protect_download")

with st.expander("How stable is this list?"):
    st.markdown(
        "We changed one rule at a time (the leafy cutoff and the loss cutoff, each up and down) and checked which "
        "hexagons stay. **The protect list moves more than the plant list** when its cutoffs change, because many "
        "hexagons lost between 1 and 1.5 points. "
        f"{(p['stability_label'] == 'core').sum()} of {len(p)} are core (kept in at least 3 of 4 tests). "
        f"The {(p['stability_label'] == 'borderline').sum()} borderline hexagons sit close to both cutoffs. "
        "Try the cutoffs yourself on the Rules lab page."
    )

st.subheader("Where they are")
show = out.copy()
show.loc[~show.index.isin(v.index), ["list", "tier", "reason"]] = ""
dc.lists_map(df, show, height=520, key="protect_map")
dc.screening_note()
