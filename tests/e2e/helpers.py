"""Helpers for the browser tests: screen sizes, waiting for Streamlit, the screen-fit check and map readers."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from playwright.sync_api import Browser, BrowserContext, Page

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "app") not in sys.path:
    sys.path.insert(0, str(ROOT / "app"))
import labels as L  # noqa: E402,F401  (the app's own words, so the tests follow any wording change)

INTRO_COOKIE = "pp_seen_intro"
SHOTS = ROOT / "reports" / "figures" / "test_runs" / "e2e"  # not tracked: each run saves them again
TABLES = ROOT / "reports" / "tables"
SIZES = [(1280, 720), (1366, 768), (1440, 900), (1920, 1080), (2560, 1440)]
PANELS = [".st-key-pp_header", ".st-key-pp_filters", ".st-key-pp_map", ".st-key-pp_panel", ".st-key-lab_left",
          ".st-key-lab_mid", ".st-key-lab_right", ".st-key-how_box", ".st-key-pp_footer"]
# Streamlit probes /<page>/_stcore/... before /_stcore/... when a page is opened by its own URL. Harmless.
KNOWN_NOISE = ("/_stcore/health", "/_stcore/host-config")


def settle(page: Page, extra: float = 0.6, timeout: float = 60) -> None:
    """Wait until Streamlit has finished running and every map has been fitted to its box."""
    page.wait_for_selector('[data-testid="stApp"]', timeout=timeout * 1000)
    time.sleep(0.3)  # let a rerun that was just triggered show its status first
    start = time.time()
    while time.time() - start < timeout:
        busy = page.evaluate("""() => {
          if (document.querySelector('[data-testid="stStatusWidget"]')) return 'running';
          if (document.querySelector('[data-testid="stSkeleton"]')) return 'skeleton';
          const maps = [...document.querySelectorAll('.js-plotly-plot')].filter(g => g._fullLayout && g._fullLayout.map);
          if (maps.some(g => !g.dataset.ppFitted)) return 'map';
          const stale = document.querySelector('[data-stale="true"]');
          return stale ? 'stale' : '';
        }""")
        if not busy:
            break
        time.sleep(0.1)
    time.sleep(extra)


FIT_JS = """(sels) => {
  const vw = innerWidth, vh = innerHeight, de = document.documentElement;
  const main = document.querySelector('[data-testid="stMain"]');
  window.scrollTo(0, 99999); if (main) { main.scrollTop = 99999; main.scrollLeft = 99999; }
  const moved = [scrollX, scrollY, main ? main.scrollTop : 0, main ? main.scrollLeft : 0];
  window.scrollTo(0, 0); if (main) { main.scrollTop = 0; main.scrollLeft = 0; }
  const tp = [...document.querySelectorAll('.st-key-pp_panel [data-testid="stTabPanel"]')].find(e => e.offsetHeight > 0);
  const tab = tp ? [tp.clientHeight, tp.scrollHeight] : null;
  const boxes = {};
  for (const s of sels) { const e = document.querySelector(s); if (!e) continue;
    const r = e.getBoundingClientRect(); boxes[s] = [r.left, r.top, r.right, r.bottom]; }
  return {vw, vh, doc: [de.scrollWidth, de.scrollHeight], moved, boxes, tab};
}"""


def check_fit(page: Page) -> dict:
    """No page scroll in either direction; every panel inside the window; no two panels overlap; nothing
    cut off at the bottom of the Map page's side panel (its tables and card scroll inside themselves)."""
    f = page.evaluate(FIT_JS, PANELS)
    if f["tab"]:
        assert f["tab"][1] <= f["tab"][0] + 1, f"side panel content cut off: {f['tab']}"
    assert f["moved"] == [0, 0, 0, 0], f"page scrolls: {f['moved']}"
    assert f["doc"][0] <= f["vw"] + 1 and f["doc"][1] <= f["vh"] + 1, f"document larger than window: {f['doc']}"
    assert len(f["boxes"]) >= 3, f["boxes"]
    for s, (l, t, r, b) in f["boxes"].items():
        assert l >= -1 and t >= -1 and r <= f["vw"] + 1 and b <= f["vh"] + 1, f"{s} outside the window: {l, t, r, b}"
        assert r - l > 20 and b - t > 10, f"{s} collapsed: {l, t, r, b}"
    items = list(f["boxes"].items())
    for i, (s1, a) in enumerate(items):
        for s2, b in items[i + 1:]:
            w = min(a[2], b[2]) - max(a[0], b[0])
            h = min(a[3], b[3]) - max(a[1], b[1])
            assert w <= 1 or h <= 1, f"{s1} overlaps {s2}"
    return f


def context(browser: Browser, url: str, w: int, h: int, first_visit: bool = False, **kw) -> BrowserContext:
    """A browser context at one size. Unless first_visit, the Start here guide counts as seen (its cookie is set),
    so it does not cover the page."""
    ctx = browser.new_context(viewport={"width": w, "height": h}, **kw)
    if not first_visit:
        ctx.add_cookies([{"name": INTRO_COOKIE, "value": "1", "url": url}])
    return ctx


def traces(page: Page, chart: str = "area_map") -> list[dict]:
    return page.evaluate(f"""() => {{ const gd = document.querySelector('.st-key-{chart} .js-plotly-plot');
      return gd.data.map(t => ({{name: t.name, locations: t.locations ? Array.from(t.locations) : null}})); }}""")


def metric(page: Page, label: str) -> str:
    return page.evaluate("""(label) => { for (const m of document.querySelectorAll('[data-testid="stMetric"]')) {
        const l = m.querySelector('[data-testid="stMetricLabel"]');
        if (l && l.textContent.trim() === label) return m.querySelector('[data-testid="stMetricValue"]').textContent.trim(); }
      return null; }""", label)


def active_tab(page: Page) -> str:
    return page.evaluate("""() => { const t = [...document.querySelectorAll('.st-key-pp_panel [role=tab]')]
      .find(e => e.getAttribute('aria-selected') === 'true'); return t ? t.textContent.trim() : ''; }""")


def wait_for(page: Page, fn, timeout: float = 30) -> float:
    """Poll fn(page) until it is truthy. Returns the seconds it took."""
    start = time.perf_counter()
    while time.perf_counter() - start < timeout:
        try:
            if fn(page):
                return time.perf_counter() - start
        except Exception:  # noqa: BLE001  (page busy rerendering)
            pass
        time.sleep(0.05)
    raise TimeoutError("condition not met")


def project(page: Page, lonlat: tuple[float, float], chart: str = "area_map") -> tuple[float, float]:
    """Screen pixel of a lon/lat point on a map chart."""
    x, y = page.evaluate(f"""(ll) => {{ const gd = document.querySelector('.st-key-{chart} .js-plotly-plot');
      const m = gd._fullLayout.map._subplot.map; const r = m.getCanvas().getBoundingClientRect();
      const p = m.project(ll); return [r.left + p.x, r.top + p.y]; }}""", list(lonlat))
    return x, y


def centroid(hex_id: str) -> tuple[float, float]:
    """Label point of an area from the app's own map file (largest part, vertex mean)."""
    feats = json.loads((ROOT / "data" / "app" / "hexagons_4326.geojson").read_text(encoding="utf-8"))["features"]
    g = next(f for f in feats if f["properties"]["hex_id"] == hex_id)["geometry"]
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    ring = max((p[0] for p in polys), key=len)[:-1]
    return sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)


def centroid_click(page: Page, hex_id: str, chart: str = "area_map") -> None:
    page.mouse.click(*project(page, centroid(hex_id), chart))
