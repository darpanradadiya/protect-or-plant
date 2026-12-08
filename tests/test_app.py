"""Dashboard tests with Streamlit's AppTest. Run from the project folder:  .venv/bin/python -m pytest tests

Each page must load without an error, both on its own and through the app's navigation.
The Rules lab test moves a slider and checks that the plant list size changes.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "mpl"))

from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app" / "app.py"
VIEWS = sorted((ROOT / "app" / "views").glob("*.py"))
TIMEOUT = 90


def run_page(path: Path) -> AppTest:
    return AppTest.from_file(str(path), default_timeout=TIMEOUT).run()


def metric(at: AppTest, label: str) -> str:
    return next(m.value for m in at.metric if m.label == label)


def test_all_seven_pages_exist():
    assert [p.stem for p in VIEWS] == ["about", "hexagon_lookup", "map_explorer", "overview", "plant_list",
                                       "protect_list", "rules_lab"]


@pytest.mark.parametrize("page", VIEWS, ids=lambda p: p.stem)
def test_page_loads_without_errors(page: Path):
    at = run_page(page)
    assert not at.exception, [e.value for e in at.exception]
    assert at.title, "every page has a title"


@pytest.mark.parametrize("page", VIEWS, ids=lambda p: p.stem)
def test_page_loads_through_navigation(page: Path):
    at = AppTest.from_file(str(APP), default_timeout=TIMEOUT).run()
    assert not at.exception
    at.switch_page(f"views/{page.name}").run()
    assert not at.exception, [e.value for e in at.exception]


def test_sidebar_links_to_source_code():
    at = AppTest.from_file(str(APP), default_timeout=TIMEOUT).run()
    assert not at.exception
    assert any("[Source code](https://github.com/darpanradadiya/protect-or-plant)" in c.value for c in at.sidebar.caption)


def test_overview_headline_numbers():
    at = run_page(ROOT / "app" / "views" / "overview.py")
    assert metric(at, "Hexagons screened") == "553"
    assert metric(at, "Protect list") == "35"
    assert metric(at, "Plant list") == "66"


def test_rules_lab_slider_changes_list_size():
    at = run_page(ROOT / "app" / "views" / "rules_lab.py")
    assert metric(at, "Plant list") == "66"
    at.slider(key="lab_heat").set_value(90).run()
    assert not at.exception
    assert int(metric(at, "Plant list")) < 66
    at.slider(key="lab_loss").set_value(2.0).run()
    assert int(metric(at, "Protect list")) < 35
    at.button(key="lab_reset").click().run()
    assert metric(at, "Plant list") == "66" and metric(at, "Protect list") == "35"


def test_plant_equity_lens_resorts_but_keeps_members():
    at = run_page(ROOT / "app" / "views" / "plant_list.py")
    before = at.dataframe[0].value
    at.toggle(key="plant_lens").set_value(True).run()
    after = at.dataframe[0].value
    assert set(before["Hexagon"]) == set(after["Hexagon"])
    shares = after["Low income share (%)"].dropna()
    assert shares.is_monotonic_decreasing
    assert any("not part of the rule" in i.value for i in at.info)


def test_lookup_explains_a_listed_hexagon():
    at = run_page(ROOT / "app" / "views" / "hexagon_lookup.py")
    assert at.info  # the default hexagon gets a status box
    at.selectbox(key="lookup_hex").set_value("AA-10").run()
    assert not at.exception
    assert at.subheader[0].value.startswith("AA-10")
    assert any("Plant, Tier 3" in s.value for s in at.info)
    assert any("Field check suggested" in c.value for c in at.caption)


def test_map_explorer_every_layer_and_neighborhood_filter():
    at = run_page(ROOT / "app" / "views" / "map_explorer.py")
    layers = at.selectbox(key="explorer_layer").options
    assert len(layers) == 6
    for layer in layers:
        at.selectbox(key="explorer_layer").set_value(layer).run()
        assert not at.exception, (layer, [e.value for e in at.exception])
    at.multiselect(key="explorer_nbs").set_value(["Dorchester"]).run()
    at.toggle(key="explorer_zone").set_value(True).run()
    assert not at.exception
    assert int(metric(at, "Screened hexagons shown")) < 553


def test_list_filters():
    at = run_page(ROOT / "app" / "views" / "protect_list.py")
    at.multiselect(key="protect_tiers").set_value(["A"]).run()
    assert len(at.dataframe[0].value) == 15
    at = run_page(ROOT / "app" / "views" / "plant_list.py")
    at.toggle(key="plant_res").set_value(True).run()
    shown = at.dataframe[0].value
    assert 0 < len(shown) < 66 and (shown["Residents"] == "Yes").all()


def test_theme_accent_matches_plot_style():
    import sys
    import tomllib

    sys.path.insert(0, str(ROOT))
    from src import plot_style as ps

    config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    accent = config["theme"]["primaryColor"].lower()
    assert accent == ps.UI_ACCENT.lower()
    assert accent not in {c.lower() for c in ps.LIST_COLOR.values()}


def test_lookup_shows_signed_net_change():
    at = run_page(ROOT / "app" / "views" / "hexagon_lookup.py")
    values = at.table[0].value
    row = values[values["Measure"] == "Net tree cover change 2019 to 2024"]["Value"].iloc[0]
    assert row.startswith("+") and row.endswith("acres")  # X-13 gained cover
    at.selectbox(key="lookup_hex").set_value("P-28").run()  # top of the protect list
    values = at.table[0].value
    assert values[values["Measure"] == "Net tree cover change 2019 to 2024"]["Value"].iloc[0].startswith("-")


def test_outlined_groups_get_a_legend_marker_with_their_edge():
    import sys

    sys.path.insert(0, str(ROOT / "app"))
    import dash_common as dc

    df = dc.load_hexes()
    out, _ = dc.baseline()
    fig = dc.new_map(600)
    dc.add_lists(fig, out, dc.hover_text(df, out))
    tier3 = [t for t in fig.data if t.name and t.name.startswith("Plant, Tier 3")]
    proxy = [t for t in tier3 if t.type == "scatter"]
    assert len(proxy) == 1 and proxy[0].marker.line.color == dc.C["plant_light"]
    assert all(not t.showlegend for t in tier3 if t.type == "choroplethmap")
