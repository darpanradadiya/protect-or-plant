"""Rehearse the presentation's live demo on the dashboard and save a screenshot of each step.

Run:  .venv/bin/python -I tests/e2e/demo_shots.py [--url URL]
Not collected by pytest. Needs internet access for the live app (the default URL).

It follows the demo script in presentation/speaker_script.md (slide 21), with the same clicks, at 1366x768:
1. Explore, as it opens: the top line and the four numbers.
2. Map layer Heat, then Tree cover change, then back to Lists.
3. The Street map switch off: the plain map (what the app shows with no internet). Then back on.
4. Plant list tab: click the X-13 row. The map outlines it and its reason shows under the list.
5. Protect list tab (for the backup slides), then a click on P-28 on the map: the Selected hexagon card.
6. Rules lab: hot cutoff to 85 percent. Hexagons are dropped. Then Reset.
7. About.
Each step checks that the app did what the script says. Screenshots go to presentation/figures/demo_*.png
(the slides use them as backups if the live app is slow). Results go to reports/tables/step9_demo.json.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from tests.e2e.helpers import TABLES, active_tab, centroid, metric, project, settle, traces, wait_for  # noqa: E402
from tests.e2e.live_smoke import URL, app_frame, look, map_style  # noqa: E402

OUT = ROOT / "presentation" / "figures"
SIZE = (1366, 768)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=URL)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    log: dict = {"url": args.url, "checked": time.strftime("%Y-%m-%d %H:%M"), "size": f"{SIZE[0]}x{SIZE[1]}",
                 "steps": {}}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        # Twice the pixels, so the screenshots stay sharp at full slide width.
        ctx = browser.new_context(viewport={"width": SIZE[0], "height": SIZE[1]}, device_scale_factor=2)
        page = ctx.new_page()
        t0 = time.time()
        state = look(page, args.url)
        assert state == "new", state
        f = app_frame(page)
        log["load_s"] = round(time.time() - t0, 1)
        off = (0.0, 0.0)
        if f != page.main_frame:  # the app sits in an iframe: page clicks need its offset
            box = f.frame_element().bounding_box()
            off = (box["x"], box["y"])

        def click(x: float, y: float) -> None:
            page.mouse.click(x + off[0], y + off[1])
            settle(f)

        def shot(name: str, note: str) -> None:
            page.mouse.move(2, 2)  # no hover tooltip in the picture
            time.sleep(0.3)
            page.screenshot(path=OUT / f"demo_{name}.png")
            log["steps"][name] = note
            print(name, note, flush=True)

        def press(scope: str, label: str) -> None:
            f.locator(scope).get_by_role("radio", name=label, exact=True).click()
            settle(f)

        # 1. Explore as it opens
        nums = {k: metric(f, k) for k in ["Hexagons screened", "Protect hexagons shown", "Plant hexagons shown",
                                          "People in shown hexagons"]}
        assert nums["Hexagons screened"] == "553" and nums["Plant hexagons shown"] == "66", nums
        shot("1_explore", f"four numbers: {nums}")

        # 2. Layers
        for layer, name in [("Heat", "2_heat"), ("Tree cover change", "3_change")]:
            press(".st-key-layer", layer)
            assert layer in [t["name"] for t in traces(f)], layer
            shot(name, f"layer {layer}")
        press(".st-key-layer", "Lists")

        # 3. Street map off: the plain map. Then back on.
        switch = f.locator(".st-key-street_map [data-testid='stCheckbox'] label").first
        assert map_style(f) == "street", map_style(f)
        switch.click()
        settle(f, timeout=120)
        wait_for(f, lambda fr: map_style(fr) == "plain")
        time.sleep(2)  # let the plain style draw its labels
        shot("4_plain_map", "Street map off: plain map")
        switch.click()
        settle(f, timeout=120)
        wait_for(f, lambda fr: map_style(fr) == "street")
        log["steps"]["4b_street_on"] = "Street map back on"

        # 4. Plant list: click the X-13 row (the first row)
        assert active_tab(f) == "Plant list"
        grid = f.locator(".st-key-plant_table [data-testid='stDataFrame']").bounding_box()
        first = f.locator(".st-key-plant_table [data-testid='glide-cell-1-0']").text_content()
        assert first == "X-13", first
        stack = f.evaluate("() => document.querySelector('.st-key-plant_table .dvn-stack').getBoundingClientRect().height")
        row_h = stack / 67  # header plus 66 rows
        click(grid["x"] + 16, grid["y"] + 1.5 * row_h)
        assert [t["locations"] for t in traces(f) if t["name"] == "Selected"] == [["X-13"]]
        reason = f.locator(".st-key-plant_detail").inner_text()
        assert "X-13" in reason, reason
        shot("5_x13_row", "X-13 row: outlined on the map, full reason under the list")

        # 5. Protect list tab, then P-28 on the map
        f.locator(".st-key-pp_panel").get_by_role("tab", name="Protect list", exact=True).click()
        settle(f)
        shot("6_protect_tab", "Protect list tab")
        x, y = project(f, centroid("P-28"))
        click(x, y)
        wait_for(f, lambda fr: active_tab(fr) == "Selected hexagon")
        card = f.locator(".st-key-pp_card").inner_text()
        assert "P-28" in card or "Protect A" in card, card[:200]
        shot("7_p28_card", "P-28 card: " + " ".join(card.split())[:160])

        # 6. Rules lab: hot cutoff to 85, then Reset
        f.get_by_test_id("stTopNavLink").filter(has_text="Rules lab").click()
        settle(f)
        slider = f.locator(".st-key-lab_heat").get_by_role("slider")
        slider.focus()
        for _ in range(5):
            page.keyboard.press("ArrowRight")
        wait_for(f, lambda fr: metric(fr, "Plant list, hexagons") not in (None, "66"))
        settle(f)
        n85 = metric(f, "Plant list, hexagons")
        mid = f.locator(".st-key-lab_mid").inner_text()
        shot("8_rules_85", f"hot cutoff 85: plant list {n85} hexagons")
        log["rules_85"] = {"plant_hexagons": n85, "panel": " ".join(mid.split())[:300]}
        f.get_by_role("button", name="Reset to the official cutoffs").click()
        settle(f)
        assert metric(f, "Plant list, hexagons") == "66"
        log["steps"]["8b_reset"] = "Reset: plant list back to 66"

        # 7. About
        f.get_by_test_id("stTopNavLink").filter(has_text="About").click()
        settle(f)
        shot("9_about", "About page")
        browser.close()
    log["result"] = "pass"
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / "step9_demo.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    print("demo rehearsal passed in", log["load_s"], "s first load")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
