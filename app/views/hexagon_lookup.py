"""Hexagon lookup: pick a hexagon or click the map, then read its card."""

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


def natural(h: str) -> tuple:
    letters, number = re.match(r"([A-Z]+)-(\d+)", h).groups()
    return (len(letters), letters, int(number))


IDS = sorted(df.index, key=natural)
st.session_state.setdefault("lookup_hex", "X-13")
st.session_state.setdefault("lookup_last_click", None)

st.title("Hexagon lookup")
st.markdown(f"{dc.HEX_WORDS} Pick one from the list or click it on the map.")

left, right = st.columns([1.15, 1], gap="large")
with right:
    hover = dc.hover_text(df, out)
    fig = dc.new_map(560, width=430, legend=False)
    dc.add_excluded(fig, df, hover)
    other = df.index[df["in_analysis"] & (out["list"] == "")]
    dc.add_category(fig, other, "#ffffff", "Other screened hexagons", hover, line_color="#c8c8c8", line_width=0.5,
                    opacity=0.35)
    dc.add_lists(fig, out, hover)
    dc.add_outlines(fig)
    current = st.session_state["lookup_hex"]
    dc.add_category(fig, [current], "rgba(0,0,0,0)", f"Selected: {current}", hover, line_color="#000000",
                    line_width=3.5, opacity=1)
    event = dc.show_map(fig, key="lookup_map", select=True)
    clicked = dc.selected_hex(event)
    if clicked and clicked != st.session_state["lookup_last_click"] and clicked in df.index:
        st.session_state["lookup_last_click"] = clicked
        st.session_state["lookup_hex"] = clicked
        st.rerun()
    st.caption("Click a hexagon to open its card. Scroll to zoom. Dark green = protect Tier A, light green = Tier B. "
               "Red = plant Tier 1, orange = Tier 2, white with an orange edge = Tier 3. Black edge = selected.")

with left:
    h = st.selectbox("Hexagon", IDS, key="lookup_hex", format_func=lambda x: f"{x} · {df.at[x, 'neighborhood']}")
    r, o = df.loc[h], out.loc[h]
    exp = dc.explain_hexagon(h, df, out, cut)

    st.subheader(f"{h} · {r['neighborhood']}")
    if o["list"]:
        # Neutral box: green or red would read as a list color.
        st.info(f"**{dc.list_label(o['list'], o['tier'])}.** {o['reason']}", icon=":material/check_circle:")
        extra = [dc.stability_words(r["stability_label"], r["n_kept"], r["n_scenarios"])]
        if r["field_check"]:
            extra.append("Field check suggested: " + r["field_check_note"])
        st.caption(" ".join(x + "." if not x.endswith(".") else x for x in extra if x))
    elif exp["screened"]:
        st.info("Not on either list. The checks below show why.", icon=":material/info:")
    else:
        st.warning(exp["protect"][0], icon=":material/block:")

    if exp["screened"]:
        c1, c2 = st.columns(2)
        for col, name, key in [(c1, "Protect list", "protect"), (c2, "Plant list", "plant")]:
            with col.container(border=True):
                st.markdown(f"**{name}: {'on the list' if exp[key + '_on'] else 'not on the list'}**")
                st.markdown("\n".join(f"- {line}" for line in exp[key]))

        with st.container(border=True):
            st.markdown("**Heat from space (Landsat satellite)**")
            lines = []
            for label, col in [("2024 and 2025 together", "lst_rank_recent_a"), ("2024", "lst_rank_2024_a"),
                               ("2025", "lst_rank_2025_a")]:
                if pd.notna(r[col]):
                    lines.append(f"- {label}: {dc.sat_words(r[col])}")
            status = dc.SAT_STATUS_WORDS.get(r["satellite_status"], "")
            lines.append(f"- Status: **{status}**. Based on {int(r['n_scenes'])} clear summer scenes. "
                         f"Median surface temperature {r['lst_c_recent']:.1f} C.")
            st.markdown("\n".join(lines))

    def row(label: str, value) -> dict:
        return {"Measure": label, "Value": value}

    def num(x, fmt: str) -> str:
        return "" if pd.isna(x) else fmt.format(x)

    def signed_acres(x) -> str:
        """Net gain (+) or loss (-) in acres. Two decimals when one would round to 0.0."""
        if pd.isna(x):
            return ""
        return f"{x:+.1f} acres" if round(abs(x), 1) > 0 else f"{x:+.2f} acres"

    values = pd.DataFrame([
        row("Tree cover 2014", num(r["canopy_pct_2014"], "{:.1f}%")),
        row("Tree cover 2019", num(r["canopy_pct_2019_1924"], "{:.1f}%")),
        row("Tree cover 2024", num(r["canopy_pct_2024"], "{:.1f}%")),
        row("Change 2014 to 2019", num(r["canopy_chg_pts_1419"], "{:+.2f} points")),
        row("Change 2019 to 2024", num(r["canopy_chg_pts_1924"], "{:+.2f} points")),
        row("Net tree cover change 2019 to 2024", signed_acres(r["canopy_chg_sqft_1924"] / dc.SQFT_PER_ACRE)),
        row("Air temperature, July 2019, 6 am / 3 pm / 7 pm",
            " / ".join(num(r[c], "{:.1f} F") for c in ["heat_am_temp_f_2019", "heat_pm_temp_f_2019",
                                                         "heat_ev_temp_f_2019"])),
        row("Heat index, July 2019, 3 pm", num(r["heat_pm_hi_f_2019"], "{:.1f} F")),
        row("Also hot at 3 pm (top fifth)", "Yes" if r["hot_at_3pm"] else "No"),
        row("Paved or built cover 2024", num(r["lc_impervious_pct_2024"], "{:.0f}%")),
        row("Residents (approx.)", num(r["svi_pop_n"], "{:,.0f}") if r["has_residents"] else "None"),
        row("Low income share", dc.share_pct(r["svi_lowinc_share"], 1)),
        row("People of color share", dc.share_pct(r["svi_poc_share"], 1)),
        row("Older adults (65+) share", dc.share_pct(r["svi_older_share"], 1)),
        row("Children (under 18) share", dc.share_pct(r["children_share_u18"], 1)),
        row("People with a disability share", dc.share_pct(r["svi_disab_share"], 1)),
    ])
    context = pd.DataFrame([
        row("Urban Forest Plan priority zone", f"{dc.share_pct(r['pz_share'])} inside "
            f"({'counts as inside' if r['in_priority_zone'] else 'counts as outside'})"),
        row("Heat event hours priority layer", "Inside" if r["pz_heat_hours"] else "Outside"),
        row("City-owned land", dc.share_pct(r["city_land_share"], 1)),
        row("Open space", dc.share_pct(r["open_space_share"], 1)),
        row("Land area", num(r["land_ac_2024"], "{:.1f} acres")),
        row("Clipped edge tile", "Yes" if r["flag_partial"] else "No"),
        row("Water share", dc.share_pct(r["water_share_2024"], 1)),
    ])
    t1, t2 = st.tabs(["Key values", "Context"])
    t1.table(values, hide_index=True)
    t2.table(context, hide_index=True)
    t2.caption("Priority zones, income and other social data are context only. They never enter a rule.")
dc.screening_note()
