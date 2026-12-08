"""Dashboard tests with Streamlit's AppTest. Run from the project folder:  .venv/bin/python -m pytest tests

Every page loads through the app's top navigation, and every widget is used with its result checked:
filters, map layers, the zone outline, tabs, the equity lens, downloads, the How to use dialog, Reset,
the Rules lab sliders and heat measure switch, and the About tabs. Browser checks (screen fit, clicks,
accessibility) live in tests/e2e.
"""

from __future__ import annotations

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
from src import plot_style as ps  # noqa: E402


def app(page: str | None = None) -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=TIMEOUT).run()
    assert not at.exception, [e.value for e in at.exception]
    if page:
        at.switch_page(f"views/{page}.py").run()
        assert not at.exception, [e.value for e in at.exception]
    return at


def metric(at: AppTest, label: str) -> str:
    return next(m.value for m in at.metric if m.label == label)


def num(at: AppTest, label: str) -> int:
    return int(metric(at, label).replace(",", ""))


def table(at: AppTest, i: int):
    """0 = plant list, 1 = protect list on Explore; 0 = added, 1 = dropped on the Rules lab."""
    return at.dataframe[i].value


def traces(at: AppTest) -> list[str]:
    spec = json.loads(at.get("plotly_chart")[0].proto.spec)
    return [t.get("name") for t in spec["data"]]


def html_text(at: AppTest) -> str:
    return " ".join(h.proto.body for h in at.html)


def check(at: AppTest) -> AppTest:
    assert not at.exception, [e.value for e in at.exception]
    return at


# ---------------------------------------------------------------- pages
def test_three_pages():
    assert [p.stem for p in VIEWS] == ["about", "explore", "rules_lab"]


def test_app_reloads_a_stale_dash_common():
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
        assert "Protect or Plant: Boston trees and heat" in html_text(at)
    finally:
        sys.modules["dash_common"] = real


@pytest.mark.parametrize("page", ["explore", "rules_lab", "about"])
def test_page_loads_through_navigation(page: str):
    at = app(page)
    text = html_text(at)
    assert "Protect or Plant: Boston trees and heat" in text
    assert dc.PAGE_HELP[{"explore": "Explore", "rules_lab": "Rules lab", "about": "About"}[page]] in text
    assert "A screening tool, not a final decision" in text, "the footer note is on every page"
    assert text.count("A screening tool, not a final decision") == 1, "the screening note appears once"
    assert [lb.proto.url for lb in at.link_button][-1] == dc.REPO_URL, "Source code link in the footer"


@pytest.mark.parametrize("page", ["explore", "rules_lab"])
def test_every_control_has_a_label_and_a_tooltip(page: str):
    at = app(page)
    widgets = [*at.selectbox, *at.button_group, *at.toggle, *at.button, *at.download_button, *at.slider]
    assert len(widgets) >= 6
    for w in widgets:
        assert w.label.strip(), w
        assert w.help and w.help.strip(), f"{w.label} has no tooltip"


def test_theme_accent_matches_plot_style():
    import tomllib

    config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    accent = config["theme"]["primaryColor"].lower()
    assert accent == ps.UI_ACCENT.lower()
    assert accent not in {c.lower() for c in ps.LIST_COLOR.values()}


def test_list_colors_come_from_plot_style():
    assert dc.TIERS[("plant", "1")][0] == ps.LIST_COLOR["plant_dark"]
    assert dc.TIERS[("plant", "2")][0] == ps.LIST_COLOR["plant_light"]
    assert dc.TIERS[("protect", "A")][0] == ps.LIST_COLOR["protect_dark"]
    assert dc.TIERS[("protect", "B")][0] == ps.LIST_COLOR["protect_light"]
    assert dc.TIER3_EDGE == ps.LIST_COLOR["plant_light"]


# ---------------------------------------------------------------- Explore
def test_explore_key_numbers_and_lists():
    at = app()
    assert num(at, "Hexagons screened") == 553
    assert num(at, "Protect hexagons shown") == 35
    assert num(at, "Plant hexagons shown") == 66
    assert num(at, "People in shown hexagons") > 0
    assert len(table(at, 0)) == 66 and len(table(at, 1)) == 35
    assert [t.label for t in at.tabs][:3] == dc.PANEL_TABS
    assert table(at, 0)["#"].is_monotonic_increasing, "plant list in list order"


def test_neighborhood_filter_changes_numbers_tables_and_map():
    at = app()
    at.selectbox(key="f_nb").set_value("Dorchester").run()
    check(at)
    assert 0 < num(at, "Hexagons screened") < 553
    plant, protect = table(at, 0), table(at, 1)
    assert num(at, "Plant hexagons shown") == len(plant) < 66
    assert num(at, "Protect hexagons shown") == len(protect) < 35
    assert set(plant["Neighborhood"]) <= {"Dorchester"} and set(protect["Neighborhood"]) <= {"Dorchester"}
    assert {"Dimmed", "Chosen neighborhood"} <= set(traces(at))
    assert "Faded: outside Dorchester" in html_text(at)


def test_list_switch_and_tier_pills():
    at = app()
    at.segmented_control(key="f_list").set_value("Protect list").run()
    check(at)
    assert at.pills(key="f_tiers").options == ["Protect A", "Protect B"]
    assert num(at, "Plant hexagons shown") == 0 and len(table(at, 0)) == 0
    at.pills(key="f_tiers").set_value(["protect:A"]).run()
    check(at)
    assert len(table(at, 1)) == 15 and set(table(at, 1)["Tier"]) == {"A"}
    assert num(at, "Protect hexagons shown") == 15
    at.segmented_control(key="f_list").set_value("Plant list").run()
    assert at.pills(key="f_tiers").value == ["plant:1", "plant:2", "plant:3"]
    at.pills(key="f_tiers").set_value(["plant:3"]).run()
    assert len(table(at, 0)) == 3 and num(at, "Protect hexagons shown") == 0


@pytest.mark.parametrize("layer", dc.LAYERS)
def test_every_map_layer(layer: str):
    at = app()
    at.segmented_control(key="layer").set_value(layer).run()
    check(at)
    names = traces(at)
    if layer == "Lists":
        assert "Listed" in names and "Tier labels" in names
        legend = html_text(at)
        for code in dc.TIER_CODES:  # tiers carry text labels, not color only
            assert dc.TIERS[tuple(code.split(":"))][2] in legend
    else:
        assert layer in names
        assert dc.NUMERIC[layer][2] in html_text(at), "the legend names the layer and its unit"


def test_tree_cover_change_layer():
    """The protect list's key input is on the map: brown to green, centered on 0, with a plain legend."""
    at = app()
    at.segmented_control(key="layer").set_value("Tree cover change").run()
    check(at)
    spec = json.loads(at.get("plotly_chart")[0].proto.spec)
    trace = next(t for t in spec["data"] if t.get("name") == "Tree cover change")
    assert (trace["zmin"], trace["zmax"]) == (-4, 4), "centered on no change"
    scale = [c for _, c in trace["colorscale"]]
    assert scale == [c for _, c in dc.colorscale("change")], "the plot_style brown to green colors"
    df = dc.load_hexes()
    screened = df.index[df["in_analysis"]]
    assert len(trace["locations"]) == df.loc[screened, "canopy_chg_pts_1924"].notna().sum()
    assert "brown = lost cover, green = gained" in html_text(at)


def map_style(at: AppTest, i: int = 0):
    return json.loads(at.get("plotly_chart")[i].proto.spec)["layout"]["map"]["style"]


def test_street_map_switch():
    """Street map on: the CARTO style. Off: the app's own plain style, on Explore and in the Rules lab."""
    at = app()
    assert map_style(at) == dc.MAP_STYLE
    at.toggle(key="street_map").set_value(False).run()
    check(at)
    style = map_style(at)
    assert isinstance(style, dict) and style["name"] == "plain"
    assert style["glyphs"].endswith("app/static/glyphs/{fontstack}/{range}.pbf")
    assert style["sources"], "MapLibre rejects a style with no sources, and Plotly drops empty objects"
    assert "Plain map" in html_text(at)
    at.switch_page("views/rules_lab.py").run()
    assert not at.exception
    assert isinstance(map_style(at), dict), "the Rules lab map follows the switch"


def test_offline_uses_plain_map(monkeypatch):
    """No internet: the switch is off and disabled, and every map is plain."""
    monkeypatch.setenv("POP_BASEMAP", "plain")
    at = app()
    sw = at.toggle(key="street_map")
    assert sw.value is False and sw.proto.disabled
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
    """The offline label font parses, holds the tier label characters, and Streamlit serves app/static."""
    pbf = ROOT / "app" / "static" / "glyphs" / "Open Sans Regular" / "0-255.pbf"
    (_, _, stack), = read_pbf(pbf.read_bytes())
    fields = read_pbf(stack)
    assert fields[0][2] == b"Open Sans Regular" and fields[1][2] == b"0-255"
    glyphs = {}
    for f, _, g in fields[2:]:
        d = {k: v for k, _, v in read_pbf(g)}
        glyphs[d[1]] = d
    for ch in "123AB":
        g = glyphs[ord(ch)]
        assert len(g[2]) == (g[3] + 6) * (g[4] + 6), f"bitmap size for {ch}"
    assert (ROOT / "app" / "static" / "sprite" / "plain.json").exists()
    assert "enableStaticServing = true" in (ROOT / ".streamlit" / "config.toml").read_text()


def test_zone_outline_toggle():
    at = app()
    assert "Priority zone" not in traces(at)
    at.toggle(key="zone").set_value(True).run()
    check(at)
    assert "Priority zone" in traces(at)
    assert "Priority zone (comparison only)" in html_text(at)


def test_equity_lens_resorts_but_keeps_members():
    at = app()
    before = table(at, 0)
    at.toggle(key="plant_lens").set_value(True).run()
    check(at)
    after = table(at, 0)
    assert set(before["Hexagon"]) == set(after["Hexagon"])
    assert after["Low income share (%)"].dropna().is_monotonic_decreasing
    assert "Income never enters the rule" in html_text(at)


def test_downloads():
    at = app()
    for key in ("plant_download", "protect_download"):
        at.download_button(key=key).click().run()
        check(at)
    labels = {b.key: b.label for b in at.download_button}
    assert labels == {"plant_download": "CSV", "protect_download": "CSV"}


def test_how_to_use_dialog():
    at = app()
    at.button(key="help_btn").click().run()
    check(at)
    text = " ".join(m.value for m in at.markdown)
    for step in ("Choose what to see", "Click to learn why", "Test the rules"):
        assert step in text


def test_reset_restores_every_filter():
    at = app()
    at.selectbox(key="f_nb").set_value("Dorchester").run()
    at.segmented_control(key="f_list").set_value("Plant list").run()
    at.segmented_control(key="layer").set_value("Heat").run()
    at.toggle(key="zone").set_value(True).run()
    at.toggle(key="plant_lens").set_value(True).run()
    at.selectbox(key="sel_hex").set_value("X-13").run()
    at.button(key="f_reset").click().run()
    check(at)
    assert at.selectbox(key="f_nb").value == dc.ALL_NB
    assert at.segmented_control(key="f_list").value == "Both lists"
    assert at.pills(key="f_tiers").value == dc.TIER_CODES
    assert at.segmented_control(key="layer").value == "Lists"
    assert not at.toggle(key="zone").value and not at.toggle(key="plant_lens").value
    assert at.selectbox(key="sel_hex").value is None
    assert num(at, "Plant hexagons shown") == 66 and num(at, "Protect hexagons shown") == 35


def test_filters_persist_across_pages():
    at = app()
    at.selectbox(key="f_nb").set_value("Dorchester").run()
    at.segmented_control(key="layer").set_value("Tree cover").run()
    n = num(at, "Hexagons screened")
    at.switch_page("views/rules_lab.py").run()
    at.switch_page("views/about.py").run()
    at.switch_page("views/explore.py").run()
    check(at)
    assert at.selectbox(key="f_nb").value == "Dorchester"
    assert at.segmented_control(key="layer").value == "Tree cover"
    assert num(at, "Hexagons screened") == n


def test_selected_hexagon_card():
    at = app()
    assert "No hexagon selected yet" in " ".join(m.value for m in at.markdown)
    at.selectbox(key="sel_hex").set_value("AA-10").run()
    check(at)
    text = " ".join(m.value for m in at.markdown)
    assert "Plant 3: not confirmed from space." in text
    assert any("Field check suggested" in c.value for c in at.caption)
    assert "Selected" in traces(at), "the selected hexagon is outlined on the map"
    values = at.table[0].value
    net = values[values["Measure"] == "Net tree cover change 2019 to 2024"]["Value"].iloc[0]
    at.selectbox(key="sel_hex").set_value("P-28").run()  # top of the protect list
    values = at.table[0].value
    assert values[values["Measure"] == "Net tree cover change 2019 to 2024"]["Value"].iloc[0].startswith("-")
    assert net.endswith("acres")


def test_selected_row_shows_full_reason_under_the_list():
    at = app()
    at.selectbox(key="sel_hex").set_value("X-13").run()
    check(at)
    out, _ = dc.baseline()
    assert out.at["X-13", "reason"] in html_text(at)
    at.button(key="plant_open").click().run()
    assert at.session_state["panel_tab"] == "Selected hexagon"


def test_map_click_and_row_click_callbacks():
    import streamlit as st

    st.session_state["explore_map"] = {"selection": {"points": [{"location": "X-13"}]}}
    dc.on_map_select("explore_map")
    assert st.session_state["sel_hex"] == "X-13" and st.session_state["panel_tab"] == "Selected hexagon"
    st.session_state["plant_table"] = {"selection": {"rows": [1], "columns": []}}
    st.session_state["plant_table_ids"] = ["X-13", "U-3"]
    dc.on_row_select("plant_table")
    assert st.session_state["sel_hex"] == "U-3"
    assert dc.selected_hex({"selection": {"points": [{"customdata": ["hover", "P-28"]}]}}) == "P-28"
    assert dc.selected_hex({"selection": {"points": []}}) is None


# ---------------------------------------------------------------- Rules lab
def test_rules_lab_sliders_measure_and_reset():
    at = app("rules_lab")
    assert metric(at, "Plant list, hexagons") == "66" and metric(at, "Protect list, hexagons") == "35"
    assert metric(at, "Plant list, same as official") == "100%"
    at.slider(key="lab_heat").set_value(90).run()
    check(at)
    assert int(metric(at, "Plant list, hexagons")) < 66
    assert len(table(at, 1)) == 66 - int(metric(at, "Plant list, hexagons")), "dropped table lists the change"
    at.slider(key="lab_canopy").set_value(30).run()
    at.slider(key="lab_heat").set_value(80).run()
    assert int(metric(at, "Plant list, hexagons")) > 66 and len(table(at, 0)) > 0
    at.segmented_control(key="lab_measure").set_value("Heat index").run()
    check(at)
    assert metric(at, "Plant list, same as official") != "100%"
    at.slider(key="lab_loss").set_value(2.0).run()
    at.slider(key="lab_leafy").set_value(80).run()
    at.segmented_control(key="lab_which").set_value("Protect list").run()
    check(at)
    assert int(metric(at, "Protect list, hexagons")) < 35
    assert "Kept on the protect list" in html_text(at)
    at.button(key="lab_reset").click().run()
    check(at)
    assert metric(at, "Plant list, hexagons") == "66" and metric(at, "Protect list, hexagons") == "35"
    assert len(table(at, 0)) == 0 and len(table(at, 1)) == 0


def test_rules_lab_never_changes_the_official_lists():
    at = app("rules_lab")
    at.slider(key="lab_heat").set_value(95).run()
    at.switch_page("views/explore.py").run()
    check(at)
    assert num(at, "Plant hexagons shown") == 66


# ---------------------------------------------------------------- About
def test_about_tabs_sources_and_findings():
    at = app("about")
    assert [t.label for t in at.tabs] == ["How it works", "Rules", "Sources and dates", "Data issues", "Limits"]
    sources = at.table[0].value
    assert len(sources) == 9 and sources["Downloaded"].str.len().gt(0).all()
    n_findings = len(re.findall(r"^\| F\d+ ", (ROOT / "reports" / "findings_log.md").read_text(), flags=re.M))
    assert len(at.dataframe[0].value) == n_findings
    text = " ".join(m.value for m in at.markdown)
    for word in ("553 of 682 hexagons", "Tier 1", "never decide who is on a list", "Two heat products"):
        assert word in text


def test_no_em_dashes_in_app_text():
    for path in [ROOT / "app" / "dash_common.py", *VIEWS]:
        assert "—" not in path.read_text(encoding="utf-8"), path.name


def test_static_base():
    """The plain map's font URL keeps the app's folder: the site root locally, /~/+/ on Streamlit Cloud."""
    sb = dc.static_base
    assert sb("http://localhost:8501/") == "http://localhost:8501/"
    assert sb("http://localhost:8501/rules_lab?x=1") == "http://localhost:8501/"
    assert sb("https://protect-or-plant.streamlit.app/~/+/") == "https://protect-or-plant.streamlit.app/~/+/"
    assert sb("https://protect-or-plant.streamlit.app/~/+/about") == "https://protect-or-plant.streamlit.app/~/+/"
    assert sb("https://protect-or-plant.streamlit.app/") == "https://protect-or-plant.streamlit.app/~/+/"
    assert sb("") == "/" and sb("not a url") == "/"
