"""Dashboard tests with Streamlit's AppTest. Run from the project folder:  .venv/bin/python -m pytest tests

Every page loads through the app's top navigation, and every widget is used with its result checked:
Show, the neighborhood, the legend, Clear filters, the map coloring, the background map, the priority zones,
the list tabs, the low income sort, downloads, Area details, the Start here guide, the What if? sliders and the
How it works tabs. Every visible word comes from app/labels.py (tests/test_labels.py checks the words).
Browser checks (screen fit, clicks, accessibility, first-visit tasks) live in tests/e2e.
"""

from __future__ import annotations

import ast
import json
import os
import re
import sys
import tempfile
from pathlib import Path

import pytest

os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "mpl"))
os.environ.setdefault("POP_BASEMAP", "street")  # skip the internet check; the plain map has its own tests

from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app" / "app.py"
VIEWS = sorted((ROOT / "app" / "views").glob("*.py"))
TIMEOUT = 90
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))

import dash_common as dc  # noqa: E402
import labels as L  # noqa: E402
from src import plot_style as ps  # noqa: E402

PAGES = {"map": "views/map_page.py", "what_if": "views/what_if.py", "how": "views/how_it_works.py"}
COUNTS = {"plant:1": 47, "plant:2": 16, "plant:3": 3, "protect:A": 15, "protect:B": 20}


def app(page: str | None = None) -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=TIMEOUT).run()
    assert not at.exception, [e.value for e in at.exception]
    if page and page != "map":
        at.switch_page(PAGES[page]).run()
        assert not at.exception, [e.value for e in at.exception]
    return at


def metric(at: AppTest, label: str) -> str:
    return next(m.value for m in at.metric if m.label == label)


def num(at: AppTest, label: str) -> int:
    return int(metric(at, label).replace(",", ""))


def table(at: AppTest, i: int):
    """0 = Plant trees list, 1 = Save trees list on the Map page."""
    return at.dataframe[i].value


def spec(at: AppTest, i: int = 0) -> dict:
    return json.loads(at.get("plotly_chart")[i].proto.spec)


def traces(at: AppTest, i: int = 0) -> list[str]:
    return [t.get("name") for t in spec(at, i)["data"]]


def html_text(at: AppTest) -> str:
    return " ".join(h.proto.body for h in at.html)


def plain(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def check(at: AppTest) -> AppTest:
    assert not at.exception, [e.value for e in at.exception]
    return at


def tab_labels(at: AppTest) -> list[str]:
    return [t.label for t in at.tabs]


# ---------------------------------------------------------------- pages
def test_three_pages():
    assert [p.stem for p in VIEWS] == ["how_it_works", "map_page", "what_if"]
    src = APP.read_text(encoding="utf-8")
    for name in ("L.PAGE_MAP", "L.PAGE_WHATIF", "L.PAGE_HOW"):
        assert f"title={name}" in src
    assert (L.PAGE_MAP, L.PAGE_WHATIF, L.PAGE_HOW) == ("Map", "What if?", "How it works")
    assert 'url_path="what-if"' in src and 'url_path="how-it-works"' in src


def test_app_reloads_a_stale_module():
    """After the Step 8 push, Streamlit Cloud ran the new app.py with an old dash_common still in memory
    (AttributeError: no inject_css). app.py must reload a copy that is older than the file."""
    import types

    real = sys.modules["dash_common"]
    stale = types.ModuleType("dash_common")
    stale.__file__ = real.__file__
    sys.modules["dash_common"] = stale
    try:
        at = AppTest.from_file(str(APP), default_timeout=TIMEOUT).run()
        assert not at.exception, [e.value for e in at.exception]
        assert hasattr(sys.modules["dash_common"], "inject_css")
        assert L.HEADER[L.PAGE_MAP][0] in html_text(at)
    finally:
        sys.modules["dash_common"] = real


@pytest.mark.parametrize("page", list(PAGES))
def test_page_loads_through_navigation(page: str):
    at = app(page)
    text = html_text(at)
    name = {"map": L.PAGE_MAP, "what_if": L.PAGE_WHATIF, "how": L.PAGE_HOW}[page]
    title, sub = L.HEADER[name]
    assert title in text and sub in text, "a plain title and one line on what to do"
    assert f"{L.APP_NAME} · {L.APP_TAGLINE}" in text
    assert text.count(L.FOOTER) == 1, "the look-first note appears once, in the footer"
    assert [lb.proto.url for lb in at.link_button][-1] == dc.REPO_URL, "Source code link in the footer"
    assert any(b.key == "help_btn" and b.label == L.START for b in at.button), "Start here on every page"


@pytest.mark.parametrize("page", ["map", "what_if"])
def test_every_control_has_a_label_and_a_tooltip(page: str):
    at = app(page)
    widgets = [*at.selectbox, *at.button_group, *at.toggle, *at.button, *at.download_button, *at.slider]
    assert len(widgets) >= 6
    for w in widgets:
        if getattr(w, "key", None) == "intro_go":
            continue
        assert w.label.strip(), w
        assert w.help and w.help.strip(), f"{w.label} has no tooltip"


def test_theme_accent_matches_plot_style():
    import tomllib

    config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    accent = config["theme"]["primaryColor"].lower()
    assert accent == ps.UI_ACCENT.lower()
    assert accent not in {c.lower() for c in ps.LIST_COLOR.values()}


def test_group_colors_come_from_plot_style():
    G = dc.GROUP_STYLE
    assert G["plant:1"][0] == ps.LIST_COLOR["plant_dark"] and G["plant:2"][0] == ps.LIST_COLOR["plant_light"]
    assert G["plant:3"][1] == ps.LIST_COLOR["plant_light"], "check on site: white fill, orange edge"
    assert G["protect:A"][0] == ps.LIST_COLOR["protect_dark"] and G["protect:B"][0] == ps.LIST_COLOR["protect_light"]
    assert G["protect:A"][1] == G["protect:B"][1] == ps.INK, "save areas carry a dark edge, a cue beyond color"
    assert len({(f, e) for f, e, _ in G.values()}) == 5, "fill and edge tell all five groups apart"


# ---------------------------------------------------------------- Map: numbers, lists, filters
def test_key_numbers_and_lists():
    at = app()
    assert num(at, L.M_PLANT) == 66 and num(at, L.M_PROTECT) == 35 and num(at, L.M_PEOPLE) > 0
    cap = next(c for c in at.caption if c.value.startswith("553 of 682"))
    assert cap.value == "553 of 682 areas checked"
    assert "We left out 129 areas" in cap.help and "Logan Airport (34)" in cap.help
    assert tab_labels(at)[:3] == ["Plant trees (66)", "Save trees (35)", "Area details"]
    plant, save = table(at, 0), table(at, 1)
    assert list(plant.columns) == [L.COL_NB, L.COL_AREA, L.COL_PRIORITY]
    assert len(plant) == 66 and len(save) == 35
    assert set(plant[L.COL_PRIORITY]) == {"Top priority", "Likely", "Check on site"}
    assert set(save[L.COL_PRIORITY]) == {"Top priority", "Watch"}
    out, _ = dc.baseline()
    order = out[out["list"] == "plant"].sort_values("order").index
    assert list(plant[L.COL_AREA]) == list(order), "most urgent first, as the scoring orders them"


def test_legend_names_and_counts():
    at = app()
    pills = at.button_group(key="f_pri")
    assert pills.options == [f"{dc.group(c).name} ({COUNTS[c]})" for c in dc.GROUPS]
    names = set(traces(at))
    for c in dc.GROUPS:
        assert dc.group(c).name in names, "each map group is named in plain words"


def test_legend_click_filters_and_moves_show():
    at = app()
    at.button_group(key="f_pri").set_value("plant:1").run()
    check(at)
    assert at.segmented_control(key="f_show").value == L.LIST_SHORT["plant"]
    assert num(at, L.M_PLANT) == 47 and num(at, L.M_PROTECT) == 0
    assert set(table(at, 0)[L.COL_PRIORITY]) == {"Top priority"} and len(table(at, 0)) == 47
    g = dc.group("plant:1")
    assert g.meaning in html_text(at) and L.LEGEND_ON in html_text(at)
    at.button_group(key="f_pri").set_value("protect:B").run()
    check(at)
    assert at.segmented_control(key="f_show").value == L.LIST_SHORT["protect"]
    assert num(at, L.M_PROTECT) == 20 and tab_labels(at)[1] == "Save trees (20)"
    assert at.session_state["panel_tab"] == "Save trees (20)", "the panel opens the chosen list"
    assert dc.group("protect:B").meaning in html_text(at)
    at.button_group(key="f_pri").set_value(None).run()  # a second click on the same item shows every group
    check(at)
    assert at.segmented_control(key="f_show").value == L.SHOW_BOTH
    assert num(at, L.M_PLANT) == 66 and num(at, L.M_PROTECT) == 35


def test_show_switch_clears_the_legend_pick():
    at = app()
    at.button_group(key="f_pri").set_value("plant:3").run()
    at.segmented_control(key="f_show").set_value(L.LIST_SHORT["protect"]).run()
    check(at)
    assert at.button_group(key="f_pri").value is None
    assert num(at, L.M_PLANT) == 0 and num(at, L.M_PROTECT) == 35
    assert tab_labels(at)[0] == "Plant trees (0)" and L.EMPTY_LIST in html_text(at)
    at.segmented_control(key="f_show").set_value(L.SHOW_BOTH).run()
    assert num(at, L.M_PLANT) == 66 and num(at, L.M_PROTECT) == 35


def test_neighborhood_filter_changes_numbers_tables_and_map():
    at = app()
    at.selectbox(key="f_nb").set_value("Dorchester").run()
    check(at)
    cap = next(c.value for c in at.caption if " areas checked" in c.value)
    assert cap.endswith("in Dorchester")
    plant, save = table(at, 0), table(at, 1)
    assert num(at, L.M_PLANT) == len(plant) < 66 and num(at, L.M_PROTECT) == len(save) < 35
    assert set(plant[L.COL_NB]) <= {"Dorchester"} and set(save[L.COL_NB]) <= {"Dorchester"}
    assert {"Dimmed", "Chosen neighborhood"} <= set(traces(at))
    assert L.MAP_FADED.format(nb="Dorchester") in html_text(at)


@pytest.mark.parametrize("layer", L.LAYERS)
def test_every_map_layer(layer: str):
    at = app()
    at.selectbox(key="layer").set_value(layer).run()
    check(at)
    names = traces(at)
    if layer == L.LAYER_REC:
        assert {dc.group(c).name for c in dc.GROUPS} <= set(names)
    else:
        assert layer in names
        assert L.LAYER_LEGEND[layer][0] in html_text(at), "the legend names the measure in plain words"
    assert at.button_group(key="f_pri").options, "the five priority names stay in the legend"


def test_no_letter_or_number_codes_on_the_map():
    for basemap in (L.BASEMAP_STREETS, L.BASEMAP_PLAIN):
        at = app()
        at.button_group(key="basemap").set_value(basemap).run()
        check(at)
        for t in spec(at)["data"]:
            if "text" in (t.get("mode") or ""):
                assert t["name"] == "Neighborhood names", t["name"]
                nbs = set(dc.load_hexes()["neighborhood"])
                assert set(t["text"]) <= nbs | set(dc.label_points("neighborhoods").index)
        assert "Tier labels" not in traces(at)


def test_tree_cover_change_layer():
    """Brown to green, centered on 0, with a plain legend."""
    at = app()
    layer = "Trees gained or lost (2019 to 2024)"
    at.selectbox(key="layer").set_value(layer).run()
    check(at)
    trace = next(t for t in spec(at)["data"] if t.get("name") == layer)
    assert (trace["zmin"], trace["zmax"]) == (-4, 4), "centered on no change"
    assert [c for _, c in trace["colorscale"]] == [c for _, c in dc.colorscale("change")]
    df = dc.load_hexes()
    checked = df.index[df["in_analysis"]]
    assert len(trace["locations"]) == df.loc[checked, "canopy_chg_pts_1924"].notna().sum()
    assert "Brown lost trees, green gained trees" in html_text(at)


def map_style(at: AppTest, i: int = 0):
    return spec(at, i)["layout"]["map"]["style"]


def test_background_map_switch():
    """Streets: the CARTO style. Plain: the app's own style with neighborhood names, on both map pages."""
    at = app()
    assert map_style(at) == dc.MAP_STYLE
    assert at.button_group(key="basemap").options == [L.BASEMAP_STREETS, L.BASEMAP_PLAIN]
    at.button_group(key="basemap").set_value(L.BASEMAP_PLAIN).run()
    check(at)
    style = map_style(at)
    assert isinstance(style, dict) and style["name"] == "plain"
    assert style["glyphs"].endswith("app/static/glyphs/{range}.pbf?font={fontstack}")
    assert style["sources"], "MapLibre rejects a style with no sources, and Plotly drops empty objects"
    assert "Neighborhood names" in traces(at)
    assert L.MAP_PLAIN in html_text(at)
    at.switch_page(PAGES["what_if"]).run()
    check(at)
    assert isinstance(map_style(at), dict), "the What if? map follows the switch"


def test_offline_uses_plain_map(monkeypatch):
    """No internet: the background map is Plain and cannot be changed, and every map is plain."""
    monkeypatch.setenv("POP_BASEMAP", "plain")
    at = app()
    sw = at.button_group(key="basemap")
    assert sw.value == L.BASEMAP_PLAIN and sw.proto.disabled
    assert isinstance(map_style(at), dict)
    assert "No internet" in sw.help


def read_pbf(buf: bytes) -> list[tuple[int, int, bytes]]:
    """Minimal protocol buffer reader: (field, wire type, value) for one message level."""
    out, i = [], 0

    def varint():
        nonlocal i
        n = shift = 0
        while True:
            b = buf[i]
            i += 1
            n |= (b & 0x7F) << shift
            shift += 7
            if not b & 0x80:
                return n
    while i < len(buf):
        key = varint()
        f, wt = key >> 3, key & 7
        if wt == 0:
            out.append((f, 0, varint()))
        else:
            n = varint()
            out.append((f, 2, buf[i:i + n]))
            i += n
    return out


def test_plain_map_files():
    """The offline label font parses, holds every letter of the neighborhood names, and app/static is served."""
    pbf = ROOT / "app" / "static" / "glyphs" / "0-255.pbf"
    (_, _, stack), = read_pbf(pbf.read_bytes())
    fields = read_pbf(stack)
    assert fields[0][2] == b"Open Sans Regular" and fields[1][2] == b"0-255"
    glyphs = {}
    for f, _, g in fields[2:]:
        d = {k: v for k, _, v in read_pbf(g)}
        glyphs[d[1]] = d
    for ch in sorted(set("".join(dc.label_points("neighborhoods").index)) - {" "}):
        g = glyphs[ord(ch)]
        assert len(g[2]) == (g[3] + 6) * (g[4] + 6), f"bitmap size for {ch}"
    assert (ROOT / "app" / "static" / "sprite" / "plain.json").exists()
    assert "enableStaticServing = true" in (ROOT / ".streamlit" / "config.toml").read_text()


def test_zone_outline_toggle():
    at = app()
    assert "Priority zone" not in traces(at)
    assert at.toggle(key="zone").label == L.ZONE_LABEL
    at.toggle(key="zone").set_value(True).run()
    check(at)
    assert "Priority zone" in traces(at) and L.MAP_ZONE in html_text(at)


def test_low_income_sort_keeps_members():
    at = app()
    before = table(at, 0)
    assert at.toggle(key="plant_lens").label == L.LENS_LABEL
    at.toggle(key="plant_lens").set_value(True).run()
    check(at)
    after = table(at, 0)
    assert set(before[L.COL_AREA]) == set(after[L.COL_AREA])
    assert after[L.COL_LOWINC].dropna().is_monotonic_decreasing
    assert L.LENS_ON in html_text(at)


def test_downloads():
    at = app()
    for key in ("plant_download", "protect_download"):
        at.download_button(key=key).click().run()
        check(at)
    assert {b.key: b.label for b in at.download_button} == {"plant_download": L.DOWNLOAD,
                                                            "protect_download": L.DOWNLOAD}


def test_start_here_opens_on_the_first_visit_and_again_on_request():
    at = app()
    text = html_text(at)
    for title, _ in L.INTRO_STEPS:
        assert title in text, "the guide opens on the first visit"
    at.selectbox(key="f_nb").set_value("Roxbury").run()
    assert L.INTRO_STEPS[0][0] not in html_text(at), "once per visit"
    at.button(key="help_btn").click().run()
    check(at)
    assert L.INTRO_STEPS[2][0] in html_text(at) and any(b.key == "intro_go" for b in at.button)


def test_clear_filters_restores_everything():
    at = app()
    at.selectbox(key="f_nb").set_value("Dorchester").run()
    at.button_group(key="f_pri").set_value("plant:2").run()
    at.selectbox(key="layer").set_value("Street heat (July 2019)").run()
    at.toggle(key="zone").set_value(True).run()
    at.toggle(key="plant_lens").set_value(True).run()
    at.selectbox(key="sel_hex").set_value("X-13").run()
    at.button(key="f_clear").click().run()
    check(at)
    assert at.button(key="f_clear").label == L.CLEAR
    assert at.selectbox(key="f_nb").value == L.NB_ALL
    assert at.segmented_control(key="f_show").value == L.SHOW_BOTH
    assert at.button_group(key="f_pri").value is None
    assert at.selectbox(key="layer").value == L.LAYER_REC
    assert not at.toggle(key="zone").value and not at.toggle(key="plant_lens").value
    assert at.selectbox(key="sel_hex").value is None
    assert num(at, L.M_PLANT) == 66 and num(at, L.M_PROTECT) == 35


def test_filters_persist_across_pages():
    at = app()
    at.selectbox(key="f_nb").set_value("Dorchester").run()
    at.selectbox(key="layer").set_value("Tree cover today (2024)").run()
    n = num(at, L.M_PLANT)
    at.switch_page(PAGES["what_if"]).run()
    at.switch_page(PAGES["how"]).run()
    at.switch_page(PAGES["map"]).run()
    check(at)
    assert at.selectbox(key="f_nb").value == "Dorchester"
    assert at.selectbox(key="layer").value == "Tree cover today (2024)"
    assert num(at, L.M_PLANT) == n


# ---------------------------------------------------------------- Area details
def details_text(at: AppTest) -> str:
    return plain(html_text(at))


def test_area_details_for_a_plant_area():
    at = app()
    assert L.NO_AREA in details_text(at)
    at.selectbox(key="sel_hex").set_value("X-13").run()
    check(at)
    text = details_text(at)
    out, _ = dc.baseline()
    assert dc.group(f"plant:{out.at['X-13', 'tier']}").name in text
    assert "This area was hotter than 9 in 10 Boston areas in July 2019." in text
    assert "Satellite images from 2024 and 2025 show it is still hot." in text
    assert re.search(r"About [\d,]+ people live here\.", text)
    assert L.WHY.upper() in text.upper() and L.NEXT in text and L.FACT["street"] in text
    assert "Selected" in traces(at), "the picked area is outlined on the map"


def test_area_details_for_field_check_and_save_areas():
    at = app()
    at.selectbox(key="sel_hex").set_value("AA-10").run()
    text = details_text(at)
    assert dc.group("plant:3").name in text and L.FIELD_CHECK_LINE.strip() in text
    at.selectbox(key="sel_hex").set_value("P-28").run()  # top of the save list
    text = details_text(at)
    assert dc.group("protect:A").name in text and "a loss of" in text and "of trees lost" in text


def test_area_details_for_unlisted_and_left_out_areas():
    df = dc.load_hexes()
    out, _ = dc.baseline()
    unlisted = next(h for h in df.index[df["in_analysis"]] if not out.at[h, "list"])
    left_out = df.index[df["exclusion_reason"].str.contains("airport")][0]
    at = app()
    at.selectbox(key="sel_hex").set_value(unlisted).run()
    text = details_text(at)
    assert L.NOT_LISTED in text and L.CHECKS_TITLE["plant"] in text and L.CHECKS_TITLE["protect"] in text
    assert text.count("Yes.") + text.count("No.") >= 4
    at.selectbox(key="sel_hex").set_value(left_out).run()
    assert "This area was left out, because it is mostly Logan Airport" in details_text(at)


def test_reasons_are_full_short_sentences():
    """Every listed area gets full plain sentences, each under 16 words, that agree with the scoring."""
    from src.readability import words

    df = dc.load_hexes()
    out, _ = dc.baseline()
    reasons = dc.reasons_for(dc.BASELINE)
    listed = out.index[out["list"] != ""]
    assert len(listed) == 101
    for h in listed:
        r = reasons[h]
        assert r and r.endswith("."), h
        for s in re.split(r"(?<=\.)\s+", r):
            assert len(s.split()) <= 15, (h, s)
        assert not re.search(r"\b(tier|rank|percentile|hexagon)\b", r, re.I), h
        if out.at[h, "list"] == "plant":
            assert L.heat_words(out.at[h, "heat_rank"]) in r
        else:
            assert "fell from" in r and f"{df.at[h, 'canopy_pct_2024']:.1f}%" in r
        assert words(r)


def test_map_click_and_row_click_callbacks():
    import streamlit as st

    st.session_state["area_map"] = {"selection": {"points": [{"location": "X-13"}]}}
    dc.on_map_select("area_map")
    assert st.session_state["sel_hex"] == "X-13" and st.session_state["panel_tab"] == "details"
    st.session_state["plant_table"] = {"selection": {"rows": [1], "columns": [], "cells": []}}
    st.session_state["plant_table_ids"] = ["X-13", "U-3"]
    dc.on_row_select("plant_table")
    assert st.session_state["sel_hex"] == "U-3"
    st.session_state["plant_table"] = {"selection": {"rows": [], "columns": [], "cells": [[0, "Area"]]}}
    dc.on_row_select("plant_table")
    assert st.session_state["sel_hex"] == "X-13", "a click on any cell opens that row's area"
    assert dc.selected_hex({"selection": {"points": [{"customdata": ["hover", "P-28"]}]}}) == "P-28"
    assert dc.selected_hex({"selection": {"points": []}}) is None


def test_hover_text_is_plain():
    hover = dc.hover_for(dc.BASELINE)
    df = dc.load_hexes()
    out, _ = dc.baseline()
    for h, text in hover.items():
        assert f"<b>{df.at[h, 'neighborhood']}" in text, "the neighborhood leads"
        assert not re.search(r"\b(tier|rank|percentile|hexagon|Plant [123]|Protect [AB])\b", text, re.I), h
        if out.at[h, "list"]:
            assert dc.group(f"{out.at[h, 'list']}:{out.at[h, 'tier']}").name in text


# ---------------------------------------------------------------- What if?
def test_what_if_sliders_measure_and_reset():
    at = app("what_if")
    assert metric(at, L.W_M_PLANT) == "66" and metric(at, L.W_M_PROTECT) == "35"
    assert metric(at, L.W_M_OVERLAP) == "100%"
    assert html_text(at).count(L.W_NONE) == 2
    at.slider(key="w_heat").set_value(90).run()
    check(at)
    n = int(metric(at, L.W_M_PLANT))
    assert n < 66
    text = html_text(at)
    assert L.W_LEAVE_HEAD.format(n=L.areas(66 - n)) in text
    assert "It no longer counts as hot." in text and L.W_HEAT_LIVE.format(v=90) in text
    at.slider(key="w_bare").set_value(30).run()
    at.slider(key="w_heat").set_value(80).run()
    check(at)
    assert int(metric(at, L.W_M_PLANT)) > 66 and "It now counts as having few trees" in html_text(at)
    at.segmented_control(key="w_measure").set_value(L.W_MEASURES[1]).run()
    check(at)
    assert metric(at, L.W_M_OVERLAP) != "100%"
    at.slider(key="w_loss").set_value(2.0).run()
    at.slider(key="w_leafy").set_value(20).run()
    at.segmented_control(key="w_which").set_value(L.LIST_SHORT["protect"]).run()
    check(at)
    assert int(metric(at, L.W_M_PROTECT)) < 35
    assert "Stays on the list" in html_text(at) and "Losing trees means a loss of 2.0 points or more" in html_text(at)
    at.button(key="w_reset").click().run()
    check(at)
    assert metric(at, L.W_M_PLANT) == "66" and metric(at, L.W_M_PROTECT) == "35"
    assert html_text(at).count(L.W_NONE) == 2


def test_what_if_defaults_are_the_main_rules():
    """The sliders start exactly on src/rules.py, so the What if? lists start equal to the main lists."""
    B = dc.BASELINE
    assert round(1 - round(100 * (1 - B.protect_leafy_pctile)) / 100, 2) == B.protect_leafy_pctile
    assert round(100 * B.plant_heat_min) / 100 == B.plant_heat_min
    assert round(100 * B.plant_canopy_pctile) / 100 == B.plant_canopy_pctile


def test_what_if_never_changes_the_main_lists():
    at = app("what_if")
    at.slider(key="w_heat").set_value(95).run()
    at.switch_page(PAGES["map"]).run()
    check(at)
    assert num(at, L.M_PLANT) == 66


# ---------------------------------------------------------------- How it works
def test_how_it_works_tabs_sources_and_glossary():
    at = app("how")
    assert tab_labels(at) == L.HOW_TABS
    text = plain(html_text(at))
    assert "We checked 553 of the 682 areas. We left out 129:" in text
    for name, *_ in L.HOW_SOURCES:
        assert name in text
    assert len(re.findall(r"20\d\d-\d\d-\d\d", text)) >= 9, "download dates come from the data log"
    for word, _ in L.GLOSSARY:
        assert word in text
    assert L.POINTS_WORDS in text and dc.FINDINGS_URL in html_text(at)
    assert 'role="img"' in html_text(at) or "alt=" in html_text(at), "pictures carry a text name"


# ---------------------------------------------------------------- code rules
def test_no_em_dashes_in_app_text():
    for path in [ROOT / "app" / "dash_common.py", ROOT / "app" / "labels.py", *VIEWS]:
        assert "—" not in path.read_text(encoding="utf-8"), path.name


def test_views_take_their_words_from_labels():
    """No sentence is typed into a page file: visible words live in app/labels.py."""
    for path in VIEWS:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        docs = {id(n.body[0].value) for n in ast.walk(tree)
                if isinstance(n, (ast.Module, ast.FunctionDef)) and n.body and isinstance(n.body[0], ast.Expr)}
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
                text = re.sub(r"<[^>]*>|\{[^}]*\}|&\w+;", " ", node.value)
                english = [t for t in text.split() if re.fullmatch(r"[A-Za-z][a-z]+[.,:;?]?", t)]
                assert len(english) < 3, f"{path.name}: {node.value!r}"


def test_static_base():
    """The plain map's font URL keeps the app's folder: the site root locally, /~/+/ on Streamlit Cloud."""
    sb = dc.static_base
    assert sb("http://localhost:8501/") == "http://localhost:8501/"
    assert sb("http://localhost:8501/what-if?x=1") == "http://localhost:8501/"
    assert sb("https://protect-or-plant.streamlit.app/~/+/") == "https://protect-or-plant.streamlit.app/~/+/"
    assert sb("https://protect-or-plant.streamlit.app/~/+/how-it-works") == \
        "https://protect-or-plant.streamlit.app/~/+/"
    assert sb("https://protect-or-plant.streamlit.app/") == "https://protect-or-plant.streamlit.app/~/+/"
    assert sb("") == "/" and sb("not a url") == "/"
