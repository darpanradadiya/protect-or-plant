"""Five first-visit tasks, each done the way a newcomer would, with a click limit.

Each task starts on the Map page in a fresh browser, after the Start here guide has been closed (the guide's
"Start exploring" button is one more click on the very first visit only). Clicks are mouse clicks. Typing into
a search box counts as one typed entry. Each task checks that the answer is on screen in plain words.
Results go to reports/tables/step16_tasks.json.

Run:  .venv/bin/python -m pytest tests/e2e/test_tasks.py
"""

from __future__ import annotations

import json
import re
import time

import pytest

from tests.e2e.helpers import SHOTS, TABLES, L, active_tab, context, metric, project, centroid, settle

pytestmark = pytest.mark.e2e
SIZE = (1366, 768)
RESULTS: dict = {}


class Counter:
    """Clicks and typed entries for one task."""

    def __init__(self, page):
        self.page, self.clicks, self.typed, self.steps = page, 0, 0, []

    def click(self, locator, what: str) -> None:
        locator.click()
        self.clicks += 1
        self.steps.append(f"click {what}")
        settle(self.page)

    def click_at(self, x: float, y: float, what: str) -> None:
        self.page.mouse.click(x, y)
        self.clicks += 1
        self.steps.append(f"click {what}")
        settle(self.page)

    def type(self, text: str) -> None:
        self.page.keyboard.type(text)
        self.page.keyboard.press("Enter")
        self.typed += 1
        self.steps.append(f"type {text!r}")
        settle(self.page)


@pytest.fixture(scope="module", autouse=True)
def save_results():
    yield
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / "step16_tasks.json").write_text(json.dumps({"size": f"{SIZE[0]}x{SIZE[1]}", "tasks": RESULTS},
                                                         indent=1), encoding="utf-8")


def run(task: str, limit: int, server, browser, body) -> None:
    ctx = context(browser, server, *SIZE)
    page = ctx.new_page()
    page.goto(server)
    settle(page)
    c = Counter(page)
    t0 = time.perf_counter()
    answer = body(page, c)
    seconds = round(time.perf_counter() - t0, 1)
    SHOTS.mkdir(parents=True, exist_ok=True)
    page.mouse.move(2, 2)
    page.screenshot(path=SHOTS / f"task_{len(RESULTS) + 1}.png")
    RESULTS[task] = {"clicks": c.clicks, "typed_entries": c.typed, "click_limit": limit, "steps": c.steps,
                     "answer_on_screen": answer, "seconds": seconds, "passed": c.clicks <= limit}
    ctx.close()
    assert c.clicks <= limit, (task, c.steps)


def test_task_1_top_priority_planting_in_dorchester(server, browser):
    """Find the top-priority places to plant trees in Dorchester."""
    def body(page, c):
        c.click(page.locator(".st-key-f_nb").get_by_role("combobox"), "Choose a neighborhood")
        c.type("Dorchester")
        c.click(page.locator(".st-key-f_pri").get_by_role("radio", name=re.compile("^Plant trees: top priority")),
                "legend: Plant trees: top priority")
        rows = page.locator(".st-key-pp_panel").get_by_role("tab", name=re.compile(r"^Plant trees \(\d+\)"))
        tab = rows.inner_text().strip()
        assert tab == "Plant trees (3)" and active_tab(page) == tab, tab
        assert metric(page, L.M_PLANT) == "3"
        assert "Plant trees: top priority" in page.locator(".st-key-pp_legend").inner_text()
        return f"{tab} tab lists the 3 Dorchester areas; the map shows only them"
    run("1. Top-priority places to plant trees in Dorchester", 4, server, browser, body)


def test_task_2_why_one_area_is_flagged(server, browser):
    """Find out why one area is flagged."""
    def body(page, c):
        c.click_at(*project(page, centroid("X-13")), "a red area on the map (X-13)")
        assert active_tab(page) == L.TAB_DETAILS
        card = page.locator(".st-key-pp_card")
        text = card.inner_text()
        assert L.WHY.upper() in text.upper() and "This area was hotter than 9 in 10 Boston areas" in text
        assert card.get_by_text(L.NEXT, exact=False).first.is_visible()
        return "Area details: " + text.split("\n")[0] + ", " + re.search(r"This area was[^.]+\.", text).group(0)
    run("2. Why one area is flagged", 2, server, browser, body)


def test_task_3_where_boston_lost_trees(server, browser):
    """See where Boston lost trees from 2019 to 2024."""
    layer = "Trees gained or lost (2019 to 2024)"

    def body(page, c):
        c.click(page.locator(".st-key-layer").get_by_role("combobox"), "Color the map by")
        c.click(page.get_by_role("option", name=layer, exact=True), f"option: {layer}")
        legend = page.locator(".st-key-pp_legend").inner_text()
        assert "Brown lost trees, green gained trees" in legend
        names = page.evaluate("() => document.querySelector('.st-key-area_map .js-plotly-plot').data.map(t => t.name)")
        assert layer in names
        return "Map colored brown (lost) to green (gained), with a plain legend"
    run("3. Where Boston lost trees from 2019 to 2024", 3, server, browser, body)


def test_task_4_what_save_trees_watch_means(server, browser):
    """Find what "Save trees: watch" means."""
    meaning = L.PRIORITY[("protect", "B")].meaning

    def body(page, c):
        c.click(page.locator(".st-key-f_pri").get_by_role("radio", name=re.compile("^Save trees: watch")),
                "legend: Save trees: watch")
        assert page.locator(".st-key-pp_legend").get_by_text(meaning, exact=False).is_visible()
        return f"Under the legend: Save trees: watch: {meaning}"
    run("4. What 'Save trees: watch' means", 2, server, browser, body)


def test_task_5_stricter_heat_rule(server, browser):
    """Make the heat rule stricter and see which areas would leave the list."""
    def body(page, c):
        c.click(page.get_by_test_id("stTopNavLink").filter(has_text=L.PAGE_WHATIF), "What if? in the top bar")
        track = page.locator(".st-key-w_heat [data-testid='stSlider'] [role='group'] > div").first.bounding_box()
        c.click_at(track["x"] + track["width"] * 0.8, track["y"] + track["height"] / 2, "the heat slider, to the right")
        n = int(metric(page, L.W_M_PLANT))
        assert n < 66
        right = page.locator(".st-key-lab_right").inner_text()
        head = L.W_LEAVE_HEAD.format(n=L.areas(66 - n))
        assert head.upper() in right.upper() and "It no longer counts as hot" in right
        live = page.locator(".st-key-lab_left .pp-live").first.inner_text()
        return f"{live} {head}, each with a reason"
    run("5. A stricter heat rule: which areas would leave", 3, server, browser, body)
