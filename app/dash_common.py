"""Shared data, colors, words and map helpers for the dashboard pages.

Colors come from src/plot_style.py and rules from src/rules.py. Nothing here copies them.
Maps use Plotly with the free Carto basemap, so no API key or token is needed.
"""

from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402
from matplotlib import colormaps  # noqa: E402
from matplotlib.colors import to_hex  # noqa: E402

from src import plot_style as ps  # noqa: E402
from src.common import FOCUS_NEIGHBORHOODS  # noqa: E402
from src.rules import BASELINE, FIELD_CHECK, Rules  # noqa: E402
from src.scoring import SQFT_PER_ACRE, build_lists, explain_hexagon, heat_words, list_ids, sat_words  # noqa: E402

DATA = ROOT / "data"
SCORED = DATA / "processed" / "hex_scored.csv"
MASTER = DATA / "processed" / "hex_master.csv"
APP_DATA = DATA / "app"
DATA_LOG = DATA / "DATA_LOG.csv"

HEX_ACRES = 62  # full hexagon: 61.78 acres (25 hectares)
HEX_WORDS = "A hexagon is a 62-acre tile. Boston is split into 682 of them."
MAP_STYLE = "carto-positron"  # free, no token
REPO_URL = "https://github.com/darpanradadiya/protect-or-plant"

__all__ = ["BASELINE", "FIELD_CHECK", "FOCUS_NEIGHBORHOODS", "Rules", "SQFT_PER_ACRE", "build_lists", "explain_hexagon",
           "heat_words", "list_ids", "sat_words", "ps"]

C = ps.LIST_COLOR
TIER_COLORS = {("protect", "A"): C["protect_dark"], ("protect", "B"): C["protect_light"],
               ("plant", "1"): C["plant_dark"], ("plant", "2"): C["plant_light"], ("plant", "3"): "#ffffff"}
TIER_NAMES = {("protect", "A"): "Protect, Tier A (lost cover in both periods)",
              ("protect", "B"): "Protect, Tier B (lost cover 2019-2024 only)",
              ("plant", "1"): "Plant, Tier 1 (still hot from space)",
              ("plant", "2"): "Plant, Tier 2 (mixed or unclear at shoreline)",
              ("plant", "3"): "Plant, Tier 3 (not confirmed from space)"}
SAT_STATUS_WORDS = {"still_hot": "Still hot", "mixed": "Middling", "unclear_shoreline": "Unclear (shoreline)",
                    "not_confirmed": "Not confirmed", "": ""}
MASTER_EXTRA = ["heat_am_temp_f_2019", "heat_ev_temp_f_2019", "heat_am_hi_f_2019", "heat_ev_hi_f_2019",
                "lc_impervious_pct_2024", "svi_poc_share", "svi_older_share", "children_share_u18", "svi_disab_share",
                "canopy_pct_2014", "hex_area_ac", "pz_ej", "pz_holc", "pz_low_canopy"]
TEXT_COLS = ["list", "tier", "reason", "exclusion_reason", "special_area", "stability_label", "field_check_note",
             "satellite_status", "neighborhood"]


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
def outline_lines(name: str) -> tuple[list, list]:
    """Polygon rings as one line trace (lon, lat lists split by None)."""
    lons, lats = [], []
    for f in load_geo(name)["features"]:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for poly in polys:
            for ring in poly:
                lons += [p[0] for p in ring] + [None]
                lats += [p[1] for p in ring] + [None]
    return lons, lats


@st.cache_data(show_spinner=False)
def hex_bounds() -> pd.DataFrame:
    """Bounding box (lon and lat) of each hexagon, for fitting the map view."""
    rows = {}
    for f in load_geo("hexagons")["features"]:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        xs = [p[0] for poly in polys for p in poly[0]]
        ys = [p[1] for poly in polys for p in poly[0]]
        rows[f["properties"]["hex_id"]] = (min(xs), min(ys), max(xs), max(ys))
    return pd.DataFrame.from_dict(rows, orient="index", columns=["x0", "y0", "x1", "y1"])


def fit_view(ids, height: int, width: int = 980, legend_px: int = 0, pad: float = 1.06) -> tuple[dict, float]:
    """Center and zoom that fit these hexagons in a map of about this size in pixels (512 px map tiles)."""
    b = hex_bounds().loc[list(ids)]
    x0, y0, x1, y1 = b["x0"].min(), b["y0"].min(), b["x1"].max(), b["y1"].max()
    lat = (y0 + y1) / 2
    deg_per_px = max((x1 - x0) * pad / width,
                     (y1 - y0) * pad / max(height - legend_px, 120) / np.cos(np.radians(lat)), 1e-6)
    return {"lon": float((x0 + x1) / 2), "lat": float(lat)}, float(np.clip(np.log2(360 / (512 * deg_per_px)), 9, 15))


@st.cache_data(show_spinner=False)
def data_log() -> pd.DataFrame:
    return pd.read_csv(DATA_LOG)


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


def hover_text(df: pd.DataFrame, out: pd.DataFrame | None = None) -> pd.Series:
    """One HTML hover label per hexagon. out = a build_lists result (defaults to the baseline lists)."""
    o = out if out is not None else df
    rows = []
    for h, r in df.iterrows():
        if not r["in_analysis"]:
            why = r["exclusion_reason"].replace(";", ", ").replace("_", " ")
            rows.append(f"<b>{h}</b> · {r['neighborhood']}<br>Not screened ({why})")
            continue
        lst, tier, reason = o.at[h, "list"], o.at[h, "tier"], o.at[h, "reason"]
        heat_rank = o.at[h, "heat_rank"] if "heat_rank" in o.columns else r["heat_rank_air_a"]
        lines = [f"<b>{h}</b> · {r['neighborhood']}",
                 f"Tree cover 2024: {pct(r['canopy_pct_2024'])}  (change 2019-2024: {r['canopy_chg_pts_1924']:+.1f} pts)",
                 cap(heat_words(heat_rank)),
                 f"Satellite 2024-2025: {SAT_STATUS_WORDS.get(r['satellite_status'], '')}",
                 f"Low income share: {share_pct(r['svi_lowinc_share']) or 'no residents'}",
                 f"<b>{list_label(lst, tier)}</b>"]
        if reason:
            lines.append(wrap(reason))
        rows.append("<br>".join(lines))
    return pd.Series(rows, index=df.index)


# ---------------------------------------------------------------- colors
def colorscale(cmap_key: str, n: int = 11, start: float = 0.08) -> list:
    """Plotly colorscale from the plot_style colormap for that meaning (canopy, heat, change, equity)."""
    cm = colormaps[ps.CMAP[cmap_key]]
    pos = np.linspace(0, 1, n)
    vals = pos if cmap_key == "change" else start + (1 - start) * pos
    return [[float(p), to_hex(cm(float(v)))] for p, v in zip(pos, vals)]


# ---------------------------------------------------------------- maps
def new_map(height: int = 620, center: dict | None = None, zoom: float | None = None, width: int = 980,
            legend_px: int = 60, legend: bool = True) -> go.Figure:
    """Empty map. Without a center it fits all screened hexagons for a map about width x height pixels.
    legend_px = room the legend below the map takes."""
    if center is None or zoom is None:
        screened = load_hexes().index[load_hexes()["in_analysis"]]
        center, zoom = fit_view(screened, height, width, legend_px if legend else 0)
    fig = go.Figure()
    fig.update_layout(
        map={"style": MAP_STYLE, "center": center, "zoom": zoom}, showlegend=legend,
        # Legend-only markers (see add_category) sit on a hidden, tiny cartesian subplot so they never block the map.
        xaxis={"visible": False, "domain": [0, 0.001], "fixedrange": True},
        yaxis={"visible": False, "domain": [0, 0.001], "fixedrange": True},
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 0, "r": 0, "t": 0, "b": 0}, height=height, uirevision="keep",
        legend={"orientation": "h", "yanchor": "top", "y": -0.01, "xanchor": "left", "x": 0, "font": {"size": 12}},
        hoverlabel={"bgcolor": "white", "font": {"size": 12}, "align": "left"},
    )
    return fig


def _choro(ids, z, colorscale_, *, name="", showscale=False, zmin=None, zmax=None, colorbar=None, hover=None,
           line_color=ps.HEX_EDGE, line_width=0.4, opacity=0.85, showlegend=False) -> go.Choroplethmap:
    ids = list(ids)
    return go.Choroplethmap(
        geojson=load_geo("hexagons"), featureidkey="properties.hex_id", locations=ids, z=z,
        colorscale=colorscale_, zmin=zmin, zmax=zmax, showscale=showscale, colorbar=colorbar, name=name,
        marker={"line": {"color": line_color, "width": line_width}, "opacity": opacity},
        customdata=np.column_stack([hover if hover is not None else ids, ids]) if ids else None,
        hovertemplate="%{customdata[0]}<extra></extra>", showlegend=showlegend, legendgroup=name or None,
    )


def add_excluded(fig: go.Figure, df: pd.DataFrame, hover: pd.Series) -> None:
    ex = df.index[~df["in_analysis"]]
    if len(ex):
        fig.add_trace(_choro(ex, [0] * len(ex), [[0, ps.EXCLUDED], [1, ps.EXCLUDED]], name="Not screened",
                             hover=hover.loc[ex], showlegend=True, opacity=0.7))


def add_category(fig: go.Figure, ids, color: str, name: str, hover: pd.Series, line_color: str | None = None,
                 line_width: float = 0.4, opacity: float = 0.9) -> None:
    """One flat-colored group of hexagons. A map legend swatch shows fill only, so an outlined group
    (for example plant Tier 3: white with an orange edge) gets a legend-only hexagon marker that shows the edge.
    Both share a legend group, so clicking the legend item still hides or shows the hexagons."""
    ids = list(ids)
    if not ids:
        return
    label = f"{name} ({len(ids)})"
    outlined = line_color is not None
    fig.add_trace(_choro(ids, [0] * len(ids), [[0, color], [1, color]], name=label,
                         hover=hover.loc[ids], showlegend=not outlined, line_color=line_color or ps.HEX_EDGE,
                         line_width=line_width, opacity=opacity))
    if outlined:
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=label, legendgroup=label, hoverinfo="skip",
                                 marker={"symbol": "hexagon", "size": 13, "color": color,
                                         "line": {"color": line_color, "width": max(1.5, min(line_width, 2.5))}}))


def add_numeric(fig: go.Figure, df: pd.DataFrame, values: pd.Series, cmap_key: str, title: str, hover: pd.Series,
                zmin: float, zmax: float, ticksuffix: str = "") -> None:
    ia = df.index[df["in_analysis"] & values.notna()]
    fig.add_trace(_choro(ia, values.loc[ia], colorscale(cmap_key), zmin=zmin, zmax=zmax, showscale=True,
                         hover=hover.loc[ia],
                         colorbar={"title": {"text": title, "side": "right"}, "thickness": 14, "len": 0.75,
                                   "ticksuffix": ticksuffix, "x": 0.99, "xanchor": "right", "bgcolor": "rgba(255,255,255,0.8)"}))
    nodata = df.index[df["in_analysis"] & values.isna()]
    if len(nodata):
        add_category(fig, nodata, "#ffffff", "No value", hover, line_color="#9a9a9a", line_width=0.8)


def add_outlines(fig: go.Figure, neighborhoods: bool = True, zone: bool = False) -> None:
    if neighborhoods:
        lon, lat = outline_lines("neighborhoods")
        fig.add_trace(go.Scattermap(lon=lon, lat=lat, mode="lines", line={"color": ps.NEIGHBORHOOD_EDGE, "width": 0.9},
                                    hoverinfo="skip", name="Neighborhoods", showlegend=False))
    if zone:
        lon, lat = outline_lines("priority_zone")
        fig.add_trace(go.Scattermap(lon=lon, lat=lat, mode="lines", line={"color": ps.ZONE_EDGE, "width": 2.2},
                                    hoverinfo="skip", name="Urban Forest Plan priority zone", showlegend=True))


def add_lists(fig: go.Figure, out: pd.DataFrame, hover: pd.Series) -> None:
    """Both lists by tier, colored like the report maps. Plant Tier 3 = white with an orange outline."""
    for (lst, tier), color in TIER_COLORS.items():
        ids = out.index[(out["list"] == lst) & (out["tier"] == tier)]
        if lst == "plant" and tier == "3":
            add_category(fig, ids, color, TIER_NAMES[(lst, tier)], hover, line_color=C["plant_light"], line_width=2.5)
        else:
            add_category(fig, ids, color, TIER_NAMES[(lst, tier)], hover)


def lists_map(df: pd.DataFrame, out: pd.DataFrame, height: int = 620, zone: bool = False,
              key: str | None = None, select: bool = False):
    hover = hover_text(df, out)
    fig = new_map(height)
    add_excluded(fig, df, hover)
    other = df.index[df["in_analysis"] & (out["list"] == "")]
    add_category(fig, other, "#ffffff", "Other screened hexagons", hover, line_color="#c8c8c8", line_width=0.5,
                 opacity=0.35)
    add_lists(fig, out, hover)
    add_outlines(fig, neighborhoods=True, zone=zone)
    return show_map(fig, key=key, select=select)


def show_map(fig: go.Figure, key: str | None = None, select: bool = False):
    if select:
        return st.plotly_chart(fig, width="stretch", key=key, on_select="rerun",
                               selection_mode=("points",), config={"scrollZoom": True, "displaylogo": False})
    st.plotly_chart(fig, width="stretch", key=key, config={"scrollZoom": True, "displaylogo": False})
    return None


def selected_hex(event) -> str | None:
    """hex_id of the first clicked hexagon in a plotly_chart selection event, if any."""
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


# ---------------------------------------------------------------- page bits
def screening_note() -> None:
    st.caption("This is a screening tool, not a final decision. A hexagon on a list is a place to look first.")


def tier_legend_note() -> None:
    st.caption("Click a legend item to hide or show it. Scroll to zoom. Hover over a hexagon for details.")
