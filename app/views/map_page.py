"""Map: where to plant new trees and where to save the trees Boston has.

One filter row (Show, neighborhood, Clear filters) with the key numbers, then the map with its legend beside it,
and a side panel with three tabs: Plant trees, Save trees and Area details.
A click on the map or on a list row opens Area details. Every visible word comes from app/labels.py.
"""

import re
import sys
from functools import partial
from html import escape
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

import dash_common as dc  # noqa: E402
import labels as L  # noqa: E402

df = dc.load_hexes()
out, cut = dc.baseline()
R = dc.BASELINE
hover = dc.hover_for(R, st.session_state.get("layer") or L.LAYER_REC)
checked = df["in_analysis"]
code = (out["list"] + ":" + out["tier"]).where(out["list"] != "", "")
reasons = dc.reasons_for(R)
HEAT = round(100 * R.plant_heat_min)
BARE = round(100 * R.plant_canopy_pctile)
LEAFY = round(100 * (1 - R.protect_leafy_pctile))
LOSS = abs(R.protect_loss_max)


def natural(h: str) -> tuple:
    letters, number = re.match(r"([A-Z]+)-(\d+)", h).groups()
    return (len(letters), letters, int(number))


IDS = sorted(df.index, key=lambda h: (df.at[h, "neighborhood"], natural(h)))
NBS = sorted(df.loc[checked, "neighborhood"].unique())

# ---------------------------------------------------------------- filter state (read before the widgets draw)
dc.init_map_state()
dc.maybe_intro()
nb = st.session_state["f_nb"] or L.NB_ALL
codes = dc.shown_codes()
in_nb = (df["neighborhood"] == nb) if nb != L.NB_ALL else pd.Series(True, index=df.index)
shown = code.isin(codes) & in_nb
n_plant = int((shown & (out["list"] == "plant")).sum())
n_protect = int((shown & (out["list"] == "protect")).sum())
people = df.loc[shown, "svi_pop_n"].fillna(0).sum()
counts = code[checked & in_nb].value_counts().to_dict()
left_out = df[~df["in_analysis"]]
reason_counts = (left_out["exclusion_reason"].str.split(";").explode().value_counts()
                 .reindex(["tiny", "harbor_islands", "heat_missing", "airport", "water"]).dropna().astype(int))

dc.header(L.PAGE_MAP)

# ---------------------------------------------------------------- filter row and key numbers
with st.container(key="pp_filters", horizontal=True, vertical_alignment="bottom", gap="medium"):
    st.segmented_control(L.SHOW_LABEL, L.SHOW_OPTIONS, key="f_show", required=True, on_change=dc.on_show_change,
                         persist_state="session", help=L.SHOW_HELP)
    st.selectbox(L.NB_LABEL, [L.NB_ALL, *NBS], key="f_nb", persist_state="session", help=L.NB_HELP)
    st.button(L.CLEAR, key="f_clear", icon=":material/restart_alt:", on_click=dc.clear_filters, help=L.CLEAR_HELP)
    st.space("stretch")
    dc.numbers([(L.M_PLANT, f"{n_plant:,}", L.M_PLANT_HELP), (L.M_PROTECT, f"{n_protect:,}", L.M_PROTECT_HELP),
                (L.M_PEOPLE, f"{people:,.0f}", L.M_PEOPLE_HELP)],
               caption=(L.checked_caption(int((checked & in_nb).sum()), int(in_nb.sum()), nb),
                        L.checked_help(len(left_out), reason_counts.to_dict())))


# ---------------------------------------------------------------- side panel helpers
def list_rows(name: str) -> pd.DataFrame:
    v = df[shown & (out["list"] == name)]
    v = v.loc[out.loc[v.index, "order"].sort_values().index]
    if name == "plant" and st.session_state.get("plant_lens"):
        v = v.sort_values("svi_lowinc_share", ascending=False, na_position="last")
    return v


def table_for(name: str, v: pd.DataFrame) -> pd.DataFrame:
    t = pd.DataFrame({L.COL_NB: v["neighborhood"].values, L.COL_AREA: v.index,
                      L.COL_PRIORITY: [dc.group(code_of).short for code_of in code.loc[v.index]]})
    if name == "plant" and st.session_state.get("plant_lens"):
        t[L.COL_LOWINC] = [None if pd.isna(x) or not o else round(100 * x) for x, o in
                           zip(v["svi_lowinc_share"], out.loc[v.index, "has_residents"])]
    return t


def csv_for(name: str, v: pd.DataFrame) -> bytes:
    """Every detail of the rows shown, with plain column names, for Excel or Google Sheets."""
    o = out.loc[v.index]
    c = L.CSV
    t = pd.DataFrame({
        c["area"]: v.index, c["nb"]: v["neighborhood"].values,
        c["priority"]: [dc.group(x).name for x in code.loc[v.index]],
        c["why"]: reasons.loc[v.index].values, c["order"]: o["order"].astype(int).values,
        c["people"]: v["svi_pop_n"].fillna(0).round(0).astype(int).values,
        c["lowinc"]: (100 * v["svi_lowinc_share"]).round(1).values,
        c["cover19"]: o["canopy_pct_2019_1924"].round(1).values, c["cover24"]: o["canopy_pct_2024"].round(1).values,
        c["change"]: o["canopy_chg_pts_1924"].round(2).values,
    })
    if name == "plant":
        t[c["sat"]] = v["satellite_status"].map(L.SAT_RESULT).values
        t[c["field"]] = o["field_check"].map({True: L.YES, False: ""}).values
    else:
        t[c["acres"]] = o["acres_lost"].round(2).values
    t[c["zone"]] = v["in_priority_zone"].map({True: L.YES, False: L.NO}).values
    t[c["steady"]] = [L.steady_words(k, n) for k, n in zip(v["n_kept"], v["n_scenarios"])]
    t[c["city"]] = (100 * v["city_land_share"]).round(1).values
    return t.to_csv(index=False).encode("utf-8-sig")  # the byte order mark tells Excel the file is UTF-8


def list_panel(name: str) -> None:
    key = f"{name}_table"
    v = list_rows(name)
    total = int((out["list"] == name).sum())
    rule = (L.LIST_RULE["plant"].format(heat=HEAT, bare=BARE, cut=cut["low_canopy_2024_pct"]) if name == "plant"
            else L.LIST_RULE["protect"].format(leafy=LEAFY, cut=cut["leafy_canopy_2019_pct"], loss=LOSS))
    st.html(f'<p class="pp-note">{rule}</p>')
    if name == "plant":
        st.toggle(L.LENS_LABEL, key="plant_lens", persist_state="session", help=L.LENS_HELP)
        if st.session_state.get("plant_lens"):
            st.html(f'<p class="pp-note">{L.LENS_ON}</p>')
    if not len(v):
        st.html(f'<p class="pp-text">{L.EMPTY_LIST}</p>')
    table = table_for(name, v)
    st.session_state[f"{key}_ids"] = list(v.index)
    cols = {L.COL_NB: st.column_config.TextColumn(help=L.COL_HELP[L.COL_NB]),
            L.COL_AREA: st.column_config.TextColumn(help=L.COL_HELP[L.COL_AREA], width="small"),
            L.COL_PRIORITY: st.column_config.TextColumn(help=L.COL_HELP[L.COL_PRIORITY]),
            L.COL_LOWINC: st.column_config.NumberColumn(help=L.COL_HELP[L.COL_LOWINC], format=L.FMT["pct_slider"],
                                                        width="small")}
    st.dataframe(table, hide_index=True, width="stretch", height="stretch", key=key,
                 on_select=partial(dc.on_row_select, key), selection_mode=["single-row", "single-cell"],
                 column_config=cols,
                 alt=L.TABLE_ALT.format(name=L.LIST_NAME[name]))
    with st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"{name}_foot"):
        st.html(f'<p class="pp-note">{L.SHOWN.format(n=len(v), total=total)}. {L.ROW_HINT}</p>')
        st.space("stretch")
        st.download_button(L.DOWNLOAD, csv_for(name, v), file_name=f"{name}_trees_list.csv".replace(
            "protect", "save"), mime="text/csv", key=f"{name}_download", icon=":material/download:",
            help=L.DOWNLOAD_HELP)


def num(x, fmt: str) -> str:
    return L.NO_READING if pd.isna(x) else L.FMT.get(fmt, fmt).format(x)


def facts(h: str) -> list[tuple[str, str]]:
    r, o = df.loc[h], out.loc[h]
    F = L.FACT
    change = r["canopy_chg_pts_1924"]
    change_txt = num(change, "change")
    if pd.notna(change) and o["list"] == "protect":
        change_txt += L.FMT["lost"].format(acres=L.acres_words(o["acres_lost"]))
    rows = [
        (F["cover"], L.FMT["cover"].format(a=num(r["canopy_pct_2019_1924"], "pct"), b=num(r["canopy_pct_2024"], "pct"))),
        (F["change"], change_txt),
    ]
    if r["in_analysis"]:
        rows.append((F["street"], L.cap(L.heat_words(o["heat_rank"]))))
    rows.append((F["temps"], ", ".join(num(r[c], "temp") for c in
                                       ["heat_am_temp_f_2019", "heat_pm_temp_f_2019", "heat_ev_temp_f_2019"])))
    rows.append((F["sat"], L.cap(L.heat_words(o["sat_rank"])) if pd.notna(o["sat_rank"]) else L.NO_READING))
    rows.append((F["people"], L.people_words(r["svi_pop_n"], bool(o["has_residents"])).rstrip(".")))
    if o["has_residents"]:
        rows.append((F["lowinc"], num(100 * r["svi_lowinc_share"], "pct0")))
    rows += [(F["paved"], num(r["lc_impervious_pct_2024"], "pct0")),
             (F["zone"], L.YES if r["in_priority_zone"] else L.NO),
             (F["size"], num(r["land_ac_2024"], "acres"))]
    if o["list"]:
        rows.append((F["steady"], L.steady_words(r["n_kept"], r["n_scenarios"])))
    return rows


def facts_html(rows: list[tuple[str, str]]) -> str:
    body = "".join(f'<tr><th scope="row">{escape(k)}</th><td>{escape(v)}</td></tr>' for k, v in rows)
    return (f'<table class="pp-facts"><thead><tr><th scope="col">{L.FACT_COLS[0]}</th>'
            f'<th scope="col">{L.FACT_COLS[1]}</th></tr></thead><tbody>{body}</tbody></table>')


def details(h: str) -> None:
    r, o = df.loc[h], out.loc[h]
    parts = [f'<p class="pp-card-head">{escape(r["neighborhood"])} <span class="pp-id">{h}</span></p>']
    if o["list"]:
        c = code.loc[h]
        g = dc.group(c)
        parts.append(f'<p class="pp-badge">{dc.group_swatch(c)}{g.name}</p>')
        parts.append(f'<p class="pp-sec">{L.WHY}</p><p class="pp-text">{escape(reasons.loc[h])}</p>')
        nxt = g.next_step
        if o["field_check"]:
            nxt += " " + L.FIELD_CHECK_LINE + r["field_check_note"]
        parts.append(f'<p class="pp-sec">{L.NEXT}</p><p class="pp-text">{escape(nxt)}</p>')
    elif r["in_analysis"]:
        parts.append(f'<p class="pp-badge">{dc.swatch("#ffffff", "#c8c8c8")}{L.NOT_LISTED}</p>')
        checks = L.not_listed_checks(
            o["heat_rank"], R.plant_heat_min, o["canopy_pct_2024"], BARE, cut["low_canopy_2024_pct"],
            o["canopy_pct_2019_1924"], LEAFY, cut["leafy_canopy_2019_pct"], o["canopy_chg_pts_1924"], LOSS,
            ok=dc.rule_checks(o, R, cut))
        for lst in ("plant", "protect"):
            items = "".join(f"<li>{escape(x)}</li>" for x in checks[lst])
            parts.append(f'<p class="pp-sec">{L.CHECKS_TITLE[lst]}</p><ul class="pp-checks">{items}</ul>')
        parts.append(f'<p class="pp-sec">{L.NEXT}</p><p class="pp-text">{L.NOT_LISTED_NEXT}</p>')
    else:
        parts.append(f'<p class="pp-badge">{dc.swatch(dc.ps.EXCLUDED)}{L.LEFT_OUT_NAME}</p>'
                     f'<p class="pp-text">{L.left_out_sentence(dc.left_out_reasons(r))}</p>')
    parts.append(f'<p class="pp-sec">{L.FACTS}</p>' + facts_html(facts(h)))
    parts.append(f'<p class="pp-note">{L.CONTEXT_NOTE}</p>')
    st.html("".join(parts))


# ---------------------------------------------------------------- body: map with its legend, and the side panel
with st.container(key="pp_body"):
    map_col, panel_col = st.columns([1.62, 1], gap="medium")

with map_col.container(key="pp_map", gap="small"):
    with st.container(key="pp_maprow", horizontal=True, vertical_alignment="bottom", gap="medium"):
        layer = st.selectbox(L.LAYER_LABEL, L.LAYERS, key="layer", persist_state="session", help=L.LAYER_HELP)
        plain = dc.basemap_control()
        st.toggle(L.ZONE_LABEL, key="zone", persist_state="session", help=L.ZONE_HELP)
    rec = layer == L.LAYER_REC
    with st.container(key="pp_mapwrap", horizontal=True, gap="small"):
        with st.container(key="pp_legend", gap="small"):
            st.html(dc.legend_css(codes))
            st.pills(L.LEGEND_LABEL, dc.GROUPS, key="f_pri", selection_mode="single", on_change=dc.on_pri_change,
                     format_func=lambda c: dc.legend_label(c, counts), persist_state="session", help=L.LEGEND_HELP)
            st.html(dc.legend_meaning(st.session_state.get("f_pri")))
            if not rec:
                st.html(dc.legend_numeric(layer, len(codes) < len(dc.GROUPS)))
            st.html(dc.map_extras(st.session_state["zone"], nb, plain, rec))
        with st.container(key="pp_mapbox"):
            fig = dc.map_figure(df, out, hover, layer, codes=codes, neighborhood=nb, zone=st.session_state["zone"],
                                selected=st.session_state.get("sel_hex"), plain=plain)
            st.plotly_chart(fig, height="stretch", key="area_map", on_select=partial(dc.on_map_select, "area_map"),
                            selection_mode=("points",), config=dc.MAP_CONFIG, alt=L.MAP_ALT)

with panel_col.container(key="pp_panel"):
    labels = dc.tab_labels(n_plant, n_protect)
    st.session_state["panel_tab"] = labels[dc.tab_role(st.session_state.get("panel_tab"))]
    plant_tab, protect_tab, details_tab = st.tabs(list(labels.values()), key="panel_tab", on_change="rerun",
                                                  height="stretch")

with plant_tab:
    list_panel("plant")
with protect_tab:
    list_panel("protect")
with details_tab:
    st.selectbox(L.FIND_LABEL, IDS, index=None, key="sel_hex", persist_state="session",
                 placeholder=L.FIND_PLACEHOLDER, help=L.FIND_HELP,
                 format_func=lambda x: f"{df.at[x, 'neighborhood']} · {x}")
    with st.container(key="pp_card", height="stretch", gap="small"):
        h = st.session_state.get("sel_hex")
        if h:
            details(h)
        else:
            st.html(f'<p class="pp-text">{L.NO_AREA}</p><p class="pp-note">{L.AREA_WORDS}</p>')

dc.footer()
