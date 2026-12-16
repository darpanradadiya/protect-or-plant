"""Shared data, map, legend, layout and filter helpers for the dashboard pages. Every visible word comes from
app/labels.py.

Colors come from src/plot_style.py and rules from src/rules.py. Nothing here copies them.
Maps use Plotly with the free CARTO basemap, so no API key or token is needed. With no internet (or with the
Background map set to Plain) the maps use a plain style instead. Its label font and empty icon sheet are served by
the app itself (app/static; the font comes from src/build_glyphs.py), so the plain map needs nothing from the
internet. The plain map prints neighborhood names, since it has no street names.

Layout rule: on screens from 1280x720 to 2560x1440 no page scrolls. The page fills the window
(CSS window units), long content scrolls inside its own panel, and the base font scales with the window.
"""

from __future__ import annotations

import json
import os
import sys
import textwrap
import urllib.parse
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = Path(__file__).resolve().parent
LOADED_MTIME = Path(__file__).stat().st_mtime  # app.py reloads this module when the file is newer (see there)
for p in (ROOT, APP):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402
from matplotlib import colormaps  # noqa: E402
from matplotlib.colors import to_hex  # noqa: E402

import labels as L  # noqa: E402
from src import plot_style as ps  # noqa: E402
from src.rules import BASELINE, FIELD_CHECK, Rules  # noqa: E402
from src.scoring import SQFT_PER_ACRE, build_lists, list_ids  # noqa: E402

DATA = ROOT / "data"
SCORED = DATA / "processed" / "hex_scored.csv"
MASTER = DATA / "processed" / "hex_master.csv"
APP_DATA = DATA / "app"
DATA_LOG = DATA / "DATA_LOG.csv"

MAP_STYLE = "carto-positron"  # free vector street map, no token
TILE_CHECK_URL = "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json"
# Streamlit static serving (.streamlit/config.toml). MapLibre needs both tokens. The font name sits in the query
# string, which the server ignores: a space in the path ("Open Sans Regular") gives 404 on Streamlit Cloud.
GLYPH_PATH = "app/static/glyphs/{range}.pbf?font={fontstack}"
SPRITE_PATH = "app/static/sprite/plain"  # an empty icon sheet, so MapLibre never looks for one online
REPO_URL = "https://github.com/darpanradadiya/protect-or-plant"
FINDINGS_URL = REPO_URL + "/blob/main/reports/findings_log.md"
INTRO_COOKIE = "pp_seen_intro"

__all__ = ["BASELINE", "FIELD_CHECK", "Rules", "SQFT_PER_ACRE", "build_lists", "list_ids", "ps", "L"]

# ---------------------------------------------------------------- the five priority groups
C = ps.LIST_COLOR
SAVE_EDGE = ps.INK  # save areas carry a dark edge, plant areas a white one: a cue that does not need color
GROUPS = ["plant:1", "plant:2", "plant:3", "protect:A", "protect:B"]  # internal codes, never shown
GROUP_STYLE = {  # fill, edge color, edge width (px)
    "plant:1": (C["plant_dark"], ps.HEX_EDGE, 0.5),
    "plant:2": (C["plant_light"], ps.HEX_EDGE, 0.5),
    "plant:3": ("#ffffff", C["plant_light"], 2.6),
    "protect:A": (C["protect_dark"], SAVE_EDGE, 1.4),
    "protect:B": (C["protect_light"], SAVE_EDGE, 1.4),
}
SHOW_CODES = {L.SHOW_BOTH: GROUPS, L.LIST_SHORT["plant"]: GROUPS[:3], L.LIST_SHORT["protect"]: GROUPS[3:]}


def group(code: str) -> L.Priority:
    return L.PRIORITY[tuple(code.split(":"))]


def code_of(lst: str, tier: str) -> str:
    return f"{lst}:{tier}" if lst else ""


# ---------------------------------------------------------------- filters (shared by the map and the panel)
MAP_DEFAULTS = {"f_nb": L.NB_ALL, "f_show": L.SHOW_BOTH, "f_pri": None, "layer": L.LAYER_REC, "zone": False,
                "plant_lens": False, "sel_hex": None}


def init_map_state() -> None:
    """Defaults for the Map filters. Widgets use persist_state="session", so values survive page changes."""
    for k, v in MAP_DEFAULTS.items():
        st.session_state.setdefault(k, v)


def shown_codes() -> list[str]:
    pri = st.session_state.get("f_pri")
    return [pri] if pri else list(SHOW_CODES[st.session_state.get("f_show") or L.SHOW_BOTH])


def _follow_list(lst: str) -> None:
    """Open that list's tab in the side panel, unless Area details is open."""
    if tab_role(st.session_state.get("panel_tab")) != "details":
        st.session_state["panel_tab"] = lst


def on_show_change() -> None:
    """A new Show choice clears a single group picked in the legend and opens that list's tab."""
    st.session_state["f_pri"] = None
    st.session_state.pop("show_before_pick", None)
    show = st.session_state.get("f_show")
    for lst, name in L.LIST_SHORT.items():
        if show == name:
            _follow_list(lst)


def on_pri_change() -> None:
    """Picking a group in the legend moves Show to that group's list, so the two controls always agree.
    Clicking the group again shows every group, with Show back where it was before the pick."""
    ss = st.session_state
    pri = ss.get("f_pri")
    if pri:
        ss.setdefault("show_before_pick", ss.get("f_show") or L.SHOW_BOTH)
        lst = pri.split(":")[0]
        ss["f_show"] = L.LIST_SHORT[lst]
        _follow_list(lst)
    else:
        ss["f_show"] = ss.pop("show_before_pick", None) or L.SHOW_BOTH


def clear_filters() -> None:
    for k, v in MAP_DEFAULTS.items():
        st.session_state[k] = v
    st.session_state.pop("show_before_pick", None)
    st.session_state["panel_tab"] = "plant"


def tab_labels(n_plant: int, n_protect: int) -> dict:
    """Side panel tab labels by role. The list tabs carry their counts, so the labels change with the filters."""
    return {"plant": L.TAB_PLANT.format(n=n_plant), "protect": L.TAB_PROTECT.format(n=n_protect),
            "details": L.TAB_DETAILS}


def tab_role(value: str | None) -> str:
    """The role of a stored tab value: a role name, or a label from an earlier run with other counts."""
    v = value or "plant"
    if v in ("plant", "protect", "details"):
        return v
    if v == L.TAB_DETAILS:
        return "details"
    return "protect" if v.startswith(L.TAB_PROTECT.split("(")[0]) else "plant"


def selected_hex(event) -> str | None:
    """hex_id of the first clicked area in a plotly_chart selection event, if any."""
    try:
        pts = event["selection"]["points"]
    except (KeyError, TypeError):
        try:
            pts = event.selection["points"]
        except (AttributeError, KeyError, TypeError):
            return None
    for p in pts:
        if p.get("location"):
            return p["location"]
        cd = p.get("customdata")
        if isinstance(cd, (list, tuple)) and len(cd) > 1:
            return cd[1]
    return None


def on_map_select(map_key: str) -> None:
    """Map click: open that area in the Area details tab."""
    h = selected_hex(st.session_state.get(map_key))
    if h and h in load_hexes().index:
        st.session_state["sel_hex"] = h
        st.session_state["panel_tab"] = "details"


def on_row_select(table_key: str) -> None:
    """List row click: that area opens in Area details and is outlined on the map."""
    sel = (st.session_state.get(table_key) or {}).get("selection", {})
    rows = list(sel.get("rows", [])) or [c[0] for c in sel.get("cells", [])]  # a click on any cell picks its row
    ids = st.session_state.get(f"{table_key}_ids", [])
    if rows and rows[0] < len(ids):
        st.session_state["sel_hex"] = ids[rows[0]]
        st.session_state["panel_tab"] = "details"


# ---------------------------------------------------------------- data
TEXT_COLS = ["list", "tier", "reason", "exclusion_reason", "special_area", "stability_label", "field_check_note",
             "satellite_status", "neighborhood"]
MASTER_EXTRA = ["heat_am_temp_f_2019", "heat_ev_temp_f_2019", "lc_impervious_pct_2024", "canopy_pct_2014",
                "hex_area_ac"]


@st.cache_data(show_spinner=False)
def load_hexes() -> pd.DataFrame:
    """All 682 areas: Step 4 scores plus a few context columns from the master table."""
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
    """Only the shapes a trace needs, so each map sends every area shape once."""
    feats = hex_features()
    return {"type": "FeatureCollection", "features": [feats[h] for h in ids]}


def _ring_area(ring: np.ndarray) -> float:
    x, y = ring[:, 0], ring[:, 1]
    return abs(float(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))) / 2


@st.cache_data(show_spinner=False)
def label_points(name: str) -> pd.DataFrame:
    """A label point per feature: the vertex mean of its largest part."""
    rows = {}
    for f in load_geo(name)["features"]:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        ring = max((np.array(p[0], dtype=float) for p in polys), key=_ring_area)
        key = f["properties"].get("hex_id") or f["properties"].get("name")
        rows[key] = (float(ring[:-1, 0].mean()), float(ring[:-1, 1].mean()))
    return pd.DataFrame.from_dict(rows, orient="index", columns=["lon", "lat"])


def _bounds() -> tuple[float, float, float, float]:
    """West, south, east, north of all 682 areas."""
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
BOSTON_ZOOM = round(fit_zoom(BOSTON_BOUNDS, 730, 330), 2)  # the map box at 1280x720

# Fit every map to Boston once it has a size, and again when the window resizes, until the user moves the map.
# The same script gives text-only scroll panels a tab stop and a name, and sets the first-visit cookie when asked.
# MapLibre's fitBounds gets an originalEvent tag, so Plotly stores the view as a user view (uirevision keeps it
# when filters change). A double-click goes back to this fitted view.
FIT_JS = """<script>
(() => {
  if (window.__ppFit) return; window.__ppFit = true;
  const B = [[%(w)f, %(s)f], [%(e)f, %(n)f]];
  const fit = gd => {
    const sub = gd._fullLayout && gd._fullLayout.map && gd._fullLayout.map._subplot;
    const m = sub && sub.map;
    if (!m) return;
    // A new map instance starts at the figure's default view: drop the fitted mark until it is refitted.
    if (gd.__ppMap !== m) { gd.__ppMap = m; gd.__ppUser = false; gd.__ppKey = null; delete gd.dataset.ppFitted; }
    if (!m.isStyleLoaded || !m.isStyleLoaded()) return;
    const c = m.getCanvas(), key = c.clientWidth + "x" + c.clientHeight;
    if (c.clientWidth < 80 || c.clientHeight < 80) return;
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
  const regions = %(regions)s;
  const label = () => Object.entries(regions).forEach(([k, name]) => document.querySelectorAll(".st-key-" + k)
    .forEach(e => { if (!e.hasAttribute("tabindex")) { e.tabIndex = 0; e.setAttribute("role", "region");
      e.setAttribute("aria-label", name); } }));
  setInterval(() => { document.querySelectorAll(".js-plotly-plot").forEach(gd => { try { fit(gd); } catch (e) {} });
    label(); }, 300);
})();
</script>""" % {**dict(zip("wsen", BOSTON_BOUNDS)),
               "regions": json.dumps({"pp_card": L.CARD_REGION, "w_join": L.W_JOIN_REGION,
                                      "w_leave": L.W_LEAVE_REGION})}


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


# ---------------------------------------------------------------- words built from the data
def wrap(text: str, width: int = 56) -> str:
    return "<br>".join(textwrap.wrap(text, width)) if text else ""


def left_out_reasons(r: pd.Series) -> list[str]:
    return [x for x in str(r["exclusion_reason"]).split(";") if x]


def full_reason(h: str, df: pd.DataFrame, out: pd.DataFrame) -> str:
    """Why an area is on a list, in full plain sentences (labels.plant_reason or labels.protect_reason)."""
    r, o = df.loc[h], out.loc[h]
    if o["list"] == "plant":
        return L.plant_reason(o["heat_rank"], o["canopy_pct_2024"], o["satellite_status"], r["svi_pop_n"],
                              bool(o["has_residents"]), bool(o["hot_at_3pm"]),
                              r["field_check_note"] if o["field_check"] else "")
    if o["list"] == "protect":
        return L.protect_reason(o["canopy_pct_2019_1924"], o["canopy_chg_pts_1924"], o["acres_lost"], o["tier"],
                                r["svi_pop_n"], bool(o["has_residents"]), bool(o["hot_at_3pm"]))
    return ""


@st.cache_data(show_spinner=False)
def reasons_for(rules: Rules) -> pd.Series:
    out, _ = run_rules(rules)
    df = load_hexes()
    listed = out.index[out["list"] != ""]
    return pd.Series({h: full_reason(h, df, out) for h in listed}, dtype=str).reindex(df.index, fill_value="")


def rule_checks(o: pd.Series, rules: Rules, cut: dict) -> tuple[bool, bool, bool, bool]:
    """(hot enough, few enough trees, leafy enough, lost enough) for one area, exactly as build_lists tests them."""
    return (bool(o["heat_rank"] >= rules.plant_heat_min), bool(o["canopy_pct_2024"] <= cut["low_canopy_2024_pct"]),
            bool(o["canopy_pct_2019_1924"] >= cut["leafy_canopy_2019_pct"]),
            bool(o["canopy_chg_pts_1924"] <= rules.protect_loss_max))


def area_title(h: str, df: pd.DataFrame) -> str:
    return f"{df.at[h, 'neighborhood']} · {h}"


NUMERIC = {  # layer -> (column, colormap, scale to percent, zmin, zmax)
    "Tree cover today (2024)": ("canopy_pct_2024", "canopy", 1, 0, 70),
    # Brown to green diverging colors, white = little change. Plus or minus 4 points covers about 98 percent.
    "Trees gained or lost (2019 to 2024)": ("canopy_chg_pts_1924", "change", 1, -4, 4),
    "Street heat (July 2019)": ("heat_rank_air_a", "heat", 1, 0, 1),
    "Ground heat from satellite (2024 and 2025)": ("lst_rank_recent_a", "heat", 1, 0, 1),
    "Residents with low income": ("svi_lowinc_share", "equity", 100, 0, 60),
}
HEAT_LAYERS = ("Street heat (July 2019)", "Ground heat from satellite (2024 and 2025)")


def layer_line(layer: str, r: pd.Series) -> str:
    if layer not in NUMERIC:
        return ""
    col, _, scale, *_ = NUMERIC[layer]
    v = r[col]
    if pd.isna(v) or (layer == "Residents with low income" and not r["has_residents"]):
        return L.NO_READING_LINE
    words = L.heat_words(v) if layer in HEAT_LAYERS else ""
    return L.LAYER_VALUE[layer].format(v=v * scale, words=words)


def hover_text(df: pd.DataFrame, out: pd.DataFrame, layer: str = L.LAYER_REC) -> pd.Series:
    """One HTML hover label per area: neighborhood (ID in small type), priority name and a one-line reason."""
    rows = []
    for h, r in df.iterrows():
        head = f"<b>{escape(r['neighborhood'])}</b>  <span style='font-size:11px;color:#555555'>{h}</span>"
        if not r["in_analysis"]:
            rows.append(f"{head}<br>{L.left_out_short(left_out_reasons(r))}")
            continue
        o = out.loc[h]
        lines = [head]
        if o["list"]:
            lines += [f"<b>{group(code_of(o['list'], o['tier'])).name}</b>",
                      wrap(L.short_reason(o["list"], o["heat_rank"], o["canopy_pct_2024"], o["canopy_pct_2019_1924"],
                                          o["canopy_chg_pts_1924"]))]
        else:
            lines.append(L.NOT_LISTED + ".")
        extra = layer_line(layer, r)
        if extra:
            lines.append(extra)
        rows.append("<br>".join(lines))
    return pd.Series(rows, index=df.index)


@st.cache_data(show_spinner=False)
def hover_for(rules: Rules, layer: str = L.LAYER_REC) -> pd.Series:
    out, _ = run_rules(rules)
    return hover_text(load_hexes(), out, layer)


# ---------------------------------------------------------------- colors
def colorscale(cmap_key: str, n: int = 11, start: float = 0.08) -> list:
    """Plotly colorscale from the plot_style colormap for that meaning (canopy, heat, change, equity)."""
    cm = colormaps[ps.CMAP[cmap_key]]
    pos = np.linspace(0, 1, n)
    vals = pos if cmap_key == "change" else start + (1 - start) * pos
    return [[float(p), to_hex(cm(float(v)))] for p, v in zip(pos, vals)]


# ---------------------------------------------------------------- map
def _hex_trace(ids, z, scale, hover, *, zmin=0.0, zmax=1.0, line_color=ps.HEX_EDGE, line_width=0.4,
               opacity=0.88, name="", hoverable=True) -> go.Choroplethmap:
    ids = list(ids)
    return go.Choroplethmap(
        geojson=geo_subset(tuple(ids)), featureidkey="properties.hex_id", locations=ids, z=z, colorscale=scale,
        zmin=zmin, zmax=zmax, showscale=False, name=name,
        marker={"line": {"color": line_color, "width": line_width}, "opacity": opacity},
        # Keep every area's look when one is clicked (Plotly would fade the others).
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


def basemap_control() -> bool:
    """The Background map switch (Streets or Plain). Offline it is set to Plain and disabled. Returns plain."""
    online = street_map_available()
    if not online:
        st.session_state["basemap"] = L.BASEMAP_PLAIN
    st.session_state.setdefault("basemap", L.BASEMAP_STREETS)
    st.segmented_control(L.BASEMAP_LABEL, [L.BASEMAP_STREETS, L.BASEMAP_PLAIN], key="basemap", required=True,
                         persist_state="session", disabled=not online,
                         help=L.BASEMAP_HELP + ("" if online else L.BASEMAP_OFFLINE))
    return not use_street_map()


def use_street_map() -> bool:
    """Street tiles when they can load and the Background map is Streets. Otherwise the plain map."""
    return street_map_available() and st.session_state.get("basemap", L.BASEMAP_STREETS) == L.BASEMAP_STREETS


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
    """A MapLibre style with no tiles: a flat background, with glyphs from this app for the neighborhood names."""
    # Plotly drops empty objects when it updates a figure, and MapLibre rejects a style with no "sources", so the
    # style carries one empty data source.
    empty = {"type": "geojson", "data": {"type": "FeatureCollection", "features": []}}
    return {"version": 8, "id": "plain", "name": "plain", "sources": {"plain-empty": empty},
            "glyphs": static_url(GLYPH_PATH),
            "sprite": static_url(SPRITE_PATH),
            "layers": [{"id": "plain-bg", "type": "background", "paint": {"background-color": ps.PLAIN_MAP_BG}}]}


def map_figure(df: pd.DataFrame, out: pd.DataFrame, hover: pd.Series, layer: str = L.LAYER_REC, *,
               codes: list[str] | None = None, neighborhood: str | None = None, zone: bool = False,
               selected: str | None = None, changes: dict | None = None, plain: bool = False) -> go.Figure:
    """The one map. Every area is always drawn, so the view (fit to Boston) never jumps when filters change.

    layer: one of labels.LAYERS. codes: the priority groups shown (internal codes). neighborhood: dim the others.
    changes: {"kept": ids, "added": ids, "dropped": ids, "list": "plant" or "protect"} for the What if? page.
    plain: no street tiles (see use_street_map), so the map also works offline. It then prints neighborhood names.
    No letters or numbers are printed on the areas: fill, shade and edge tell the groups apart.
    """
    codes = GROUPS if codes is None else codes
    fig = go.Figure()
    checked = df.index[df["in_analysis"]]
    left_out = df.index[~df["in_analysis"]]
    if len(left_out):
        fig.add_trace(_flat(left_out, ps.EXCLUDED, hover, opacity=0.7, name="Left out"))
    area_code = (out.loc[checked, "list"] + ":" + out.loc[checked, "tier"]).where(out.loc[checked, "list"] != "", "")

    if changes is not None:
        n = changes["list"]
        dark, light = GROUP_STYLE[f"{n}:{'1' if n == 'plant' else 'A'}"][0], GROUP_STYLE[
            f"{n}:{'2' if n == 'plant' else 'B'}"][0]
        edge = SAVE_EDGE if n == "protect" else ps.HEX_EDGE
        width = 1.4 if n == "protect" else 0.5
        parts = [("kept", dark, edge, width), ("added", light, edge, width), ("dropped", "#ffffff", ps.INK, 2.6)]
        rest = checked.difference(pd.Index([h for g, *_ in parts for h in changes[g]]))
        fig.add_trace(_flat(rest, "#ffffff", hover, line_color="#c8c8c8", line_width=0.5, opacity=0.35,
                            name="Other areas"))
        names = {"kept": "Stays", "added": "Would join", "dropped": "Would leave"}
        for g, color, e, w in parts:
            if changes[g]:
                fig.add_trace(_flat(sorted(changes[g]), color, hover, line_color=e, line_width=w, opacity=0.92,
                                    name=names[g]))
    elif layer == L.LAYER_REC:
        on = area_code.isin(codes)
        fig.add_trace(_flat(checked[~on], "#ffffff", hover, line_color="#c8c8c8", line_width=0.5, opacity=0.35,
                            name="Other areas"))
        for c in GROUPS:
            ids = checked[(area_code == c).values & on.values]
            if len(ids):
                fill, edge, width = GROUP_STYLE[c]
                fig.add_trace(_flat(ids, fill, hover, line_color=edge, line_width=width, opacity=0.92,
                                    name=group(c).name))
    else:
        col, cmap, scale, zmin, zmax = NUMERIC[layer]
        values = df.loc[checked, col] * scale
        if layer == "Residents with low income":
            values = values.where(df.loc[checked, "has_residents"].astype(bool))
        has = checked[values.notna()]
        nodata = checked[values.isna()]
        if len(nodata):
            fig.add_trace(_flat(nodata, "#ffffff", hover, line_color="#9a9a9a", line_width=0.8, opacity=0.9,
                                name="No reading"))
        fig.add_trace(_hex_trace(has, values.loc[has], colorscale(cmap), hover, zmin=zmin, zmax=zmax, name=layer))
        chosen = checked[area_code.isin(codes).values & (area_code != "").values]
        if len(chosen) and len(codes) < len(GROUPS):  # the groups picked in the legend get a dark edge
            fig.add_trace(_flat(chosen, "rgba(0,0,0,0)", hover, line_color=ps.INK, line_width=1.6, opacity=1,
                                name="Chosen groups"))

    lon, lat = outline_lines("neighborhoods")
    fig.add_trace(go.Scattermap(lon=lon, lat=lat, mode="lines", line={"color": ps.NEIGHBORHOOD_EDGE, "width": 0.8},
                                hoverinfo="skip", name="Neighborhoods"))
    if neighborhood and neighborhood != L.NB_ALL:
        outside = df.index[df["neighborhood"] != neighborhood]
        fig.add_trace(_flat(outside, "#ffffff", hover, line_width=0, opacity=0.6, name="Dimmed", hoverable=False))
        lon, lat = outline_lines("neighborhoods", only=neighborhood)
        fig.add_trace(go.Scattermap(lon=lon, lat=lat, mode="lines", line={"color": ps.INK, "width": 2.6},
                                    hoverinfo="skip", name="Chosen neighborhood"))
    if zone:
        lon, lat = outline_lines("priority_zone")
        fig.add_trace(go.Scattermap(lon=lon, lat=lat, mode="lines", line={"color": ps.ZONE_EDGE, "width": 2.2},
                                    hoverinfo="skip", name="Priority zone"))
    if plain:  # no street names on the plain map, so print the neighborhood names
        pts = label_points("neighborhoods")
        fig.add_trace(go.Scattermap(lon=pts["lon"], lat=pts["lat"], mode="text", text=list(pts.index),
                                    hoverinfo="skip", name="Neighborhood names",
                                    textfont={"size": 11, "color": ps.NEIGHBORHOOD_EDGE}))
    if selected and selected in df.index:
        fig.add_trace(_flat([selected], "rgba(0,0,0,0)", hover, line_color="#000000", line_width=4, opacity=1,
                            name="Selected"))
    fig.update_layout(
        # Plotly cannot auto-fit a map that holds choropleth traces, so the figure starts on Boston at a zoom that
        # fits a laptop map box, and FIT_JS (above) refits it to the real box size once it is drawn.
        map={"style": plain_style() if plain else MAP_STYLE, "center": BOSTON_CENTER, "zoom": BOSTON_ZOOM},
        showlegend=False, uirevision="keep",
        margin={"l": 0, "r": 0, "t": 0, "b": 0}, dragmode="pan",
        hoverlabel={"bgcolor": "white", "font": {"size": 13}, "align": "left"},
    )
    return fig


MAP_CONFIG = {"scrollZoom": True, "displaylogo": False, "displayModeBar": False, "responsive": True}


# ---------------------------------------------------------------- legends (next to the map)
def swatch(color: str, edge: str = "#9a9a9a", width: float = 1) -> str:
    return f'<span class="pp-sw" style="background:{color};border:{width}px solid {edge}"></span>'


def group_swatch(code: str) -> str:
    fill, edge, width = GROUP_STYLE[code]
    if edge == ps.HEX_EDGE:
        edge, width = "#9a9a9a", 1
    return swatch(fill, edge, min(width, 2.5))


def legend_label(code: str, counts: dict) -> str:
    return f"{group(code).name} ({counts.get(code, 0)})"


def legend_css(shown: list[str]) -> str:
    """Swatches inside the legend buttons (one per group, in GROUPS order), faded when the group is hidden.
    Our own fixed CSS: the buttons are Streamlit pills, so a colored mark is added with ::before."""
    rules = []
    for i, c in enumerate(GROUPS, start=1):
        fill, edge, width = GROUP_STYLE[c]
        if edge == ps.HEX_EDGE:
            edge, width = "#9a9a9a", 1
        sel = f".st-key-f_pri [role='radiogroup'] > button:nth-of-type({i})"
        rules.append(f"{sel}::before {{ content: ''; display: inline-block; width: 0.95rem; height: 0.95rem; "
                     f"margin-right: 0.4rem; border-radius: 2px; box-sizing: border-box; background: {fill}; "
                     f"border: {min(width, 2.5)}px solid {edge}; flex: 0 0 auto; }}")
        if c not in shown:  # hidden group: a faded mark and gray text (still above 4.5:1 contrast)
            rules.append(f"{sel}::before {{ opacity: 0.35; }} {sel} p {{ color: #595959; }}")
    return "<style>" + "\n".join(rules) + "</style>"


def legend_meaning(pri: str | None) -> str:
    if not pri:
        return f'<p class="pp-note">{L.LEGEND_HINT}</p>'
    g = group(pri)
    return f'<p class="pp-note"><b>{g.name}</b>: {g.meaning} {L.LEGEND_ON}</p>'


def legend_numeric(layer: str, outlined: bool) -> str:
    _, cmap, *_ = NUMERIC[layer]
    title, lo, hi = L.LAYER_LEGEND[layer]
    stops = ", ".join(c for _, c in colorscale(cmap))
    bits = [f'<span class="pp-li"><b>{title}</b></span>',
            f'<span class="pp-li">{lo}<span class="pp-grad" style="background:linear-gradient(90deg,{stops})">'
            f'</span>{hi}</span>',
            f'<span class="pp-li">{swatch("#ffffff", "#9a9a9a")}{L.LEGEND_NO_VALUE}</span>',
            f'<span class="pp-li">{swatch(ps.EXCLUDED)}{L.LEGEND_LEFT_OUT}</span>']
    if outlined:
        bits.append(f'<span class="pp-li">{swatch("transparent", ps.INK, 2)}{L.MAP_LISTED_OUTLINE}</span>')
    return f'<div class="pp-legend" role="note" aria-label="{L.LEGEND_ARIA}">' + "".join(bits) + "</div>"


def legend_changes(n: str, counts: dict) -> str:
    dark = GROUP_STYLE[f"{n}:{'1' if n == 'plant' else 'A'}"][0]
    light = GROUP_STYLE[f"{n}:{'2' if n == 'plant' else 'B'}"][0]
    edge = SAVE_EDGE if n == "protect" else "#9a9a9a"
    items = [(dark, edge, 1.4, L.W_STAY.format(n=counts["kept"])),
             (light, edge, 1.4, L.W_JOIN.format(n=counts["added"])),
             ("#ffffff", ps.INK, 2.5, L.W_LEAVE.format(n=counts["dropped"])),
             (ps.EXCLUDED, "#9a9a9a", 1, L.LEGEND_LEFT_OUT)]
    return (f'<div class="pp-legend" role="note" aria-label="{L.LEGEND_ARIA}">'
            + "".join(f'<span class="pp-li">{swatch(c, e, w)}{t}</span>' for c, e, w, t in items) + "</div>")


def map_extras(zone: bool, neighborhood: str | None, plain: bool, rec: bool) -> str:
    bits = []
    if rec:
        bits += [f'<span class="pp-li">{swatch("#ffffff", "#c8c8c8")}{L.LEGEND_OTHER}</span>',
                 f'<span class="pp-li">{swatch(ps.EXCLUDED)}{L.LEGEND_LEFT_OUT}</span>']
    bits.append(f'<span class="pp-li">{swatch("transparent", "#000", 3)}{L.MAP_SELECTED}</span>')
    if plain:
        bits.append(f'<span class="pp-li">{L.MAP_PLAIN}</span>')
    if neighborhood and neighborhood != L.NB_ALL:
        bits.append(f'<span class="pp-li">{L.MAP_FADED.format(nb=escape(neighborhood))}</span>')
    if zone:
        bits.append(f'<span class="pp-li"><span class="pp-line"></span>{L.MAP_ZONE}</span>')
    bits.append(f'<span class="pp-li pp-hint">{L.MAP_HINT}</span>')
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
  height: calc(100dvh - var(--pp-head) - 0.65rem); gap: 0.4rem; flex-wrap: nowrap; }
[data-testid="stLayoutWrapper"]:has(> .st-key-pp_body), .st-key-pp_body > [data-testid="stLayoutWrapper"], [data-testid="stLayoutWrapper"]:has(> .st-key-pp_map), [data-testid="stLayoutWrapper"]:has(> .st-key-pp_panel), [data-testid="stLayoutWrapper"]:has(> .st-key-pp_card), [data-testid="stLayoutWrapper"]:has(> .st-key-lab_left), [data-testid="stLayoutWrapper"]:has(> .st-key-lab_mid), [data-testid="stLayoutWrapper"]:has(> .st-key-lab_right), [data-testid="stLayoutWrapper"]:has(> .st-key-how_box), [data-testid="stLayoutWrapper"]:has(> .st-key-w_join), [data-testid="stLayoutWrapper"]:has(> .st-key-w_leave) {
  flex: 1 1 0 !important; min-height: 0 !important; display: flex; flex-direction: column; }
.st-key-pp_body { flex: 1 1 0 !important; min-height: 0 !important; }
.st-key-pp_body > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] { flex: 1 1 0; min-height: 0; flex-wrap: nowrap; align-items: stretch; }
.st-key-pp_body [data-testid="stColumn"] { min-height: 0; display: flex; flex-direction: column; }
.st-key-pp_body [data-testid="stColumn"] > [data-testid="stVerticalBlock"] { flex: 1 1 0; min-height: 0; flex-wrap: nowrap; }
.st-key-pp_map, .st-key-pp_panel, .st-key-pp_card, .st-key-lab_left, .st-key-lab_mid, .st-key-lab_right, .st-key-how_box, .st-key-w_join, .st-key-w_leave { flex: 1 1 0 !important; min-height: 0 !important; flex-wrap: nowrap !important; }
.st-key-pp_map [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]),
.st-key-lab_mid [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]) { flex: 1 1 0; min-height: 0; }
.st-key-lab_left, .st-key-pp_card, .st-key-w_join, .st-key-w_leave { overflow-y: auto; }
/* List tables fill what is left of their tab. */
.st-key-plant_table, .st-key-protect_table { flex: 1 1 0 !important; min-height: 7rem !important; }
.st-key-plant_table .stDataFrameResizable, .st-key-protect_table .stDataFrameResizable,
.st-key-plant_table .stDataFrameGlideDataEditor, .st-key-protect_table .stDataFrameGlideDataEditor { min-height: 0 !important; }
/* Compact header and numbers. */
.st-key-pp_header { align-items: center; }
.pp-brand { font-size: 0.72rem; font-weight: 600; color: #4a4a4a; letter-spacing: 0.02em; margin: 0; text-transform: uppercase; }
.pp-title { font-size: 1.22rem; font-weight: 700; color: #222; line-height: 1.2; margin: 0; }
.pp-sub { font-size: 0.85rem; color: #3d3d3d; line-height: 1.3; margin: 0.1rem 0 0; }
.pp-narrow { display: none; font-size: 0.8rem; color: #3d3d3d; }
[data-testid="stMetric"] { padding: 0; }
[data-testid="stMetricLabel"] p { font-size: 0.75rem !important; color: #3d3d3d; }
[data-testid="stMetricValue"] { font-size: 1.35rem !important; line-height: 1.2; }
.st-key-pp_numbers [data-testid="stCaptionContainer"] p { font-size: 0.72rem; margin: 0; }
/* Streamlit pulls captions up with a negative bottom margin. Here that put the caption's help icon on top of the
   side panel tabs below (WCAG 2.5.8 target size), so the caption keeps its own space. */
.st-key-pp_numbers [data-testid="stCaptionContainer"] { margin-bottom: 0 !important; }
.pp-foot { font-size: 0.75rem; color: #4a4a4a; margin: 0; }
/* Streamlit Cloud draws a fixed badge (about 120 px) in the bottom right corner. Keep the Source code link clear of it. */
.st-key-pp_footer { min-height: 0; padding-right: max(8rem, 125px); }
.st-key-pp_footer [data-testid="stLinkButton"] a { font-size: 0.75rem; min-height: 0; padding: 0 0.3rem; }
.st-key-pp_titlebox { flex: 1 1 auto; min-width: 16rem; }
.st-key-pp_filters .st-key-f_nb { flex: 0 0 15rem !important; width: 15rem !important; }
.st-key-pp_maprow .st-key-layer { flex: 0 0 19rem !important; width: 19rem !important; }
.st-key-pp_maprow [data-testid="stWidgetLabel"] p, .st-key-pp_maprow label p { font-size: 0.8rem; }
/* The legend is a row of buttons (Streamlit pills) with a colored mark each. */
.st-key-f_pri button { font-size: 0.8rem !important; min-height: 1.9rem; padding: 0.1rem 0.6rem !important; }
.st-key-f_pri [data-testid="stWidgetLabel"] p { font-size: 0.8rem; font-weight: 600; }
/* Legends. */
.pp-legend { display: flex; flex-wrap: wrap; gap: 0.15rem 0.9rem; font-size: 0.78rem; color: #222; line-height: 1.35; }
.pp-legend2 { color: #3d3d3d; }
.pp-li { display: inline-flex; align-items: center; gap: 0.3rem; white-space: nowrap; }
.pp-hint { color: #4a4a4a; }
.pp-sw { display: inline-block; width: 0.95rem; height: 0.95rem; border-radius: 2px; box-sizing: border-box; flex: 0 0 auto; }
.pp-grad { display: inline-block; width: 7rem; height: 0.7rem; border: 1px solid #9a9a9a; border-radius: 2px; }
.pp-line { display: inline-block; width: 1.2rem; border-top: 2px solid #000; }
.pp-note { font-size: 0.8rem; color: #3d3d3d; margin: 0; line-height: 1.35; }
.pp-id { font-size: 0.78em; color: #555; font-weight: 400; margin-left: 0.35em; }
.pp-card-head { font-size: 1.05rem; font-weight: 700; color: #222; margin: 0; }
.pp-badge { display: inline-flex; align-items: center; gap: 0.4rem; font-weight: 600; font-size: 0.9rem; margin: 0.2rem 0 0; }
.pp-sec { font-size: 0.8rem; font-weight: 700; color: #3d3d3d; text-transform: uppercase; letter-spacing: 0.03em; margin: 0.5rem 0 0.1rem; }
.pp-text { font-size: 0.92rem; color: #222; line-height: 1.45; margin: 0; }
.pp-items { margin: 0; padding: 0; list-style: none; }
.pp-items li { padding: 0.35rem 0; border-bottom: 1px solid #e6e6e6; font-size: 0.85rem; line-height: 1.4; color: #222; }
.pp-items li b { font-weight: 600; }
.pp-steps { margin: 0; padding-left: 1.2rem; }
.pp-steps li { margin: 0 0 0.6rem; line-height: 1.45; }
.pp-key { display: grid; grid-template-columns: auto 1fr; gap: 0.25rem 0.5rem; align-items: center; margin: 0.4rem 0 0; font-size: 0.85rem; }
.pp-cards { display: flex; flex-wrap: wrap; gap: 0.8rem; margin: 0.5rem 0; }
.pp-card { flex: 1 1 16rem; border: 1px solid #d9d9d9; border-radius: 6px; padding: 0.6rem 0.8rem; }
.pp-card h4 { margin: 0 0 0.3rem; font-size: 1rem; display: flex; align-items: center; gap: 0.4rem; }
.pp-card p { margin: 0.15rem 0; font-size: 0.9rem; line-height: 1.4; }
.st-key-how_box [data-testid="stMarkdownContainer"], .st-key-how_box .pp-text { max-width: 85ch; }
.st-key-pp_card [data-testid="stMarkdownContainer"] p, .st-key-pp_card li { font-size: 0.9rem; }
/* The map with its legend beside it. */
[data-testid="stLayoutWrapper"]:has(> .st-key-pp_mapwrap) { flex: 1 1 0 !important; min-height: 0 !important; display: flex; flex-direction: column; }
.st-key-pp_mapwrap { flex: 1 1 0 !important; min-height: 0 !important; flex-wrap: nowrap !important; align-items: stretch !important; }
[data-testid="stLayoutWrapper"]:has(> .st-key-pp_legend), .st-key-pp_mapwrap > .st-key-pp_legend { flex: 0 0 15.5rem !important; width: 15.5rem !important; min-height: 0 !important; display: flex; flex-direction: column; }
.st-key-pp_legend { flex: 1 1 0 !important; overflow-y: auto; min-height: 0 !important; padding-right: 0.2rem; }
[data-testid="stLayoutWrapper"]:has(> .st-key-pp_mapbox), .st-key-pp_mapwrap > .st-key-pp_mapbox { flex: 1 1 0 !important; min-width: 0 !important; min-height: 0 !important; display: flex; flex-direction: column; }
.st-key-pp_mapbox { flex: 1 1 0 !important; min-height: 0 !important; }
.st-key-pp_mapbox [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]) { flex: 1 1 0; min-height: 0; }
/* The legend buttons stack, one group per line, and their text wraps instead of being cut off. */
.st-key-f_pri [role="radiogroup"] { flex-direction: column; align-items: stretch; flex-wrap: nowrap; gap: 0.3rem; }
.st-key-f_pri [role="radiogroup"] > button { width: 100%; justify-content: flex-start; text-align: left; height: auto; }
.st-key-f_pri [role="radiogroup"] > button > div { justify-content: flex-start; flex: 1 1 auto; min-width: 0; }
.st-key-f_pri [role="radiogroup"] > button p { white-space: normal; text-align: left; }
.st-key-pp_legend .pp-li { white-space: normal; align-items: flex-start; }
.st-key-pp_legend .pp-legend { flex-direction: column; gap: 0.2rem; }
/* Area details, the How it works tables and the What if? sentences. */
.pp-live { font-size: 0.85rem; color: #222; background: #f3f3f3; border-radius: 4px; padding: 0.3rem 0.5rem; margin: -0.3rem 0 0.2rem; line-height: 1.35; }
.pp-facts { border-collapse: collapse; width: 100%; font-size: 0.85rem; margin: 0.2rem 0 0.4rem; }
.pp-facts th, .pp-facts td { text-align: left; vertical-align: top; padding: 0.3rem 0.4rem; border-bottom: 1px solid #e6e6e6; line-height: 1.35; }
.pp-facts thead th { font-weight: 700; color: #3d3d3d; border-bottom: 2px solid #c8c8c8; }
.pp-facts tbody th { font-weight: 600; color: #3d3d3d; width: 42%; }
.pp-wide tbody th { width: auto; }
.pp-glossary tbody th { width: 14rem; }
.pp-checks, .pp-bullets { margin: 0.1rem 0 0.3rem; padding-left: 1.1rem; }
.pp-checks li, .pp-bullets li { font-size: 0.88rem; line-height: 1.4; margin: 0.15rem 0; color: #222; }
.pp-fig { margin: 0.2rem 0 0.5rem; }
.pp-fig figcaption { font-size: 0.8rem; color: #3d3d3d; }
.pp-time { display: flex; gap: 0.6rem; list-style: none; margin: 0.6rem 0; padding: 0; flex-wrap: wrap; }
.pp-time li { flex: 1 1 9rem; border-top: 4px solid #4d4d4d; padding: 0.35rem 0.2rem 0; font-size: 0.85rem; line-height: 1.35; }
.pp-time li b { display: block; font-size: 1rem; }
.st-key-how_box .pp-text, .st-key-how_box .pp-cards, .st-key-how_box .pp-bullets, .st-key-how_box .pp-wide { max-width: 75rem; }
.st-key-how_box .pp-text { font-size: 0.95rem; margin: 0 0 0.6rem; }
.st-key-how_box .pp-bullets li, .st-key-how_box .pp-facts { font-size: 0.92rem; }
/* Streamlit draws captions at 60% opacity, below 4.5:1 contrast. */
[data-testid="stCaptionContainer"] { opacity: 1 !important; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: #4a4a4a !important; }
/* Streamlit's "Clear value" button in a select box is about 22 px wide on a laptop. WCAG 2.5.8 wants 24 px. */
[data-testid="stSelectbox"] button[aria-label="Clear value"] { min-width: 24px; min-height: 24px; }
/* Visible keyboard focus everywhere. */
:focus-visible { outline: 3px solid #1a1a1a !important; outline-offset: 2px; }
/* Narrow windows: stack and scroll down (never sideways), and say so. Panels get window-based heights. */
@media (max-width: 1023px) {
  [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] { height: auto !important; }
  .st-key-pp_header, .st-key-pp_metrics, .st-key-pp_filters, .st-key-pp_footer, .st-key-pp_maprow { flex-wrap: wrap !important; }
  [data-testid="stLayoutWrapper"]:has(> .st-key-pp_body), [data-testid="stLayoutWrapper"]:has(> .st-key-pp_map), [data-testid="stLayoutWrapper"]:has(> .st-key-pp_panel), [data-testid="stLayoutWrapper"]:has(> .st-key-pp_card), [data-testid="stLayoutWrapper"]:has(> .st-key-lab_left), [data-testid="stLayoutWrapper"]:has(> .st-key-lab_mid), [data-testid="stLayoutWrapper"]:has(> .st-key-lab_right), [data-testid="stLayoutWrapper"]:has(> .st-key-how_box), [data-testid="stLayoutWrapper"]:has(> .st-key-w_join), [data-testid="stLayoutWrapper"]:has(> .st-key-w_leave), .st-key-pp_body > [data-testid="stLayoutWrapper"] { flex: 0 0 auto !important; height: auto !important; }
  .st-key-pp_body { flex: 0 0 auto !important; height: auto !important; }
  .st-key-pp_body > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] {
    flex: 0 0 auto !important; flex-direction: column !important; flex-wrap: nowrap !important; height: auto !important; }
  .st-key-pp_body [data-testid="stColumn"] { width: 100% !important; min-width: 100% !important; flex: 0 0 auto !important; }
  .st-key-pp_body [data-testid="stColumn"] > [data-testid="stVerticalBlock"] { flex: 0 0 auto !important; }
  .st-key-pp_map, .st-key-lab_mid { flex: 0 0 auto !important; height: max(30rem, 80vh) !important; }
  .st-key-pp_panel, .st-key-lab_right { flex: 0 0 auto !important; height: max(30rem, 80vh) !important; }
  .st-key-how_box { flex: 0 0 auto !important; height: max(30rem, 85vh) !important; }
  .st-key-lab_left, .st-key-pp_card { flex: 0 0 auto !important; height: auto !important; overflow: visible; }
  .st-key-w_join, .st-key-w_leave { flex: 1 1 0 !important; height: auto !important; overflow-y: auto; }
  .st-key-pp_panel .st-key-pp_card { flex: 1 1 0 !important; height: auto !important; overflow-y: auto; }
  .pp-narrow { display: block; }
}
@media (max-width: 700px) {
  .st-key-pp_mapwrap { flex-wrap: wrap !important; }
  [data-testid="stLayoutWrapper"]:has(> .st-key-pp_legend), .st-key-pp_mapwrap > .st-key-pp_legend { flex: 0 0 100% !important; width: 100% !important; }
  [data-testid="stLayoutWrapper"]:has(> .st-key-pp_mapbox), .st-key-pp_mapwrap > .st-key-pp_mapbox { flex: 0 0 100% !important; height: max(24rem, 60vh) !important; }
  .st-key-pp_legend { overflow: visible; }
}
</style>
"""


def inject_css() -> None:
    """Layout CSS and the map fit script (our own fixed code, no user input)."""
    st.html(CSS + FIT_JS, unsafe_allow_javascript=True)


def intro_html() -> str:
    """The three steps of the Start here guide, with the five groups and their meanings."""
    key = "".join(f"{group_swatch(c)}<span><b>{group(c).name}</b>: {group(c).meaning}</span>" for c in GROUPS)
    (t1, d1), (t2, d2), (t3, d3) = L.INTRO_STEPS
    end = lambda t: t if t.endswith("?") else t + "."  # noqa: E731
    return (f'<ol class="pp-steps"><li><b>{end(t1)}</b> {d1}<div class="pp-key">{key}</div></li>'
            f"<li><b>{end(t2)}</b> {d2}</li><li><b>{end(t3)}</b> {d3}</li></ol>")


@st.dialog(L.INTRO_TITLE, width="large")
def intro() -> None:
    st.html(intro_html())
    st.caption(L.INTRO_ONCE)
    # Remember the visit for a year, so the guide opens on the first visit only (read back in maybe_intro).
    st.html(f"<script>document.cookie = '{INTRO_COOKIE}=1; path=/; max-age=31536000; SameSite=Lax';</script>",
            unsafe_allow_javascript=True)
    if st.button(L.INTRO_GO, type="primary", key="intro_go", help=L.INTRO_ONCE):
        st.rerun()


def seen_intro() -> bool:
    try:
        return st.context.cookies.get(INTRO_COOKIE) == "1"
    except Exception:  # noqa: BLE001  (no browser context)
        return False


def maybe_intro() -> None:
    """Open the Start here guide on a visitor's first visit (no cookie yet), once per session."""
    if not st.session_state.get("intro_shown") and not seen_intro():
        st.session_state["intro_shown"] = True
        intro()


def header(page: str) -> None:
    """Title and one plain instruction line, and the Start here button."""
    title, sub = L.HEADER[page]
    with st.container(key="pp_header", horizontal=True, vertical_alignment="center", gap="medium", wrap=False):
        with st.container(key="pp_titlebox", gap=None):
            st.html(f'<p class="pp-brand">{L.APP_NAME} · {L.APP_TAGLINE}</p>'
                    f'<p class="pp-title">{title}</p><p class="pp-sub">{sub}</p>'
                    f'<p class="pp-narrow">{L.NARROW_NOTE}</p>')
        if st.button(L.START, key="help_btn", icon=":material/help:", help=L.START_HELP):
            intro()


def numbers(metrics: list[tuple[str, str, str]], caption: tuple[str, str] | None = None) -> None:
    """Key numbers (label, value, tooltip), with an optional small caption and its tooltip under them."""
    with st.container(key="pp_numbers", gap=None, width="content"):
        with st.container(key="pp_metrics", horizontal=True, gap="medium", width="content", wrap=False):
            for label, value, help_ in metrics:
                st.metric(label, value, help=help_, width="content")
        if caption:
            st.caption(caption[0], help=caption[1])


def footer() -> None:
    with st.container(key="pp_footer", horizontal=True, vertical_alignment="center", gap="medium", wrap=False):
        st.html(f'<p class="pp-foot">{L.FOOTER}</p>')
        st.link_button(L.SOURCE_CODE, REPO_URL, icon=":material/code:", type="tertiary", help=L.SOURCE_CODE_HELP)
