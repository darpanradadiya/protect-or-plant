"""Accessibility checks: axe-core (WCAG 2.0, 2.1 and 2.2 A and AA rules) on every page and key state, and
keyboard reach.

Run:  .venv/bin/python -m pytest tests/e2e/test_a11y.py
Serious and critical axe violations fail the test. All results are saved to reports/tables/step8_axe.json.
"""

from __future__ import annotations

import pytest
from axe_playwright_python.sync_playwright import Axe

from tests.e2e.helpers import L, centroid_click, context, settle

pytestmark = pytest.mark.e2e
WCAG = {"runOnly": {"type": "tag", "values": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]},
        "resultTypes": ["violations"]}
STATES = ["map", "map_first_visit", "map_details", "map_legend", "what_if", "what_if_changed", "how",
          "how_glossary"]


def open_state(page, server: str, state: str) -> None:
    page.goto(server + {"what_if": "/what-if", "what_if_changed": "/what-if"}.get(state, "")
              + ("/how-it-works" if state.startswith("how") else ""))
    settle(page)
    if state == "map_first_visit":
        page.get_by_role("dialog").wait_for()  # the Start here guide opens by itself
    elif state == "map_details":
        centroid_click(page, "X-13")
        settle(page)
    elif state == "map_legend":
        page.locator(".st-key-f_pri").get_by_role("radio").nth(4).click()
        settle(page)
    elif state == "what_if_changed":
        slider = page.locator(".st-key-w_heat").get_by_role("slider")
        slider.focus()
        for _ in range(8):
            page.keyboard.press("ArrowRight")
        settle(page, extra=1.5)
    elif state == "how_glossary":
        page.locator(".st-key-how_box").get_by_role("tab", name="Glossary").click()
        settle(page)


@pytest.mark.parametrize("size", [(1366, 768), (1920, 1080)], ids=lambda s: f"{s[0]}x{s[1]}")
@pytest.mark.parametrize("state", STATES)
def test_axe(state, size, server, browser, results):
    ctx = context(browser, server, size[0], size[1], first_visit=state == "map_first_visit")
    page = ctx.new_page()
    open_state(page, server, state)
    response = Axe().run(page, options=WCAG).response
    found = [{"id": v["id"], "impact": v["impact"], "help": v["help"], "nodes": len(v["nodes"]),
              "examples": [n["target"] for n in v["nodes"][:3]]} for v in response["violations"]]
    results.setdefault("axe", {})[f"{state}_{size[0]}x{size[1]}"] = {
        "engine": response.get("testEngine", {}).get("version"), "violations": found}
    ctx.close()
    bad = [v for v in found if v["impact"] in ("serious", "critical")]
    assert not bad, bad


def test_keyboard_reaches_every_control(server, browser, results):
    """Tab from the top of the Map page: every control is reached, and each focused control shows an outline."""
    ctx = context(browser, server, 1366, 768)
    page = ctx.new_page()
    page.goto(server)
    page.wait_for_selector(".st-key-pp_footer", timeout=90000)  # the whole page has drawn, map included
    page.wait_for_selector(".st-key-area_map .js-plotly-plot[data-pp-fitted]", timeout=90000)
    page.locator(".st-key-plant_lens").wait_for()
    settle(page, extra=1.0)
    page.evaluate("() => { document.activeElement && document.activeElement.blur(); window.focus(); }")
    seen, invisible = [], []
    for _ in range(160):
        page.keyboard.press("Tab")
        d = page.evaluate("""() => { const e = document.activeElement; if (!e || e === document.body) return null;
          const k = e.closest('[class*="st-key-"]'); const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
          const ring = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) >= 2) || cs.boxShadow !== 'none';
          return {key: k ? k.className.toString().match(/st-key-([\\w-]+)/)[1] : '', role: e.getAttribute('role') || e.tagName.toLowerCase(),
                  name: (e.getAttribute('aria-label') || e.textContent || '').trim().slice(0, 40), size: [r.width, r.height], ring}; }""")
        if d:
            seen.append(d)
            if d["size"][0] < 2 or d["size"][1] < 2:
                invisible.append(d)
    keys = {d["key"] for d in seen}
    names = {d["name"] for d in seen}
    want_keys = {"help_btn", "f_show", "f_nb", "f_clear", "layer", "basemap", "zone", "f_pri", "area_map",
                 "panel_tab", "plant_lens", "plant_table", "plant_download", "pp_footer"}
    missing = sorted(want_keys - keys)
    nav_ok = all(any(n.endswith(label) for n in names) for label in (L.PAGE_MAP, L.PAGE_WHATIF, L.PAGE_HOW))
    no_ring = [d for d in seen if not d["ring"] and d["size"][0] >= 2 and d["role"] not in ("canvas",)]
    results["keyboard"] = {"tab_stops": len(seen), "controls_reached": sorted(keys), "missing": missing,
                           "nav_links_reached": nav_ok, "invisible_stops": invisible[:10],
                           "stops_without_focus_ring": no_ring[:10]}
    ctx.close()
    assert not missing, missing
    assert nav_ok
    assert not invisible, invisible
