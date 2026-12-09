"""Explore: one map, one filter bar and one side panel (plant list, protect list, selected hexagon).

The filters drive everything on the page: the four numbers, the map and both lists.
A map click opens the Selected hexagon tab. A list row click outlines that hexagon on the map.
"""

import re
import sys
from functools import partial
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
hover = dc.hover_for(R)
screened = df["in_analysis"]


def natural(h: str) -> tuple:
    letters, number = re.match(r"([A-Z]+)-(\d+)", h).groups()
    return (len(letters), letters, int(number))


IDS = sorted(df.index, key=natural)
NBS = sorted(df.loc[screened, "neighborhood"].unique())

# ---------------------------------------------------------------- filter state (read before the widgets draw)
dc.init_explore_state()
nb = st.session_state["f_nb"]
tiers = list(st.session_state["f_tiers"] or [])
code = (out["list"] + ":" + out["tier"]).where(out["list"] != "", "")
in_nb = (df["neighborhood"] == nb) if nb != dc.ALL_NB else pd.Series(True, index=df.index)
shown = code.isin(tiers) & in_nb
n_screened = int((screened & in_nb).sum())
n_protect = int((shown & (out["list"] == "protect")).sum())
n_plant = int((shown & (out["list"] == "plant")).sum())
people = df.loc[shown, "svi_pop_n"].fillna(0).sum()
where = "in Boston" if nb == dc.ALL_NB else f"in {nb}"

dc.header("Explore", metrics=[
    ("Hexagons screened", f"{n_screened:,}",
     f"Hexagons {where} with enough land and a July 2019 heat reading. Boston has 682 hexagons in all; "
     f"{int((~screened).sum())} are left out (water, Logan Airport, Harbor Islands or no heat reading)."),
    ("Protect hexagons shown", f"{n_protect:,}",
     "Leafy hexagons that lost tree cover from 2019 to 2024, for the tiers and neighborhood you picked."),
    ("Plant hexagons shown", f"{n_plant:,}",
     "Hot hexagons with little tree cover, for the tiers and neighborhood you picked."),
    ("People in shown hexagons", f"{people:,.0f}",
     "Approximate residents of the listed hexagons shown, from census estimates (2008 to 2012) spread by "
     "residential land. Context only."),
])

# ---------------------------------------------------------------- filter bar (one, shared by the map and the panel)
with st.container(key="pp_filters", horizontal=True, vertical_alignment="bottom", gap="medium"):
    st.selectbox("Neighborhood", [dc.ALL_NB, *NBS], key="f_nb", persist_state="session",
                 help="Show one neighborhood. The map fades the rest, and the numbers and lists count only "
                      "this neighborhood.")
    st.segmented_control("Lists", dc.LIST_OPTIONS, key="f_list", required=True, on_change=dc.on_list_change,
                         persist_state="session", help="Show the plant list, the protect list, or both.")
    st.pills("Tiers", dc.tier_options(st.session_state["f_list"]), selection_mode="multi", key="f_tiers",
             format_func=dc.tier_label, persist_state="session",
             help="Plant 1 = still hot from space, 2 = mixed or unclear at the shore, 3 = not confirmed. "
                  "Protect A = lost at least 1 point in both periods. B = lost at least 1 point from 2019 to 2024, but not also from 2014 to 2019.")
    st.button("Reset", key="f_reset", icon=":material/restart_alt:", on_click=dc.reset_explore,
              help="Back to all neighborhoods, both lists, all tiers and the Lists map layer.")


# ---------------------------------------------------------------- tables
def stability(v: pd.DataFrame) -> list[str]:
    return [dc.stability_words(lbl, k, n) for lbl, k, n in zip(v["stability_label"], v["n_kept"], v["n_scenarios"])]


def plant_table(v: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "Hexagon": v.index,
        "Tier": out.loc[v.index, "tier"].values,
        "Why it is listed": out.loc[v.index, "reason"].values,
        "Neighborhood": v["neighborhood"].values,
        "#": out.loc[v.index, "order"].astype(int).values,
        "Satellite check": v["satellite_status"].map(dc.SAT_STATUS_WORDS).values,
        "Field check": v["field_check"].map({True: "Suggested", False: ""}).values,
        "People (approx.)": v["svi_pop_n"].fillna(0).round(0).astype(int).values,
        "Low income share (%)": (100 * v["svi_lowinc_share"]).round(1).values,
        "Tree cover 2024 (%)": v["canopy_pct_2024"].round(1).values,
        "Stability": stability(v),
        "In priority zone": v["in_priority_zone"].map({True: "Yes", False: "No"}).values,
    })


def protect_table(v: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "Hexagon": v.index,
        "Tier": out.loc[v.index, "tier"].values,
        "Why it is listed": out.loc[v.index, "reason"].values,
        "Neighborhood": v["neighborhood"].values,
        "#": out.loc[v.index, "order"].astype(int).values,
        "Acres lost": v["acres_lost"].round(2).values,
        "Tree cover 2019 (%)": v["canopy_pct_2019_1924"].round(1).values,
        "Change 2019 to 2024 (points)": v["canopy_chg_pts_1924"].round(2).values,
        "Stability": stability(v),
        "In priority zone": v["in_priority_zone"].map({True: "Yes", False: "No"}).values,
        "City-owned land (%)": (100 * v["city_land_share"]).round(1).values,
    })


COLS = {"#": st.column_config.NumberColumn(width="small", help="Order on the list."),
        "Hexagon": st.column_config.TextColumn(pinned=True),
        "Tier": st.column_config.TextColumn(width="small"),
        "Why it is listed": st.column_config.TextColumn(width="large"),
        "Acres lost": st.column_config.NumberColumn(format="%.2f")}


def open_card() -> None:
    st.session_state["panel_tab"] = "Selected hexagon"


def list_panel(name: str, table: pd.DataFrame, rule: str, note: str = "") -> None:
    key = f"{name}_table"
    total = int((out["list"] == name).sum())
    st.html(f'<p class="pp-note"><b>Rule:</b> {rule}</p>' + (f'<p class="pp-note">{note}</p>' if note else ""))
    with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
        if name == "plant":
            st.toggle("Equity lens: sort by low income share", key="plant_lens", persist_state="session",
                      help="Sorts the table by the share of residents with low income, highest first. It never "
                           "changes who is on the list.")
        st.html(f'<p class="pp-note"><b>{len(table)}</b> of {total} shown</p>', width="content")
        st.space("stretch")
        st.download_button("CSV", table.to_csv(index=False).encode("utf-8"), file_name=f"{name}_list.csv",
                           mime="text/csv", key=f"{name}_download", icon=":material/download:",
                           help=f"Download the {name} rows shown here (all columns) as a CSV file.")
    ids = list(table["Hexagon"])
    st.session_state[f"{key}_ids"] = ids
    st.dataframe(table, hide_index=True, width="stretch", height="stretch", key=key,
                 on_select=partial(dc.on_row_select, key), selection_mode="single-row", column_config=COLS,
                 alt=f"{name.capitalize()} list table. Scroll sideways inside the table for more columns.")
    h = st.session_state.get("sel_hex")
    with st.container(key=f"{name}_detail", horizontal=True, vertical_alignment="center", gap="small"):
        if h in ids:
            st.html(f'<p class="pp-note"><b>{h} · {df.at[h, "neighborhood"]}</b> '
                    f'({dc.tier_label(f"{name}:{out.at[h, 'tier']}")}): {out.at[h, "reason"]}</p>')
            st.button("Full card", key=f"{name}_open", icon=":material/arrow_forward:", on_click=open_card,
                      help="Open this hexagon in the Selected hexagon tab.")
        else:
            st.html('<p class="pp-note">Click a row to read its full reason here and outline it on the map.</p>')


# ---------------------------------------------------------------- body: map and panel
with st.container(key="pp_body"):
    map_col, panel_col = st.columns([1.5, 1], gap="medium")

with map_col.container(key="pp_map", gap="small"):
    with st.container(horizontal=True, vertical_alignment="bottom", gap="medium"):
        layer = st.segmented_control(
            "Map layer", dc.LAYERS, key="layer", required=True, persist_state="session",
            help="Lists = the two lists by tier. Tree cover = 2024. Tree cover change = 2019 to 2024, the protect "
                 "list's key input. Heat = July 2019 air temperature. Satellite heat = ground heat in summers 2024 "
                 "and 2025. Low income = context only.")
        with st.container(key="pp_map_switches", gap=None):  # two switches stacked: as tall as the layer bar
            st.toggle("Priority zone outline", key="zone", persist_state="session",
                      help="Outline of the city's Urban Forest Plan priority zones, for comparison. Never a rule "
                           "input.")
            online = dc.street_map_available()
            if not online:
                st.session_state["street_map"] = False
            st.session_state.setdefault("street_map", True)
            st.toggle(dc.STREET_MAP_LABEL, key="street_map", persist_state="session", disabled=not online,
                      help="Streets and place names under the hexagons, from the free CARTO map. Needs internet. "
                           "Off, the map is plain and works offline. "
                           + ("" if online else "No internet right now, so the map is plain."))
    plain = not dc.use_street_map()
    counts = code[screened & in_nb].value_counts().to_dict()
    st.html(dc.legend_lists(tiers, counts) if layer == "Lists" else dc.legend_numeric(layer))
    sel = st.session_state.get("sel_hex")
    fig = dc.map_figure(df, out, hover, layer, tiers=tiers, neighborhood=nb, zone=st.session_state["zone"],
                        selected=sel, plain=plain)
    st.plotly_chart(fig, height="stretch", key="explore_map", on_select=partial(dc.on_map_select, "explore_map"),
                    selection_mode=("points",), config=dc.MAP_CONFIG,
                    alt="Map of Boston hexagons. Use the list tabs for the same information as tables.")
    st.html(dc.map_extras_legend(st.session_state["zone"], nb, plain))

with panel_col.container(key="pp_panel"):
    plant_tab, protect_tab, sel_tab = st.tabs(dc.PANEL_TABS, key="panel_tab", on_change="rerun", height="stretch")

with plant_tab:
    v = df[shown & (out["list"] == "plant")]
    v = v.loc[out.loc[v.index, "order"].sort_values().index]
    if st.session_state.get("plant_lens"):
        v = v.sort_values("svi_lowinc_share", ascending=False, na_position="last")
    note = ("Equity lens on: sorted by low income share, highest first. Income never enters the rule. Places with "
            "no residents sort last." if st.session_state.get("plant_lens") else "")
    list_panel("plant", plant_table(v),
               f"Hotter than {100 * R.plant_heat_min:.0f}% of screened hexagons (July 2019 air temperature) and tree "
               f"cover in 2024 of {cut['low_canopy_2024_pct']:.1f}% or less. Tiers come from the satellite check.",
               note)

with protect_tab:
    v = df[shown & (out["list"] == "protect")]
    v = v.loc[out.loc[v.index, "order"].sort_values().index]
    list_panel("protect", protect_table(v),
               f"Tree cover in 2019 of {cut['leafy_canopy_2019_pct']:.1f}% or more and a loss of at least "
               f"{abs(R.protect_loss_max):g} point from 2019 to 2024. Tier A also lost tree cover from 2014 to 2019.")


# ---------------------------------------------------------------- selected hexagon card
def num(x, fmt: str) -> str:
    return "" if pd.isna(x) else fmt.format(x)


def signed_acres(x) -> str:
    """Net gain (+) or loss (-) in acres. Two decimals when one would round to 0.0."""
    if pd.isna(x):
        return ""
    return f"{x:+.1f} acres" if round(abs(x), 1) > 0 else f"{x:+.2f} acres"


def key_values(r: pd.Series) -> pd.DataFrame:
    rows = [
        ("Tree cover 2014 / 2019 / 2024", " / ".join(num(r[c], "{:.1f}%") for c in
                                                     ["canopy_pct_2014", "canopy_pct_2019_1924", "canopy_pct_2024"])),
        ("Change 2014 to 2019", num(r["canopy_chg_pts_1419"], "{:+.2f} points")),
        ("Change 2019 to 2024", num(r["canopy_chg_pts_1924"], "{:+.2f} points")),
        ("Net tree cover change 2019 to 2024", signed_acres(r["canopy_chg_sqft_1924"] / dc.SQFT_PER_ACRE)),
        ("Air temperature, July 2019, 6 am / 3 pm / 7 pm",
         " / ".join(num(r[c], "{:.1f} F") for c in ["heat_am_temp_f_2019", "heat_pm_temp_f_2019", "heat_ev_temp_f_2019"])),
        ("Heat index, July 2019, 3 pm", num(r["heat_pm_hi_f_2019"], "{:.1f} F")),
        ("Also hot at 3 pm (top fifth)", "Yes" if r["hot_at_3pm"] else "No"),
        ("Paved or built cover 2024", num(r["lc_impervious_pct_2024"], "{:.0f}%")),
        ("Residents (approx.)", num(r["svi_pop_n"], "{:,.0f} people") if r["has_residents"] else "None"),
        ("Low income share", dc.share_pct(r["svi_lowinc_share"], 1)),
        ("People of color share", dc.share_pct(r["svi_poc_share"], 1)),
        ("Older adults (65+) share", dc.share_pct(r["svi_older_share"], 1)),
        ("Children (under 18) share", dc.share_pct(r["children_share_u18"], 1)),
        ("People with a disability share", dc.share_pct(r["svi_disab_share"], 1)),
        ("Urban Forest Plan priority zone", f"{dc.share_pct(r['pz_share'])} inside "
         f"({'counts as inside' if r['in_priority_zone'] else 'counts as outside'})"),
        ("Heat event hours priority layer", "Inside" if r["pz_heat_hours"] else "Outside"),
        ("City-owned land / open space", f"{dc.share_pct(r['city_land_share'], 1)} / {dc.share_pct(r['open_space_share'], 1)}"),
        ("Land area", num(r["land_ac_2024"], "{:.1f} acres")),
        ("Clipped edge tile / water share", f"{'Yes' if r['flag_partial'] else 'No'} / {dc.share_pct(r['water_share_2024'], 1)}"),
    ]
    return pd.DataFrame(rows, columns=["Measure", "Value"])


with sel_tab:
    st.selectbox("Hexagon", IDS, index=None, key="sel_hex", persist_state="session",
                 placeholder="Click a hexagon on the map, click a list row, or pick one here",
                 format_func=lambda x: f"{x} · {df.at[x, 'neighborhood']}",
                 help="Each hexagon has a letter and number ID, such as X-13.")
    h = st.session_state.get("sel_hex")
    with st.container(key="pp_card", height="stretch", gap="small"):
        if not h:
            st.markdown(f"No hexagon selected yet. {dc.HEX_WORDS}")
        else:
            r, o = df.loc[h], out.loc[h]
            exp = dc.explain_hexagon(h, df, out, cut)
            if o["list"]:
                st.markdown(f"**{dc.list_label(o['list'], o['tier'])}.** {o['reason']}")
                extra = [dc.stability_words(r["stability_label"], r["n_kept"], r["n_scenarios"])]
                if r["field_check"]:
                    extra.append("Field check suggested: " + r["field_check_note"])
                st.caption(" ".join(x if x.endswith(".") else x + "." for x in extra if x))
            elif exp["screened"]:
                st.markdown("Not on either list. The checks below show why.")
            else:
                st.markdown(exp["protect"][0])
            if exp["screened"]:
                for name, k in [("Protect list", "protect"), ("Plant list", "plant")]:
                    st.markdown(f"**{name}: {'on the list' if exp[k + '_on'] else 'not on the list'}**\n"
                                + "\n".join(f"- {line}" for line in exp[k]))
                lines = [f"- {label}: {dc.sat_words(r[c])}" for label, c in
                         [("2024 and 2025 together", "lst_rank_recent_a"), ("2024", "lst_rank_2024_a"),
                          ("2025", "lst_rank_2025_a")] if pd.notna(r[c])]
                status = dc.SAT_STATUS_WORDS.get(r["satellite_status"], "") or "Not checked"
                scenes = f" Based on {int(r['n_scenes'])} clear summer scenes." if pd.notna(r["n_scenes"]) else ""
                temp = f" Median ground temperature {r['lst_c_recent']:.1f} C." if pd.notna(r["lst_c_recent"]) else ""
                st.markdown("**Heat from space (Landsat)**\n" + "\n".join(lines)
                            + f"\n- Status: {status}.{scenes}{temp}")
            st.table(key_values(r), hide_index=True)
            st.caption("Income, priority zones and other social data are context only. They never enter a rule.")

dc.footer()
