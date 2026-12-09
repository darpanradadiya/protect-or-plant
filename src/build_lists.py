"""Step 4 runner: protect list, plant list, satellite check, sensitivity test, validation.

Run:  .venv/bin/python -I src/build_lists.py

Reads  data/processed/hex_master.gpkg and data/interim/landsat_by_scene.csv (from build_master.py).
Writes data/processed/hex_scored.csv, hex_scored_4326.geojson, hex_scored_columns.csv,
       protect_list.csv, plant_list.csv,
       reports/figures/fig_s4_*.png, reports/tables/tab_s4_*.csv/.tex and step4_results.json.
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import plot_style as ps  # noqa: E402  (sets the matplotlib backend first)

import geopandas as gpd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from src.common import INTERIM, PROCESSED  # noqa: E402
from src.eda import FIG, FOCUS, TAB, load, title, write_table  # noqa: E402
from src.rules import BASELINE, FIELD_CHECK, SCENARIOS  # noqa: E402
from src.scoring import INPUT_COLUMNS, build_lists, check_lists, prepare, sensitivity  # noqa: E402

BY_SCENE = INTERIM / "landsat_by_scene.csv"
SCORED_CSV = PROCESSED / "hex_scored.csv"
SCORED_GEOJSON = PROCESSED / "hex_scored_4326.geojson"
SCORED_COLUMNS = PROCESSED / "hex_scored_columns.csv"
PROTECT_CSV = PROCESSED / "protect_list.csv"
PLANT_CSV = PROCESSED / "plant_list.csv"
RESULTS = TAB / "step4_results.json"

C = ps.LIST_COLOR
TIER_STYLE = {
    ("protect", "A"): {"facecolor": C["protect_dark"], "edgecolor": "white"},
    ("protect", "B"): {"facecolor": C["protect_light"], "edgecolor": "white"},
    ("plant", "1"): {"facecolor": C["plant_dark"], "edgecolor": "white"},
    ("plant", "2"): {"facecolor": C["plant_light"], "edgecolor": "white"},
    ("plant", "3"): {"facecolor": "white", "edgecolor": C["plant_light"], "hatch": ps.LIST_HATCH},
}
TIER_LABEL = {("protect", "A"): "Protect, Tier A (lost at least 1 point in both periods)",
              ("protect", "B"): "Protect, Tier B (lost at least 1 point from 2019 to 2024, but not also from 2014 to 2019)",
              ("plant", "1"): "Plant, Tier 1 (still hot in satellite data)",
              ("plant", "2"): "Plant, Tier 2 (mixed or unclear at shoreline)",
              ("plant", "3"): "Plant, Tier 3 (not confirmed by satellite)"}
STAB_STYLE = {("protect", "core"): {"facecolor": C["protect_dark"], "edgecolor": "white"},
              ("protect", "borderline"): {"facecolor": C["protect_light"], "edgecolor": "white"},
              ("plant", "core"): {"facecolor": C["plant_dark"], "edgecolor": "white"},
              ("plant", "borderline"): {"facecolor": C["plant_light"], "edgecolor": "white"}}

# hex_scored columns: (name, meaning)
SCORED_DOC = [
    ("hex_id", "Hexagon id"),
    ("neighborhood", "Neighborhood with the largest overlap"),
    ("in_analysis", "In the analysis set (553 hexagons)"),
    ("exclusion_reason", "Why the hexagon is left out (tiny, water, airport, harbor_islands, heat_missing)"),
    ("special_area", "airport, harbor_islands or blank"),
    ("list", "protect, plant or blank (baseline rules in src/rules.py)"),
    ("tier", "Protect: A or B. Plant: 1, 2 or 3"),
    ("order", "Position within the list, 1 = first"),
    ("reason", "One-sentence plain-language reason (listed hexagons only)"),
    ("stability", "Share of that list's sensitivity scenarios that keep the hexagon on the list"),
    ("stability_label", "core (kept in all of that list's scenarios but at most one) or borderline"),
    ("n_kept", "Number of that list's sensitivity scenarios that keep the hexagon"),
    ("n_scenarios", "Number of sensitivity scenarios that change this list's rules"),
    ("field_check", "Suggested for a field check (see field_check_note)"),
    ("field_check_note", "Why a field check is suggested"),
    ("satellite_status", "still_hot, mixed, unclear_shoreline or not_confirmed (analysis hexagons only)"),
    ("still_hot_both_years", "2024 and 2025 satellite ranks both 0.6 or higher"),
    ("hot_at_3pm", "Top 20 percent of 3 pm air temperature in the analysis set (reason label only)"),
    ("has_residents", "Hexagon has residential or mixed use land"),
    ("shoreline", "Partial hexagon or at least 1 percent water (used for unclear_shoreline)"),
    ("need", "Plant order key: mean of heat rank and (1 minus canopy 2024 percentile)"),
    ("heat_rank_air_a", "Heat rank 2019, air temperature, ranked inside the analysis set (main)"),
    ("heat_rank_hi_a", "Heat rank 2019, heat index, ranked inside the analysis set (sensitivity)"),
    ("heat_rank_air_all", "Old Step 2 heat rank, air temperature, over all hexagons with heat data (reference)"),
    ("heat_rank_hi_all", "Old Step 2 heat rank, heat index, over all hexagons with heat data (reference)"),
    ("lst_rank_recent_a", "Satellite rank 2024-2025, ranked inside the analysis set (3 or more scenes)"),
    ("lst_rank_2024_a", "Satellite rank 2024, ranked inside the analysis set"),
    ("lst_rank_2025_a", "Satellite rank 2025, ranked inside the analysis set"),
    ("lst_rank_recent_all", "Old Step 2 satellite rank 2024-2025 over all hexagons (reference)"),
    ("lst_rank_2024_all", "Old Step 2 satellite rank 2024 over all hexagons (reference)"),
    ("lst_rank_2025_all", "Old Step 2 satellite rank 2025 over all hexagons (reference)"),
    ("lst_c_recent", "Median land surface temperature 2024-2025 (C)"),
    ("n_scenes", "Number of valid Landsat scenes"),
    ("heat_pm_temp_f_2019", "Air temperature at 3 pm, July 2019 Heat Watch (F)"),
    ("heat_pm_hi_f_2019", "Heat index at 3 pm, July 2019 Heat Watch (F)"),
    ("canopy_pct_2019_1924", "Canopy 2019, percent of land (2019-2024 assessment)"),
    ("canopy_pctile_2019", "Percentile of canopy_pct_2019_1924 inside the analysis set"),
    ("canopy_pct_2024", "Canopy 2024, percent of land"),
    ("canopy_pctile_2024", "Percentile of canopy_pct_2024 inside the analysis set"),
    ("canopy_chg_pts_1924", "Canopy change 2019-2024 (points, own field)"),
    ("canopy_chg_pts_1419", "Canopy change 2014-2019 (points, own field)"),
    ("canopy_chg_sqft_1924", "Net canopy change 2019-2024 (sq ft)"),
    ("acres_lost", "Net canopy acres lost 2019-2024 (0 if gained)"),
    ("water_share_2024", "Water share of the 2024 land cover area"),
    ("flag_partial", "Clipped edge hexagon"),
    ("flag_no_residential", "No residential or mixed use land"),
    ("land_ac_2024", "Land area (acres)"),
    ("svi_pop_n", "Residents (placed by residential land area)"),
    ("svi_lowinc_share", "Low income share (0 to 1), context only"),
    ("in_priority_zone", "Mostly inside the Urban Forest Plan priority zone, comparison only"),
    ("pz_share", "Share inside the Urban Forest Plan priority zone, comparison only"),
    ("pz_heat_hours", "Mostly inside the heat event hours priority layer (2022 Heat Resilience model), comparison only"),
    ("city_land_share", "Share of land owned by the city"),
    ("open_space_share", "Share of land that is open space"),
]


# ---------------------------------------------------------------- data
def load_inputs():
    m, nb = load()
    for c in ["pz_ej", "pz_heat_hours", "pz_holc", "pz_low_canopy"]:
        if m[c].isna().any():
            raise RuntimeError(f"{c} has missing values")
        m[c] = m[c].astype(bool)
    by_scene = pd.read_csv(BY_SCENE)
    df = prepare(pd.DataFrame(m.drop(columns="geometry")), by_scene)
    return m, nb, df


def scored_table(df: pd.DataFrame, out: pd.DataFrame, stab: pd.DataFrame) -> pd.DataFrame:
    s = df.copy()
    for c in ["list", "tier", "order", "reason", "need", "satellite_status", "still_hot_both_years", "hot_at_3pm",
              "has_residents", "shoreline", "canopy_pctile_2019", "canopy_pctile_2024", "acres_lost", "field_check"]:
        s[c] = out[c]
    s["field_check_note"] = s.index.map(FIELD_CHECK).fillna("")
    s = s.join(stab[["stability", "stability_label", "n_kept", "n_scenarios"]])
    s["stability_label"] = s["stability_label"].fillna("")
    s["n_kept"] = s["n_kept"].astype("Int64")
    s["n_scenarios"] = s["n_scenarios"].astype("Int64")
    cols = [c for c, _ in SCORED_DOC if c != "hex_id"]
    missing = [c for c in INPUT_COLUMNS if c not in cols]
    if missing:
        raise RuntimeError(f"hex_scored is missing build_lists inputs: {missing}")
    s = s[cols]
    s.index.name = "hex_id"
    return s


def list_tables(s: pd.DataFrame, out: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    p = s[s["list"] == "protect"].sort_values("order")
    protect = pd.DataFrame({
        "order": p["order"], "tier": p["tier"], "neighborhood": p["neighborhood"],
        "canopy_2019_pct": p["canopy_pct_2019_1924"], "change_2019_2024_pts": p["canopy_chg_pts_1924"],
        "change_2014_2019_pts": p["canopy_chg_pts_1419"], "acres_lost": p["acres_lost"],
        "heat_rank": p["heat_rank_air_a"], "hot_at_3pm": p["hot_at_3pm"], "in_priority_zone": p["in_priority_zone"],
        "city_land_share": p["city_land_share"], "has_residents": p["has_residents"],
        "population": p["svi_pop_n"], "satellite_status": p["satellite_status"],
        "stability": p["stability"], "scenarios_kept": p["n_kept"], "n_scenarios": p["n_scenarios"],
        "stability_label": p["stability_label"], "reason": p["reason"]})
    q = s[s["list"] == "plant"].sort_values("order")
    plant = pd.DataFrame({
        "order": q["order"], "tier": q["tier"], "neighborhood": q["neighborhood"],
        "heat_rank": q["heat_rank_air_a"], "canopy_2024_pct": q["canopy_pct_2024"],
        "canopy_2024_pctile": q["canopy_pctile_2024"], "need": q["need"],
        "satellite_rank": q["lst_rank_recent_a"], "satellite_rank_2024": q["lst_rank_2024_a"],
        "satellite_rank_2025": q["lst_rank_2025_a"], "satellite_status": q["satellite_status"],
        "still_hot_both_years": q["still_hot_both_years"], "hot_at_3pm": q["hot_at_3pm"],
        "has_residents": q["has_residents"], "population": q["svi_pop_n"], "flag_partial": q["flag_partial"],
        "water_share": q["water_share_2024"], "in_priority_zone": q["in_priority_zone"],
        "pz_heat_hours": q["pz_heat_hours"], "city_land_share": q["city_land_share"],
        "lowinc_share": q["svi_lowinc_share"], "stability": q["stability"], "scenarios_kept": q["n_kept"],
        "n_scenarios": q["n_scenarios"], "stability_label": q["stability_label"], "field_check": q["field_check"],
        "reason": q["reason"]})
    return protect, plant


# ---------------------------------------------------------------- validation and profile
def share(mask: pd.Series) -> float:
    return float(mask.mean()) if len(mask) else float("nan")


def profile(s: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    a = s[s["in_analysis"]]
    groups = {"All analysis hexagons": a, "Protect list": a[a["list"] == "protect"],
              "Plant list": a[a["list"] == "plant"]}
    city_median = float(a["svi_lowinc_share"].median())
    rows, res = [], {}
    for name, g in groups.items():
        pop = g["svi_pop_n"].fillna(0)
        res[name] = {
            "hexagons": int(len(g)),
            "in_priority_zone_n": int(g["in_priority_zone"].sum()),
            "in_priority_zone_share": share(g["in_priority_zone"]),
            "focus_n": int(g["neighborhood"].isin(FOCUS).sum()),
            "focus_share": share(g["neighborhood"].isin(FOCUS)),
            "pz_heat_hours_n": int(g["pz_heat_hours"].sum()),
            "pz_heat_hours_share": share(g["pz_heat_hours"]),
            "with_residents_n": int(g["has_residents"].sum()),
            "population": float(pop.sum()),
            "lowinc_median": float(g["svi_lowinc_share"].median()),
            "lowinc_pooled": float((g["svi_lowinc_share"].fillna(0) * pop).sum() / pop.sum()) if pop.sum() else np.nan,
            "canopy_2024_median": float(g["canopy_pct_2024"].median()),
            "heat_rank_median": float(g["heat_rank_air_a"].median()),
        }
    for key, label, kind in [
        ("hexagons", "Hexagons", "n"),
        ("in_priority_zone", "In Urban Forest Plan priority zone", "share"),
        ("focus", "In the five heat focus neighborhoods", "share"),
        ("pz_heat_hours", "In heat event hours layer (comparison only)", "share"),
        ("with_residents_n", "Hexagons with residents", "n"),
        ("population", "Residents", "pop"),
        ("lowinc_median", "Median low income share, hexagons (%)", "pct"),
        ("lowinc_pooled", "Low income share, all residents (%)", "pct"),
        ("canopy_2024_median", "Median canopy 2024 (%)", "raw"),
        ("heat_rank_median", "Median heat rank (air, 0 to 1)", "rank"),
    ]:
        row = {"measure": label}
        for name in groups:
            r = res[name]
            if kind == "share":
                row[name] = f"{r[key + '_n']} ({100 * r[key + '_share']:.0f}%)"
            elif kind == "n":
                row[name] = f"{r[key]:,d}"
            elif kind == "pop":
                row[name] = f"{r[key]:,.0f}"
            elif kind == "pct":
                row[name] = f"{100 * r[key]:.1f}"
            elif kind == "raw":
                row[name] = f"{r[key]:.1f}"
            else:
                row[name] = f"{r[key]:.2f}"
        rows.append(row)
    res["city_median_lowinc"] = city_median
    return pd.DataFrame(rows), res


def by_neighborhood(s: pd.DataFrame) -> pd.DataFrame:
    a = s[s["in_analysis"]]
    t = pd.DataFrame({"analysis_hexagons": a.groupby("neighborhood").size()})
    key = (a["list"] + "_" + a["tier"]).where(a["list"] != "")
    ct = pd.crosstab(a["neighborhood"], key)
    for c in ["protect_A", "protect_B", "plant_1", "plant_2", "plant_3"]:
        t[c] = ct[c].reindex(t.index).fillna(0).astype(int) if c in ct else 0
    t["protect_total"] = t["protect_A"] + t["protect_B"]
    t["plant_total"] = t["plant_1"] + t["plant_2"] + t["plant_3"]
    t = t.sort_values(["plant_total", "protect_total", "analysis_hexagons"], ascending=False)
    t.loc["All neighborhoods"] = t.sum()
    t = t.astype(int).reset_index()
    return t[["neighborhood", "analysis_hexagons", "protect_A", "protect_B", "protect_total",
              "plant_1", "plant_2", "plant_3", "plant_total"]]


# ---------------------------------------------------------------- figures
def limits(m) -> tuple[tuple, tuple]:
    x0, y0, x1, y1 = m.total_bounds
    pad = 0.02 * (x1 - x0)
    return (x0 - pad, x1 + pad), (y0 - pad, y1 + pad)


def list_map(m, nb, s, key_col: str, styles: dict, labels: dict, main: str, sub: str, path: Path) -> None:
    ia = s["in_analysis"]
    g = m[["geometry"]].join(s[["list", key_col]])
    fig, ax = ps.map_axes(figsize=(7.2, 8.4))
    ps.draw_excluded(ax, g, ia)
    unl = g[ia & (g["list"] == "")]
    unl.plot(ax=ax, facecolor=ps.UNLISTED, edgecolor=ps.UNLISTED_EDGE, linewidth=0.3)
    items = []
    for (lst, k), st in styles.items():
        sub_g = g[(g["list"] == lst) & (g[key_col] == k)]
        if len(sub_g):
            sub_g.plot(ax=ax, linewidth=0.5 if "hatch" in st else 0.2, **st)
        items.append((f"{labels[(lst, k)]} ({len(sub_g)})", {**st, "linewidth": 0.6,
                      "edgecolor": st["edgecolor"] if "hatch" in st else "#9a9a9a"}))
    ps.draw_outlines(ax, nb)
    xl, yl = limits(m)
    ax.set_xlim(*xl)
    ax.set_ylim(*yl)
    items.append((f"Other analysis hexagons ({len(unl)})", {"facecolor": ps.UNLISTED, "edgecolor": "#9a9a9a",
                                                            "linewidth": 0.6}))
    items.append(ps.excluded_patch(int((~ia).sum())))
    ps.legend_patches(ax, items, loc="upper center", ncol=1, bbox_to_anchor=(0.5, 0.0))
    ps.scale_bar(ax)
    title(ax, main, sub)
    ps.save(fig, path)


def satellite_scatter(s: pd.DataFrame, path: Path) -> None:
    a = s[s["in_analysis"]]
    r = BASELINE
    fig, ax = plt.subplots(figsize=(7.2, 6.4))
    ax.axvspan(r.plant_heat_min, 1.0, color="#f6f6f6", zorder=0)
    other = a[a["list"] != "plant"]
    ax.scatter(other["heat_rank_air_a"], other["lst_rank_recent_a"], s=12, color="#c4c4c4", lw=0, zorder=2)
    pl = a[a["list"] == "plant"]
    marks = [("1", "o", C["plant_dark"], C["plant_dark"], "Tier 1: still hot"),
             ("2", "o", C["plant_light"], C["plant_light"], "Tier 2: mixed"),
             ("2s", "D", C["plant_light"], C["plant_light"], "Tier 2: unclear at shoreline"),
             ("3", "o", "white", C["plant_light"], "Tier 3: not confirmed")]
    handles = [Line2D([], [], marker="o", ls="", color="#c4c4c4", markersize=6,
                      label=f"Other analysis hexagons ({len(other)})")]
    for key, mk, fc, ec, lab in marks:
        if key == "2":
            g = pl[(pl["tier"] == "2") & (pl["satellite_status"] == "mixed")]
        elif key == "2s":
            g = pl[(pl["tier"] == "2") & (pl["satellite_status"] == "unclear_shoreline")]
        else:
            g = pl[pl["tier"] == key]
        ax.scatter(g["heat_rank_air_a"], g["lst_rank_recent_a"], s=42 if mk == "o" else 36, marker=mk,
                   facecolor=fc, edgecolor="white" if fc != "white" else ec, linewidth=0.9 if fc != "white" else 1.6,
                   zorder=4)
        handles.append(Line2D([], [], marker=mk, ls="", markerfacecolor=fc, markeredgecolor=ec, markersize=8,
                              markeredgewidth=1.4 if fc == "white" else 0.6, label=f"Plant list, {lab} ({len(g)})"))
    for y, lab in [(r.sat_hot_min, "still hot (0.6)"), (r.sat_mixed_min, "mixed (0.4)")]:
        ax.axhline(y, color=ps.MUTED, lw=1, ls="--", zorder=1)
        ax.text(0.01, y + 0.012, lab, color=ps.MUTED, fontsize=9.5, ha="left", va="bottom")
    ax.axvline(r.plant_heat_min, color=ps.MUTED, lw=1, ls=":", zorder=1)
    ax.text(r.plant_heat_min - 0.01, 0.01, "plant heat cutoff (0.8)", color=ps.MUTED, fontsize=9.5,
            ha="right", va="bottom")
    ax.set_xlim(0, 1.01)
    ax.set_ylim(0, 1.01)
    ax.set_xlabel("Heat rank, July 2019 air temperature (1 = hottest)")
    ax.set_ylabel("Satellite surface temperature rank, 2024-2025")
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=1, fontsize=9.5)
    title(ax, "Satellite check of the plant list",
          "Shaded = hot enough for the plant list. Gray dots there have too much tree cover.")
    ps.save(fig, path)


def sensitivity_chart(tab: pd.DataFrame, base_sizes: dict, path: Path) -> None:
    rows = []
    for _, r in tab.iterrows():
        n = r["changes list"]
        rows.append({"label": r["scenario"], "list": n, "jaccard": r[f"{n}_jaccard"], "size": r[f"{n}_size"],
                     "added": r[f"{n}_n_added"], "dropped": r[f"{n}_n_dropped"]})
    d = pd.DataFrame(rows)
    d["order"] = d["list"].map({"plant": 0, "protect": 1})
    d = d.sort_values(["order", "jaccard"], ascending=[True, False]).reset_index(drop=True)
    ypos, y, prev = [], 0.0, None
    for n in d["list"]:
        if prev is not None and n != prev:
            y += 0.9
        ypos.append(y)
        y += 1
        prev = n
    d["y"] = ypos
    fig, ax = plt.subplots(figsize=(8.6, 6.0))
    color = {"plant": C["plant_dark"], "protect": C["protect_dark"]}
    ax.barh(d["y"], d["jaccard"], height=0.62, color=d["list"].map(color), zorder=3)
    for _, r in d.iterrows():
        ax.text(r["jaccard"] + 0.012, r["y"], f"{r['jaccard']:.2f}", va="center", fontsize=9.5, color=ps.INK)
        ax.text(1.12, r["y"], f"{int(r['size'])} hexagons: {int(r['added'])} added, {int(r['dropped'])} dropped",
                va="center", fontsize=9.5, color=ps.INK)
    ax.set_yticks(d["y"])
    ax.set_yticklabels(d["label"])
    ax.invert_yaxis()
    ax.set_xlim(0, 1.75)
    ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.spines["bottom"].set_bounds(0, 1.0)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Jaccard overlap with the baseline list (1 = same hexagons)")
    handles = [Line2D([], [], marker="s", ls="", color=color["plant"], markersize=10,
                      label=f"Plant list (baseline {base_sizes['plant']})"),
               Line2D([], [], marker="s", ls="", color=color["protect"], markersize=10,
                      label=f"Protect list (baseline {base_sizes['protect']})")]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.3, -0.12), ncol=2, fontsize=9.5)
    title(ax, "Sensitivity test: one rule changed at a time",
          "Bar = overlap with the baseline list. Right: scenario list size and hexagons added and dropped.")
    ps.save(fig, path)


def zone_chart(res: dict, path: Path) -> None:
    groups = ["All analysis hexagons", "Protect list", "Plant list"]
    colors = ["#9a9a9a", C["protect_dark"], C["plant_dark"]]
    panels = [("in_priority_zone", "Urban Forest Plan\npriority zone"),
              ("focus", "Five heat focus\nneighborhoods"),
              ("pz_heat_hours", "Heat event hours layer\n(comparison only)")]
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.9), sharey=True)
    for ax, (key, lab) in zip(axes, panels):
        vals = [100 * res[g][f"{key}_share"] for g in groups]
        ns = [res[g][f"{key}_n"] for g in groups]
        tot = [res[g]["hexagons"] for g in groups]
        y = np.arange(len(groups))
        ax.barh(y, vals, color=colors, height=0.6, zorder=3)
        for yi, v, n, t in zip(y, vals, ns, tot):
            ax.text(v + 2, yi, f"{v:.0f}% ({n} of {t})", va="center", fontsize=9.5)
        ax.set_xlim(0, 125)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_title(lab, fontsize=11.5, loc="left")
        ax.grid(axis="y", visible=False)
        ax.set_xlabel("Share of hexagons (%)")
    axes[0].set_yticks(np.arange(len(groups)))
    axes[0].set_yticklabels(groups)
    axes[0].invert_yaxis()
    fig.suptitle("Where the lists fall compared with all analysis hexagons", x=0.01, ha="left",
                 fontsize=14, fontweight="bold", y=1.04)
    fig.text(0.01, 0.955, "Priority layers count a hexagon when at least half of it is covered. "
             "They are never score inputs.", fontsize=10.5, color=ps.MUTED, ha="left")
    fig.subplots_adjust(wspace=0.12, top=0.78)
    ps.save(fig, path)


# ---------------------------------------------------------------- tables
def sensitivity_tables(tab: pd.DataFrame, base_sizes: dict) -> pd.DataFrame:
    rows = []
    for _, r in tab.iterrows():
        n = r["changes list"]
        rows.append({"scenario": r["scenario"], "list_changed": n, "baseline_size": base_sizes[n],
                     "scenario_size": int(r[f"{n}_size"]), "jaccard": r[f"{n}_jaccard"],
                     "n_added": int(r[f"{n}_n_added"]), "n_dropped": int(r[f"{n}_n_dropped"]),
                     "plant_tier_1": r.get("plant_tier_1"), "plant_tier_2": r.get("plant_tier_2"),
                     "plant_tier_3": r.get("plant_tier_3"),
                     "added": r[f"{n}_added"], "dropped": r[f"{n}_dropped"]})
    full = pd.DataFrame(rows)
    for c in ["plant_tier_1", "plant_tier_2", "plant_tier_3"]:
        full[c] = full[c].astype("Int64")
    tex = full.drop(columns=["added", "dropped", "plant_tier_1", "plant_tier_2", "plant_tier_3"]).rename(columns={
        "scenario": "Scenario", "list_changed": "List", "baseline_size": "Baseline", "scenario_size": "Scenario size",
        "jaccard": "Jaccard", "n_added": "Added", "n_dropped": "Dropped"})
    write_table(full, "tab_s4_sensitivity",
                "Sensitivity test. One rule changed at a time from the baseline. Jaccard = hexagons on both lists "
                "divided by hexagons on either list. The CSV lists the hexagon ids added and dropped.",
                fmt={"jaccard": "{:.2f}", "Jaccard": "{:.2f}"}, tex_df=tex)
    return full


def top10_tables(protect: pd.DataFrame, plant: pd.DataFrame) -> None:
    for name, d in [("protect", protect), ("plant", plant)]:
        t = d.head(10).reset_index()[["order", "hex_id", "neighborhood", "tier", "reason"]]
        t["order"] = t["order"].astype(int)
        tex = t.rename(columns={"order": "#", "hex_id": "Hexagon", "neighborhood": "Neighborhood", "tier": "Tier",
                                "reason": "Reason"})
        write_table(t, f"tab_s4_top10_{name}", f"Top 10 of the {name} list with plain-language reasons.",
                    column_format="rlllp{7.9cm}", tex_df=tex)


# ---------------------------------------------------------------- main
def main() -> None:
    ps.apply_style()
    FIG.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    m, nb, df = load_inputs()
    ia = df["in_analysis"]
    n_a = int(ia.sum())
    print(f"Analysis hexagons: {n_a} of {len(df)}")

    out = build_lists(df, BASELINE)
    passed = check_lists(out, df)
    print(f"List checks passed: {len(passed)}")
    tab, stab = sensitivity(df)
    s = scored_table(df, out, stab)

    # outputs
    PROCESSED.mkdir(parents=True, exist_ok=True)
    s.to_csv(SCORED_CSV)

    # reload check: build_lists on hex_scored.csv alone gives the same lists (what the dashboard will do)
    back = pd.read_csv(SCORED_CSV, index_col="hex_id")
    again = build_lists(back, BASELINE)
    cols = ["list", "tier", "order", "reason"]
    if not again[cols].astype(str).equals(out[cols].astype(str)):
        raise RuntimeError("build_lists on hex_scored.csv does not reproduce the baseline lists")
    passed.append("build_lists on hex_scored.csv alone reproduces the baseline lists")
    fc = s[s["field_check"]]
    if set(fc.index) != set(FIELD_CHECK) or not (fc["list"] == "plant").all():
        raise RuntimeError("field_check hexagons must exist and be on the plant list")
    passed.append(f"field_check is set for {len(fc)} hexagons, all on the plant list")
    g = gpd.GeoDataFrame(s.join(m[["geometry"]]), geometry="geometry", crs=m.crs).to_crs(4326)
    g.reset_index().to_file(SCORED_GEOJSON, driver="GeoJSON")
    pd.DataFrame(SCORED_DOC, columns=["column", "meaning"]).to_csv(SCORED_COLUMNS, index=False)
    protect, plant = list_tables(s, out)
    protect.to_csv(PROTECT_CSV)
    plant.to_csv(PLANT_CSV)

    # validation and profile
    val, prof = profile(s)
    write_table(val, "tab_s4_validation",
                f"Validation and profile of the two lists against all {n_a} analysis hexagons. Priority layers count "
                "a hexagon when at least half of it is covered and are comparison only. Low income shares are context "
                "only.")
    a = s[ia]
    outside = a[(a["list"] == "plant") & ~a["in_priority_zone"]].sort_values("order")
    out_tab = outside.reset_index()[["order", "hex_id", "neighborhood", "tier", "pz_share", "satellite_status",
                                     "has_residents"]]
    out_tab["order"] = out_tab["order"].astype(int)
    write_table(out_tab, "tab_s4_plant_outside_zone",
                "Plant list hexagons outside the Urban Forest Plan priority zone (less than half covered). "
                "These are the new places the tool finds.", fmt={"pz_share": "{:.2f}"})
    nbt = by_neighborhood(s)
    write_table(nbt.rename(columns={"analysis_hexagons": "Analysis", "protect_A": "Protect A",
                                    "protect_B": "Protect B", "protect_total": "Protect",
                                    "plant_1": "Plant 1", "plant_2": "Plant 2", "plant_3": "Plant 3",
                                    "plant_total": "Plant", "neighborhood": "Neighborhood"}),
                "tab_s4_by_neighborhood", "Protect and plant list hexagons by neighborhood and tier "
                "(analysis hexagons only).")
    base_sizes = {"protect": int((out["list"] == "protect").sum()), "plant": int((out["list"] == "plant").sum())}
    sens = sensitivity_tables(tab, base_sizes)
    top10_tables(protect, plant)

    # figures
    list_map(m, nb, s, "tier", TIER_STYLE, TIER_LABEL, "Protect and plant lists",
             f"{n_a} analysis hexagons. Baseline rules. Lines = neighborhoods.", FIG / "fig_s4_lists_map.png")
    s_lab = s.copy()
    stab_label = {(lst, k): f"{lst.capitalize()}, {k}" for lst, k in STAB_STYLE}
    stab_label[("protect", "core")] = "Protect, core (kept in 3 or 4 of 4 scenarios)"
    stab_label[("protect", "borderline")] = "Protect, borderline"
    stab_label[("plant", "core")] = "Plant, core (kept in 5 or 6 of 6 scenarios)"
    stab_label[("plant", "borderline")] = "Plant, borderline"
    list_map(m, nb, s_lab, "stability_label", STAB_STYLE, stab_label, "Core and borderline hexagons",
             "Core = stays on its list in all of that list's sensitivity scenarios but at most one.",
             FIG / "fig_s4_stability_map.png")
    satellite_scatter(s, FIG / "fig_s4_satellite_check.png")
    sensitivity_chart(tab, base_sizes, FIG / "fig_s4_sensitivity_jaccard.png")
    zone_chart(prof, FIG / "fig_s4_priority_zone.png")

    # results
    sat_all = a["satellite_status"].value_counts().to_dict()
    pl = a[a["list"] == "plant"]
    pr = a[a["list"] == "protect"]
    hot = a[a["heat_rank_air_a"] >= BASELINE.plant_heat_min]
    res = {
        "n_analysis": n_a, "n_total": int(len(s)), "rules": asdict(BASELINE), "cutoffs": out.attrs["cutoffs"],
        "checks_passed": passed,
        "sizes": {"protect": base_sizes["protect"], "plant": base_sizes["plant"],
                  "protect_by_tier": pr["tier"].value_counts().sort_index().to_dict(),
                  "plant_by_tier": pl["tier"].value_counts().sort_index().to_dict(),
                  "plant_no_residents": int((~pl["has_residents"]).sum()),
                  "protect_no_residents": int((~pr["has_residents"]).sum()),
                  "plant_hot_at_3pm": int(pl["hot_at_3pm"].sum()), "protect_hot_at_3pm": int(pr["hot_at_3pm"].sum())},
        "satellite": {"all_analysis": sat_all,
                      "all_still_hot_both_years": int(a["still_hot_both_years"].sum()),
                      "hot_2019": int(len(hot)), "hot_2019_by_status": hot["satellite_status"].value_counts().to_dict(),
                      "plant_by_status": pl["satellite_status"].value_counts().to_dict(),
                      "plant_still_hot_both_years": int(pl["still_hot_both_years"].sum()),
                      "plant_not_confirmed": pl.loc[pl["tier"] == "3", ["neighborhood", "lst_rank_recent_a",
                                                                         "flag_partial", "water_share_2024"]]
                      .reset_index().to_dict("records"),
                      "protect_by_status": pr["satellite_status"].value_counts().to_dict()},
        "sensitivity": sens.drop(columns=["added", "dropped"]).to_dict("records"),
        "stability": {n: stab[stab["list"] == n]["stability_label"].value_counts().to_dict() for n in ("protect", "plant")},
        "stability_values": {n: stab[stab["list"] == n]["stability"].round(3).value_counts().sort_index().to_dict()
                             for n in ("protect", "plant")},
        "profile": prof,
        "plant_outside_zone": out_tab.to_dict("records"),
        "top10": {"protect": protect.head(10).reset_index()[["order", "hex_id", "neighborhood", "tier", "reason"]]
                  .to_dict("records"),
                  "plant": plant.head(10).reset_index()[["order", "hex_id", "neighborhood", "tier", "reason"]]
                  .to_dict("records")},
        "by_neighborhood": nbt.to_dict("records"),
        "field_check": s.loc[s["field_check"], ["neighborhood", "list", "tier", "reason"]].reset_index()
        .to_dict("records"),
        "rank_agreement": {
            "heat_air_a_vs_all_spearman": float(a["heat_rank_air_a"].corr(a["heat_rank_air_all"], method="spearman")),
            "lst_a_vs_all_spearman": float(a["lst_rank_recent_a"].corr(a["lst_rank_recent_all"], method="spearman")),
            "heat_air_a_vs_lst_a_spearman": float(a["heat_rank_air_a"].corr(a["lst_rank_recent_a"],
                                                                             method="spearman"))},
        "reason_words_max": int(s.loc[s["list"] != "", "reason"].str.split().str.len().max()),
    }
    RESULTS.write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    print(f"Protect {base_sizes['protect']} {res['sizes']['protect_by_tier']}  "
          f"Plant {base_sizes['plant']} {res['sizes']['plant_by_tier']}")
    print(f"Stability: {res['stability']}")
    print(f"Wrote {SCORED_CSV.name}, {SCORED_GEOJSON.name}, {PROTECT_CSV.name}, {PLANT_CSV.name}, "
          f"5 figures and {len(list(TAB.glob('tab_s4_*.csv')))} tables.")


if __name__ == "__main__":
    main()
