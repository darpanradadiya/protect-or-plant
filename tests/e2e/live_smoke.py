"""Smoke test of the live app on Streamlit Community Cloud, at 1366x768 and 1920x1080.

Run:  .venv/bin/python -I tests/e2e/live_smoke.py [--url URL] [--wait SECONDS]
Not collected by pytest (the file name does not start with test_). Needs internet access.

With --wait it reloads every 30 seconds until the redesigned app is served (after a push, Streamlit
Cloud takes a few minutes to redeploy). Then, at each size, it opens Explore, Rules lab and About
through the top bar and checks: the page loads, the key numbers match the official lists, no page
scroll, every panel inside the window, and no console errors from the app.
Screenshots go to reports/figures/step8_live/, results to reports/tables/step8_live.json.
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

from tests.e2e.helpers import TABLES, check_fit, metric, settle  # noqa: E402

URL = "https://protect-or-plant.streamlit.app"
SHOTS = ROOT / "reports" / "figures" / "step8_live"
SIZES = [(1366, 768), (1920, 1080)]
EXPECTED = {"Hexagons screened": "553", "Protect hexagons shown": "35", "Plant hexagons shown": "66"}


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


def open_app(page, url: str, wait: float) -> tuple[object, float]:
    """Load until the redesigned app (with its header container) is served. Returns the frame and seconds."""
    start, seen = time.time(), "nothing yet"
    while True:
        page.goto(url, wait_until="domcontentloaded", timeout=120_000)
        deadline = time.time() + 120
        while time.time() < deadline:
            wake(page)
            f = app_frame(page)
            try:
                if f.locator(".st-key-pp_header").count():
                    settle(f, timeout=120)
                    return f, time.time() - start
                if f.locator('[data-testid="stException"]').count():
                    seen = "app error: " + f.locator('[data-testid="stException"]').first.inner_text()[:300]
                    print(seen, flush=True)
                    break
                if f.locator('[data-testid="stApp"]').count() and f.locator('[data-testid="stSidebar"]').count():
                    seen = "the old app"
                    break
            except Exception:  # noqa: BLE001  (frame replaced while loading)
                pass
            time.sleep(2)
        if time.time() - start > wait:
            raise TimeoutError(f"redesigned app not served after {wait:.0f} s (last seen: {seen})")
        time.sleep(30)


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
        for w, h in SIZES:
            tag = f"{w}x{h}"
            ctx = browser.new_context(viewport={"width": w, "height": h})
            page = ctx.new_page()
            errors: list[str] = []
            page.on("console", lambda m: errors.append(f"{m.location.get('url', '')}: {m.text}")
                    if m.type == "error" else None)
            res: dict = {"pages": {}}
            try:
                frame, secs = open_app(page, args.url, args.wait)
                res["load_s"] = round(secs, 1)
                res["numbers"] = {k: metric(frame, k) for k in EXPECTED}
                assert res["numbers"] == EXPECTED, res["numbers"]
                for name in ["Explore", "Rules lab", "About"]:
                    if name != "Explore":
                        frame.get_by_test_id("stTopNavLink").filter(has_text=name).click()
                        settle(frame, timeout=120)
                    fit = check_fit(frame)
                    assert outer_scroll(page) == [0, 0], f"wrapper page scrolls: {outer_scroll(page)}"
                    slug = name.lower().split()[0]
                    page.screenshot(path=SHOTS / f"{slug}_{tag}.png")
                    res["pages"][name] = {"fits": True, "panels": len(fit["boxes"])}
                app_errors = [e for e in errors if "/~/+/" in e and "/_stcore/health" not in e
                              and "/_stcore/host-config" not in e]
                res["console_errors_app"] = app_errors
                res["console_errors_wrapper"] = len(errors) - len(app_errors)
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
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / "step8_live.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
