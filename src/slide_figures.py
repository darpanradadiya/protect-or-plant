"""Slide versions of the report figures: same data and plot_style colors, larger type, no figure titles.

The slide title carries the message, so these figures drop the report titles and subtitles, use short labels
and keep legends to a few large items. Saved at 200 dpi to presentation/figures/.

Run after build_lists.py and report_figures.py:  .venv/bin/python -I src/slide_figures.py

Writes presentation/figures/:
- slide_analysis_set.png   screened and left out hexagons (slide 7)
- slide_canopy_map.png     tree cover 2024 (slide 11)
- slide_heat_map.png       final heat rank (slide 11)
- slide_lisa.png           local heat clusters of the final heat rank (slide 12)
- slide_income.png         median tree cover and heat rank by low income group, bar version (slide 13)
- slide_lists_map.png      the two lists by tier (slide 16)
- slide_satellite.png      the satellite check of the plant list (backup)
- slide_sensitivity.png    overlap with the baseline list, one rule changed at a time (slide 18)
- slide_priority.png       plant list against all screened hexagons, priority layers (slide 19)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib.colors as mcolors  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from src import eda  # noqa: E402
from src import plot_style as ps  # noqa: E402
from src import report_figures as rf  # noqa: E402
from src.common import PROCESSED  # noqa: E402
from src.rules import BASELINE, FIELD_CHECK  # noqa: E402

OUT = ROOT / "presentation" / "figures"
TAB = ROOT / "reports" / "tables"
DPI = 200
C = ps.LIST_COLOR
BAR_GRAY = "#8a8a8a"   # neutral bars, so green and red stay for the two lists
SCREENED = "#9e9e9e"


def style() -> None:
    ps.apply_style()
    plt.rcParams.update({
        "font.family": ["Arial", "DejaVu Sans"], "font.size": 17, "axes.labelsize": 18,
        "xtick.labelsize": 16, "ytick.labelsize": 16, "legend.fontsize": 16, "axes.titlesize": 18,
        "savefig.dpi": DPI, "savefig.pad_inches": 0.08,
    })


def save(fig, name: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    fig.savefig(path, dpi=DPI, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return path


def legend(ax, items, loc="lower right", ncol=1, **kw) -> None:
    handles = [Patch(label=label, **style_kw) for label, style_kw in items]
    ax.legend(handles=handles, loc=loc, ncol=ncol, fontsize=16, handlelength=1.3, handleheight=1.1,
              borderaxespad=0.1, frameon=False, **kw)


def base(m, nb, figsize=(6.6, 6.9)):
    fig, ax = ps.map_axes(figsize=figsize)
    ps.draw_excluded(ax, m.geometry.to_frame(), m["in_analysis"])
    return fig, ax


def finish(ax, nb) -> None:
    ps.draw_outlines(ax, nb)
    ax.set_xlim(*eda.XLIM)
    ax.set_ylim(*eda.YLIM)
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    length = 2 * 5280
    xs, ys = x0 + 0.04 * (x1 - x0), y0 + 0.04 * (y1 - y0)
    ax.plot([xs, xs + length], [ys, ys], color=ps.INK, lw=2.5, solid_capstyle="butt", zorder=10)
    ax.text(xs + length / 2, ys + 0.015 * (y1 - y0), "2 miles", ha="center", va="bottom", fontsize=15, zorder=10)


def colorbar(fig, ax, cmap, norm, label, extend="neither", ticks=None) -> None:
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    cb = fig.colorbar(sm, ax=ax, orientation="horizontal", fraction=0.05, pad=0.02, aspect=24, extend=extend,
                      ticks=ticks)
    cb.set_label(label, fontsize=18)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=16)


# ---------------------------------------------------------------- maps
def analysis_set_map(m, nb) -> Path:
    ia = m["in_analysis"]
    fig, ax = base(m, nb)
    m.loc[ia].plot(ax=ax, color=SCREENED, edgecolor=ps.HEX_EDGE, linewidth=0.2)
    finish(ax, nb)
    for text, xy in [("Logan Airport", m.loc[m["special_area"] == "airport"].union_all().centroid),
                     ("Harbor Islands", m.loc[m["special_area"] == "harbor_islands"].union_all().centroid)]:
        ax.annotate(text, (xy.x, xy.y), xytext=(28, 34) if text == "Logan Airport" else (-10, -70),
                    textcoords="offset points", fontsize=16, color=ps.INK,
                    arrowprops={"arrowstyle": "-", "color": ps.MUTED, "lw": 1.2})
    legend(ax, [(f"Screened ({int(ia.sum())})", {"facecolor": SCREENED, "edgecolor": "#9a9a9a"}),
                (f"Left out ({int((~ia).sum())})", {"facecolor": ps.EXCLUDED, "edgecolor": "#9a9a9a"})],
           loc="lower right")
    return save(fig, "slide_analysis_set.png")


def canopy_map(m, nb) -> Path:
    fig, ax = base(m, nb)
    norm = mcolors.Normalize(0, 80)
    ps.choropleth(ax, m.geometry.to_frame(), m["canopy_pct_2024"], ps.CMAP["canopy"], norm, m["in_analysis"])
    finish(ax, nb)
    colorbar(fig, ax, ps.CMAP["canopy"], norm, "Tree cover in 2024, % of land", extend="max",
             ticks=[0, 20, 40, 60, 80])
    return save(fig, "slide_canopy_map.png")


def heat_map(m, nb) -> Path:
    fig, ax = base(m, nb)
    norm = mcolors.Normalize(0, 100)
    ps.choropleth(ax, m.geometry.to_frame(), 100 * m[rf.FINAL], ps.CMAP["heat"], norm, m["in_analysis"])
    finish(ax, nb)
    colorbar(fig, ax, ps.CMAP["heat"], norm, "Hotter than this % of hexagons", ticks=[0, 20, 40, 60, 80, 100])
    return save(fig, "slide_heat_map.png")


def lisa_map(m, nb) -> tuple[Path, dict]:
    a = m[m["in_analysis"]].copy()
    aw, w, islands, _ = eda.weights(a)
    cat, sig_fdr = rf.lisa(aw, w, rf.FINAL)
    fig, ax = base(m, nb)
    g = m.geometry.to_frame()
    rest = a.index.difference(cat.index[cat.isin([1, 3])])
    g.loc[rest].plot(ax=ax, color=ps.LISA_NOT_SIG, edgecolor=ps.HEX_EDGE, linewidth=0.2)
    for q in (1, 3, 2, 4):
        ids = cat.index[cat == q]
        if len(ids) and q in (1, 3):
            g.loc[ids].plot(ax=ax, color=ps.LISA["heat"][q], edgecolor=ps.HEX_EDGE, linewidth=0.2)
    finish(ax, nb)
    n = {q: int((cat == q).sum()) for q in (1, 2, 3, 4)}
    legend(ax, [(f"Hot spot ({n[1]})", {"facecolor": ps.LISA["heat"][1]}),
                (f"Cool spot ({n[3]})", {"facecolor": ps.LISA["heat"][3]}),
                ("No cluster", {"facecolor": ps.LISA_NOT_SIG}),
                ("Left out", {"facecolor": ps.EXCLUDED, "edgecolor": "#9a9a9a"})], loc="lower right")
    return save(fig, "slide_lisa.png"), n


TIERS = [(("protect", "A"), C["protect_dark"], "Protect A"), (("protect", "B"), C["protect_light"], "Protect B"),
         (("plant", "1"), C["plant_dark"], "Plant 1"), (("plant", "2"), C["plant_light"], "Plant 2"),
         (("plant", "3"), ps.UNLISTED, "Plant 3")]


def lists_map(m, nb, s) -> Path:
    fig, ax = base(m, nb, figsize=(7.4, 7.2))
    g = m.geometry.to_frame()
    a = s[s["in_analysis"]]
    other = a.index[a["list"].isna() | (a["list"] == "")]
    g.loc[other].plot(ax=ax, facecolor=ps.UNLISTED, edgecolor=ps.UNLISTED_EDGE, linewidth=0.3)
    items = []
    for (lst, tier), color, label in TIERS:
        ids = a.index[(a["list"] == lst) & (a["tier"].astype(str) == tier)]
        if tier == "3":
            g.loc[ids].plot(ax=ax, facecolor=ps.UNLISTED, edgecolor=C["plant_light"], hatch=ps.LIST_HATCH,
                            linewidth=1.6)
            kw = {"facecolor": ps.UNLISTED, "edgecolor": C["plant_light"], "hatch": ps.LIST_HATCH, "linewidth": 1.6}
        else:
            g.loc[ids].plot(ax=ax, color=color, edgecolor=ps.HEX_EDGE, linewidth=0.2)
            kw = {"facecolor": color}
        items.append((f"{label} ({len(ids)})", kw))
    finish(ax, nb)
    legend(ax, items, loc="lower right")
    return save(fig, "slide_lists_map.png")


# ---------------------------------------------------------------- charts
def income_bars(s6: dict) -> Path:
    t = pd.DataFrame(s6["income"]["groups"])
    cut = s6["income"]["plant_heat_cutoff"]
    labels = [f"Q{k}\n{r}" for k, r in zip(range(1, 6), t["low income share (%)"])]  # Q1 to Q5, as in the report
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 5.0))
    colors = [BAR_GRAY] * 4 + [ps.INK]
    for ax, col, ylab, fmt, top in [
            (axes[0], "median canopy 2024 (%)", "Median tree cover, 2024 (%)", "{:.1f}%", 40),
            (axes[1], "median final heat rank", "Median heat rank (1 = hottest)", "{:.2f}", 1.0)]:
        v = t[col].to_numpy()
        ax.bar(range(5), v, color=colors, width=0.62)
        for i, x in enumerate(v):
            ax.text(i, x + top * 0.02, fmt.format(x), ha="center", va="bottom", fontsize=16)
        ax.set_xticks(range(5), labels)
        ax.set_ylim(0, top)
        ax.set_title(ylab, loc="left", fontsize=18, fontweight="bold")
        ax.grid(axis="x", visible=False)
        ax.set_xlabel("Low income group (share of residents)")
    axes[1].axhline(cut, color=ps.INK, ls="--", lw=1.6)
    axes[1].text(-0.4, cut + 0.025, f"plant list cutoff ({cut:.2f})", fontsize=15, va="bottom")
    fig.tight_layout(w_pad=3)
    return save(fig, "slide_income.png")


def satellite(s) -> Path:
    a = s[s["in_analysis"]]
    plant = a[a["list"] == "plant"]
    rest = a[a["list"] != "plant"]
    fig, ax = plt.subplots(figsize=(7.4, 6.6))
    ax.axvspan(BASELINE.plant_heat_min, 1.025, color="#f2f2f2", zorder=0)
    ax.scatter(rest["heat_rank_air_a"], rest["lst_rank_recent_a"], s=14, color="#c4c4c4", zorder=2)
    tier = plant["tier"].astype(str)
    for t, color, label, kw in [("1", C["plant_dark"], "Tier 1: still hot", {}),
                                ("2", C["plant_light"], "Tier 2: mixed or shore", {}),
                                ("3", "none", "Tier 3: not confirmed", {"edgecolors": C["plant_light"],
                                                                         "linewidths": 2.2})]:
        p = plant[tier == t]
        ax.scatter(p["heat_rank_air_a"], p["lst_rank_recent_a"], s=70 if t == "3" else 46,
                   color=color if t != "3" else "none", label=f"{label} ({len(p)})", zorder=4, **kw)
    for y, txt in [(BASELINE.sat_hot_min, "still hot"), (BASELINE.sat_mixed_min, "mixed")]:
        ax.axhline(y, color=ps.MUTED, ls="--", lw=1.2, zorder=1)
        ax.text(0.01, y + 0.012, txt, fontsize=15, color=ps.MUTED)
    ax.text(0.79, 0.02, "plant heat cutoff", fontsize=14, color=ps.MUTED, ha="right")
    ax.set_xlim(0, 1.025)
    ax.set_ylim(0, 1.025)
    ax.set_xlabel("Heat rank, July 2019 (1 = hottest)")
    ax.set_ylabel("Satellite rank, 2024 and 2025")
    ax.legend(loc="upper left", fontsize=15, frameon=True, framealpha=0.95, edgecolor="#dddddd",
              handletextpad=0.3, borderpad=0.5)
    return save(fig, "slide_satellite.png")


SHORT = {
    "plant heat cutoff 0.75": "Heat cutoff 0.75", "plant canopy cutoff 25th percentile": "Few trees: 25th pct",
    "plant heat cutoff 0.85": "Heat cutoff 0.85", "plant canopy cutoff 15th percentile": "Few trees: 15th pct",
    "ranks over all hexagons (old ranks)": "Ranks over all hexagons",
    "heat index instead of air temperature": "Heat index, not air",
    "protect leafy cutoff 60th percentile": "Leafy: 60th pct", "protect loss cutoff -0.5 points": "Loss: 0.5 points",
    "protect leafy cutoff 75th percentile": "Leafy: 75th pct", "protect loss cutoff -1.5 points": "Loss: 1.5 points",
}


def sensitivity() -> Path:
    t = pd.read_csv(TAB / "tab_s4_sensitivity.csv")
    t = pd.concat([t[t["list_changed"] == "plant"].sort_values("jaccard", ascending=False),
                   t[t["list_changed"] == "protect"].sort_values("jaccard", ascending=False)])
    fig, ax = plt.subplots(figsize=(8.6, 6.4))
    y, ys, colors = 0.0, [], []
    for _, r in t.iterrows():
        if ys and r["list_changed"] == "protect" and colors[-1] == C["plant_dark"]:
            y += 0.7
        ys.append(y)
        colors.append(C["plant_dark"] if r["list_changed"] == "plant" else C["protect_dark"])
        y += 1
    ax.barh(ys, t["jaccard"], color=colors, height=0.66)
    for yy, v in zip(ys, t["jaccard"]):
        ax.text(v + 0.012, yy, f"{v:.2f}", va="center", fontsize=15)
    ax.set_yticks(ys, [SHORT.get(s, s) for s in t["scenario"]])
    ax.invert_yaxis()
    ax.set_xlim(0, 1.0)
    ax.set_xlabel("Overlap with the official list (1 = same)")
    ax.grid(axis="y", visible=False)
    legend(ax, [("Plant list", {"facecolor": C["plant_dark"]}), ("Protect list", {"facecolor": C["protect_dark"]})],
           loc="lower left", ncol=2, bbox_to_anchor=(-0.02, -0.32))
    return save(fig, "slide_sensitivity.png")


def priority(s4: dict) -> Path:
    p = s4["profile"]
    rows = [("Priority zone", "in_priority_zone_share"), ("Heat hours layer", "pz_heat_hours_share"),
            ("Heat focus\nneighborhoods", "focus_share")]
    fig, ax = plt.subplots(figsize=(8.2, 5.4))
    x = np.arange(len(rows))
    for off, key, color, label in [(-0.2, "Plant list", C["plant_dark"], "Plant list"),
                                   (0.2, "All analysis hexagons", BAR_GRAY, "All screened hexagons")]:
        v = [100 * p[key][k] for _, k in rows]
        ax.bar(x + off, v, width=0.38, color=color, label=label)
        for xi, vi in zip(x + off, v):
            ax.text(xi, vi + 1.5, f"{vi:.0f}%", ha="center", va="bottom", fontsize=17)
    ax.set_xticks(x, [r for r, _ in rows])
    ax.set_ylim(0, 85)
    ax.set_ylabel("Share of hexagons (%)")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right", fontsize=16, frameon=False)
    return save(fig, "slide_priority.png")


def main() -> None:
    style()
    m, nb = eda.load()
    s = pd.read_csv(PROCESSED / "hex_scored.csv", index_col="hex_id", dtype={"tier": str})
    m[rf.FINAL] = s["heat_rank_air_a"].reindex(m.index)
    x0, y0, x1, y1 = m.total_bounds
    pad = 0.02 * (x1 - x0)
    eda.XLIM, eda.YLIM = (x0 - pad, x1 + pad), (y0 - pad, y1 + pad)
    s4 = json.loads((TAB / "step4_results.json").read_text(encoding="utf-8"))
    s6 = json.loads((TAB / "step6_results.json").read_text(encoding="utf-8"))
    done = [analysis_set_map(m, nb), canopy_map(m, nb), heat_map(m, nb)]
    path, n = lisa_map(m, nb)
    done += [path, lists_map(m, nb, s), income_bars(s6), satellite(s), sensitivity(), priority(s4)]
    assert set(FIELD_CHECK) <= set(s.index[s["field_check"]])
    print("LISA counts (quadrant: hexagons):", n)
    for p in done:
        print(p.relative_to(ROOT))


if __name__ == "__main__":
    main()
