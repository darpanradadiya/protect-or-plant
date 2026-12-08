"""Shared colors and map style for the report figures and, later, the dashboard.

Palettes (all colorblind safe):
- canopy: ColorBrewer Greens (one hue, light to dark)
- heat: ColorBrewer OrRd (orange to red, light to dark)
- canopy change: ColorBrewer BrBG (brown = loss, gray-white midpoint = no change, blue-green = gain)
- social vulnerability shares: ColorBrewer Purples, so they never look like heat or canopy
- correlations: RdBu reversed (blue = negative, red = positive), centered on 0
- LISA clusters: two hues per map, dark = cluster, light = outlier. Checked with the dataviz
  validator (OKLab, protanopia and deuteranopia, all pairs): every pair is at least 10 apart.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "mpl"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.colors as mcolors  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

DPI = 300
SEED = 42

# ---- colormaps by meaning
CMAP = {
    "canopy": "Greens",
    "heat": "OrRd",
    "change": "BrBG",
    "equity": "Purples",
    "corr": "RdBu_r",
}

# ---- fixed colors
EXCLUDED = "#e3e3e3"        # hexagons outside the analysis set
PLAIN_MAP_BG = "#f3f3f3"    # dashboard map background when there are no street tiles (offline)
NO_DATA = "#ffffff"         # in the analysis set but no value (drawn with a gray hatch)
NO_DATA_HATCH = "////"
HEX_EDGE = "#ffffff"        # thin white gap between hexagons
NEIGHBORHOOD_EDGE = "#4d4d4d"
UI_ACCENT = NEIGHBORHOOD_EDGE  # dashboard sliders, chips and tabs: neutral, so it never reads as a list color
ZONE_EDGE = "#000000"       # priority zone outline
INK = "#222222"             # text
MUTED = "#6b6b6b"           # secondary text, reference lines
POINT = "#3d3d3d"           # scatter points
CANOPY_LINE = "#1b7837"
HEAT_LINE = "#b8321a"
BOX_FILL = {"canopy": "#a1d99b", "heat": "#fdbb84"}

# LISA cluster colors: 1 = High-High, 2 = Low-High, 3 = Low-Low, 4 = High-Low (esda quadrant codes)
LISA_NOT_SIG = "#bdbdbd"
LISA = {
    "heat": {1: "#b8321a", 4: "#ec8a3c", 3: "#1f5aa6", 2: "#5fa2dd"},
    "change": {1: "#00866a", 4: "#45b89a", 3: "#8c510a", 2: "#cc8a2a"},
}
# Step 4 lists: dark = protect Tier A / plant Tier 1 / core, light = protect Tier B / plant Tier 2 / borderline.
# Plant Tier 3 = white with the light orange hatch. Validator (light mode, all pairs): CVD worst 8.7 (deutan),
# normal vision worst 21.5. Light colors are under 3:1 contrast, so every map has a labeled legend.
LIST_COLOR = {"protect_dark": "#00734a", "protect_light": "#5cc08a", "plant_dark": "#b8321a",
              "plant_light": "#f08c3a"}
LIST_HATCH = "////"
UNLISTED = "#ffffff"        # analysis hexagons on neither list
UNLISTED_EDGE = "#cfcfcf"

LISA_LABEL = {
    "heat": {1: "Hot spot (hot, hot neighbors)", 4: "Hot outlier (hot, cool neighbors)",
             3: "Cool spot (cool, cool neighbors)", 2: "Cool outlier (cool, hot neighbors)"},
    "change": {1: "Gain cluster (gain, gaining neighbors)", 4: "Gain outlier (gain, losing neighbors)",
               3: "Loss cluster (loss, losing neighbors)", 2: "Loss outlier (loss, gaining neighbors)"},
}


def apply_style() -> None:
    """Large, plain type so figures stay readable when shrunk onto a slide."""
    plt.rcParams.update({
        "figure.dpi": 100, "savefig.dpi": DPI, "savefig.bbox": "tight", "savefig.pad_inches": 0.15,
        "font.size": 11, "axes.titlesize": 14, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.labelsize": 12, "xtick.labelsize": 10.5, "ytick.labelsize": 10.5, "legend.fontsize": 10,
        "axes.edgecolor": "#9a9a9a", "axes.labelcolor": INK, "text.color": INK,
        "xtick.color": "#4d4d4d", "ytick.color": "#4d4d4d",
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "grid.linestyle": "-",
        "axes.axisbelow": True, "legend.frameon": False,
    })


def save(fig, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor="white")
    plt.close(fig)
    return path


# ---------------------------------------------------------------- maps
def map_axes(figsize=(7.2, 7.6)):
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_axis_off()
    ax.set_aspect("equal")
    return fig, ax


def scale_bar(ax, miles: float = 2.0) -> None:
    """Scale bar for maps drawn in EPSG:2249 (US feet)."""
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    length = miles * 5280
    xs = x0 + 0.04 * (x1 - x0)
    ys = y0 + 0.04 * (y1 - y0)
    ax.plot([xs, xs + length], [ys, ys], color=INK, lw=2.2, solid_capstyle="butt", zorder=10)
    ax.text(xs + length / 2, ys + 0.012 * (y1 - y0), f"{miles:g} miles", ha="center", va="bottom",
            fontsize=9.5, color=INK, zorder=10)


def draw_excluded(ax, hexes, in_analysis) -> None:
    """Hexagons outside the analysis set in light gray."""
    hexes.loc[~in_analysis].plot(ax=ax, color=EXCLUDED, edgecolor=HEX_EDGE, linewidth=0.15)


def draw_outlines(ax, neighborhoods) -> None:
    neighborhoods.boundary.plot(ax=ax, color=NEIGHBORHOOD_EDGE, linewidth=0.55, zorder=5)


def choropleth(ax, hexes, values, cmap, norm, in_analysis) -> None:
    """Fill analysis hexagons by value. Analysis hexagons with no value get a white fill and gray hatch."""
    sub = hexes.loc[in_analysis].copy()
    sub["_v"] = values.loc[in_analysis]
    has = sub["_v"].notna()
    sub.loc[has].plot(ax=ax, column="_v", cmap=cmap, norm=norm, edgecolor=HEX_EDGE, linewidth=0.15)
    if (~has).any():
        sub.loc[~has].plot(ax=ax, facecolor=NO_DATA, edgecolor="#9a9a9a", hatch=NO_DATA_HATCH, linewidth=0.15)


def colorbar(fig, ax, cmap, norm, label, extend="neither", ticks=None, fmt=None) -> None:
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    cb = fig.colorbar(sm, ax=ax, orientation="horizontal", fraction=0.045, pad=0.02, aspect=32, extend=extend,
                      ticks=ticks, format=fmt)
    cb.set_label(label, fontsize=11)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=10)


def legend_patches(ax, items: list[tuple[str, dict]], loc="upper left", ncol=1, title=None,
                   bbox_to_anchor=None) -> None:
    handles = [Patch(label=label, **kw) for label, kw in items]
    ax.legend(handles=handles, loc=loc, ncol=ncol, title=title, fontsize=9.5, title_fontsize=10,
              handlelength=1.4, handleheight=1.1, borderaxespad=0.2, bbox_to_anchor=bbox_to_anchor,
              columnspacing=1.2)


def excluded_patch(n: int) -> tuple[str, dict]:
    return (f"Not in analysis ({n})", {"facecolor": EXCLUDED, "edgecolor": "#9a9a9a", "linewidth": 0.4})


def no_data_patch(label: str, n: int) -> tuple[str, dict]:
    return (f"{label} ({n})", {"facecolor": NO_DATA, "edgecolor": "#9a9a9a", "hatch": NO_DATA_HATCH,
                               "linewidth": 0.4})


def symmetric_norm(values, q: float = 0.98) -> mcolors.TwoSlopeNorm:
    v = np.nanquantile(np.abs(values), q)
    return mcolors.TwoSlopeNorm(vmin=-v, vcenter=0.0, vmax=v)


def to_hex(values, cmap: str, vmin: float, vmax: float) -> list[str]:
    """Value to hex color with a named palette (for the dashboard)."""
    cm = plt.get_cmap(cmap)
    norm = mcolors.Normalize(vmin=vmin, vmax=vmax, clip=True)
    return [mcolors.to_hex(cm(norm(v))) if np.isfinite(v) else EXCLUDED for v in values]
