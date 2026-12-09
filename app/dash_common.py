"""Shared data, words, map, legend, layout and filter helpers for the dashboard pages.

Colors come from src/plot_style.py and rules from src/rules.py. Nothing here copies them.
Maps use Plotly with the free CARTO basemap, so no API key or token is needed. With no internet (or with the Street map
switch off) the maps use a plain style instead. Its tier label font and empty icon sheet are served by the app itself
(app/static; the font comes from src/build_glyphs.py), so the plain map needs nothing from the internet.

Layout rule: on screens from 1280x720 to 2560x1440 no page scrolls. The page fills the window
(CSS window units), long content scrolls inside its own panel, and the base font scales with the window.
"""

from __future__ import annotations

import json
import os
import re
import sys
import textwrap
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOADED_MTIME = Path(__file__).stat().st_mtime  # app.py reloads this module when the file is newer (see there)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402
from matplotlib import colormaps  # noqa: E402
from matplotlib.colors import to_hex  # noqa: E402

from src import plot_style as ps  # noqa: E402
from src.rules import BASELINE, FIELD_CHECK, Rules  # noqa: E402
from src.scoring import SQFT_PER_ACRE, build_lists, explain_hexagon, heat_words, list_ids, sat_words  # noqa: E402

DATA = ROOT / "data"
SCORED = DATA / "processed" / "hex_scored.csv"
MASTER = DATA / "processed" / "hex_master.csv"
APP_DATA = DATA / "app"
DATA_LOG = DATA / "DATA_LOG.csv"
FINDINGS = ROOT / "reports" / "findings_log.md"

MAP_STYLE = "carto-positron"  # free vector street map, no token
STREET_MAP_LABEL = "Street map"
TILE_CHECK_URL = "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json"
# Streamlit static serving (.streamlit/config.toml). MapLibre needs both tokens. The font name sits in the query
# string, which the server ignores: a space in the path ("Open Sans Regular") gives 404 on Streamlit Cloud.
GLYPH_PATH = "app/static/glyphs/{range}.pbf?font={fontstack}"
SPRITE_PATH = "app/static/sprite/plain"  # an empty icon sheet, so MapLibre never looks for one online
REPO_URL = "https://github.com/darpanradadiya/protect-or-plant"
GROUP = "Project Group 2"
AUTHORS = ["Darpan Radadiya", "Hyun Jin Kim", "Jierong Zhang", "Kuan-Yu Chen"]  # this order everywhere
HEX_WORDS = "A hexagon is a 62-acre tile. Boston is split into 682 of them."

__all__ = ["BASELINE", "FIELD_CHECK", "Rules", "SQFT_PER_ACRE", "build_lists", "explain_hexagon", "heat_words",
           "list_ids", "sat_words", "ps"]

C = ps.LIST_COLOR
# (list, tier) -> fill color, short label, plain words. Plant Tier 3 is white with an orange edge.
TIERS = {
    ("plant", "1"): (C["plant_dark"], "Plant 1", "still hot from space"),
    ("plant", "2"): (C["plant_light"], "Plant 2", "mixed, or unclear at the shore"),
    ("plant", "3"): ("#ffffff", "Plant 3", "not confirmed from space"),
    ("protect", "A"): (C["protect_dark"], "Protect A", "lost at least 1 point in both periods"),
    ("protect", "B"): (C["protect_light"], "Protect B", "lost at least 1 point from 2019 to 2024, but not also from 2014 to 2019"),
}
TIER3_EDGE = C["plant_light"]
TIER_CODES = [f"{lst}:{tier}" for lst, tier in TIERS]
TIER_NAMES = {k: f"{v[1]}: {v[2]}" for k, v in TIERS.items()}
SAT_STATUS_WORDS = {"still_hot": "Still hot", "mixed": "Middling", "unclear_shoreline": "Unclear (shoreline)",
                    "not_confirmed": "Not confirmed", "": ""}
MASTER_EXTRA = ["heat_am_temp_f_2019", "heat_ev_temp_f_2019", "heat_am_hi_f_2019", "heat_ev_hi_f_2019",
                "lc_impervious_pct_2024", "svi_poc_share", "svi_older_share", "children_share_u18", "svi_disab_share",
                "canopy_pct_2014", "hex_area_ac", "pz_ej", "pz_holc", "pz_low_canopy"]
TEXT_COLS = ["list", "tier", "reason", "exclusion_reason", "special_area", "stability_label", "field_check_note",
             "satellite_status", "neighborhood"]

# ---------------------------------------------------------------- filters (shared by the map and the panel)
ALL_NB = "All neighborhoods"
LIST_OPTIONS = ["Both lists", "Plant list", "Protect list"]
LAYERS = ["Lists", "Tree cover", "Tree cover change", "Heat", "Satellite heat", "Low income"]
PANEL_TABS = ["Plant list", "Protect list", "Selected hexagon"]
EXPLORE_DEFAULTS = {"f_nb": ALL_NB, "f_list": "Both lists", "f_tiers": TIER_CODES, "layer": "Lists", "zone": False,
                    "plant_lens": False, "sel_hex": None}


def tier_options(list_choice: str) -> list[str]:
    want = {"Both lists": ("plant", "protect"), "Plant list": ("plant",), "Protect list": ("protect",)}[list_choice]
    return [c for c in TIER_CODES if c.split(":")[0] in want]


def tier_label(code: str) -> str:
    return TIERS[tuple(code.split(":"))][1]


def init_explore_state() -> None:
    """Defaults for the Explore filters. Widgets use persist_state="session", so values survive page changes."""
    for k, v in EXPLORE_DEFAULTS.items():
        st.session_state.setdefault(k, list(v) if isinstance(v, list) else v)
    opts = tier_options(st.session_state["f_list"])
    if any(t not in opts for t in st.session_state["f_tiers"]):
        st.session_state["f_tiers"] = opts


def on_list_change() -> None:
    """A new list choice selects all of its tiers, so the tier pills always match the list."""
    st.session_state["f_tiers"] = tier_options(st.session_state.get("f_list") or "Both lists")


def reset_explore() -> None:
    for k, v in EXPLORE_DEFAULTS.items():
        st.session_state[k] = list(v) if isinstance(v, list) else v
    st.session_state["panel_tab"] = PANEL_TABS[0]


def selected_hex(event) -> str | None:
    """hex_id of the first clicked hexagon in a plotly_chart selection event, if any."""
    try:
        points = event["selection"]["points"]
    except (KeyError, TypeError):
        try:
            points = event.selection["points"]
        except (AttributeError, KeyError, TypeError):
            return None
    for p in points:
        if p.get("location"):
            return p["location"]
        cd = p.get("customdata")
        if isinstance(cd, (list, tuple)) and len(cd) > 1:
            return cd[1]
    return None


def on_map_select(map_key: str) -> None:
    """Map click: open that hexagon in the Selected hexagon tab."""
    h = selected_hex(st.session_state.get(map_key))
    if h and h in load_hexes().index:
        st.session_state["sel_hex"] = h
        st.session_state["panel_tab"] = "Selected hexagon"


def on_row_select(table_key: str) -> None:
    """List row click: that hexagon becomes the selected one and is outlined on the map."""
    rows = (st.session_state.get(table_key) or {}).get("selection", {}).get("rows", [])
    ids = st.session_state.get(f"{table_key}_ids", [])
    if rows and rows[0] < len(ids):
        st.session_state["sel_hex"] = ids[rows[0]]


# ---------------------------------------------------------------- data
@st.cache_data(show_spinner=False)
def load_hexes() -> pd.DataFrame:
    """All 682 hexagons: Step 4 scores plus a few context columns from the master table."""
    s = pd.read_csv(SCORED, index_col="hex_id", dtype={"tier": str})
    m = pd.read_csv(MASTER, index_col="hex_id", usecols=["hex_id", *MASTER_EXTRA])
    df = s.join(m)
    for c in TEXT_COLS:
        df[c] = df[c].fillna("").astype(str)
    return df


@st.cache_data(show_spinner=False)
def baseline() -> tuple[pd.DataFrame, dict]:
    out = build_lists(load_hexes(), BASELINE)
    return out, out.attrs["cutoffs"]


@st.cache_data(show_spinner=False)
def run_rules(rules: Rules) -> tuple[pd.DataFrame, dict]:
    out = build_lists(load_hexes(), rules)
    return out, out.attrs["cutoffs"]


@st.cache_data(show_spinner=False)
def load_geo(name: str) -> dict:
    return json.loads((APP_DATA / f"{name}_4326.geojson").read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def hex_features() -> dict:
    return {f["properties"]["hex_id"]: f for f in load_geo("hexagons")["features"]}


@st.cache_data(show_spinner=False)
def geo_subset(ids: tuple) -> dict:
    """Only the shapes a trace needs, so each map sends every hexagon shape once."""
    feats = hex_features()
    return {"type": "FeatureCollection", "features": [feats[h] for h in ids]}


@st.cache_data(show_spinner=False)
def centroids() -> pd.DataFrame:
    """Label point per hexagon: the vertex mean of its largest part (clipped edge tiles can have several parts)."""
    def area(ring: np.ndarray) -> float:
        x, y = ring[:, 0], ring[:, 1]
        return abs(float(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))) / 2

    rows = {}
    for h, f in hex_features().items():
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        ring = max((np.array(p[0], dtype=float) for p in polys), key=area)
        rows[h] = (float(ring[:-1, 0].mean()), float(ring[:-1, 1].mean()))
    return pd.DataFrame.from_dict(rows, orient="index", columns=["lon", "lat"])


def _bounds() -> tuple[float, float, float, float]:
    """West, south, east, north of all 682 hexagons."""
    xs, ys = [], []
    for f in load_geo.__wrapped__("hexagons")["features"]:
        g = f["geometry"]
        for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            ring = np.array(poly[0], dtype=float)
            xs += [ring[:, 0].min(), ring[:, 0].max()]
            ys += [ring[:, 1].min(), ring[:, 1].max()]
    return float(min(xs)), float(min(ys)), float(max(xs)), float(max(ys))


def fit_zoom(bounds: tuple, width: float, height: float, pad: float = 8) -> float:
    """Web Mercator zoom (512 px tiles, as MapLibre uses) that fits bounds into a width x height box."""
    w, s, e, n = bounds
    merc = lambda lat: np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))  # noqa: E731
    zx = np.log2((width - 2 * pad) * 360 / (512 * (e - w)))
    zy = np.log2((height - 2 * pad) * 2 * np.pi / (512 * (merc(n) - merc(s))))
    return float(min(zx, zy))


BOSTON_BOUNDS = _bounds()
BOSTON_CENTER = {"lon": (BOSTON_BOUNDS[0] + BOSTON_BOUNDS[2]) / 2, "lat": (BOSTON_BOUNDS[1] + BOSTON_BOUNDS[3]) / 2}
BOSTON_ZOOM = round(fit_zoom(BOSTON_BOUNDS, 730, 370), 2)  # the map box at 1280x720

# Fit every map to Boston once it has a size, and again when the window resizes, until the user moves the map.
# The same script gives text-only scroll panels a tab stop.
# MapLibre's fitBounds gets an originalEvent tag, so Plotly stores the view as a user view (uirevision keeps it
# when filters change). A double-click goes back to this fitted view.
FIT_JS = """<script>
(() => {
  if (window.__ppFit) return; window.__ppFit = true;
  const B = [[%(w)f, %(s)f], [%(e)f, %(n)f]];
  const fit = gd => {
    const sub = gd._fullLayout && gd._fullLayout.map && gd._fullLayout.map._subplot;
    const m = sub && sub.map;
    if (!m || !m.isStyleLoaded || !m.isStyleLoaded()) return;
    const c = m.getCanvas(), key = c.clientWidth + "x" + c.clientHeight;
    if (c.clientWidth < 80 || c.clientHeight < 80) return;
    if (gd.__ppMap !== m) { gd.__ppMap = m; gd.__ppUser = false; gd.__ppKey = null; }
    if (!gd.__ppHooked) {
      gd.__ppHooked = true;
      gd.on("plotly_relayout", ev => {
        if (!gd.__ppFitting && ev && Object.keys(ev).some(k => k.startsWith("map."))) gd.__ppUser = true; });
    }
    if (gd.__ppUser || gd.__ppKey === key) return;
    gd.__ppFitting = true;
    try { m.fitBounds(B, {padding: 8, animate: false}, {originalEvent: {type: "pp-fit"}}); }
    finally { gd.__ppFitting = false; }
    const ctr = m.getCenter();
    sub.viewInitial = {center: {lon: ctr.lng, lat: ctr.lat}, zoom: m.getZoom(), bearing: 0, pitch: 0};
    gd.__ppKey = key; gd.dataset.ppFitted = key;
  };
  // Scroll panels with only text get a tab stop and a name, so keyboard users can scroll them (WCAG 2.1.1).
  const regions = {"pp_card": "Selected hexagon details"};
  const label = () => Object.entries(regions).forEach(([k, name]) => document.querySelectorAll(".st-key-" + k)
    .forEach(e => { if (!e.hasAttribute("tabindex")) { e.tabIndex = 0; e.setAttribute("role", "region");
      e.setAttribute("aria-label", name); } }));
  setInterval(() => { document.querySelectorAll(".js-plotly-plot").forEach(gd => { try { fit(gd); } catch (e) {} });
    label(); }, 300);
})();
</script>""" % dict(zip("wsen", BOSTON_BOUNDS))


@st.cache_data(show_spinner=False)
def outline_lines(name: str, only: str | None = None) -> tuple[list, list]:
    """Polygon rings as one line trace (lon, lat lists split by None). only = one feature name."""
    lons, lats = [], []
    for f in load_geo(name)["features"]:
        if only and f["properties"].get("name") != only:
            continue
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for poly in polys:
            for ring in poly:
                lons += [p[0] for p in ring] + [None]
                lats += [p[1] for p in ring] + [None]
    return lons, lats


@st.cache_data(show_spinner=False)
def data_log() -> pd.DataFrame:
    return pd.read_csv(DATA_LOG)


@st.cache_data(show_spinner=False)
def findings() -> pd.DataFrame:
    rows = []
    for line in FINDINGS.read_text(encoding="utf-8").splitlines():
        if re.match(r"^\| F\d+ ", line):
            rows.append([c.strip() for c in line.strip().strip("|").split("|")][:5])
    return pd.DataFrame(rows, columns=["ID", "Step", "What", "Evidence", "How handled"])


# ---------------------------------------------------------------- words
def pct(x: float, digits: int = 0) -> str:
    return "" if pd.isna(x) else f"{x:.{digits}f}%"


def share_pct(x: float, digits: int = 0) -> str:
    return "" if pd.isna(x) else f"{100 * x:.{digits}f}%"


def cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def wrap(text: str, width: int = 58) -> str:
    return "<br>".join(textwrap.wrap(text, width)) if text else ""


def list_label(lst: str, tier: str) -> str:
    return TIER_NAMES.get((lst, tier), "Not on a list")


def stability_words(label: str, kept, n) -> str:
    if not label:
        return ""
    return f"{label.capitalize()}, kept in {int(kept)} of {int(n)} tests" if pd.notna(kept) else label


def hover_text(df: pd.DataFrame, out: pd.DataFrame) -> pd.Series:
    """One HTML hover label per hexagon for a build_lists result."""
    rows = []
    for h, r in df.iterrows():
        if not r["in_analysis"]:
            why = r["exclusion_reason"].replace(";", ", ").replace("_", " ")
            rows.append(f"<b>{h}</b> · {r['neighborhood']}<br>Not screened ({why})")
            continue
        lst, tier, reason = out.at[h, "list"], out.at[h, "tier"], out.at[h, "reason"]
        heat_rank = out.at[h, "heat_rank"] if "heat_rank" in out.columns else r["heat_rank_air_a"]
        lines = [f"<b>{h}</b> · {r['neighborhood']}",
                 f"Tree cover 2024: {pct(r['canopy_pct_2024'])} (change 2019 to 2024: {r['canopy_chg_pts_1924']:+.1f} points)",
                 cap(heat_words(heat_rank)),
                 f"Satellite heat 2024 and 2025: {SAT_STATUS_WORDS.get(r['satellite_status'], '') or 'not checked'}",
                 f"Low income share: {share_pct(r['svi_lowinc_share']) or 'no residents'}",
                 f"<b>{list_label(lst, tier)}</b>"]
        if reason:
            lines.append(wrap(reason))
        rows.append("<br>".join(lines))
    return pd.Series(rows, index=df.index)


@st.cache_data(show_spinner=False)
def hover_for(rules: Rules) -> pd.Series:
    out, _ = run_rules(rules)
    return hover_text(load_hexes(), out)


# ---------------------------------------------------------------- colors
def colorscale(cmap_key: str, n: int = 11, start: float = 0.08) -> list:
    """Plotly colorscale from the plot_style colormap for that meaning (canopy, heat, change, equity)."""
    cm = colormaps[ps.CMAP[cmap_key]]
    pos = np.linspace(0, 1, n)
    vals = pos if cmap_key == "change" else start + (1 - start) * pos
    return [[float(p), to_hex(cm(float(v)))] for p, v in zip(pos, vals)]


def discrete_scale(colors: list[str]) -> list:
    """Stepped colorscale: z = 0, 1, ... k-1 maps to colors[z]."""
    k = len(colors)
    scale = []
    for i, c in enumerate(colors):
        scale += [[i / k, c], [(i + 1) / k, c]]
    return scale


# ---------------------------------------------------------------- map
NUMERIC = {  # layer -> (column, colormap, legend title, low label, high label, scale to percent)
    "Tree cover": ("canopy_pct_2024", "canopy", "Tree cover in 2024, percent of land", "0%", "70% or more", 1),
    # The protect list's key input. Brown to green diverging colors, white = little change.
    "Tree cover change": ("canopy_chg_pts_1924", "change",
                          "Tree cover change 2019 to 2024, in percentage points: brown = lost cover, green = gained",
                          "Lost 4 or more", "Gained 4 or more", 1),
    "Heat": ("heat_rank_air_a", "heat", "Air temperature, July 2019: hotter than this share of screened hexagons",
             "0% (coolest)", "100% (hottest)", 100),
    "Satellite heat": ("lst_rank_recent_a", "heat",
                       "Ground heat from space, summers 2024 and 2025: warmer than this share of screened hexagons",
                       "0% (coolest)", "100% (warmest)", 100),
    "Low income": ("svi_lowinc_share", "equity", "Share of residents with low income (context only, never a rule)",
                   "0%", "60% or more", 100),
}
ZMAX = {"Tree cover": 70, "Tree cover change": 4, "Heat": 100, "Satellite heat": 100, "Low income": 60}
# Change is centered on 0. Plus or minus 4 points covers about 98 percent of screened hexagons.
ZMIN = {"Tree cover change": -4}


def _hex_trace(ids, z, scale, hover, *, zmin=0.0, zmax=1.0, line_color=ps.HEX_EDGE, line_width=0.4,
               opacity=0.88, name="", hoverable=True) -> go.Choroplethmap:
    ids = list(ids)
    return go.Choroplethmap(
        geojson=geo_subset(tuple(ids)), featureidkey="properties.hex_id", locations=ids, z=z, colorscale=scale,
        zmin=zmin, zmax=zmax, showscale=False, name=name,
        marker={"line": {"color": line_color, "width": line_width}, "opacity": opacity},
        # Keep every hexagon's look when one is clicked (Plotly would fade the others).
        selected={"marker": {"opacity": opacity}}, unselected={"marker": {"opacity": opacity}},
        customdata=np.column_stack([hover.loc[ids], ids]) if ids else None,
        hovertemplate="%{customdata[0]}<extra></extra>" if hoverable else None,
        hoverinfo=None if hoverable else "skip",
    )


def _flat(ids, color, hover, **kw) -> go.Choroplethmap:
    return _hex_trace(ids, [0] * len(list(ids)), [[0, color], [1, color]], hover, **kw)


@st.cache_data(ttl=300, show_spinner=False)
def _tiles_reachable() -> bool:
    try:
        import requests
        return requests.head(TILE_CHECK_URL, timeout=2).ok
    except Exception:  # no internet, a blocked host or a proxy refusal all mean the same thing here
        return False


def street_map_available() -> bool:
    """Can the free street map load? Checked from the server, at most every 5 minutes.

    POP_BASEMAP=street or POP_BASEMAP=plain skips the check (tests, and demos on a network that blocks the tiles).
    """
    force = os.environ.get("POP_BASEMAP", "auto").strip().lower()
    if force in ("street", "plain"):
        return force == "street"
    return _tiles_reachable()


def use_street_map() -> bool:
    """Street tiles when they can load and the Street map switch is on. Otherwise the plain map."""
    return street_map_available() and bool(st.session_state.get("street_map", True))


def static_base(url: str) -> str:
    """The folder the app is served from, as an absolute URL ending in "/", or "/" when it is unknown.

    Locally that is the site root. Streamlit Community Cloud serves the app under /~/+/, and a bare /app/static
    there redirects to a sign-in page, so the prefix is kept (and added if the browser URL lacks it)."""
    try:
        u = urllib.parse.urlsplit(url or "")
        if not (u.scheme and u.netloc):
            return "/"
        base = urllib.parse.urljoin(f"{u.scheme}://{u.netloc}{u.path or '/'}", ".")  # drop a page name
        if u.netloc.endswith(".streamlit.app") and "/~/+/" not in base:
            base = f"{u.scheme}://{u.netloc}/~/+/"
        return base
    except Exception:  # noqa: BLE001
        return "/"


def static_url(path: str) -> str:
    """Absolute URL of a file the app serves itself (app/static), so the plain map needs no internet.
    MapLibre loads glyphs and sprites by absolute URL."""
    try:
        url = st.context.url
    except Exception:  # no browser context (for example in AppTest)
        url = ""
    return static_base(url) + path


def plain_style() -> dict:
    """A MapLibre style with no tiles: a flat background, with glyphs from this app for the tier labels."""
    # Plotly drops empty objects when it updates a figure, and MapLibre rejects a style with no "sources", so the
    # style carries one empty data source.
    empty = {"type": "geojson", "data": {"type": "FeatureCollection", "features": []}}
    return {"version": 8, "id": "plain", "name": "plain", "sources": {"plain-empty": empty},
            "glyphs": static_url(GLYPH_PATH),
            "sprite": static_url(SPRITE_PATH),
            "layers": [{"id": "plain-bg", "type": "background", "paint": {"background-color": ps.PLAIN_MAP_BG}}]}


def map_figure(df: pd.DataFrame, out: pd.DataFrame, hover: pd.Series, layer: str = "Lists", *,
               tiers: list[str] | None = None, neighborhood: str | None = None, zone: bool = False,
               selected: str | None = None, changes: dict | None = None, plain: bool = False) -> go.Figure:
    """The one map. Every hexagon is always drawn, so the view (fit to Boston) never jumps when filters change.

    layer: one of LAYERS. tiers: list:tier codes to color on the Lists layer. neighborhood: dim the others.
    changes: {"kept": ids, "added": ids, "dropped": ids, "list": "plant" or "protect"} for the Rules lab.
    plain: no street tiles (see use_street_map), so the map also works offline.
    """
    fig = go.Figure()
    screened = df.index[df["in_analysis"]]
    excluded = df.index[~df["in_analysis"]]
    if len(excluded):
        fig.add_trace(_flat(excluded, ps.EXCLUDED, hover, opacity=0.7, name="Not screened"))

    if changes is not None:
        n = changes["list"]
        groups = [("kept", C[f"{n}_dark"], ps.HEX_EDGE, 0.4), ("added", C[f"{n}_light"], ps.HEX_EDGE, 0.4),
                  ("dropped", "#ffffff", ps.INK, 2.2)]
        rest = screened.difference(pd.Index([h for g, *_ in groups for h in changes[g]]))
        fig.add_trace(_flat(rest, "#ffffff", hover, line_color="#c8c8c8", line_width=0.5, opacity=0.35, name="Other"))
        for g, color, edge, width in groups:
            if changes[g]:
                fig.add_trace(_flat(sorted(changes[g]), color, hover, line_color=edge, line_width=width, opacity=0.92,
                                    name=g.capitalize()))
    elif layer == "Lists":
        codes = (out.loc[screened, "list"] + ":" + out.loc[screened, "tier"]).where(out.loc[screened, "list"] != "", "")
        show = codes.isin(tiers if tiers is not None else TIER_CODES)
        listed, other = screened[show], screened[~show]
        fig.add_trace(_flat(other, "#ffffff", hover, line_color="#c8c8c8", line_width=0.5, opacity=0.35,
                            name="Other screened"))
        if len(listed):
            order = [c for c in TIER_CODES]
            z = [order.index(codes[h]) for h in listed]
            is3 = [codes[h] == "plant:3" for h in listed]
            fig.add_trace(_hex_trace(listed, z, discrete_scale([TIERS[tuple(c.split(":"))][0] for c in order]), hover,
                                     zmin=0, zmax=len(order), name="Listed",
                                     line_color=[TIER3_EDGE if t else ps.HEX_EDGE for t in is3],
                                     line_width=[2.5 if t else 0.4 for t in is3], opacity=0.92))
            # Tier letters on the map, so a tier never depends on color alone.
            dark = codes[listed].isin(["plant:1", "protect:A"])
            for ids, ink in [(listed[dark.values], "#ffffff"), (listed[~dark.values], ps.INK)]:
                if len(ids):
                    cen = centroids().loc[ids]
                    fig.add_trace(go.Scattermap(lon=cen["lon"], lat=cen["lat"], mode="text", hoverinfo="skip",
                                                name="Tier labels", text=[tier_label(codes[h]).split()[-1] for h in ids],
                                                textfont={"size": 10, "color": ink}))
    else:
        col, cmap, *_ , scale_to = NUMERIC[layer]
        values = df.loc[screened, col] * scale_to
        has = screened[values.notna()]
        nodata = screened[values.isna()]
        if len(nodata):
            fig.add_trace(_flat(nodata, "#ffffff", hover, line_color="#9a9a9a", line_width=0.8, opacity=0.9,
                                name="No value"))
        fig.add_trace(_hex_trace(has, values.loc[has], colorscale(cmap), hover, zmin=ZMIN.get(layer, 0), zmax=ZMAX[layer],
                                 name=layer))

    lon, lat = outline_lines("neighborhoods")
    fig.add_trace(go.Scattermap(lon=lon, lat=lat, mode="lines", line={"color": ps.NEIGHBORHOOD_EDGE, "width": 0.8},
                                hoverinfo="skip", name="Neighborhoods"))
    if neighborhood and neighborhood != ALL_NB:
        outside = df.index[df["neighborhood"] != neighborhood]
        fig.add_trace(_flat(outside, "#ffffff", hover, line_width=0, opacity=0.6, name="Dimmed", hoverable=False))
        lon, lat = outline_lines("neighborhoods", only=neighborhood)
        fig.add_trace(go.Scattermap(lon=lon, lat=lat, mode="lines", line={"color": ps.INK, "width": 2.6},
                                    hoverinfo="skip", name="Chosen neighborhood"))
    if zone:
        lon, lat = outline_lines("priority_zone")
        fig.add_trace(go.Scattermap(lon=lon, lat=lat, mode="lines", line={"color": ps.ZONE_EDGE, "width": 2.2},
                                    hoverinfo="skip", name="Priority zone"))
    if selected and selected in df.index:
        fig.add_trace(_flat([selected], "rgba(0,0,0,0)", hover, line_color="#000000", line_width=4, opacity=1,
                            name="Selected"))
    fig.update_layout(
        # Plotly cannot auto-fit a map that holds choropleth traces, so the figure starts on Boston at a zoom that
        # fits a laptop map box, and FIT_JS (below) refits it to the real box size once it is drawn.
        map={"style": plain_style() if plain else MAP_STYLE, "center": BOSTON_CENTER, "zoom": BOSTON_ZOOM},
        showlegend=False, uirevision="keep",
        margin={"l": 0, "r": 0, "t": 0, "b": 0}, dragmode="pan",
        hoverlabel={"bgcolor": "white", "font": {"size": 13}, "align": "left"},
    )
    return fig


MAP_CONFIG = {"scrollZoom": True, "displaylogo": False, "displayModeBar": False, "responsive": True}


# ---------------------------------------------------------------- legends (HTML, next to the map)
def _swatch(color: str, edge: str = "#9a9a9a", width: float = 1) -> str:
    return (f'<span class="pp-sw" style="background:{color};border:{width}px solid {edge}"></span>')


def legend_lists(tiers: list[str], counts: dict) -> str:
    items = []
    for code in TIER_CODES:
        fill, short, words = TIERS[tuple(code.split(":"))]
        edge, width = (TIER3_EDGE, 2.5) if code == "plant:3" else ("#9a9a9a", 1)
        off = "" if code in tiers else " pp-off"
        items.append(f'<span class="pp-li{off}">{_swatch(fill, edge, width)}<b>{short.split()[-1]}</b>&nbsp;'
                     f'{short.split()[0]}: {words} ({counts.get(code, 0)})</span>')
    items.append(f'<span class="pp-li">{_swatch(ps.EXCLUDED)}Gray: not screened</span>')
    return '<div class="pp-legend" role="note" aria-label="Map legend">' + "".join(items) + "</div>"


def legend_numeric(layer: str) -> str:
    col, cmap, title, lo, hi, _ = NUMERIC[layer]
    stops = ", ".join(c for _, c in colorscale(cmap))
    return ('<div class="pp-legend" role="note" aria-label="Map legend">'
            f'<span class="pp-li"><b>{title}</b></span>'
            f'<span class="pp-li">{lo}<span class="pp-grad" style="background:linear-gradient(90deg,{stops})"></span>{hi}</span>'
            f'<span class="pp-li">{_swatch("#ffffff", "#9a9a9a")}No value</span>'
            f'<span class="pp-li">{_swatch(ps.EXCLUDED)}Not screened</span></div>')


def legend_changes(n: str, counts: dict) -> str:
    name = "plant" if n == "plant" else "protect"
    items = [(C[f"{n}_dark"], "#9a9a9a", 1, f"Kept on the {name} list ({counts['kept']})"),
             (C[f"{n}_light"], "#9a9a9a", 1, f"Added ({counts['added']})"),
             ("#ffffff", ps.INK, 2.5, f"Dropped, white with a dark edge ({counts['dropped']})"),
             (ps.EXCLUDED, "#9a9a9a", 1, "Not screened")]
    return ('<div class="pp-legend" role="note" aria-label="Map legend">'
            + "".join(f'<span class="pp-li">{_swatch(c, e, w)}{t}</span>' for c, e, w, t in items) + "</div>")


def map_extras_legend(zone: bool, neighborhood: str | None, plain: bool = False) -> str:
    bits = ['<span class="pp-li"><span class="pp-sw" style="border:3px solid #000;background:transparent"></span>'
            'Black edge: selected hexagon</span>']
    if plain:
        bits.append('<span class="pp-li">Plain map: no streets or place names</span>')
    if neighborhood and neighborhood != ALL_NB:
        bits.append(f'<span class="pp-li">Faded: outside {neighborhood}</span>')
    if zone:
        bits.append('<span class="pp-li"><span class="pp-line"></span>Priority zone (comparison only)</span>')
    bits.append('<span class="pp-li pp-hint">Scroll to zoom, drag to move, double-click to reset.</span>')
    return '<div class="pp-legend pp-legend2">' + "".join(bits) + "</div>"


# ---------------------------------------------------------------- layout
CSS = """
<style>
/* Scale all text with the window: 14 px on a 1280x720 laptop, about 22 px on a 2560x1440 projector. */
html { font-size: clamp(14px, calc(6px + 1.1vmin), 22px) !important; }
:root { --pp-head: 3.75rem; }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none !important; }
[data-testid="stElementContainer"]:has(> .stHtml > style), [data-testid="stElementContainer"]:has(> .stHtml > script) { display: none; }
[data-testid="stMainBlockContainer"] { max-width: 100% !important; padding: calc(var(--pp-head) + 0.35rem) 1.1rem 0.3rem !important; }
/* The page is one column that exactly fills the window. Only the body grows; its panels scroll inside. */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {
  height: calc(100dvh - var(--pp-head) - 0.65rem); gap: 0.45rem; flex-wrap: nowrap; }
[data-testid="stLayoutWrapper"]:has(> .st-key-pp_body), .st-key-pp_body > [data-testid="stLayoutWrapper"], [data-testid="stLayoutWrapper"]:has(> .st-key-pp_map), [data-testid="stLayoutWrapper"]:has(> .st-key-pp_panel), [data-testid="stLayoutWrapper"]:has(> .st-key-pp_card), [data-testid="stLayoutWrapper"]:has(> .st-key-lab_left), [data-testid="stLayoutWrapper"]:has(> .st-key-lab_mid), [data-testid="stLayoutWrapper"]:has(> .st-key-lab_right), [data-testid="stLayoutWrapper"]:has(> .st-key-about_box) {
  flex: 1 1 0 !important; min-height: 0 !important; display: flex; flex-direction: column; }
.st-key-pp_body { flex: 1 1 0 !important; min-height: 0 !important; }
.st-key-pp_body > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] { flex: 1 1 0; min-height: 0; flex-wrap: nowrap; align-items: stretch; }
.st-key-pp_body [data-testid="stColumn"] { min-height: 0; display: flex; flex-direction: column; }
.st-key-pp_body [data-testid="stColumn"] > [data-testid="stVerticalBlock"] { flex: 1 1 0; min-height: 0; flex-wrap: nowrap; }
.st-key-pp_map, .st-key-pp_panel, .st-key-pp_card, .st-key-lab_left, .st-key-lab_mid, .st-key-lab_right, .st-key-about_box { flex: 1 1 0 !important; min-height: 0 !important; flex-wrap: nowrap !important; }
.st-key-pp_map [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]),
.st-key-lab_mid [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]) { flex: 1 1 0; min-height: 0; }
.st-key-lab_left, .st-key-pp_card { overflow-y: auto; }
/* List tables fill what is left of their tab. Streamlit gives a stretch table a 25rem minimum, which on short
   screens pushed the row detail below the panel edge. */
.st-key-plant_table, .st-key-protect_table { flex: 1 1 0 !important; min-height: 7rem !important; }
.st-key-plant_table .stDataFrameResizable, .st-key-protect_table .stDataFrameResizable,
.st-key-plant_table .stDataFrameGlideDataEditor, .st-key-protect_table .stDataFrameGlideDataEditor { min-height: 0 !important; }
/* Compact header and numbers. */
.st-key-pp_header { align-items: center; }
.pp-title { font-size: 1.3rem; font-weight: 700; color: #222; line-height: 1.2; margin: 0; }
.pp-sub { font-size: 0.85rem; color: #3d3d3d; line-height: 1.3; margin: 0.1rem 0 0; }
.pp-narrow { display: none; font-size: 0.8rem; color: #3d3d3d; }
[data-testid="stMetric"] { padding: 0; }
[data-testid="stMetricLabel"] p { font-size: 0.75rem !important; color: #3d3d3d; }
[data-testid="stMetricValue"] { font-size: 1.35rem !important; line-height: 1.2; }
.pp-foot { font-size: 0.75rem; color: #4a4a4a; margin: 0; }
/* Streamlit Cloud draws a fixed badge (about 120 px) in the bottom right corner. Keep the Source code link clear of it. */
.st-key-pp_footer { min-height: 0; padding-right: max(8rem, 125px); }
.st-key-pp_footer [data-testid="stLinkButton"] a { font-size: 0.75rem; min-height: 0; padding: 0 0.3rem; }
.st-key-pp_titlebox { flex: 1 1 auto; min-width: 16rem; }
.st-key-pp_filters .st-key-f_nb { flex: 0 0 15rem !important; width: 15rem !important; }
/* Legends. */
.pp-legend { display: flex; flex-wrap: wrap; gap: 0.15rem 0.9rem; font-size: 0.78rem; color: #222; line-height: 1.35; }
.pp-legend2 { color: #3d3d3d; }
.pp-li { display: inline-flex; align-items: center; gap: 0.3rem; white-space: nowrap; }
.pp-off { opacity: 0.45; text-decoration: line-through; }
.pp-hint { color: #4a4a4a; }
.pp-sw { display: inline-block; width: 0.95rem; height: 0.95rem; border-radius: 2px; box-sizing: border-box; }
.pp-grad { display: inline-block; width: 7rem; height: 0.7rem; border: 1px solid #9a9a9a; border-radius: 2px; }
.pp-line { display: inline-block; width: 1.2rem; border-top: 2px solid #000; }
.pp-note { font-size: 0.8rem; color: #3d3d3d; margin: 0; line-height: 1.35; }
.st-key-about_box [data-testid="stMarkdownContainer"] { max-width: 85ch; }
.st-key-pp_card [data-testid="stMarkdownContainer"] p, .st-key-pp_card li { font-size: 0.9rem; }
/* Streamlit draws captions at 60% opacity, below 4.5:1 contrast. */
[data-testid="stCaptionContainer"] { opacity: 1 !important; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: #4a4a4a !important; }
/* Visible keyboard focus everywhere. */
:focus-visible { outline: 3px solid #1a1a1a !important; outline-offset: 2px; }
/* Narrow windows: stack and scroll down (never sideways), and say so. Panels get window-based heights. */
@media (max-width: 1023px) {
  [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] { height: auto !important; }
  .st-key-pp_header, .st-key-pp_metrics, .st-key-pp_filters, .st-key-pp_footer { flex-wrap: wrap !important; }
  [data-testid="stLayoutWrapper"]:has(> .st-key-pp_body), [data-testid="stLayoutWrapper"]:has(> .st-key-pp_map), [data-testid="stLayoutWrapper"]:has(> .st-key-pp_panel), [data-testid="stLayoutWrapper"]:has(> .st-key-pp_card), [data-testid="stLayoutWrapper"]:has(> .st-key-lab_left), [data-testid="stLayoutWrapper"]:has(> .st-key-lab_mid), [data-testid="stLayoutWrapper"]:has(> .st-key-lab_right), [data-testid="stLayoutWrapper"]:has(> .st-key-about_box), .st-key-pp_body > [data-testid="stLayoutWrapper"] { flex: 0 0 auto !important; height: auto !important; }
  .st-key-pp_body { flex: 0 0 auto !important; height: auto !important; }
  .st-key-pp_body > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] {
    flex: 0 0 auto !important; flex-direction: column !important; flex-wrap: nowrap !important; height: auto !important; }
  .st-key-pp_body [data-testid="stColumn"] { width: 100% !important; min-width: 100% !important; flex: 0 0 auto !important; }
  .st-key-pp_body [data-testid="stColumn"] > [data-testid="stVerticalBlock"] { flex: 0 0 auto !important; }
  .st-key-pp_map, .st-key-lab_mid { flex: 0 0 auto !important; height: max(26rem, 70vh) !important; }
  .st-key-pp_panel, .st-key-lab_right { flex: 0 0 auto !important; height: max(30rem, 80vh) !important; }
  .st-key-about_box { flex: 0 0 auto !important; height: max(30rem, 85vh) !important; }
  .st-key-lab_left, .st-key-pp_card { flex: 0 0 auto !important; height: auto !important; overflow: visible; }
  .st-key-pp_panel .st-key-pp_card { flex: 1 1 0 !important; height: auto !important; overflow-y: auto; }
  .pp-narrow { display: block; }
}
</style>
"""

PAGE_HELP = {
    "Explore": "Find places to check first. Pick a layer or a filter, then click a hexagon or a list row to see "
               "why it is flagged.",
    "Rules lab": "Move a cutoff to see how the lists would change. The official lists stay the same.",
    "About": "How the lists are made, where the data comes from, and the limits of the tool.",
}


def inject_css() -> None:
    """Layout CSS and the map fit script (our own fixed code, no user input)."""
    st.html(CSS + FIT_JS, unsafe_allow_javascript=True)


@st.dialog("How to use this dashboard")
def how_to() -> None:
    st.markdown(
        "1. **Choose what to see.** Pick a map layer, then filter by neighborhood, list and tier. The numbers, "
        "the map and the lists all follow the filters.\n"
        "2. **Click to learn why.** Click a hexagon on the map, or a row in a list. The Selected hexagon tab "
        "explains in plain words why it is or is not listed.\n"
        "3. **Test the rules.** Open the Rules lab and move a cutoff to see which places would join or leave a "
        "list. Download any list as a CSV file from its tab.")
    st.caption("Each hexagon is a 62-acre tile. A listed hexagon is a place to look first, not a planting order.")


def header(page: str, metrics: list[tuple[str, str, str]] | None = None) -> None:
    """Title and one plain instruction line, optional key numbers, and the How to use button."""
    with st.container(key="pp_header", horizontal=True, vertical_alignment="center", gap="medium", wrap=False):
        with st.container(key="pp_titlebox", gap=None):
            st.html(f'<p class="pp-title">Protect or Plant: Boston trees and heat</p>'
                    f'<p class="pp-sub">{PAGE_HELP[page]}</p>'
                    '<p class="pp-narrow">Narrow window: the layout stacks, so scroll to see everything.</p>')
        if metrics:
            with st.container(key="pp_metrics", horizontal=True, gap="medium", width="content", wrap=False):
                for label, value, help_ in metrics:
                    st.metric(label, value, help=help_, width="content")
        if st.button("How to use", key="help_btn", icon=":material/help:", help="A short 3-step guide."):
            how_to()


def footer() -> None:
    with st.container(key="pp_footer", horizontal=True, vertical_alignment="center", gap="medium", wrap=False):
        st.html('<p class="pp-foot">A screening tool, not a final decision: a listed hexagon is a place to look '
                'first, before any site visit or planting plan. Data sources and dates are on the About page.</p>')
        st.link_button("Source code", REPO_URL, icon=":material/code:", type="tertiary",
                       help="The code, data outputs and report on GitHub.")
