"""Step 3 exploratory data analysis on the analysis hexagons (in_analysis = True).

Writes figures to reports/figures/ (PNG, 300 dpi), tables to reports/tables/ (CSV + LaTeX booktabs),
and the key numbers to reports/tables/eda_results.json.

Sections follow the Step 3 plan:
C1 summary table, C2 maps, C3 relationships, C4 spatial patterns (Moran's I, LISA),
C5 time of day, C6 canopy change, C7 equity and neighborhoods, C8 inputs for Step 4.

Run from the project root:
    .venv/bin/python -I src/eda.py
"""

from __future__ import annotations

import json
import re
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import plot_style as ps  # noqa: E402  (sets the matplotlib backend first)

import geopandas as gpd  # noqa: E402
import matplotlib.colors as mcolors  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from esda import Moran, Moran_Local, fdr  # noqa: E402
from libpysal.weights import Queen  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402
from statsmodels.nonparametric.smoothers_lowess import lowess  # noqa: E402

from src.common import FOCUS_NEIGHBORHOODS, PROCESSED, RAW, REPORTS  # noqa: E402

FIG = REPORTS / "figures"
TAB = REPORTS / "tables"
GPKG = PROCESSED / "hex_master.gpkg"
NEIGHBORHOODS = RAW / "boston" / "boston_neighborhood_boundaries.geojson"
SEED = ps.SEED
PERMUTATIONS = 999
LISA_ALPHA = 0.05
DEAD_ZONE = 0.5  # canopy change smaller than this (in points) counts as steady
TOP_SHARE = 0.20
FOCUS = FOCUS_NEIGHBORHOODS
PCTS = [10, 20, 25, 33, 50, 67, 75, 80, 90]

LABEL = {
    "canopy_pct_2019": "Canopy 2019 (% of land, 2014-2019 assessment)",
    "canopy_pct_2019_1924": "Canopy 2019 (% of land, 2019-2024 assessment)",
    "canopy_pct_2024": "Canopy 2024 (% of land)",
    "canopy_chg_pts_1924": "Canopy change 2019-2024 (points)",
    "canopy_chg_pts_1419": "Canopy change 2014-2019 (points)",
    "heat_am_hi_f_2019": "Heat index, morning 6 am (F)",
    "heat_pm_hi_f_2019": "Heat index, afternoon 3 pm (F)",
    "heat_ev_hi_f_2019": "Heat index, evening 7 pm (F)",
    "heat_am_temp_f_2019": "Air temperature, morning 6 am (F)",
    "heat_pm_temp_f_2019": "Air temperature, afternoon 3 pm (F)",
    "heat_ev_temp_f_2019": "Air temperature, evening 7 pm (F)",
    "lst_c_recent": "Land surface temperature 2024-25 (C)",
    "heat_rank_2019": "Heat rank 2019 (heat index)",
    "heat_rank_2019_air": "Heat rank 2019 (air temperature)",
    "lst_rank_recent": "Surface temperature rank 2024-25",
    "lc_impervious_pct_2024": "Impervious cover 2024 (%)",
    "svi_lowinc_share": "Low income share (%)",
    "svi_poc_share": "People of color share (%)",
    "svi_older_share": "Older adults 65+ share (%)",
    "children_share_u18": "Children under 18 share (%)",
    "svi_disab_share": "People with a disability share (%)",
}
SHARE_COLS = ["svi_lowinc_share", "svi_poc_share", "svi_older_share", "children_share_u18", "svi_disab_share"]

warnings.filterwarnings("ignore", message=".*islands.*")
warnings.filterwarnings("ignore", message=".*not fully connected.*")


# ---------------------------------------------------------------- helpers
def load() -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    m = gpd.read_file(GPKG, layer="hex_master").set_index("hex_id")
    for c in [c for c in m.columns if c.startswith("flag_")] + ["in_analysis", "in_priority_zone"]:
        m[c] = m[c].astype(bool)
    m["exclusion_reason"] = m["exclusion_reason"].fillna("")
    m["special_area"] = m["special_area"].fillna("")
    nb = gpd.read_file(NEIGHBORHOODS).to_crs(m.crs)
    nb["geometry"] = nb.geometry.make_valid()
    return m, nb


TEX_HEADERS = {
    "hexagons": "Hexagons", "land_acres": "Land (ac)", "canopy_2019": "Canopy 2019 (%)",
    "canopy_2024": "Canopy 2024 (%)", "change_pts": "Change (pts)", "heat_index_pm_f": "Heat index 3 pm (F)",
    "heat_rank": "Heat rank", "lst_c": "LST (C)", "population": "Population", "lowinc_share": "Low income (%)",
    "poc_share": "POC (%)",
}


def write_table(df: pd.DataFrame, name: str, caption: str, fmt: dict | None = None, index: bool = False,
                default_fmt: str = "{:,.2f}", column_format: str | None = None, tex_df: pd.DataFrame | None = None
                ) -> None:
    """CSV with full values, LaTeX (booktabs) with formatted strings.

    column_format overrides the automatic alignment (for example p{9cm} for long text) and turns off
    resizebox. tex_df, if given, is written to LaTeX instead of df (for a shorter LaTeX version).
    Otherwise tables with 7 or more columns are wrapped in resizebox (needs the graphicx package)."""
    TAB.mkdir(parents=True, exist_ok=True)
    df.to_csv(TAB / f"{name}.csv", index=index)
    if tex_df is not None:
        df = tex_df
    fmt = fmt or {}
    out = df.copy()
    for c in out.columns:
        f = fmt.get(c, default_fmt)
        if pd.api.types.is_bool_dtype(out[c]):
            out[c] = out[c].map({True: "yes", False: "no"})
        elif pd.api.types.is_integer_dtype(out[c]):
            out[c] = out[c].map(lambda v: f"{v:,d}")
        elif pd.api.types.is_float_dtype(out[c]):
            out[c] = out[c].map(lambda v: "" if pd.isna(v) else f.format(v))
    align = "".join("r" if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c])
                    else "l" for c in df.columns)
    if index:
        align = "l" + align
    align = column_format or align
    out = out.rename(columns={c: TEX_HEADERS[c] for c in out.columns if c in TEX_HEADERS})
    tex = out.to_latex(index=index, escape=True, caption=latex_escape(caption), label=f"tab:{name}",
                       position="htbp", column_format=align)
    if column_format is None and df.shape[1] + int(index) >= 7:
        tex = tex.replace("\\begin{tabular}", "\\resizebox{\\linewidth}{!}{%\n\\begin{tabular}")
        tex = tex.replace("\\end{tabular}", "\\end{tabular}}")
    (TAB / f"{name}.tex").write_text(tex, encoding="utf-8")


def latex_escape(text: str) -> str:
    """Escape LaTeX special characters in one pass (captions are passed to LaTeX as is by pandas)."""
    table = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
             "{": r"\{", "}": r"\}"}
    return re.sub(r"[\\&%$#_{}]", lambda mt: table[mt.group(0)], text)


def title(ax, main: str, sub: str | None = None) -> None:
    ax.set_title(main, pad=24 if sub else 8, loc="left")
    if sub:
        ax.text(0, 1.01, sub, transform=ax.transAxes, fontsize=10.5, color=ps.MUTED, va="bottom", ha="left")


def nice_ceil(x: float, step: float) -> float:
    return float(np.ceil(x / step) * step)


def land_weighted(g: pd.DataFrame, canopy: str, land: str = "land_sqft_2024") -> float:
    return float(100 * g[canopy].sum() / g[land].sum())


# ---------------------------------------------------------------- C1
C1_VARS = [
    "canopy_pct_2019", "canopy_pct_2019_1924", "canopy_pct_2024", "canopy_chg_pts_1924",
    "heat_am_hi_f_2019", "heat_pm_hi_f_2019", "heat_ev_hi_f_2019",
    "heat_am_temp_f_2019", "heat_pm_temp_f_2019", "heat_ev_temp_f_2019",
    "lst_c_recent", *SHARE_COLS,
]


def c1_summary(a: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for c in C1_VARS:
        s = a[c].dropna() * (100 if c in SHARE_COLS else 1)
        rows.append({"variable": LABEL[c], "column": c, "n": int(s.size), "mean": s.mean(), "min": s.min(),
                     "q25": s.quantile(0.25), "median": s.median(), "q75": s.quantile(0.75), "max": s.max()})
    df = pd.DataFrame(rows)
    write_table(df.drop(columns="column"), "tab_c1_summary",
                f"Summary of key variables, {len(a)} analysis hexagons. Shares are percent of population. "
                "Social vulnerability shares are missing for hexagons with no residential land.",
                default_fmt="{:,.1f}")
    return df


# ---------------------------------------------------------------- C2
def base_map(m, nb, values, cmap, norm, main, sub, cb_label, extend="neither", nodata_label=None, fmt=None):
    ia = m["in_analysis"]
    fig, ax = ps.map_axes()
    ps.draw_excluded(ax, m.geometry.to_frame(), ia)
    ps.choropleth(ax, m.geometry.to_frame(), values, cmap, norm, ia)
    ps.draw_outlines(ax, nb)
    ax.set_xlim(*XLIM)
    ax.set_ylim(*YLIM)
    items = [ps.excluded_patch(int((~ia).sum()))]
    n_nodata = int((values[ia].isna()).sum())
    if n_nodata and nodata_label:
        items.append(ps.no_data_patch(nodata_label, n_nodata))
    ps.legend_patches(ax, items, loc="lower right")
    ps.scale_bar(ax)
    ps.colorbar(fig, ax, cmap, norm, cb_label, extend=extend, fmt=fmt)
    title(ax, main, sub)
    return fig, ax


def c2_maps(m, nb, n_a) -> dict:
    a = m[m["in_analysis"]]
    out = {}
    sub = f"{n_a} analysis hexagons (25 ha each). Gray = not in analysis. Lines = neighborhoods."

    vmax = nice_ceil(a["canopy_pct_2024"].quantile(0.98), 10)
    norm = mcolors.Normalize(0, vmax)
    fig, _ = base_map(m, nb, m["canopy_pct_2024"], ps.CMAP["canopy"], norm, "Tree canopy, 2024", sub,
                      "Canopy, percent of land", extend="max")
    out["canopy_pct_2024"] = ps.save(fig, FIG / "fig_c2_map_canopy_pct_2024.png")

    norm = ps.symmetric_norm(a["canopy_chg_pts_1924"])
    fig, _ = base_map(m, nb, m["canopy_chg_pts_1924"], ps.CMAP["change"], norm,
                      "Canopy change, 2019 to 2024", sub,
                      "Change in canopy, percentage points (brown = loss, green = gain)", extend="both")
    out["canopy_chg_pts_1924"] = ps.save(fig, FIG / "fig_c2_map_canopy_change_1924.png")

    lo, hi = a["heat_pm_hi_f_2019"].quantile([0.02, 0.98])
    norm = mcolors.Normalize(np.floor(lo), np.ceil(hi))
    fig, _ = base_map(m, nb, m["heat_pm_hi_f_2019"], ps.CMAP["heat"], norm,
                      "Afternoon heat index, July 2019 (Heat Watch)", sub, "Heat index at 3 pm, degrees F",
                      extend="both")
    out["heat_pm_hi_f_2019"] = ps.save(fig, FIG / "fig_c2_map_heat_pm_2019.png")

    lo, hi = a["lst_c_recent"].quantile([0.02, 0.98])
    norm = mcolors.Normalize(np.floor(lo), np.ceil(hi))
    fig, _ = base_map(m, nb, m["lst_c_recent"], ps.CMAP["heat"], norm,
                      "Land surface temperature, summers 2024 and 2025 (Landsat)", sub,
                      "Median surface temperature over 6 clear scenes, degrees C", extend="both")
    out["lst_c_recent"] = ps.save(fig, FIG / "fig_c2_map_lst_recent.png")

    vmax = nice_ceil(100 * a["svi_lowinc_share"].quantile(0.98), 10) / 100
    norm = mcolors.Normalize(0, vmax)
    fig, _ = base_map(m, nb, m["svi_lowinc_share"], ps.CMAP["equity"], norm,
                      "Low income share (below 150% of poverty level)", sub,
                      "Share of residents, percent (ACS 2008-2012)", extend="max",
                      nodata_label="No residential land", fmt=mcolors_percent())
    out["svi_lowinc_share"] = ps.save(fig, FIG / "fig_c2_map_lowinc_share.png")

    vmax = nice_ceil(a["canopy_pct_2024"].quantile(0.98), 10)
    norm = mcolors.Normalize(0, vmax)
    fig, ax = base_map(m, nb, m["canopy_pct_2024"], ps.CMAP["canopy"], norm,
                       "Urban Forest Plan priority zone over tree canopy, 2024", sub,
                       "Canopy, percent of land", extend="max")
    zone = m.loc[m["in_priority_zone"]].dissolve()
    zone.boundary.plot(ax=ax, color=ps.ZONE_EDGE, linewidth=1.8, zorder=6)
    n_zone, n_zone_a = int(m["in_priority_zone"].sum()), int(a["in_priority_zone"].sum())
    handles = ax.get_legend().legend_handles
    labels = [t.get_text() for t in ax.get_legend().get_texts()]
    handles.append(Line2D([0], [0], color=ps.ZONE_EDGE, lw=1.8))
    labels.append(f"Priority zone: hexagons at least\nhalf inside ({n_zone}; {n_zone_a} in analysis)")
    ax.legend(handles, labels, loc="lower right", fontsize=9.5, handlelength=1.4, borderaxespad=0.2)
    out["priority_zone"] = ps.save(fig, FIG / "fig_c2_map_priority_zone_over_canopy.png")
    return {k: str(v.relative_to(ROOT)) for k, v in out.items()}


def mcolors_percent():
    from matplotlib.ticker import FuncFormatter
    return FuncFormatter(lambda v, _: f"{100 * v:.0f}%")


# ---------------------------------------------------------------- C3
def scatter_trend(a, x, y, main, xlabel, ylabel, path, line_color, frac=0.4, diag=False):
    d = a[[x, y]].dropna()
    rho, p = spearmanr(d[x], d[y])
    fig, ax = plt.subplots(figsize=(7.0, 5.4))
    ax.scatter(d[x], d[y], s=14, color=ps.POINT, alpha=0.45, linewidths=0, zorder=2)
    if diag:
        lim = [0, 1]
        ax.plot(lim, lim, color=ps.MUTED, lw=1.2, zorder=1, label="Equal ranks")
        ax.legend(loc="upper left")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
    else:
        sm = lowess(d[y], d[x], frac=frac, return_sorted=True)
        ax.plot(sm[:, 0], sm[:, 1], color=line_color, lw=2.4, zorder=3, label=f"LOWESS trend (frac = {frac})")
        ax.legend(loc="upper right")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.text(0.02, 0.03, f"Spearman rho = {rho:.2f}, n = {len(d)}", transform=ax.transAxes, fontsize=10.5,
            color=ps.INK, ha="left", va="bottom",
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.85, "pad": 2})
    title(ax, main, "Each dot is one analysis hexagon")
    ps.save(fig, path)
    return {"rho": float(rho), "p_naive": float(p), "n": int(len(d)), "figure": str(path.relative_to(ROOT))}


SHORT = {"canopy_pct_2024": "Canopy 24", "canopy_chg_pts_1924": "Change 19-24", "heat_rank_2019": "Heat rank",
         "heat_rank_2019_air": "Heat rank (air)", "lst_rank_recent": "LST rank", "lc_impervious_pct_2024": "Imperv.",
         "svi_lowinc_share": "Low inc.", "svi_poc_share": "POC", "svi_older_share": "65+",
         "children_share_u18": "Under 18"}
CORR_VARS = ["canopy_pct_2024", "canopy_chg_pts_1924", "heat_rank_2019", "heat_rank_2019_air", "lst_rank_recent",
             "lc_impervious_pct_2024", "svi_lowinc_share", "svi_poc_share", "svi_older_share", "children_share_u18"]


def c3_relationships(a) -> dict:
    res = {}
    res["canopy19_vs_heat_pm"] = scatter_trend(
        a, "canopy_pct_2019", "heat_pm_hi_f_2019", "More canopy, cooler afternoons (July 2019)",
        "Canopy 2019, percent of land (2014-2019 assessment)", "Afternoon heat index, 3 pm (F)",
        FIG / "fig_c3_scatter_canopy2019_vs_heat_pm.png", ps.HEAT_LINE)
    res["canopy24_vs_lst"] = scatter_trend(
        a, "canopy_pct_2024", "lst_c_recent", "More canopy, cooler surfaces (summers 2024-2025)",
        "Canopy 2024, percent of land", "Land surface temperature, median of 6 scenes (C)",
        FIG / "fig_c3_scatter_canopy2024_vs_lst.png", ps.HEAT_LINE)
    res["heat_rank_vs_lst_rank"] = scatter_trend(
        a, "heat_rank_2019", "lst_rank_recent", "Do 2019 hot spots stay hot from space?",
        "Heat rank 2019, Heat Watch heat index (1 = hottest)", "Surface temperature rank 2024-25 (1 = hottest)",
        FIG / "fig_c3_scatter_heat_rank_vs_lst_rank.png", ps.HEAT_LINE, diag=True)

    # canopy against each time of day
    per_rows = []
    for hc in ["heat_am_hi_f_2019", "heat_pm_hi_f_2019", "heat_ev_hi_f_2019",
               "heat_am_temp_f_2019", "heat_pm_temp_f_2019", "heat_ev_temp_f_2019", "heat_rank_2019",
               "heat_rank_2019_air", "lst_rank_recent"]:
        per_rows.append({"heat measure": LABEL[hc],
                         "canopy 2019 (2014-2019 file)": a[["canopy_pct_2019", hc]].corr("spearman").iat[0, 1],
                         "canopy 2024": a[["canopy_pct_2024", hc]].corr("spearman").iat[0, 1]})
    per = pd.DataFrame(per_rows)
    write_table(per, "tab_c3_canopy_vs_heat_by_time",
                f"Spearman correlation of canopy with each heat measure, {len(a)} analysis hexagons.")
    res["canopy_vs_heat_by_time"] = per.to_dict("records")
    off = a[(a["heat_rank_2019"] > 0.7) & (a["lst_rank_recent"] < 0.4)]
    res["hot_2019_cool_lst"] = {"n": int(len(off)), "neighborhoods": off["neighborhood"].value_counts().to_dict(),
                                "median_land_share": float(off["land_share"].median()),
                                "median_land_share_all": float(a["land_share"].median()),
                                "n_partial": int(off["flag_partial"].sum())}
    res["air_rank_vs_lst_rank"] = float(a[["heat_rank_2019_air", "lst_rank_recent"]].corr("spearman").iat[0, 1])

    d = a[CORR_VARS]
    rho = d.corr(method="spearman")
    n = d.notna().astype(int).T @ d.notna().astype(int)
    pvals = pd.DataFrame(np.nan, index=CORR_VARS, columns=CORR_VARS)
    for i in CORR_VARS:
        for j in CORR_VARS:
            if i != j:
                dd = d[[i, j]].dropna()
                pvals.loc[i, j] = spearmanr(dd[i], dd[j])[1]
    labels = [LABEL[c] for c in CORR_VARS]
    fig, ax = plt.subplots(figsize=(9.2, 7.8))
    mask = np.triu(np.ones_like(rho, dtype=bool), k=1)
    vals = rho.mask(mask)
    im = ax.imshow(vals, cmap=ps.CMAP["corr"], vmin=-1, vmax=1)
    for i in range(len(CORR_VARS)):
        for j in range(i + 1):
            v = rho.iat[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=9.5,
                    color="white" if abs(v) > 0.6 else ps.INK)
    ax.set_xticks(range(len(labels)), labels, rotation=40, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cb.set_label("Spearman rank correlation")
    cb.outline.set_visible(False)
    title(ax, "How the key variables move together",
          f"Spearman correlations, {len(a)} analysis hexagons (pairwise; shares missing where no residents)")
    ps.save(fig, FIG / "fig_c3_spearman_heatmap.png")
    tab = rho.copy()
    tab.index = labels
    tab.columns = [SHORT[c] for c in CORR_VARS]
    tab = tab.reset_index().rename(columns={"index": "variable"})
    write_table(tab, "tab_c3_spearman", "Spearman rank correlations between key variables, analysis hexagons "
                "(pairwise complete). Simple p-values overstate significance because nearby hexagons are alike.")
    res["spearman"] = {f"{i}|{j}": {"rho": float(rho.loc[i, j]), "p_naive": float(pvals.loc[i, j]),
                                    "n": int(n.loc[i, j])} for i in CORR_VARS for j in CORR_VARS if i < j}
    return res


# ---------------------------------------------------------------- C4
MORAN_VARS = ["canopy_pct_2024", "canopy_chg_pts_1924", "heat_rank_2019", "lst_rank_recent"]


def weights(a: gpd.GeoDataFrame):
    w = Queen.from_dataframe(a, use_index=True)
    islands = list(w.islands)
    if islands:
        a = a.drop(index=islands)
        w = Queen.from_dataframe(a, use_index=True)
    w.transform = "R"
    card = pd.Series(w.cardinalities)
    comp = pd.Series(w.component_labels, index=a.index)
    comp_nb = {int(k): a.loc[comp == k, "neighborhood"].value_counts().to_dict() for k in sorted(comp.unique())}
    return a, w, islands, {"n": int(w.n), "islands": islands, "min_neighbors": int(card.min()),
                           "mean_neighbors": float(card.mean()), "max_neighbors": int(card.max()),
                           "components": int(w.n_components), "component_neighborhoods": comp_nb}


def lisa_map(m, nb, cat: pd.Series, sig_fdr, islands: list, n: int, key: str, main: str, path: Path) -> Path:
    """Map of local Moran's I clusters. cat = quadrant (1 to 4) where significant, else 0, on the analysis set."""
    ia = m["in_analysis"]
    fig, ax = ps.map_axes()
    geo = m.geometry.to_frame()
    ps.draw_excluded(ax, geo, ia)
    full = pd.Series(np.nan, index=m.index)
    full.loc[cat.index] = cat
    colors = full.map(lambda q: ps.LISA[key].get(int(q), ps.LISA_NOT_SIG) if pd.notna(q) else None)
    sel = ia & full.notna()
    geo.loc[sel].plot(ax=ax, color=colors[sel].tolist(), edgecolor=ps.HEX_EDGE, linewidth=0.15)
    if islands:
        geo.loc[islands].plot(ax=ax, facecolor="white", edgecolor="#9a9a9a", hatch="////", linewidth=0.15)
    ps.draw_outlines(ax, nb)
    ax.set_xlim(*XLIM)
    ax.set_ylim(*YLIM)
    items = [(f"{ps.LISA_LABEL[key][q]} ({int((cat == q).sum())})", {"facecolor": ps.LISA[key][q]})
             for q in [1, 4, 3, 2]]
    items.append((f"Not significant ({int((cat == 0).sum())})", {"facecolor": ps.LISA_NOT_SIG}))
    if islands:
        items.append(ps.no_data_patch("No neighbors in analysis set", len(islands)))
    items.append(ps.excluded_patch(int((~ia).sum())))
    ps.legend_patches(ax, items, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 0.0))
    ps.scale_bar(ax)
    n_fdr = int((sig_fdr & (cat > 0).to_numpy()).sum())
    title(ax, main, f"Pseudo p < {LISA_ALPHA}, {PERMUTATIONS} permutations, queen neighbors, {n} hexagons. "
                    f"{n_fdr} of {int((cat > 0).sum())} stay significant after FDR correction.")
    return ps.save(fig, path)


def c4_spatial(a: gpd.GeoDataFrame, m: gpd.GeoDataFrame, nb) -> dict:
    aw, w, islands, wdiag = weights(a)
    rows, lisas = [], {}
    for c in MORAN_VARS:
        y = aw[c].to_numpy(dtype=float)
        if np.isnan(y).any():
            raise RuntimeError(f"{c} has missing values in the analysis set")
        np.random.seed(SEED)
        mi = Moran(y, w, permutations=PERMUTATIONS)
        rows.append({"variable": LABEL[c], "column": c, "n": int(w.n), "moran_i": mi.I, "expected_i": mi.EI,
                     "z_sim": mi.z_sim, "p_sim": mi.p_sim})
    tab = pd.DataFrame(rows)
    write_table(tab.drop(columns="column"), "tab_c4_morans_i",
                f"Global Moran's I, queen contiguity (row standardized), {PERMUTATIONS} permutations. "
                f"p_sim = pseudo p-value; the smallest possible value is 0.001.",
                fmt={"moran_i": "{:.3f}", "expected_i": "{:.4f}", "z_sim": "{:.1f}", "p_sim": "{:.3f}"})

    lisa_rows, by_nb = [], {}
    for c, key, main in [("heat_rank_2019", "heat", "Heat clusters, July 2019 (local Moran's I)"),
                         ("canopy_chg_pts_1924", "change", "Canopy change clusters, 2019 to 2024 (local Moran's I)")]:
        y = aw[c].to_numpy(dtype=float)
        lm = Moran_Local(y, w, permutations=PERMUTATIONS, seed=SEED)
        sig = lm.p_sim < LISA_ALPHA
        cat = pd.Series(np.where(sig, lm.q, 0), index=aw.index)
        fdr_p = fdr(lm.p_sim, LISA_ALPHA)
        sig_fdr = lm.p_sim <= fdr_p
        lisas[c] = cat
        by_nb[c] = {ps.LISA_LABEL[key][q].split(" (")[0]: aw.loc[cat == q, "neighborhood"].value_counts().to_dict()
                    for q in [1, 2, 3, 4]}
        for q in [1, 2, 3, 4, 0]:
            lisa_rows.append({"variable": LABEL[c], "cluster": ps.LISA_LABEL[key][q] if q else "Not significant",
                              "hexagons": int((cat == q).sum()),
                              "hexagons_fdr": int(((cat == q) & sig_fdr).sum()) if q else int((~sig_fdr).sum())})
        lisa_map(m, nb, cat, sig_fdr, islands, int(w.n), key, main,
                 FIG / f"fig_c4_lisa_{'heat_rank_2019' if key == 'heat' else 'canopy_change_1924'}.png")
    lt = pd.DataFrame(lisa_rows)
    write_table(lt, "tab_c4_lisa_counts", f"Local Moran's I cluster counts (pseudo p < {LISA_ALPHA}). "
                "hexagons_fdr = clusters that stay significant after a false discovery rate correction.")
    return {"weights": wdiag, "moran": tab.drop(columns="variable").set_index("column").to_dict("index"),
            "lisa": lt.to_dict("records"), "lisa_by_neighborhood": by_nb, "lisa_series": lisas}


# ---------------------------------------------------------------- C5
def c5_time_of_day(a) -> dict:
    periods = {"Morning": "heat_am_hi_f_2019", "Afternoon": "heat_pm_hi_f_2019", "Evening": "heat_ev_hi_f_2019"}
    top = pd.DataFrame({p: a[c] >= a[c].quantile(1 - TOP_SHARE) for p, c in periods.items()})
    counts = {p: int(top[p].sum()) for p in periods}
    pair = pd.DataFrame({p: [int((top[p] & top[q]).sum()) for q in periods] for p in periods}, index=list(periods))
    pair.index.name = "hottest 20% in"
    pair_out = pair.reset_index()
    write_table(pair_out, "tab_c5_top20_pairwise",
                f"Hexagons in the hottest 20 percent (heat index) by time of day, {len(a)} analysis hexagons. "
                "Diagonal = hexagons in that period's top 20 percent; off diagonal = in both periods.")
    combo = top.apply(lambda r: " + ".join(p for p in periods if r[p]) or "none", axis=1)
    order = ["Morning + Afternoon + Evening", "Morning + Afternoon", "Morning + Evening", "Afternoon + Evening",
             "Morning", "Afternoon", "Evening"]
    pattern = combo.value_counts().reindex(order, fill_value=0).rename_axis("hottest 20% in").reset_index(name="hexagons")
    write_table(pattern, "tab_c5_top20_pattern",
                "Which times of day each hot hexagon is in the hottest 20 percent (each hexagon counted once).")
    any_top = int(top.any(axis=1).sum())
    return {"top_counts": counts, "pairwise": pair.to_dict(), "pattern": dict(zip(pattern["hottest 20% in"],
            pattern["hexagons"])), "any_period": any_top, "all_three": int(top.all(axis=1).sum()),
            "thresholds_f": {p: float(a[c].quantile(1 - TOP_SHARE)) for p, c in periods.items()}}


# ---------------------------------------------------------------- C6
def classify(s: pd.Series, cut: float) -> pd.Series:
    return pd.Series(np.select([s < -cut, s > cut], ["lost", "gained"], "steady"), index=s.index)


def c6_canopy_change(a) -> dict:
    rows = []
    for cut in [0.0, DEAD_ZONE, 1.0]:
        for col, per in [("canopy_chg_pts_1924", "2019-2024"), ("canopy_chg_pts_1419", "2014-2019")]:
            k = classify(a[col], cut)
            rows.append({"period": per, "dead zone (points)": cut, "lost": int((k == "lost").sum()),
                         "steady": int((k == "steady").sum()), "gained": int((k == "gained").sum())})
        both = (a["canopy_chg_pts_1419"] < -cut) & (a["canopy_chg_pts_1924"] < -cut)
        rows.append({"period": "lost in both periods", "dead zone (points)": cut, "lost": int(both.sum()),
                     "steady": np.nan, "gained": np.nan})
    tab = pd.DataFrame(rows)
    tab["steady"] = tab["steady"].astype("Int64")
    tab["gained"] = tab["gained"].astype("Int64")
    write_table(tab, "tab_c6_canopy_change_counts",
                f"Hexagons that lost, kept or gained canopy, {len(a)} analysis hexagons. A change smaller than the "
                f"dead zone counts as steady. {DEAD_ZONE} points is the main cutoff; 0 and 1 are shown for comparison. "
                "Each period uses its own change field.", fmt={"dead zone (points)": "{:.1f}"})
    # histogram
    s = a["canopy_chg_pts_1924"]
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    lim = float(np.ceil(np.nanquantile(np.abs(s), 0.995)))
    bins = np.arange(-lim, lim + 0.25, 0.5)
    cm = plt.get_cmap(ps.CMAP["change"])
    norm = mcolors.TwoSlopeNorm(vmin=-lim, vcenter=0, vmax=lim)
    counts, edges = np.histogram(s.clip(-lim, lim), bins=bins)
    centers = (edges[:-1] + edges[1:]) / 2
    ax.bar(centers, counts, width=0.46, color=[cm(norm(c)) for c in centers], edgecolor="none", zorder=2)
    ax.axvspan(-DEAD_ZONE, DEAD_ZONE, color="#d9d9d9", alpha=0.5, zorder=1, lw=0)
    k = classify(s, DEAD_ZONE)
    ax.text(0, counts.max() * 1.02, f"steady\n{int((k == 'steady').sum())}", ha="center", va="bottom", fontsize=10)
    ax.text(-lim * 0.6, counts.max() * 0.55, f"lost\n{int((k == 'lost').sum())}", ha="center", fontsize=11,
            color="#8c510a", fontweight="bold")
    ax.text(lim * 0.6, counts.max() * 0.55, f"gained\n{int((k == 'gained').sum())}", ha="center", fontsize=11,
            color="#01665e", fontweight="bold")
    ax.set_ylim(0, counts.max() * 1.25)
    n_out = int((s.abs() > lim).sum())
    ax.set_xlabel("Canopy change 2019-2024, percentage points of land")
    ax.set_ylabel("Hexagons")
    title(ax, f"{(s.abs() < 2).mean():.0%} of hexagons changed by less than 2 points",
          f"Gray band = dead zone of +/- {DEAD_ZONE} points (steady). {len(a)} analysis hexagons; "
          f"{n_out} beyond +/- {lim:g} are drawn at the ends.")
    ps.save(fig, FIG / "fig_c6_canopy_change_histogram.png")
    acres = {"gain_acres_1924": float(a["canopy_gain_sqft_1924"].sum() / 43_560),
             "loss_acres_1924": float(a["canopy_loss_sqft_1924"].sum() / 43_560),
             "net_acres_1924": float(a["canopy_chg_sqft_1924"].sum() / 43_560),
             "gain_acres_1419": float(a["canopy_gain_sqft_1419"].sum() / 43_560),
             "loss_acres_1419": float(a["canopy_loss_sqft_1419"].sum() / 43_560),
             "net_acres_1419": float(a["canopy_chg_sqft_1419"].sum() / 43_560)}
    return {"table": tab.astype(object).where(tab.notna(), None).to_dict("records"), "acres": acres,
            "dead_zone": DEAD_ZONE}


# ---------------------------------------------------------------- C7
def quintile(s: pd.Series) -> tuple[pd.Series, list[str]]:
    d = s.dropna()
    q = pd.qcut(d.rank(method="first"), 5, labels=False) + 1
    labels = []
    for k in range(1, 6):
        v = d[q == k] * 100
        labels.append(f"Q{k}\n{v.min():.0f}-{v.max():.0f}%")
    return q.reindex(s.index), labels


def quintile_boxes(a, q: pd.Series, qlab: list[str], name: str, panels: list[tuple[str, str, str]], path: Path,
                   title: str | None = None, hline: dict | None = None) -> tuple[list[dict], int]:
    """Side-by-side box plots of each panel column by quintile q of a share.

    panels: (column, y label, BOX_FILL key). hline: {column: (value, label)} draws a dashed reference line,
    named in the subtitle so the label never covers a box or whisker.
    Returns one row per panel and quintile (n, median, mean) and the number of hexagons with a quintile.
    """
    fig, axes = plt.subplots(1, len(panels), figsize=(11, 4.8))
    rows = []
    for ax, (y, ylab, fill) in zip(axes, panels):
        data = [a.loc[q == k, y].dropna() for k in range(1, 6)]
        bp = ax.boxplot(data, patch_artist=True, widths=0.55, showfliers=True,
                        medianprops={"color": ps.INK, "lw": 1.8},
                        flierprops={"marker": "o", "markersize": 3, "markerfacecolor": ps.MUTED,
                                    "markeredgecolor": "none", "alpha": 0.6},
                        whiskerprops={"color": ps.MUTED}, capprops={"color": ps.MUTED})
        for b in bp["boxes"]:
            b.set(facecolor=ps.BOX_FILL[fill], edgecolor=ps.MUTED)
        if hline and y in hline:
            ax.axhline(hline[y][0], color=ps.INK, lw=1.2, ls="--", zorder=1)
        ax.set_xticks(range(1, 6), qlab)
        ax.set_ylabel(ylab)
        ax.set_xlabel(f"Quintile of {name} (Q1 lowest)")
        for k, dd in enumerate(data, start=1):
            rows.append({"grouping": name, "quintile": f"Q{k}", "share range (%)": qlab[k - 1].split("\n")[1],
                         "variable": y, "n": int(dd.size), "median": float(dd.median()), "mean": float(dd.mean())})
    n_q = int(q.notna().sum())
    fig.suptitle(title or f"Canopy and heat by {name}", x=0.01, y=0.985, ha="left", fontsize=14, fontweight="bold")
    lines = "".join(f" Dashed line = {label}." for _, label in (hline or {}).values())
    fig.text(0.01, 0.9, f"{n_q} analysis hexagons with residents, about {n_q // 5} per quintile. "
             f"Boxes = middle 50%, line = median.{lines}", fontsize=10.5, color=ps.MUTED, ha="left")
    fig.subplots_adjust(top=0.84, bottom=0.2, left=0.07, right=0.99, wspace=0.22)
    ps.save(fig, path)
    return rows, n_q


def c7_equity(a, nb) -> dict:
    res = {}
    med_rows = []
    for col, name, short in [("svi_lowinc_share", "low income share", "lowinc"),
                             ("svi_poc_share", "people of color share", "poc")]:
        q, qlab = quintile(a[col])
        rows, n_q = quintile_boxes(a, q, qlab, name,
                                   [("canopy_pct_2024", "Canopy 2024, percent of land", "canopy"),
                                    ("heat_rank_2019", "Heat rank 2019 (1 = hottest)", "heat")],
                                   FIG / f"fig_c7_box_by_{short}_quintile.png")
        med_rows += rows
        res[f"n_{short}"] = n_q
    med = pd.DataFrame(med_rows)
    write_table(med, "tab_c7_quintile_medians",
                "Median and mean canopy 2024 and heat rank 2019 by quintile of low income share and people of "
                "color share (analysis hexagons with residents).", fmt={"median": "{:.2f}", "mean": "{:.2f}"})
    res["quintile_medians"] = med.to_dict("records")

    def summarize(g: pd.DataFrame) -> dict:
        pop = g["svi_pop_n"].sum()
        return {"hexagons": int(len(g)), "land_acres": float(g["land_sqft_2024"].sum() / 43_560),
                "canopy_2019": land_weighted(g, "canopy_sqft_2019_1924"),
                "canopy_2024": land_weighted(g, "canopy_sqft_2024"),
                "change_pts": land_weighted(g, "canopy_sqft_2024") - land_weighted(g, "canopy_sqft_2019_1924"),
                "heat_index_pm_f": float(g["heat_pm_hi_f_2019"].mean()),
                "heat_rank": float(g["heat_rank_2019"].mean()),
                "lst_c": float(g["lst_c_recent"].mean()),
                "population": float(pop),
                "lowinc_share": float(100 * g["svi_lowinc_n"].sum() / pop) if pop > 0 else np.nan,
                "poc_share": float(100 * g["svi_poc_n"].sum() / pop) if pop > 0 else np.nan}

    rows = [{"area": n, **summarize(a[a["neighborhood"] == n])} for n in FOCUS]
    rows.append({"area": "Five focus neighborhoods", **summarize(a[a["neighborhood"].isin(FOCUS)])})
    rows.append({"area": "Rest of the city", **summarize(a[~a["neighborhood"].isin(FOCUS)])})
    rows.append({"area": "All analysis hexagons", **summarize(a)})
    focus = pd.DataFrame(rows)
    fmt = {"land_acres": "{:,.0f}", "canopy_2019": "{:.1f}", "canopy_2024": "{:.1f}", "change_pts": "{:+.2f}",
           "heat_index_pm_f": "{:.1f}", "heat_rank": "{:.2f}", "lst_c": "{:.1f}", "population": "{:,.0f}",
           "lowinc_share": "{:.1f}", "poc_share": "{:.1f}"}
    write_table(focus, "tab_c7_focus_vs_rest",
                "Heat focus neighborhoods compared with the rest of the city (analysis hexagons only). Canopy is "
                "land weighted (total canopy / total land, 2019-2024 assessment). Heat index is the afternoon mean, "
                "July 2019. Population shares are population weighted.", fmt=fmt)
    res["focus"] = focus.to_dict("records")

    nb_rows = [{"neighborhood": n, **summarize(g)} for n, g in a.groupby("neighborhood")]
    nbt = pd.DataFrame(nb_rows).drop(columns=["heat_rank", "lowinc_share", "poc_share", "land_acres"])
    write_table(nbt, "tab_c7_neighborhood_summary",
                "Neighborhood summary, analysis hexagons only (each hexagon belongs to the neighborhood it overlaps "
                "most). Canopy is land weighted. Heat index is the afternoon mean, July 2019. Landsat is the mean of "
                "hexagon medians, 2024-2025.", fmt=fmt)
    res["neighborhoods"] = nbt.to_dict("records")

    # Chinatown check
    nbf = nb[nb["name"] == "Chinatown"]
    ct = nbf.geometry.iloc[0]
    ov = a.geometry.intersection(ct).area
    ov = ov[ov > 0].sort_values(ascending=False)
    res["chinatown"] = {
        "in_file": True, "acres": float(ct.area / 43_560),
        "assigned_hexes": a.index[a["neighborhood"] == "Chinatown"].tolist(),
        "overlaps": {i: {"overlap_acres": float(v / 43_560), "share_of_hex": float(v / a.at[i, "hex_area_sqft"]),
                         "assigned": a.at[i, "neighborhood"]} for i, v in ov.items()},
    }
    return res


# ---------------------------------------------------------------- C8
def c8_step4_inputs(a) -> dict:
    hq = pd.qcut(a["heat_rank_2019"], 5, labels=False) + 1
    cq = pd.qcut(a["canopy_pct_2024"], 5, labels=False) + 1
    he = a.groupby(hq)["heat_rank_2019"].agg(["min", "max"])
    ce = a.groupby(cq)["canopy_pct_2024"].agg(["min", "max"])
    rl = {k: f"H{k} ({he.at[k, 'min']:.2f}-{he.at[k, 'max']:.2f})" for k in range(1, 6)}
    cl = {k: f"C{k} ({ce.at[k, 'min']:.1f}-{ce.at[k, 'max']:.1f}%)" for k in range(1, 6)}
    ct = pd.crosstab(hq.map(rl), cq.map(cl))
    ct = ct.reindex(index=[rl[k] for k in range(5, 0, -1)], columns=[cl[k] for k in range(1, 6)])
    ct["total"] = ct.sum(axis=1)
    ct.loc["total"] = ct.sum(axis=0)
    ct.index.name = "heat quintile (H5 hottest)"
    write_table(ct.reset_index(), "tab_c8_heat_by_canopy_quintile",
                f"Hexagon counts by heat_rank_2019 quintile (rows, H5 hottest) and canopy 2024 quintile (columns, "
                f"C1 lowest), {len(a)} analysis hexagons. Ranges in brackets.")

    # figure
    core = ct.drop(index="total", columns="total")
    fig, ax = plt.subplots(figsize=(7.6, 5.6))
    im = ax.imshow(core.to_numpy(), cmap="Greys", vmin=0, vmax=core.to_numpy().max() * 1.6)
    for i in range(5):
        for j in range(5):
            v = core.iat[i, j]
            dark = v > core.to_numpy().max() * 0.8
            ax.text(j, i, f"{v}", ha="center", va="center", fontsize=13,
                    fontweight="bold" if (i == 0 and j == 0) else "normal", color="white" if dark else ps.INK)
    ax.add_patch(plt.Rectangle((-0.5, -0.5), 1, 1, fill=False, edgecolor=ps.HEAT_LINE, lw=2.5))
    ax.set_xticks(range(5), [f"C{k}\n{ce.at[k, 'min']:.0f}-{ce.at[k, 'max']:.0f}%" for k in range(1, 6)])
    ax.set_yticks(range(5), core.index)
    ax.set_xlabel("Canopy 2024 quintile (C1 = least canopy)")
    ax.set_ylabel("Heat rank 2019 quintile")
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    title(ax, "Hot and low canopy: the corner that feeds the plant list",
          f"Hexagon counts, {len(a)} analysis hexagons. Red box = hottest fifth with the least canopy.")
    _ = im
    ps.save(fig, FIG / "fig_c8_heat_by_canopy_quintile.png")

    pt = pd.DataFrame({"percentile": PCTS,
                       "canopy_pct_2024": [a["canopy_pct_2024"].quantile(p / 100) for p in PCTS],
                       "canopy_chg_pts_1924": [a["canopy_chg_pts_1924"].quantile(p / 100) for p in PCTS]})
    write_table(pt, "tab_c8_percentiles",
                f"Percentiles of canopy 2024 (percent of land) and canopy change 2019-2024 (points), "
                f"{len(a)} analysis hexagons.", fmt={"canopy_pct_2024": "{:.1f}", "canopy_chg_pts_1924": "{:+.2f}"})
    corner = a[(hq == 5) & (cq == 1)]
    return {"heat_by_canopy": ct.to_dict(), "percentiles": pt.to_dict("records"),
            "corner_hot_low": int(core.iat[0, 0]),
            "corner_detail": {"neighborhoods": corner["neighborhood"].value_counts().to_dict(),
                              "no_residential": int(corner["flag_no_residential"].sum()),
                              "partial": int(corner["flag_partial"].sum()),
                              "population": float(corner["svi_pop_n"].sum()),
                              "median_lst_rank": float(corner["lst_rank_recent"].median()),
                              "in_priority_zone": int(corner["in_priority_zone"].sum())},
            "heat_quintile_edges": he.to_dict("index"), "canopy_quintile_edges": ce.to_dict("index")}


# ---------------------------------------------------------------- main
XLIM: tuple[float, float] = (0, 1)
YLIM: tuple[float, float] = (0, 1)


def main() -> None:
    global XLIM, YLIM
    ps.apply_style()
    FIG.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    m, nb = load()
    a = m[m["in_analysis"]].copy()
    n_a = len(a)
    print(f"Analysis hexagons: {n_a} of {len(m)}")
    x0, y0, x1, y1 = m.total_bounds
    pad = 0.02 * (x1 - x0)
    XLIM, YLIM = (x0 - pad, x1 + pad), (y0 - pad, y1 + pad)

    res: dict = {"n_analysis": n_a, "n_total": int(len(m)),
                 "excluded_by_reason": m.loc[~m["in_analysis"], "exclusion_reason"].value_counts().to_dict()}
    print("C1 summary")
    res["c1"] = c1_summary(a).drop(columns="variable").set_index("column").to_dict("index")
    print("C2 maps")
    res["c2_figures"] = c2_maps(m, nb, n_a)
    print("C3 relationships")
    res["c3"] = c3_relationships(a)
    print("C4 spatial patterns")
    c4 = c4_spatial(a, m, nb)
    c4.pop("lisa_series")
    res["c4"] = c4
    print("C5 time of day")
    res["c5"] = c5_time_of_day(a)
    print("C6 canopy change")
    res["c6"] = c6_canopy_change(a)
    print("C7 equity and neighborhoods")
    res["c7"] = c7_equity(a, nb)
    print("C8 Step 4 inputs")
    res["c8"] = c8_step4_inputs(a)
    (TAB / "eda_results.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    print(f"Figures: {len(list(FIG.glob('*.png')))}  Tables: {len(list(TAB.glob('*.csv')))}")


if __name__ == "__main__":
    main()
