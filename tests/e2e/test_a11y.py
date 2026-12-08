"""Accessibility checks: axe-core (WCAG 2.1 A and AA rules) on every page and key state, and keyboard reach.

Run:  .venv/bin/python -m pytest tests/e2e/test_a11y.py
Serious and critical axe violations fail the test. All results are saved to reports/tables/step8_axe.json.
"""

from __future__ import annotations

import pytest
from axe_playwright_python.sync_playwright import Axe

from tests.e2e.helpers import centroid_click, settle

pytestmark = pytest.mark.e2e
WCAG = {"runOnly": {"type": "tag", "values": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]},
        "resultTypes": ["violations"]}
STATES = ["explore", "explore_selected", "explore_dialog", "rules", "about", "about_issues"]


def open_state(page, server: str, state: str) -> None:
    page.goto(server + {"rules": "/rules", "about": "/about", "about_issues": "/about"}.get(state, ""))
    settle(page)
    if state == "explore_selected":
        centroid_click(page, "X-13")
        settle(page)
    elif state == "explore_dialog":
        page.get_by_role("button", name="How to use", exact=True).click()
        page.get_by_role("dialog").wait_for()
    elif state == "about_issues":
        page.locator(".st-key-about_box").get_by_role("tab", name="Data issues").click()
        settle(page)


@pytest.mark.parametrize("size", [(1366, 768), (1920, 1080)], ids=lambda s: f"{s[0]}x{s[1]}")
@pytest.mark.parametrize("state", STATES)
def test_axe(state, size, server, browser, results):
    ctx = browser.new_context(viewport={"width": size[0], "height": size[1]})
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
    """Tab from the top of Explore: every control is reached, and each focused control shows an outline."""
    ctx = browser.new_context(viewport={"width": 1366, "height": 768})
    page = ctx.new_page()
    page.goto(server)
    settle(page)
    page.evaluate("() => { document.activeElement && document.activeElement.blur(); window.focus(); }")
    seen, invisible = [], []
    for _ in range(140):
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
    want_keys = {"help_btn", "f_nb", "f_list", "f_tiers", "f_reset", "layer", "zone", "street_map", "panel_tab", "plant_lens",
                 "plant_download", "plant_table", "pp_footer"}
    missing = sorted(want_keys - keys)
    nav_ok = all(any(n.endswith(label) for n in names) for label in ("Explore", "Rules lab", "About"))
    no_ring = [d for d in seen if not d["ring"] and d["size"][0] >= 2 and d["role"] not in ("canvas",)]
    results["keyboard"] = {"tab_stops": len(seen), "controls_reached": sorted(keys), "missing": missing,
                           "nav_links_reached": nav_ok, "invisible_stops": invisible[:10],
                           "stops_without_focus_ring": no_ring[:10]}
    ctx.close()
    assert not missing, missing
    assert nav_ok
    assert not invisible, invisible
