"""Plant list: hot hexagons with few trees, with the satellite check and an equity lens."""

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
R = dc.BASELINE
a = df[df["in_analysis"]]
p = df[out["list"] == "plant"].copy()
p["order"] = out.loc[p.index, "order"].astype(int)
p = p.sort_values("order")

st.title("Plant list")
st.markdown(
    f"**Hot hexagons with few trees.** A hexagon is on this list when it was hotter than "
    f"{100 * R.plant_heat_min:.0f} percent of screened hexagons in July 2019 (air temperature, averaged over 6 am, "
    f"3 pm and 7 pm) and its tree cover in 2024 was {cut['low_canopy_2024_pct']:.1f}% or less (the barest "
    f"{100 * R.plant_canopy_pctile:.0f} percent). **Tiers come from satellite data:** Tier 1 is still hot in 2024 "
    "and 2025, Tier 2 is middling or unclear at the shoreline, Tier 3 is not confirmed. Within a tier, places "
    "where people live come first, then the hottest and barest."
)

f1, f2, f3, f4 = st.columns([1, 1.3, 2, 1.3])
tiers = f1.multiselect("Tier", ["1", "2", "3"], default=["1", "2", "3"], key="plant_tiers")
sat = f2.multiselect("Satellite check", list(dc.SAT_STATUS_WORDS)[:4], default=list(dc.SAT_STATUS_WORDS)[:4],
                     format_func=dc.SAT_STATUS_WORDS.get, key="plant_sat")
nbs = f3.multiselect("Neighborhoods", sorted(p["neighborhood"].unique()), key="plant_nbs",
                     placeholder="All neighborhoods")
residents_only = f4.toggle("Only places with residents", key="plant_res")

lens = st.toggle("Equity lens: sort by low income share", key="plant_lens",
                 help="Re-sorts the table. It does not change who is on the list.")
waterfront = p["neighborhood"].isin(HARBOR).sum()
if lens:
    st.info(
        "**Equity is not part of the rule.** The lens only changes the order of this table, highest low income "
        f"share first. The base plant list leans toward the waterfront: {waterfront} of {len(p)} plant hexagons "
        "are in South Boston, the South Boston Waterfront, Charlestown and East Boston. The typical plant hexagon "
        f"has a low income share of {dc.share_pct(p['svi_lowinc_share'].median(), 1)}, against "
        f"{dc.share_pct(a['svi_lowinc_share'].median(), 1)} for all screened hexagons. "
        f"{(~p['has_residents']).sum()} plant hexagons have no residents and sort last.",
        icon=":material/balance:")

v = p[p["tier"].isin(tiers) & p["satellite_status"].isin(sat)]
if nbs:
    v = v[v["neighborhood"].isin(nbs)]
if residents_only:
    v = v[v["has_residents"]]
if lens:
    v = v.sort_values("svi_lowinc_share", ascending=False, na_position="last")

table = pd.DataFrame({
    "#": v["order"],
    "Hexagon": v.index,
    "Tier": v["tier"],
    "Neighborhood": v["neighborhood"],
    "Why it is listed": v["reason"],
    "Satellite check": v["satellite_status"].map(dc.SAT_STATUS_WORDS),
    "Residents": v["has_residents"].map({True: "Yes", False: "No"}),
    "People (approx.)": v["svi_pop_n"].fillna(0).round(0).astype(int),
    "Low income share (%)": (100 * v["svi_lowinc_share"]).round(1),
    "Field check": v["field_check"].map({True: "Suggested", False: ""}),
    "Stability": [dc.stability_words(lbl, k, n) for lbl, k, n in zip(v["stability_label"], v["n_kept"],
                                                                        v["n_scenarios"])],
    "Tree cover 2024 (%)": v["canopy_pct_2024"].round(1),
    "In priority zone": v["in_priority_zone"].map({True: "Yes", False: "No"}),
})
st.markdown(f"Showing **{len(table)}** of {len(p)} plant hexagons"
            + (", sorted by low income share." if lens else ", in list order."))
st.dataframe(table, hide_index=True, width="stretch", height=min(66 * len(table) + 40, 720), row_height=66,
             column_config={"Why it is listed": st.column_config.TextColumn(width="large"),
                            "#": st.column_config.NumberColumn(width="small"),
                            "Hexagon": st.column_config.TextColumn(pinned=True)})
st.download_button("Download this table (CSV)", table.to_csv(index=False).encode("utf-8"),
                   file_name="plant_list.csv", mime="text/csv", key="plant_download")

with st.expander("Why three hexagons need a field check"):
    fc = p[p["field_check"]]
    st.markdown(
        f"{', '.join(f'{h} ({n})' for h, n in zip(fc.index, fc['neighborhood']))} were hot in July 2019, but the "
        "satellite does not confirm it, and they are not on the shoreline.")
    st.markdown(next(iter(dc.FIELD_CHECK.values())))

with st.expander("How stable is this list?"):
    st.markdown(
        "We changed one rule at a time (the heat cutoff and the tree cover cutoff, each up and down, the heat "
        "measure, and the ranking method) and checked which hexagons stay. "
        f"{(p['stability_label'] == 'core').sum()} of {len(p)} plant hexagons are core (kept in at least 5 of 6 "
        "tests). Try the cutoffs yourself on the Rules lab page.")

st.subheader("Where they are")
show = out.copy()
show.loc[~show.index.isin(v.index), ["list", "tier", "reason"]] = ""
dc.lists_map(df, show, height=520, key="plant_map")
dc.screening_note()
