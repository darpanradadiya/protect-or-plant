"""Smoke test of the live app on Streamlit Community Cloud, at 1366x768 and 1920x1080.

Run:  .venv/bin/python -I tests/e2e/live_smoke.py [--url URL] [--wait SECONDS]
Not collected by pytest (the file name does not start with test_). Needs internet access.

With --wait it tries once a minute until the redesigned app is served (after a push, Streamlit Cloud
takes a few minutes to redeploy). It keeps no page open between tries (see wait_for_new). Then, at each size, it opens Explore, Rules lab and About
through the top bar and checks: the page loads, the key numbers match the official lists, no page
scroll, every panel inside the window, and no console errors from the app. At 1366x768 it also turns the
street map off and checks that the plain map loads its label font from the app itself (status 200).
Screenshots go to reports/figures/test_runs/live/ (not tracked), results to reports/tables/step8_live.json.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from tests.e2e.helpers import KNOWN_NOISE, TABLES, check_fit, metric, settle  # noqa: E402

URL = "https://protect-or-plant.streamlit.app"
SHOTS = ROOT / "reports" / "figures" / "test_runs" / "live"  # not tracked: each run saves them again
SIZES = [(1366, 768), (1920, 1080)]
PLATFORM = ("/api/v1/", "/api/v2/")  # Streamlit Cloud's own calls on the app's host
EXPECTED = {"Hexagons screened": "553", "Protect hexagons shown": "35", "Plant hexagons shown": "66"}
# The map layers in the local code. The live app counts as updated only when it shows the same ones.
LAYERS = ast.literal_eval(re.search(r"^LAYERS = (\[.*\])$", (ROOT / "app" / "dash_common.py")
                                    .read_text(encoding="utf-8"), re.M).group(1))
NEW_MARK = ".st-key-street_map"  # the newest control (Step 10): the live app must show it too
# The newest words (Step 11): the Protect B legend text in the local code. The live app must show the same.
NEW_TEXT = re.search(r'\("protect", "B"\): \(C\["protect_light"\], "Protect B", "([^"]+)"\)',
                     (ROOT / "app" / "dash_common.py").read_text(encoding="utf-8")).group(1)


def map_style(frame) -> str:
    """"street" for the CARTO street map, "plain" for the app's own offline style."""
    return frame.evaluate("""() => { const s = document.querySelector('.st-key-explore_map .js-plotly-plot')
      .layout.map.style; return typeof s === 'string' ? 'street' : s.name; }""")


def plain_map_check(page, frame) -> dict:
    """Turn the street map off: the map must switch to the plain style and fetch its glyphs from the app."""
    glyphs: list[tuple[int, str]] = []
    page.on("response", lambda r: glyphs.append((r.status, r.url)) if "/app/static/glyphs/" in r.url else None)
    assert map_style(frame) == "street", map_style(frame)
    switch = frame.locator(".st-key-street_map [data-testid='stCheckbox'] label").first
    switch.click()
    settle(frame, timeout=120)
    deadline = time.time() + 20
    while time.time() < deadline and not glyphs:
        time.sleep(0.5)
    style = map_style(frame)
    res = {"style": style, "glyphs": sorted({f"{s} {u.split('//', 1)[-1]}" for s, u in glyphs})}
    switch.click()  # back to the street map
    settle(frame, timeout=120)
    assert style == "plain" and glyphs and {s for s, _ in glyphs} == {200}, res
    return res


def live_layers(frame) -> list[str]:
    return [t.strip() for t in frame.locator(".st-key-layer").get_by_role("radio").all_inner_texts()]


def app_frame(page):
    """Community Cloud serves the app in an iframe under /~/+/. Fall back to the page itself."""
    for f in page.frames:
        if "/~/+/" in f.url:
            return f
    return page.main_frame


def wake(page) -> None:
    """A sleeping app shows a wake-up button on the wrapper page."""
    btn = page.get_by_role("button", name="Yes, get this app back up!")
    if btn.count():
        btn.first.click()


def look(page, url: str) -> str:
    """Open the app and wait up to 2 minutes for it to settle. Returns new, old, error: ..., or loading."""
    page.goto(url, wait_until="domcontentloaded", timeout=120_000)
    deadline = time.time() + 120
    while time.time() < deadline:
        wake(page)
        f = app_frame(page)
        try:
            if f.locator(".st-key-pp_header").count():
                settle(f, timeout=120)
                if live_layers(f) != LAYERS:
                    return f"old (layers: {', '.join(live_layers(f))})"
                if not f.locator(NEW_MARK).count():
                    return "old (no street map switch)"
                legend = " ".join(f.locator(".pp-legend").first.inner_text().split())
                return "new" if NEW_TEXT in legend else "old (legend wording)"
            if f.locator('[data-testid="stException"]').count():
                return "error: " + " ".join(f.locator('[data-testid="stException"]').first.inner_text().split())[:300]
            if f.locator('[data-testid="stApp"]').count() and f.locator('[data-testid="stSidebar"]').count():
                return "old"
        except Exception:  # noqa: BLE001  (frame replaced while loading)
            pass
        time.sleep(2)
    return "loading"


def wait_for_new(browser, url: str, wait: float) -> float:
    """Try in a fresh browser context, close it, and stay away 60 seconds between tries. Streamlit drops its
    cached compiled scripts only when no session is connected, so a check that keeps a page open can hold an
    old version in place after a push."""
    start = time.time()
    while True:
        ctx = browser.new_context(viewport={"width": 1366, "height": 768})
        try:
            state = look(ctx.new_page(), url)
        finally:
            ctx.close()
        print(f"{time.time() - start:5.0f} s: {state}", flush=True)
        if state == "new":
            return time.time() - start
        if time.time() - start > wait:
            raise TimeoutError(f"redesigned app not served after {wait:.0f} s (last seen: {state})")
        time.sleep(60)


def outer_scroll(page) -> list[int]:
    return page.evaluate("() => [document.documentElement.scrollWidth - innerWidth,"
                         " document.documentElement.scrollHeight - innerHeight]")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=URL)
    ap.add_argument("--wait", type=float, default=0, help="seconds to wait for the new version")
    args = ap.parse_args()
    SHOTS.mkdir(parents=True, exist_ok=True)
    out: dict = {"url": args.url, "checked": time.strftime("%Y-%m-%d %H:%M"), "sizes": {}}
    ok = True
    with sync_playwright() as p:
        browser = p.chromium.launch()
        if args.wait:
            out["redeploy_wait_s"] = round(wait_for_new(browser, args.url, args.wait))
        for w, h in SIZES:
            tag = f"{w}x{h}"
            ctx = browser.new_context(viewport={"width": w, "height": h})
            page = ctx.new_page()
            errors: list[str] = []
            page.on("console", lambda m: errors.append((m.location.get("url", ""), m.text))
                    if m.type == "error" else None)
            res: dict = {"pages": {}}
            try:
                t0 = time.time()
                state = look(page, args.url)
                assert state == "new", state
                frame = app_frame(page)
                res["load_s"] = round(time.time() - t0, 1)
                res["numbers"] = {k: metric(frame, k) for k in EXPECTED}
                assert res["numbers"] == EXPECTED, res["numbers"]
                res["layers"] = live_layers(frame)
                assert res["layers"] == LAYERS, res["layers"]
                if (w, h) == SIZES[0]:
                    res["plain_map"] = plain_map_check(page, frame)
                for name in ["Explore", "Rules lab", "About"]:
                    if name != "Explore":
                        frame.get_by_test_id("stTopNavLink").filter(has_text=name).click()
                        settle(frame, timeout=120)
                    fit = check_fit(frame)
                    assert outer_scroll(page) == [0, 0], f"wrapper page scrolls: {outer_scroll(page)}"
                    slug = name.lower().split()[0]
                    page.screenshot(path=SHOTS / f"{slug}_{tag}.png")
                    res["pages"][name] = {"fits": True, "panels": len(fit["boxes"])}
                # The app's own errors come from its host. The platform's calls (its status widget, and its
                # /api/v1 and /api/v2 calls for visitors who are not signed in) are counted apart.
                host = args.url.split("//", 1)[-1].split("/", 1)[0]
                app_errors = [f"{u}: {t}" for u, t in errors if (not u or host in u)
                              and not any(n in u for n in KNOWN_NOISE + PLATFORM)]
                res["console_errors_app"] = app_errors
                res["console_errors_other"] = len(errors) - len(app_errors)
                assert not app_errors, app_errors
                res["result"] = "pass"
            except Exception as e:  # noqa: BLE001
                ok = False
                res["result"] = f"fail: {e}"
                page.screenshot(path=SHOTS / f"failure_{tag}.png")
            out["sizes"][tag] = res
            print(tag, res.get("result"), res.get("load_s"), list(res["pages"]))
            ctx.close()
        browser.close()
    out["expected_layers"] = LAYERS
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / "step8_live.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
