"""Smoke test of the live app on Streamlit Community Cloud, at 1366x768 and 1920x1080.

Run:  .venv/bin/python -I tests/e2e/live_smoke.py [--url URL] [--wait SECONDS]
Not collected by pytest (the file name does not start with test_). Needs internet access.

With --wait it tries once a minute until the redesigned app is served (after a push, Streamlit Cloud
takes a few minutes to redeploy). It keeps no page open between tries (see wait_for_new). Then, at each size,
it opens Map, What if? and How it works through the top bar and checks: the page loads, the key numbers match
the main lists, the legend shows the five priority names, no page scroll, every panel inside the window, and
no console errors from the app. The Start here guide counts as seen (its cookie is set), and is closed if it
opens anyway. At 1366x768 it also sets the background map to Plain and checks that the plain map loads its
label font from the app itself (status 200).
Screenshots go to reports/figures/test_runs/live/ (not tracked), results to reports/tables/step8_live.json.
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

from tests.e2e.helpers import INTRO_COOKIE, KNOWN_NOISE, TABLES, L, check_fit, metric, settle  # noqa: E402

URL = "https://protect-or-plant.streamlit.app"
SHOTS = ROOT / "reports" / "figures" / "test_runs" / "live"  # not tracked: each run saves them again
SIZES = [(1366, 768), (1920, 1080)]
PLATFORM = ("/api/v1/", "/api/v2/")  # Streamlit Cloud's own calls on the app's host
EXPECTED = {L.M_PLANT: "66", L.M_PROTECT: "35"}
# The legend in the local code (app/labels.py). The live app counts as updated only when it shows the same.
LEGEND = [f"{p.name} ({n})" for p, n in zip(L.PRIORITY.values(), [47, 16, 3, 15, 20])]
NEW_MARK = ".st-key-basemap"  # the newest control (Step 16): the live app must show it too
NEW_TEXT = L.HEADER[L.PAGE_MAP][0]  # the newest words (Step 16): the Map page title


def map_style(frame) -> str:
    """"street" for the CARTO street map, "plain" for the app's own offline style."""
    return frame.evaluate("""() => { const s = document.querySelector('.st-key-area_map .js-plotly-plot')
      .layout.map.style; return typeof s === 'string' ? 'street' : s.name; }""")


def plain_map_check(page, frame) -> dict:
    """Set the background map to Plain: the map must switch to the plain style and fetch its glyphs from the app."""
    glyphs: list[tuple[int, str]] = []
    page.on("response", lambda r: glyphs.append((r.status, r.url)) if "/app/static/glyphs/" in r.url else None)
    assert map_style(frame) == "street", map_style(frame)
    frame.locator(".st-key-basemap").get_by_role("radio", name=L.BASEMAP_PLAIN, exact=True).click()
    settle(frame, timeout=120)
    deadline = time.time() + 20
    while time.time() < deadline and not glyphs:
        time.sleep(0.5)
    style = map_style(frame)
    res = {"style": style, "glyphs": sorted({f"{s} {u.split('//', 1)[-1]}" for s, u in glyphs})}
    frame.locator(".st-key-basemap").get_by_role("radio", name=L.BASEMAP_STREETS, exact=True).click()
    settle(frame, timeout=120)
    assert style == "plain" and glyphs and {s for s, _ in glyphs} == {200}, res
    return res


def live_legend(frame) -> list[str]:
    return [t.strip() for t in frame.locator(".st-key-f_pri").get_by_role("radio").all_inner_texts()]


def close_guide(frame) -> None:
    """Close the Start here guide if it opened (it should not: its cookie is set)."""
    if frame.get_by_role("dialog").count():
        frame.get_by_role("button", name=L.INTRO_GO).click()
        settle(frame, timeout=120)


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
                close_guide(f)
                title = " ".join(f.locator(".st-key-pp_header").inner_text().split())
                if NEW_TEXT not in title:
                    return "old (page title)"
                if not f.locator(NEW_MARK).count():
                    return "old (no background map switch)"
                return "new" if live_legend(f) == LEGEND else f"old (legend: {live_legend(f)})"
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
        ctx = new_context(browser, url, 1366, 768)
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


def new_context(browser, url: str, w: int, h: int):
    """A browser context in which the Start here guide counts as seen (the app's cookie on the app's host)."""
    ctx = browser.new_context(viewport={"width": w, "height": h})
    host = url.split("//", 1)[-1].split("/", 1)[0]
    ctx.add_cookies([{"name": INTRO_COOKIE, "value": "1", "domain": host, "path": "/"}])
    return ctx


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
            ctx = new_context(browser, args.url, w, h)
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
                res["legend"] = live_legend(frame)
                assert res["legend"] == LEGEND, res["legend"]
                if (w, h) == SIZES[0]:
                    res["plain_map"] = plain_map_check(page, frame)
                for name in [L.PAGE_MAP, L.PAGE_WHATIF, L.PAGE_HOW]:
                    if name != L.PAGE_MAP:
                        frame.get_by_test_id("stTopNavLink").filter(has_text=name).click()
                        settle(frame, timeout=120)
                    fit = check_fit(frame)
                    assert outer_scroll(page) == [0, 0], f"wrapper page scrolls: {outer_scroll(page)}"
                    slug = re.sub(r"[^a-z]+", "_", name.lower()).strip("_")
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
    out["expected_legend"] = LEGEND
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / "step8_live.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
