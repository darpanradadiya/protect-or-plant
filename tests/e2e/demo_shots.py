"""Rehearse the presentation's live demo on the dashboard and save a screenshot of each step.

Run:  .venv/bin/python -I tests/e2e/demo_shots.py [--url URL]
Not collected by pytest. Needs internet access for the live app (the default URL).

The demo (slide 21 of the deck) runs the five first-visit tasks of tests/e2e/test_tasks.py, at 1366x768:
1. The Map page as it opens: the question, the key with the five priority names and the three numbers.
2. The Start here guide, opened with its button, then closed (backup only).
3. Task 1: Choose a neighborhood, Dorchester, then Plant trees: top priority in the key. Three areas remain.
4. Task 2: Clear filters, then a click on X-13 on the map. Area details shows the full reason.
5. Task 3: Color the map by Trees gained or lost (2019 to 2024). Then back to Recommendations.
6. Task 4: Save trees: watch in the key. Its meaning shows under the key. A second click shows every group.
7. Task 5: What if? The heat rule moves from 80 to 85 out of 100. Areas would leave the list. Then back.
8. The Background map set to Plain: the map the app shows with no internet (backup only). Then Streets.
9. How it works (backup only).
Each step checks that the app did what the script says. Screenshots go to presentation/figures/demo_*.png
(the backup slides use them if the live app is slow). Results go to reports/tables/step9_demo.json.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from tests.e2e.helpers import TABLES, L, active_tab, centroid, metric, project, settle, wait_for  # noqa: E402
from tests.e2e.live_smoke import URL, app_frame, look, map_style  # noqa: E402

OUT = ROOT / "presentation" / "figures"
SIZE = (1366, 768)
TREES = "Trees gained or lost (2019 to 2024)"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=URL)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    log: dict = {"url": args.url, "checked": time.strftime("%Y-%m-%d %H:%M"), "size": f"{SIZE[0]}x{SIZE[1]}",
                 "steps": {}, "clicks": {}}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        # Twice the pixels, so the screenshots stay sharp at full slide width.
        ctx = browser.new_context(viewport={"width": SIZE[0], "height": SIZE[1]}, device_scale_factor=2)
        page = ctx.new_page()
        t0 = time.time()
        state = look(page, args.url)  # closes the Start here guide, which opens on this first visit
        assert state == "new", state
        f = app_frame(page)
        log["load_s"] = round(time.time() - t0, 1)
        off = (0.0, 0.0)
        if f != page.main_frame:  # the app sits in an iframe: page clicks need its offset
            box = f.frame_element().bounding_box()
            off = (box["x"], box["y"])
        clicks = {"n": 0}

        def click(locator) -> None:
            locator.click()
            clicks["n"] += 1
            settle(f)

        def click_at(x: float, y: float) -> None:
            page.mouse.click(x + off[0], y + off[1])
            clicks["n"] += 1
            settle(f)

        def shot(name: str, note: str) -> None:
            page.mouse.move(2, 2)  # no hover tooltip in the picture
            time.sleep(0.4)
            page.screenshot(path=OUT / f"demo_{name}.png")
            log["steps"][name] = note
            print(name, note, flush=True)

        def task(name: str) -> None:
            log["clicks"][name] = clicks["n"]
            clicks["n"] = 0

        def key(name: str):
            return f.locator(".st-key-f_pri").get_by_role("radio", name=re.compile("^" + re.escape(name)))

        # 1. The Map page as it opens
        nums = {k: metric(f, k) for k in [L.M_PLANT, L.M_PROTECT, L.M_PEOPLE]}
        assert nums[L.M_PLANT] == "66" and nums[L.M_PROTECT] == "35", nums
        legend = [t.strip() for t in f.locator(".st-key-f_pri").get_by_role("radio").all_inner_texts()]
        log["map"] = {"numbers": nums, "key": legend}
        shot("1_map", f"three numbers {nums}; key {legend}")

        # 2. The Start here guide (backup only)
        f.get_by_role("button", name=L.START, exact=True).click()
        f.get_by_role("dialog").wait_for(timeout=20_000)
        time.sleep(0.8)
        shot("2_start_here", "Start here guide, step 1 of 3")
        f.get_by_role("dialog").get_by_role("button", name=L.INTRO_GO).click()
        settle(f)
        clicks["n"] = 0

        # 3. Task 1: top-priority places to plant trees in Dorchester
        click(f.locator(".st-key-f_nb").get_by_role("combobox"))
        page.keyboard.type("Dorchester")
        page.keyboard.press("Enter")
        settle(f)
        click(key(L.PRIORITY[("plant", "1")].name))
        tab = active_tab(f)
        assert tab == L.TAB_PLANT.format(n=3), tab
        rows = f.locator(".st-key-pp_panel [role=tabpanel]").first.inner_text()
        log["task1"] = {"tab": tab, "panel": " ".join(rows.split())[:300]}
        shot("3_dorchester", f"Dorchester, Plant trees: top priority: {tab}")
        task("1_dorchester")

        # 4. Task 2: why is X-13 flagged?
        click(f.get_by_role("button", name=L.CLEAR, exact=True))
        assert metric(f, L.M_PLANT) == "66", metric(f, L.M_PLANT)
        x, y = project(f, centroid("X-13"))
        click_at(x, y)
        wait_for(f, lambda fr: active_tab(fr) == L.TAB_DETAILS)
        card = f.locator(".st-key-pp_card").inner_text()
        assert "X-13" in card and "hotter than 9 in 10 Boston areas" in card, card[:300]
        log["task2"] = {"card": " ".join(card.split())[:900]}
        shot("4_x13_details", "X-13 Area details: " + " ".join(card.split())[:160])
        task("2_x13")

        # 5. Task 3: where Boston lost trees
        click(f.locator(".st-key-layer").get_by_role("combobox"))
        click(f.get_by_role("option", name=TREES, exact=True))
        legend3 = f.locator(".st-key-pp_legend").inner_text()
        assert "lost" in legend3.lower(), legend3
        log["task3"] = {"legend": " ".join(legend3.split())[:300]}
        shot("5_tree_change", f"Color the map by: {TREES}")
        task("3_trees")
        f.locator(".st-key-layer").get_by_role("combobox").click()
        f.get_by_role("option", name=L.LAYER_REC, exact=True).click()
        settle(f)
        clicks["n"] = 0

        # 6. Task 4: what "Save trees: watch" means
        watch = L.PRIORITY[("protect", "B")]
        click(key(watch.name))
        assert f.locator(".st-key-pp_legend").get_by_text(watch.meaning, exact=False).is_visible()
        log["task4"] = {"meaning": watch.meaning, "tab": active_tab(f)}
        shot("6_save_watch", f"{watch.name}: {watch.meaning}")
        task("4_watch")
        key(watch.name).click()  # a second click shows every group again
        settle(f)

        # 7. Task 5: a stricter heat rule on What if?
        click(f.get_by_test_id("stTopNavLink").filter(has_text=L.PAGE_WHATIF))
        slider = f.locator(".st-key-w_heat").get_by_role("slider")
        slider.focus()
        for _ in range(5):  # 80 to 85 out of 100
            page.keyboard.press("ArrowRight")
        wait_for(f, lambda fr: metric(fr, L.W_M_PLANT) not in (None, "66"))
        settle(f)
        n85 = metric(f, L.W_M_PLANT)
        live = f.locator(".st-key-lab_left .pp-live").first.inner_text()
        right = f.locator(".st-key-lab_right").inner_text()
        head = L.W_LEAVE_HEAD.format(n=L.areas(66 - int(n85)))
        assert head.upper() in right.upper(), right[:200]
        shot("7_whatif_85", f"heat rule 85: plant list {n85} areas; {live}")
        log["rules_85"] = {"plant_hexagons": n85, "live": live, "leave": head,
                           "panel": " ".join(right.split())[:400]}
        task("5_whatif")
        f.get_by_role("button", name=L.W_RESET).click()
        settle(f)
        assert metric(f, L.W_M_PLANT) == "66"
        log["steps"]["7b_reset"] = "Back to the main rules: plant list back to 66"

        # 8. The plain map (backup only)
        f.get_by_test_id("stTopNavLink").filter(has_text=L.PAGE_MAP).click()
        settle(f)
        assert map_style(f) == "street", map_style(f)
        f.locator(".st-key-basemap").get_by_role("radio", name=L.BASEMAP_PLAIN, exact=True).click()
        settle(f, timeout=120)
        wait_for(f, lambda fr: map_style(fr) == "plain")
        time.sleep(2)  # let the plain style draw its labels
        shot("8_plain_map", "Background map: Plain")
        f.locator(".st-key-basemap").get_by_role("radio", name=L.BASEMAP_STREETS, exact=True).click()
        settle(f, timeout=120)
        wait_for(f, lambda fr: map_style(fr) == "street")

        # 9. How it works (backup only)
        f.get_by_test_id("stTopNavLink").filter(has_text=L.PAGE_HOW).click()
        settle(f)
        shot("9_how_it_works", "How it works page")
        browser.close()
    log["result"] = "pass"
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / "step9_demo.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    print("demo rehearsal passed in", log["load_s"], "s first load; clicks per task:", log["clicks"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
