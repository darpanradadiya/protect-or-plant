"""Step 16 screen audit: screenshots of every page at 1280x720 and 1920x1080, and all visible text.

Usage: .venv/bin/python -I tests/e2e/screen_audit.py OUT_PREFIX TAG
  OUT_PREFIX: before or after. Screenshots go to reports/figures/step16/{prefix}_{page}_{size}.png,
  text to reports/tables/step16_{prefix}_text.json (main area text, once per tab, at 1280x720).
  TAG: new (Map, What if?, How it works) for the app as it is now. old (Explore, Rules lab, About) was run on
  commit a7da73b, before the Step 16 rebuild.
Then python -m src.screen_text_stats scores the before and after text the same way.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREFIX = sys.argv[1]
TAG = sys.argv[2]
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from tests.e2e.helpers import settle  # noqa: E402
from tests.e2e.server import app_server  # noqa: E402

FIG = ROOT / "reports" / "figures" / "step16"
FIG.mkdir(parents=True, exist_ok=True)
SIZES = [(1280, 720), (1920, 1080)]
if TAG == "old":
    PAGES = [("explore", "", ".st-key-pp_panel", ["Plant list", "Protect list", "Selected hexagon"]),
             ("rules", "/rules", None, []),
             ("about", "/about", ".st-key-about_box", ["How it works", "Rules", "Sources and dates", "Data issues",
                                                      "Limits"])]
else:
    PAGES = [("map", "", ".st-key-pp_panel", None),
             ("whatif", "/what-if", None, []),
             ("howitworks", "/how-it-works", ".st-key-how_box", None)]

MAIN_TEXT = """() => { const m = document.querySelector('[data-testid="stMain"]'); return m ? m.innerText : ''; }"""


def close_intro(page):
    d = page.get_by_role("dialog")
    if d.count() and d.first.is_visible():
        page.keyboard.press("Escape")
        d.first.wait_for(state="hidden")
        settle(page)


texts = {}
with app_server() as url, sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in SIZES:
        ctx = b.new_context(viewport={"width": w, "height": h})
        if TAG == "new":
            ctx.add_cookies([{"name": "pp_seen_intro", "value": "1", "url": url}])
        page = ctx.new_page()
        for name, path, tabbox, tabs in PAGES:
            page.goto(url + path)
            page.wait_for_selector(".st-key-pp_footer", timeout=90000)
            if page.locator(".js-plotly-plot").count():
                page.wait_for_selector(".js-plotly-plot[data-pp-fitted]", timeout=90000)
            settle(page, extra=1.5)
            close_intro(page)
            page.mouse.move(2, 2)
            page.screenshot(path=FIG / f"{PREFIX}_{name}_{w}x{h}.png")
            if (w, h) != SIZES[0]:
                continue
            parts = [page.evaluate(MAIN_TEXT)]
            if tabbox:
                labels = tabs if tabs is not None else [t.strip() for t in page.locator(tabbox).get_by_role("tab").all_inner_texts()]
                for t in labels:
                    page.locator(tabbox).get_by_role("tab", name=t).first.click()
                    settle(page)
                    parts.append(page.evaluate(MAIN_TEXT))
                    if name in ("explore", "map") and t == labels[-1]:
                        # the selected area card with one area chosen
                        sel = page.locator(".st-key-sel_hex").get_by_role("combobox")
                        sel.click()
                        page.keyboard.type("X-13")
                        page.keyboard.press("Enter")
                        settle(page)
                        parts.append(page.evaluate(MAIN_TEXT))
                        page.screenshot(path=FIG / f"{PREFIX}_{name}_details_{w}x{h}.png")
            texts[name] = parts
        ctx.close()
    b.close()
(ROOT / "reports" / "tables" / f"step16_{PREFIX}_text.json").write_text(json.dumps(texts, indent=1), encoding="utf-8")
print({k: sum(len(x) for x in v) for k, v in texts.items()})
