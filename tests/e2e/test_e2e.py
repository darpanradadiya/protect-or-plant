"""Browser tests at five screen sizes: screen fit, every control, map and row clicks, console errors, speed.

Run:  .venv/bin/python -m pytest tests/e2e
"""

from __future__ import annotations

import csv
import time

import pytest

from tests.e2e.helpers import (KNOWN_NOISE, SHOTS, SIZES, active_tab, centroid, centroid_click, check_fit, metric,
                               project, settle, traces, wait_for)
from tests.e2e.server import app_server

pytestmark = pytest.mark.e2e
REPO_URL = "https://github.com/darpanradadiya/protect-or-plant"
LAYERS = ["Lists", "Tree cover", "Tree cover change", "Heat", "Satellite heat", "Low income"]
ABOUT_TABS = ["Rules", "Sources and dates", "Data issues", "Limits", "How it works"]


def names(page) -> list[str]:
    return [t["name"] for t in traces(page)]


def press(page, scope: str, label: str) -> None:
    """Click an option of a segmented control (a radio) or a pill or button (a button)."""
    box = page.locator(scope)
    radio = box.get_by_role("radio", name=label, exact=True)
    (radio if radio.count() else box.get_by_role("button", name=label, exact=True)).click()
    settle(page)


def tab(page, scope: str, label: str) -> None:
    page.locator(scope).get_by_role("tab", name=label, exact=True).click()
    settle(page)


def nav(page, label: str) -> None:
    page.get_by_test_id("stTopNavLink").filter(has_text=label).click()
    settle(page)


def toggle(page, key: str) -> None:
    page.locator(f".st-key-{key} [data-testid='stCheckbox'] label").first.click()  # the input itself is hidden
    settle(page)


def choose(page, key: str, text: str) -> None:
    page.locator(f".st-key-{key}").get_by_role("combobox").click()
    page.keyboard.type(text)
    page.keyboard.press("Enter")
    settle(page)


def selected(page) -> str:
    return page.locator(".st-key-sel_hex").get_by_role("combobox").input_value()


def map_style(page, chart: str = "explore_map") -> str:
    """"street" for the CARTO street map, "plain" for the app's own offline style."""
    return page.evaluate(f"""() => {{ const s = document.querySelector('.st-key-{chart} .js-plotly-plot').layout.map.style;
      return typeof s === 'string' ? 'street' : s.name; }}""")


def watch_errors(page) -> list[str]:
    errors: list[str] = []
    page.on("console", lambda m: errors.append(f"console: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("response", lambda r: errors.append(f"{r.status} {r.url}")
            if r.status >= 400 and not r.url.endswith(KNOWN_NOISE) else None)
    return errors


@pytest.mark.parametrize("size", SIZES, ids=lambda s: f"{s[0]}x{s[1]}")
def test_tour(size, server, browser, results):
    """Every page and control at one screen size. The page never scrolls, whatever state it is in."""
    w, h = size
    tag = f"{w}x{h}"
    SHOTS.mkdir(parents=True, exist_ok=True)
    ctx = browser.new_context(viewport={"width": w, "height": h}, accept_downloads=True)
    ctx.route("https://github.com/**", lambda route: route.fulfill(status=200, body="stub"))  # no external calls
    page = ctx.new_page()
    errors = watch_errors(page)
    fits, done = {}, []

    def fit(state: str) -> None:
        f = check_fit(page)
        fits[state] = {"doc": f["doc"], "panels": len(f["boxes"])}

    page.goto(server)
    settle(page)
    fit("explore")
    page.screenshot(path=SHOTS / f"explore_{tag}.png")
    assert metric(page, "Hexagons screened") == "553" and metric(page, "Plant hexagons shown") == "66"

    for layer in LAYERS:  # map layer switch
        press(page, ".st-key-layer", layer)
        assert ("Listed" if layer == "Lists" else layer) in names(page), layer
        fit(f"layer {layer}")
        if layer in ("Tree cover change", "Heat"):
            page.screenshot(path=SHOTS / f"layer_{layer.lower().replace(' ', '_')}_{tag}.png")
    done.append(f"{len(LAYERS)} map layers")

    toggle(page, "zone")
    assert "Priority zone" in names(page)
    fit("zone on")
    toggle(page, "zone")
    assert "Priority zone" not in names(page)
    done.append("zone toggle")

    assert map_style(page) == "street"  # this machine is online
    toggle(page, "street_map")
    assert map_style(page) == "plain"  # tier labels are checked offline, on the Lists layer
    assert "Plain map" in page.locator(".st-key-pp_map").inner_text()
    fit("street map off")
    toggle(page, "street_map")
    assert map_style(page) == "street"
    done.append("street map switch")

    for label in ["Protect list", "Selected hexagon", "Plant list"]:
        tab(page, ".st-key-pp_panel", label)
        assert active_tab(page) == label
        fit(f"tab {label}")
        if label == "Protect list":
            page.screenshot(path=SHOTS / f"explore_protect_{tag}.png")
    done.append("3 panel tabs")

    toggle(page, "plant_lens")
    assert "Equity lens on" in page.locator(".st-key-pp_panel").inner_text()
    fit("equity lens")
    toggle(page, "plant_lens")
    done.append("equity lens")

    page.get_by_role("button", name="How to use", exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.wait_for()
    assert "Click to learn why" in dialog.inner_text()
    page.screenshot(path=SHOTS / f"dialog_{tag}.png")
    page.keyboard.press("Escape")
    dialog.wait_for(state="hidden")
    done.append("How to use dialog")

    choose(page, "f_nb", "Dorchester")
    assert int(metric(page, "Hexagons screened")) < 553
    assert {"Dimmed", "Chosen neighborhood"} <= set(names(page))
    fit("Dorchester")
    press(page, ".st-key-f_list", "Protect list")
    assert metric(page, "Plant hexagons shown") == "0"
    press(page, ".st-key-f_list", "Plant list")
    assert metric(page, "Protect hexagons shown") == "0"
    press(page, ".st-key-f_list", "Both lists")
    for pill in ["Plant 1", "Plant 2", "Plant 3", "Protect A", "Protect B"]:  # every tier pill off, then on
        press(page, ".st-key-f_tiers", pill)
    assert metric(page, "Plant hexagons shown") == "0" and metric(page, "Protect hexagons shown") == "0"
    for pill in ["Plant 1", "Plant 2", "Plant 3", "Protect A", "Protect B"]:
        press(page, ".st-key-f_tiers", pill)
    page.get_by_role("button", name="Reset", exact=True).click()
    settle(page)
    assert metric(page, "Hexagons screened") == "553" and metric(page, "Plant hexagons shown") == "66"
    assert "Dimmed" not in names(page)
    done.append("neighborhood, list, 5 tier pills, Reset")

    # A map click opens the Selected hexagon tab, keeps the view and outlines the hexagon.
    before = page.evaluate("() => document.querySelector('.st-key-explore_map .js-plotly-plot')"
                           "._fullLayout.map._subplot.map.getZoom()")
    page.mouse.click(*project(page, centroid("X-13")))
    settle(page)
    assert active_tab(page) == "Selected hexagon"
    assert selected(page).startswith("X-13")
    assert [t["locations"] for t in traces(page) if t["name"] == "Selected"] == [["X-13"]]
    assert "Plant 1: still hot from space." in page.locator(".st-key-pp_card").inner_text()
    after = page.evaluate("() => document.querySelector('.st-key-explore_map .js-plotly-plot')"
                          "._fullLayout.map._subplot.map.getZoom()")
    assert abs(after - before) < 0.01, "the map keeps its zoom"
    fit("selected hexagon")
    page.screenshot(path=SHOTS / f"explore_selected_{tag}.png")
    done.append("map click")

    # A list row click outlines that hexagon on the map and shows its full reason under the list.
    tab(page, ".st-key-pp_panel", "Plant list")
    grid = page.locator(".st-key-plant_table [data-testid='stDataFrame']")
    want = page.locator(".st-key-plant_table [data-testid='glide-cell-1-1']").text_content()
    box = grid.bounding_box()
    stack = page.evaluate("() => document.querySelector('.st-key-plant_table .dvn-stack').getBoundingClientRect().height")
    row_h = stack / 67  # header plus 66 rows
    page.mouse.click(box["x"] + 16, box["y"] + 2.5 * row_h)
    settle(page)
    assert [t["locations"] for t in traces(page) if t["name"] == "Selected"] == [[want]]
    assert want in page.locator(".st-key-plant_detail").inner_text()
    assert active_tab(page) == "Plant list"
    inside = page.evaluate("""() => { const p = document.querySelector('.st-key-pp_panel').getBoundingClientRect();
      const b = document.querySelector('.st-key-plant_open').getBoundingClientRect();
      return b.height > 0 && b.top >= p.top - 1 && b.bottom <= p.bottom + 1; }""")
    assert inside, "Full card button is outside the side panel"
    check_fit(page)
    page.screenshot(path=SHOTS / f"explore_rowclick_{tag}.png")
    page.locator(".st-key-pp_panel").get_by_role("button", name="Full card").click()
    settle(page)
    assert active_tab(page) == "Selected hexagon" and selected(page).startswith(want)
    done.append("row click and Full card")

    for key, name, rows in [("plant_download", "plant_list.csv", 66), ("protect_download", "protect_list.csv", 35)]:
        tab(page, ".st-key-pp_panel", "Plant list" if key.startswith("plant") else "Protect list")
        with page.expect_download() as d:
            page.locator(f".st-key-{key}").get_by_role("button", name="CSV").click()
        with open(d.value.path(), newline="", encoding="utf-8") as f:
            body = list(csv.reader(f))
        assert d.value.suggested_filename == name and len(body) == rows + 1
    done.append("2 CSV downloads")

    link = page.locator(".st-key-pp_footer").get_by_role("link", name="Source code")
    assert link.get_attribute("href") == REPO_URL
    with ctx.expect_page() as popup:
        link.click()
    assert popup.value.url.rstrip("/") == REPO_URL
    popup.value.close()
    done.append("Source code link")

    press(page, ".st-key-layer", "Heat")  # carried to the next page and back
    nav(page, "Rules lab")
    fit("rules lab")
    page.screenshot(path=SHOTS / f"rules_{tag}.png")
    slider = page.locator(".st-key-lab_heat").get_by_role("slider")
    slider.focus()
    for _ in range(10):
        page.keyboard.press("ArrowRight")
    wait_for(page, lambda p: metric(p, "Plant list, hexagons") not in (None, "66"))
    settle(page)
    assert int(metric(page, "Plant list, hexagons")) < 66
    page.mouse.move(2, 2)  # no hover tooltip in the screenshot (the report uses it)
    page.screenshot(path=SHOTS / f"rules_slider_{tag}.png")
    press(page, ".st-key-lab_measure", "Heat index")
    press(page, ".st-key-lab_which", "Protect list")
    assert "Kept on the protect list" in page.locator(".st-key-lab_mid").inner_text()
    fit("rules lab changed")
    page.screenshot(path=SHOTS / f"rules_changed_{tag}.png")
    page.get_by_role("button", name="Reset to the official cutoffs").click()
    settle(page)
    assert metric(page, "Plant list, hexagons") == "66" and metric(page, "Protect list, hexagons") == "35"
    done.append("Rules lab slider, heat measure, list switch, Reset")

    nav(page, "About")
    fit("about")
    page.screenshot(path=SHOTS / f"about_{tag}.png")
    for label in ABOUT_TABS:
        tab(page, ".st-key-about_box", label)
        fit(f"about {label}")
        if label == "Data issues":
            page.screenshot(path=SHOTS / f"about_issues_{tag}.png")
    done.append("5 About tabs")

    nav(page, "Explore")
    assert "Heat" in names(page), "filters persist across pages"
    assert metric(page, "Plant hexagons shown") == "66"
    done.append("3 nav items, state kept")

    assert not errors, errors
    results.setdefault("tour", {})[tag] = {"states_checked": len(fits), "states": fits, "actions": done,
                                           "console_errors": errors}
    ctx.close()


@pytest.mark.parametrize("size", [(900, 800), (600, 900)], ids=lambda s: f"{s[0]}x{s[1]}")
def test_narrow_window_stacks_and_says_so(size, server, browser):
    """Below 1024 px wide the layout stacks and scrolls down, never sideways, and the header says so."""
    w, h = size
    ctx = browser.new_context(viewport={"width": w, "height": h})
    page = ctx.new_page()
    for path, boxes in [("", [".st-key-pp_header", ".st-key-pp_filters", ".st-key-pp_map", ".st-key-pp_panel",
                              ".st-key-pp_footer"]),
                        ("/rules", [".st-key-pp_header", ".st-key-lab_left", ".st-key-lab_mid", ".st-key-lab_right",
                                    ".st-key-pp_footer"])]:
        page.goto(server + path)
        settle(page)
        assert page.locator(".pp-narrow").first.is_visible()
        f = page.evaluate("""(sels) => { const main = document.querySelector('[data-testid="stMain"]');
          const b = sels.map(s => { const r = document.querySelector(s).getBoundingClientRect();
            return [r.left, r.top + main.scrollTop, r.right, r.bottom + main.scrollTop]; });
          return {b, sw: [document.documentElement.scrollWidth, main.scrollWidth, innerWidth],
                  sh: [main.scrollHeight, main.clientHeight]}; }""", boxes)
        assert max(f["sw"][:2]) <= f["sw"][2] + 1, f"sideways scroll: {f['sw']}"
        assert f["sh"][0] > f["sh"][1], "the stacked page scrolls down"
        for (s1, a), (s2, c) in zip(zip(boxes, f["b"]), list(zip(boxes, f["b"]))[1:]):
            assert c[1] >= a[3] - 1, f"{s2} overlaps {s1}: {a} {c}"
            assert a[3] - a[1] > 30, f"{s1} collapsed"
        name = "explore" if path == "" else "rules"
        page.screenshot(path=SHOTS / f"{name}_{w}x{h}_narrow.png")
        chart = ".st-key-explore_map" if path == "" else ".st-key-lab_map"
        page.evaluate(f"""() => {{ const m = document.querySelector('[data-testid="stMain"]');
          m.scrollTop += document.querySelector('{chart}').getBoundingClientRect().top - 120; }}""")
        page.wait_for_selector(f"{chart} .js-plotly-plot[data-pp-fitted]", timeout=30000)  # charts load when seen
        settle(page)
        page.screenshot(path=SHOTS / f"{name}_{w}x{h}_narrow_map.png")
    ctx.close()


def test_speed(browser, results):
    """First load and filter change times on a fresh server (cold) and a second visit (warm)."""
    times = {}
    with app_server() as url:
        for run in ("cold", "warm"):
            ctx = browser.new_context(viewport={"width": 1366, "height": 768})
            page = ctx.new_page()
            t0 = time.perf_counter()
            page.goto(url)
            page.wait_for_selector(".st-key-explore_map .js-plotly-plot[data-pp-fitted]", timeout=90000)
            wait_for(page, lambda p: p.locator(".st-key-plant_table [data-testid='glide-cell-1-0']").count() > 0)
            times[f"first_load_{run}_s"] = round(time.perf_counter() - t0, 2)
            settle(page)
            if run == "warm":
                page.locator(".st-key-f_nb").get_by_role("combobox").click()
                page.keyboard.type("Dorchester")
                t0 = time.perf_counter()
                page.keyboard.press("Enter")
                wait_for(page, lambda p: metric(p, "Hexagons screened") not in (None, "553")
                         and "Dimmed" in names(p) and not p.query_selector('[data-testid="stStatusWidget"]'))
                times["filter_change_s"] = round(time.perf_counter() - t0, 2)
                settle(page)
                t0 = time.perf_counter()
                page.locator(".st-key-layer").get_by_role("radio", name="Satellite heat", exact=True).click()
                wait_for(page, lambda p: "Satellite heat" in names(p)
                         and not p.query_selector('[data-testid="stStatusWidget"]'))
                times["layer_change_s"] = round(time.perf_counter() - t0, 2)
                settle(page)
                t0 = time.perf_counter()
                page.get_by_test_id("stTopNavLink").filter(has_text="Rules lab").click()
                page.wait_for_selector(".st-key-lab_map .js-plotly-plot[data-pp-fitted]", timeout=60000)
                times["page_switch_s"] = round(time.perf_counter() - t0, 2)
                settle(page)
                slider = page.locator(".st-key-lab_heat").get_by_role("slider")
                slider.focus()
                t0 = time.perf_counter()
                page.keyboard.press("ArrowRight")
                wait_for(page, lambda p: metric(p, "Plant list, hexagons") not in (None, "66")
                         and not p.query_selector('[data-testid="stStatusWidget"]'))
                times["rules_lab_slider_s"] = round(time.perf_counter() - t0, 2)
            ctx.close()
    results["speed"] = times
    assert times["first_load_warm_s"] < 5 and times["filter_change_s"] < 3, times
    assert times["first_load_cold_s"] < 15, times


@pytest.mark.parametrize("size", [(1366, 768), (1920, 1080)], ids=lambda s: f"{s[0]}x{s[1]}")
def test_offline_plain_map(size, browser, results):
    """No internet at all: the app server reaches nothing outside (a dead proxy) and the browser may load only
    the app itself. The maps switch to the plain style, keep their tier labels and clicks, and nothing breaks."""
    w, h = size
    tag = f"{w}x{h}"
    dead = "http://127.0.0.1:9"
    outside: list[str] = []

    def gate(route):
        url = route.request.url
        if url.startswith(("http://127.0.0.1", "http://localhost", "data:", "blob:")):
            route.continue_()
        else:
            outside.append(url)
            route.abort()

    with app_server(env={"HTTPS_PROXY": dead, "HTTP_PROXY": dead, "NO_PROXY": "127.0.0.1,localhost"}) as url:
        ctx = browser.new_context(viewport={"width": w, "height": h})
        ctx.route("**/*", gate)
        page = ctx.new_page()
        errors = watch_errors(page)
        glyphs: list[int] = []
        page.on("response", lambda r: glyphs.append(r.status) if "/app/static/glyphs/" in r.url else None)
        page.goto(url)
        page.wait_for_selector(".st-key-explore_map .js-plotly-plot[data-pp-fitted]", timeout=90000)
        settle(page)
        check_fit(page)
        assert map_style(page) == "plain"
        assert page.locator(".st-key-street_map input").is_disabled()
        assert "Tier labels" in names(page) and glyphs and set(glyphs) == {200}, glyphs
        assert "Plain map" in page.locator(".st-key-pp_map").inner_text()
        page.screenshot(path=SHOTS / f"offline_explore_{tag}.png")
        press(page, ".st-key-layer", "Heat")
        assert "Heat" in names(page)
        press(page, ".st-key-layer", "Lists")
        centroid_click(page, "X-13")
        wait_for(page, lambda p: active_tab(p) == "Selected hexagon")
        assert selected(page).startswith("X-13")
        check_fit(page)
        nav(page, "Rules lab")
        page.wait_for_selector(".st-key-lab_map .js-plotly-plot[data-pp-fitted]", timeout=60000)
        assert map_style(page, "lab_map") == "plain"
        check_fit(page)
        page.screenshot(path=SHOTS / f"offline_rules_{tag}.png")
        nav(page, "About")
        check_fit(page)
        ctx.close()
    assert not outside, f"requests outside the app: {sorted(set(outside))[:5]}"
    assert not errors, errors
    results.setdefault("offline", {})[tag] = {"map_style": "plain", "glyph_status": sorted(set(glyphs)),
                                               "outside_requests": len(outside), "console_errors": len(errors),
                                               "map_click": "X-13 opened", "pages_fit": 3}
