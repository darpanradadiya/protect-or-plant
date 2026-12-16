"""Browser tests at five screen sizes: screen fit, every control, map and row clicks, console errors, speed.

Run:  .venv/bin/python -m pytest tests/e2e
Words come from app/labels.py, so these tests follow any wording change.
"""

from __future__ import annotations

import csv
import re
import time

import pytest

from tests.e2e.helpers import (KNOWN_NOISE, SHOTS, SIZES, L, active_tab, centroid, centroid_click, check_fit, context,
                               metric, project, settle, traces, wait_for)
from tests.e2e.server import app_server

pytestmark = pytest.mark.e2e
REPO_URL = "https://github.com/darpanradadiya/protect-or-plant"
GROUP_NAMES = [p.name for p in L.PRIORITY.values()]
COUNTS = dict(zip(GROUP_NAMES, [47, 16, 3, 15, 20]))


def names(page, chart: str = "area_map") -> list[str]:
    return [t["name"] for t in traces(page, chart)]


def press(page, scope: str, label: str, exact: bool = True) -> None:
    """Click an option of a segmented control or a legend item (radios), or a button."""
    box = page.locator(scope)
    name = label if exact else re.compile("^" + re.escape(label))
    radio = box.get_by_role("radio", name=name, exact=exact or None)
    (radio if radio.count() else box.get_by_role("button", name=name, exact=exact or None)).first.click()
    settle(page)


def legend(page, group: str) -> None:
    press(page, ".st-key-f_pri", group, exact=False)


def tab(page, scope: str, label: str) -> None:
    page.locator(scope).get_by_role("tab", name=re.compile("^" + re.escape(label))).click()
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


def map_style(page, chart: str = "area_map") -> str:
    """"street" for the CARTO street map, "plain" for the app's own offline style."""
    return page.evaluate(f"""() => {{ const s = document.querySelector('.st-key-{chart} .js-plotly-plot').layout.map.style;
      return typeof s === 'string' ? 'street' : s.name; }}""")


def pressed(page, scope: str) -> list[str]:
    return [t.strip() for t in page.locator(f"{scope} [role=radio][aria-checked=true]").all_inner_texts()]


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
    ctx = context(browser, server, w, h, accept_downloads=True)
    ctx.route("https://github.com/**", lambda route: route.fulfill(status=200, body="stub"))  # no external calls
    page = ctx.new_page()
    errors = watch_errors(page)
    fits, done = {}, []

    def fit(state: str) -> None:
        f = check_fit(page)
        fits[state] = {"doc": f["doc"], "panels": len(f["boxes"])}

    page.goto(server)
    settle(page)
    fit("map")
    page.screenshot(path=SHOTS / f"map_{tag}.png")
    assert metric(page, L.M_PLANT) == "66" and metric(page, L.M_PROTECT) == "35"
    assert page.locator(".st-key-pp_numbers").get_by_text("553 of 682 areas checked").is_visible()
    items = [t.strip() for t in page.locator(".st-key-f_pri [role=radio]").all_inner_texts()]
    assert items == [f"{n} ({c})" for n, c in COUNTS.items()], items
    assert not set(GROUP_NAMES) - set(names(page)), "map groups carry the legend names"

    for layer in L.LAYERS:  # "Color the map by"
        choose(page, "layer", layer)
        assert (GROUP_NAMES[0] if layer == L.LAYER_REC else layer) in names(page), layer
        fit(f"layer {layer}")
        if layer.startswith(("Trees gained", "Street heat")):
            page.screenshot(path=SHOTS / f"layer_{layer.split()[0].lower()}_{tag}.png")
    done.append(f"{len(L.LAYERS)} map colorings")

    toggle(page, "zone")
    assert "Priority zone" in names(page)
    fit("zone on")
    toggle(page, "zone")
    assert "Priority zone" not in names(page)
    done.append("priority zone toggle")

    assert map_style(page) == "street"  # this machine is online
    press(page, ".st-key-basemap", L.BASEMAP_PLAIN)
    assert map_style(page) == "plain" and "Neighborhood names" in names(page)
    assert L.MAP_PLAIN in page.locator(".st-key-pp_map").inner_text()
    fit("plain map")
    press(page, ".st-key-basemap", L.BASEMAP_STREETS)
    assert map_style(page) == "street"
    done.append("background map switch")

    for group, n in COUNTS.items():  # each legend item shows only its group, then all again
        legend(page, group)
        plant = group.startswith("Plant")
        assert metric(page, L.M_PLANT if plant else L.M_PROTECT) == str(n)
        assert metric(page, L.M_PROTECT if plant else L.M_PLANT) == "0"
        assert pressed(page, ".st-key-f_show") == [L.LIST_SHORT["plant" if plant else "protect"]]
        meaning = next(p.meaning for p in L.PRIORITY.values() if p.name == group)
        assert meaning in page.locator(".st-key-pp_legend").inner_text()
        fit(f"legend {group}")
        if group == GROUP_NAMES[4]:
            page.screenshot(path=SHOTS / f"map_legend_watch_{tag}.png")
        legend(page, group)
    assert metric(page, L.M_PLANT) == "66" and metric(page, L.M_PROTECT) == "35"
    done.append("5 legend items")

    for label in ["Save trees", "Area details", "Plant trees"]:
        tab(page, ".st-key-pp_panel", label)
        assert active_tab(page).startswith(label)
        fit(f"tab {label}")
    done.append("3 panel tabs")

    toggle(page, "plant_lens")
    assert L.LENS_ON in page.locator(".st-key-pp_panel").inner_text()
    fit("low income sort")
    toggle(page, "plant_lens")
    done.append("low income sort")

    page.get_by_role("button", name=L.START, exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.wait_for()
    assert L.INTRO_STEPS[1][0] in dialog.inner_text()
    page.screenshot(path=SHOTS / f"start_here_{tag}.png")
    page.keyboard.press("Escape")
    dialog.wait_for(state="hidden")
    done.append("Start here guide")

    choose(page, "f_nb", "Dorchester")
    assert page.locator(".st-key-pp_numbers").get_by_text(re.compile(r"areas checked in Dorchester")).is_visible()
    assert {"Dimmed", "Chosen neighborhood"} <= set(names(page))
    fit("Dorchester")
    press(page, ".st-key-f_show", L.LIST_SHORT["protect"])
    assert metric(page, L.M_PLANT) == "0"
    press(page, ".st-key-f_show", L.LIST_SHORT["plant"])
    assert metric(page, L.M_PROTECT) == "0"
    press(page, ".st-key-f_show", L.SHOW_BOTH)
    page.get_by_role("button", name=L.CLEAR, exact=True).click()
    settle(page)
    assert metric(page, L.M_PLANT) == "66" and metric(page, L.M_PROTECT) == "35"
    assert "Dimmed" not in names(page)
    done.append("neighborhood, Show, Clear filters")

    # A map click opens Area details, keeps the view and outlines the area.
    zoom_js = "() => document.querySelector('.st-key-area_map .js-plotly-plot')._fullLayout.map._subplot.map.getZoom()"

    def zoom() -> float:  # read the zoom once two reads half a second apart agree
        last = page.evaluate(zoom_js)
        for _ in range(20):
            time.sleep(0.5)
            now = page.evaluate(zoom_js)
            if abs(now - last) < 1e-6:
                return now
            last = now
        return last

    before = zoom()
    page.mouse.click(*project(page, centroid("X-13")))
    settle(page)
    assert active_tab(page) == L.TAB_DETAILS
    assert selected(page).endswith("X-13")
    assert [t["locations"] for t in traces(page) if t["name"] == "Selected"] == [["X-13"]]
    card = page.locator(".st-key-pp_card").inner_text()
    assert "Plant trees: top priority" in card and "hotter than 9 in 10 Boston areas" in card
    assert abs(zoom() - before) < 0.01, "the map keeps its zoom"
    fit("area details")
    page.screenshot(path=SHOTS / f"map_details_{tag}.png")
    done.append("map click")

    # A click on any cell of a list row opens that area in Area details and outlines it on the map.
    tab(page, ".st-key-pp_panel", "Plant trees")
    want = page.locator(".st-key-plant_table [data-testid='glide-cell-2-1']").text_content()
    box = page.locator(".st-key-plant_table [data-testid='stDataFrame']").bounding_box()
    stack = page.evaluate("() => document.querySelector('.st-key-plant_table .dvn-stack').getBoundingClientRect().height")
    row_h = stack / 67  # header plus 66 rows
    x, y = box["x"] + box["width"] * 0.35, box["y"] + 2.5 * row_h
    page.mouse.move(x - 40, y - 20)  # the grid reads the pointer from mouse moves, as a real mouse makes them
    page.mouse.move(x, y, steps=5)
    page.mouse.click(x, y)
    settle(page)
    assert active_tab(page) == L.TAB_DETAILS and selected(page).endswith(want)
    assert [t["locations"] for t in traces(page) if t["name"] == "Selected"] == [[want]]
    fit("row click")
    done.append("row click")

    for key, name, rows in [("plant_download", "plant_trees_list.csv", 66),
                            ("protect_download", "save_trees_list.csv", 35)]:
        tab(page, ".st-key-pp_panel", "Plant trees" if key.startswith("plant") else "Save trees")
        with page.expect_download() as d:
            page.locator(f".st-key-{key}").get_by_role("button", name=L.DOWNLOAD).click()
        with open(d.value.path(), newline="", encoding="utf-8-sig") as f:
            body = list(csv.reader(f))
        assert d.value.suggested_filename == name and len(body) == rows + 1
        assert body[0][:3] == [L.CSV["area"], L.CSV["nb"], L.CSV["priority"]]
    done.append("2 CSV downloads")

    link = page.locator(".st-key-pp_footer").get_by_role("link", name=L.SOURCE_CODE)
    assert link.get_attribute("href") == REPO_URL
    with ctx.expect_page() as popup:
        link.click()
    assert popup.value.url.rstrip("/") == REPO_URL
    popup.value.close()
    done.append("Source code link")

    choose(page, "layer", "Street heat (July 2019)")  # carried to the next page and back
    nav(page, L.PAGE_WHATIF)
    fit("what if")
    page.screenshot(path=SHOTS / f"whatif_{tag}.png")
    slider = page.locator(".st-key-w_heat").get_by_role("slider")
    slider.focus()
    for _ in range(10):
        page.keyboard.press("ArrowRight")
    wait_for(page, lambda p: metric(p, L.W_M_PLANT) not in (None, "66"))
    settle(page)
    n = int(metric(page, L.W_M_PLANT))
    assert n < 66
    right = page.locator(".st-key-lab_right").inner_text()
    assert L.W_LEAVE_HEAD.format(n=L.areas(66 - n)).upper() in right.upper() and "no longer counts as hot" in right
    assert L.W_HEAT_LIVE.format(v=90) in page.locator(".st-key-lab_left").inner_text()
    page.mouse.move(2, 2)  # no hover tooltip in the screenshot
    page.screenshot(path=SHOTS / f"whatif_slider_{tag}.png")
    press(page, ".st-key-w_measure", L.W_MEASURES[1])
    press(page, ".st-key-w_which", L.LIST_SHORT["protect"])
    assert "Stays on the list" in page.locator(".st-key-lab_mid").inner_text()
    fit("what if changed")
    page.get_by_role("button", name=L.W_RESET).click()
    settle(page)
    assert metric(page, L.W_M_PLANT) == "66" and metric(page, L.W_M_PROTECT) == "35"
    done.append("What if? slider, heat measure, list switch, reset")

    nav(page, L.PAGE_HOW)
    fit("how it works")
    page.screenshot(path=SHOTS / f"how_{tag}.png")
    for label in L.HOW_TABS[1:]:
        tab(page, ".st-key-how_box", label)
        fit(f"how {label}")
        if label == "Glossary":
            page.screenshot(path=SHOTS / f"how_glossary_{tag}.png")
    done.append(f"{len(L.HOW_TABS)} How it works tabs")

    nav(page, L.PAGE_MAP)
    assert "Street heat (July 2019)" in names(page), "filters persist across pages"
    assert metric(page, L.M_PLANT) == "66"
    done.append("3 nav items, state kept")

    assert not errors, errors
    results.setdefault("tour", {})[tag] = {"states_checked": len(fits), "states": fits, "actions": done,
                                           "console_errors": errors}
    ctx.close()


@pytest.mark.parametrize("size", [(900, 800), (600, 900)], ids=lambda s: f"{s[0]}x{s[1]}")
def test_narrow_window_stacks_and_says_so(size, server, browser):
    """Below 1024 px wide the layout stacks and scrolls down, never sideways, and the header says so."""
    w, h = size
    ctx = context(browser, server, w, h)
    page = ctx.new_page()
    for path, boxes, chart in [
            ("", [".st-key-pp_header", ".st-key-pp_filters", ".st-key-pp_map", ".st-key-pp_panel",
                  ".st-key-pp_footer"], ".st-key-area_map"),
            ("/what-if", [".st-key-pp_header", ".st-key-lab_left", ".st-key-lab_mid", ".st-key-lab_right",
                          ".st-key-pp_footer"], ".st-key-w_map")]:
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
        name = "map" if path == "" else "whatif"
        page.screenshot(path=SHOTS / f"{name}_{w}x{h}_narrow.png")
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
            ctx = context(browser, url, 1366, 768)
            page = ctx.new_page()
            t0 = time.perf_counter()
            page.goto(url)
            page.wait_for_selector(".st-key-area_map .js-plotly-plot[data-pp-fitted]", timeout=90000)
            wait_for(page, lambda p: p.locator(".st-key-plant_table [data-testid='glide-cell-1-0']").count() > 0)
            times[f"first_load_{run}_s"] = round(time.perf_counter() - t0, 2)
            settle(page)
            if run == "warm":
                page.locator(".st-key-f_nb").get_by_role("combobox").click()
                page.keyboard.type("Dorchester")
                t0 = time.perf_counter()
                page.keyboard.press("Enter")
                wait_for(page, lambda p: metric(p, L.M_PLANT) not in (None, "66")
                         and "Dimmed" in names(p) and not p.query_selector('[data-testid="stStatusWidget"]'))
                times["filter_change_s"] = round(time.perf_counter() - t0, 2)
                settle(page)
                layer = "Ground heat from satellite (2024 and 2025)"
                page.locator(".st-key-layer").get_by_role("combobox").click()
                page.keyboard.type(layer)
                t0 = time.perf_counter()
                page.keyboard.press("Enter")
                wait_for(page, lambda p: layer in names(p) and not p.query_selector('[data-testid="stStatusWidget"]'))
                times["layer_change_s"] = round(time.perf_counter() - t0, 2)
                settle(page)
                t0 = time.perf_counter()
                page.get_by_test_id("stTopNavLink").filter(has_text=L.PAGE_WHATIF).click()
                page.wait_for_selector(".st-key-w_map .js-plotly-plot[data-pp-fitted]", timeout=60000)
                times["page_switch_s"] = round(time.perf_counter() - t0, 2)
                settle(page)
                slider = page.locator(".st-key-w_heat").get_by_role("slider")
                slider.focus()
                t0 = time.perf_counter()
                page.keyboard.press("ArrowRight")
                wait_for(page, lambda p: metric(p, L.W_M_PLANT) not in (None, "66")
                         and not p.query_selector('[data-testid="stStatusWidget"]'))
                times["what_if_slider_s"] = round(time.perf_counter() - t0, 2)
            ctx.close()
    results["speed"] = times
    assert times["first_load_warm_s"] < 5 and times["filter_change_s"] < 3, times
    assert times["first_load_cold_s"] < 15, times


@pytest.mark.parametrize("size", [(1366, 768), (1920, 1080)], ids=lambda s: f"{s[0]}x{s[1]}")
def test_offline_plain_map(size, browser, results):
    """No internet at all: the app server reaches nothing outside (a dead proxy) and the browser may load only
    the app itself. The maps switch to the plain style, print neighborhood names with the app's own font, keep
    their clicks, and nothing breaks."""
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
        ctx = context(browser, url, w, h)
        ctx.route("**/*", gate)
        page = ctx.new_page()
        errors = watch_errors(page)
        glyphs: list[int] = []
        page.on("response", lambda r: glyphs.append(r.status) if "/app/static/glyphs/" in r.url else None)
        page.goto(url)
        page.wait_for_selector(".st-key-area_map .js-plotly-plot[data-pp-fitted]", timeout=90000)
        settle(page)
        check_fit(page)
        assert map_style(page) == "plain"
        group = page.locator(".st-key-basemap [role=radiogroup]")
        assert group.get_attribute("aria-disabled") == "true", "the background map cannot be changed offline"
        assert pressed(page, ".st-key-basemap") == [L.BASEMAP_PLAIN]
        assert "Neighborhood names" in names(page) and glyphs and set(glyphs) == {200}, glyphs
        assert L.MAP_PLAIN in page.locator(".st-key-pp_map").inner_text()
        page.screenshot(path=SHOTS / f"offline_map_{tag}.png")
        choose(page, "layer", "Street heat (July 2019)")
        assert "Street heat (July 2019)" in names(page)
        choose(page, "layer", L.LAYER_REC)
        centroid_click(page, "X-13")
        wait_for(page, lambda p: active_tab(p) == L.TAB_DETAILS)
        assert selected(page).endswith("X-13")
        check_fit(page)
        nav(page, L.PAGE_WHATIF)
        page.wait_for_selector(".st-key-w_map .js-plotly-plot[data-pp-fitted]", timeout=60000)
        assert map_style(page, "w_map") == "plain"
        check_fit(page)
        page.screenshot(path=SHOTS / f"offline_whatif_{tag}.png")
        nav(page, L.PAGE_HOW)
        check_fit(page)
        ctx.close()
    assert not outside, f"requests outside the app: {sorted(set(outside))[:5]}"
    assert not errors, errors
    results.setdefault("offline", {})[tag] = {"map_style": "plain", "glyph_status": sorted(set(glyphs)),
                                               "outside_requests": len(outside), "console_errors": len(errors),
                                               "map_click": "X-13 opened", "pages_fit": 3}
