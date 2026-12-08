"""Protect list, plant list and satellite check.

Two pure functions do the work:
- prepare(master, by_scene) adds the ranks computed inside the analysis set (run once).
- build_lists(df, rules) applies the rules and returns one row per hexagon with the list, tier,
  order, satellite status and a one-sentence reason. It does no I/O and does not change df,
  so the dashboard can call it on every slider move.

sensitivity() and check_lists() reuse build_lists for the Step 4 tests.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from src.common import pct_rank
from src.rules import BASELINE, FIELD_CHECK, SCENARIOS, Rules

PERIODS = ("am", "pm", "ev")
MEASURE_FIELD = {"air": "temp", "hi": "hi"}
LISTS = ("protect", "plant")
SQFT_PER_ACRE = 43_560
REASON_MAX_WORDS = 30

# Columns build_lists reads. hex_scored.csv carries all of them, so the dashboard can call
# build_lists on it directly without the per-scene Landsat file.
INPUT_COLUMNS = [
    "in_analysis", "flag_partial", "flag_no_residential", "water_share_2024",
    "heat_rank_air_a", "heat_rank_hi_a", "heat_rank_air_all", "heat_rank_hi_all",
    "lst_rank_recent_a", "lst_rank_2024_a", "lst_rank_2025_a",
    "lst_rank_recent_all", "lst_rank_2024_all", "lst_rank_2025_all",
    "heat_pm_temp_f_2019", "heat_pm_hi_f_2019",
    "canopy_pct_2019_1924", "canopy_pct_2024", "canopy_chg_pts_1924", "canopy_chg_pts_1419", "canopy_chg_sqft_1924",
]


# ---------------------------------------------------------------- ranks
def prepare(master: pd.DataFrame, by_scene: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of master (indexed by hex_id) with the Step 4 rank columns added.

    Inside the analysis set:
      heat_rank_{air,hi}_a   rank each time of day, mean, rank again
      lst_rank_recent_a      rank within each scene, median over scenes (3 or more), rank again
      lst_rank_{2024,2025}_a the same within each year
    Old all-hexagon ranks are copied to *_all names for the rank_basis = "all" scenario.
    """
    df = master.copy()
    ia = df["in_analysis"].astype(bool)
    a = df.loc[ia]
    for measure, field in MEASURE_FIELD.items():
        per = pd.concat({p: pct_rank(a[f"heat_{p}_{field}_f_2019"]) for p in PERIODS}, axis=1)
        df[f"heat_rank_{measure}_a"] = pct_rank(per.mean(axis=1)).reindex(df.index)

    sc = by_scene[by_scene["hex_id"].isin(a.index)].dropna(subset=["mean_c"]).copy()
    sc["rank_a"] = sc.groupby("scene_id")["mean_c"].rank(method="average", pct=True)
    g = sc.groupby("hex_id")["rank_a"]
    df["lst_rank_recent_a"] = pct_rank(g.median().where(g.size() >= 3)).reindex(df.index)
    for y in (2024, 2025):
        gy = sc[sc["year"] == y].groupby("hex_id")["rank_a"].median()
        df[f"lst_rank_{y}_a"] = pct_rank(gy).reindex(df.index)

    df["heat_rank_air_all"] = df["heat_rank_2019_air"]
    df["heat_rank_hi_all"] = df["heat_rank_2019"]
    df["lst_rank_recent_all"] = df["lst_rank_recent"]
    df["lst_rank_2024_all"] = df["lst_rank_2024"]
    df["lst_rank_2025_all"] = df["lst_rank_2025"]
    total = df["lc_total_sqft_2024"].where(df["lc_total_sqft_2024"] > 0)
    df["water_share_2024"] = (df["lc_water_sqft_2024"] / total).fillna(0.0)
    return df


def rank_columns(rules: Rules) -> dict[str, str]:
    b = "a" if rules.rank_basis == "analysis" else "all"
    return {"heat": f"heat_rank_{rules.heat_measure}_{b}", "sat": f"lst_rank_recent_{b}",
            "sat24": f"lst_rank_2024_{b}", "sat25": f"lst_rank_2025_{b}",
            "pm": f"heat_pm_{MEASURE_FIELD[rules.heat_measure]}_f_2019"}


# ---------------------------------------------------------------- reasons
def _join(clauses: list[str], extras: list[str]) -> str:
    core = ", ".join(clauses[:-1]) + ", and " + clauses[-1] if len(clauses) > 1 else clauses[0]
    text = core[0].upper() + core[1:]
    return text + "".join("; " + e for e in extras) + "."


def _acres(x: float) -> str:
    return "under 0.1 acres" if x < 0.05 else f"{x:.1f} acres"


def _cover(pct: float) -> str:
    return "under 1% tree cover" if pct < 1 else f"only {pct:.0f}% tree cover"


def _k_in_10(share: float) -> int:
    return min(int(math.floor(share * 10 + 1e-9)), 9)


def heat_words(rank: float) -> str:
    """Everyday words for a heat rank: 'hotter than 9 in 10 hexagons in July 2019'."""
    if rank >= 0.5:
        return f"hotter than {_k_in_10(rank)} in 10 hexagons in July 2019"
    return f"cooler than {_k_in_10(1 - rank)} in 10 hexagons in July 2019"


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _points(x: float) -> str:
    x = abs(x)
    return f"{x:g} point" + ("" if x == 1 else "s")


SAT_WORDS = {
    "still_hot": "still hot in 2024-2025 satellite data overall",
    "still_hot_both": "still hot in 2024 and 2025 satellite data",
    "mixed": "only middling in 2024-2025 satellite data",
    "unclear_shoreline": "unclear in satellite data at the shoreline",
    "not_confirmed": "not confirmed hot in 2024-2025 satellite data",
}


def plant_reason(r) -> str:
    sat = "still_hot_both" if (r.satellite_status == "still_hot" and r.still_hot_both_years) else r.satellite_status
    extras = ((["also hot at 3 pm"] if r.hot_at_3pm else []) + ([] if r.has_residents else ["no residents"])
              + (["field check suggested"] if r.field_check else []))
    return _join([heat_words(r.heat_rank), _cover(r.canopy_pct_2024), SAT_WORDS[sat]], extras)


def protect_reason(r) -> str:
    clauses = [f"{r.canopy_pct_2019_1924:.0f}% tree cover in 2019",
               f"lost {abs(r.canopy_chg_pts_1924):.1f} points ({_acres(r.acres_lost)}) by 2024"]
    if r.tier == "A":
        clauses.append("also lost cover from 2014 to 2019")
    extras = (["also hot at 3 pm"] if r.hot_at_3pm else []) + ([] if r.has_residents else ["no residents"])
    if len(clauses) == 2:  # no "and" before the loss clause when Tier B
        text = f"{clauses[0][0].upper()}{clauses[0][1:]}, {clauses[1]}"
        return text + "".join("; " + e for e in extras) + "."
    return _join(clauses, extras)


# ---------------------------------------------------------------- lists
def build_lists(df: pd.DataFrame, rules: Rules = BASELINE) -> pd.DataFrame:
    """Apply the rules. Pure: returns a new DataFrame indexed like df; df is not changed."""
    cols = rank_columns(rules)
    ia = df["in_analysis"].astype(bool).to_numpy()
    out = pd.DataFrame(index=df.index)
    heat = df[cols["heat"]]
    sat = df[cols["sat"]]
    c19 = df["canopy_pct_2019_1924"]
    c24 = df["canopy_pct_2024"]
    chg = df["canopy_chg_pts_1924"]
    out["heat_rank"] = heat.where(ia)
    out["sat_rank"] = sat.where(ia)
    out["sat_rank_2024"] = df[cols["sat24"]].where(ia)
    out["sat_rank_2025"] = df[cols["sat25"]].where(ia)
    out["canopy_pctile_2024"] = pct_rank(c24.where(ia))
    out["canopy_pctile_2019"] = pct_rank(c19.where(ia))
    out["canopy_pct_2019_1924"] = c19
    out["canopy_pct_2024"] = c24
    out["canopy_chg_pts_1924"] = chg
    out["canopy_chg_pts_1419"] = df["canopy_chg_pts_1419"]
    out["acres_lost"] = (-df["canopy_chg_sqft_1924"]).clip(lower=0) / SQFT_PER_ACRE

    # labels (never rule inputs)
    pm = df[cols["pm"]].where(ia)
    out["hot_at_3pm"] = ia & (pm >= pm.quantile(1 - rules.hot_3pm_top_share)).to_numpy()
    out["has_residents"] = ~df["flag_no_residential"].astype(bool)
    out["field_check"] = df.index.isin(list(FIELD_CHECK))
    shore = df["flag_partial"].astype(bool) | (df["water_share_2024"] >= rules.shoreline_water_min)
    out["shoreline"] = shore & ia

    # satellite check (all analysis hexagons)
    status = np.select(
        [sat >= rules.sat_hot_min, sat >= rules.sat_mixed_min, (sat < rules.sat_mixed_min) & shore,
         sat < rules.sat_mixed_min],
        ["still_hot", "mixed", "unclear_shoreline", "not_confirmed"], default="no_data")
    out["satellite_status"] = np.where(ia, status, "")
    out["still_hot_both_years"] = ia & ((out["sat_rank_2024"] >= rules.sat_hot_min)
                                        & (out["sat_rank_2025"] >= rules.sat_hot_min)).to_numpy()

    # protect
    leafy_cut = c19[ia].quantile(rules.protect_leafy_pctile)
    protect = ia & (c19 >= leafy_cut).to_numpy() & (chg <= rules.protect_loss_max).to_numpy()
    prior = (df["canopy_chg_pts_1419"] <= rules.protect_prior_loss_max).to_numpy()

    # plant
    low_cut = c24[ia].quantile(rules.plant_canopy_pctile)
    plant = ia & (heat >= rules.plant_heat_min).to_numpy() & (c24 <= low_cut).to_numpy()
    out["need"] = ((out["heat_rank"] + (1 - out["canopy_pctile_2024"])) / 2).where(ia)

    out["list"] = np.select([protect & plant, protect, plant], ["both", "protect", "plant"], default="")
    plant_tier = pd.Series(np.select([out["satellite_status"] == "still_hot",
                                      out["satellite_status"].isin(["mixed", "unclear_shoreline"])],
                                     ["1", "2"], default="3"), index=df.index)
    out["tier"] = np.select([out["list"] == "protect", out["list"] == "plant"],
                            [np.where(prior, "A", "B"), plant_tier], default="")

    # order within each list
    out["order"] = np.nan
    p = out[out["list"] == "protect"].sort_values(["tier", "canopy_chg_pts_1924"], kind="mergesort")
    out.loc[p.index, "order"] = np.arange(1, len(p) + 1)
    q = out[out["list"] == "plant"].assign(_nores=lambda d: ~d["has_residents"])
    q = q.sort_values(["tier", "_nores", "need"], ascending=[True, True, False], kind="mergesort")
    out.loc[q.index, "order"] = np.arange(1, len(q) + 1)
    out["order"] = out["order"].astype("Int64")

    # reasons
    out["reason"] = ""
    if len(p):
        out.loc[p.index, "reason"] = [protect_reason(r) for r in out.loc[p.index].itertuples()]
    if len(q):
        out.loc[q.index, "reason"] = [plant_reason(r) for r in out.loc[q.index].itertuples()]
    out.attrs["cutoffs"] = {"leafy_canopy_2019_pct": float(leafy_cut), "low_canopy_2024_pct": float(low_cut),
                            "hot_3pm_value": float(pm.quantile(1 - rules.hot_3pm_top_share))}
    return out


def list_ids(out: pd.DataFrame, name: str) -> set:
    return set(out.index[out["list"] == name])


# ---------------------------------------------------------------- lookup card
EXCLUSION_WORDS = {"tiny": "it is a tiny sliver of land", "water": "it is mostly water",
                   "airport": "it is mostly Logan Airport", "harbor_islands": "it is in the Harbor Islands",
                   "heat_missing": "the 2019 heat campaign has no data here"}
TIER_WORDS = {"A": "Tier A: it also lost cover from 2014 to 2019.",
              "B": "Tier B: it did not lose a full point from 2014 to 2019.",
              "1": "Tier 1: still hot in 2024-2025 satellite data.",
              "2": "Tier 2: the satellite reading is middling or unclear at the shoreline.",
              "3": "Tier 3: the satellite does not confirm the heat."}


def sat_words(rank: float) -> str:
    """Everyday words for a satellite rank."""
    if rank >= 0.5:
        return f"warmer from space than {_k_in_10(rank)} in 10 hexagons"
    return f"cooler from space than {_k_in_10(1 - rank)} in 10 hexagons"


def explain_hexagon(hex_id: str, df: pd.DataFrame, out: pd.DataFrame, cutoffs: dict,
                    rules: Rules = BASELINE) -> dict:
    """Plain sentences on why a hexagon is or is not on each list. Pure, for the dashboard lookup card.

    out and cutoffs come from build_lists(df, rules) (cutoffs = out.attrs["cutoffs"]).
    """
    r, o = df.loc[hex_id], out.loc[hex_id]
    if not bool(r["in_analysis"]):
        why = [EXCLUSION_WORDS.get(x, x) for x in str(r["exclusion_reason"]).split(";") if x]
        msg = "Not screened, because " + " and ".join(why) + "."
        return {"screened": False, "protect_on": False, "plant_on": False, "protect": [msg], "plant": [msg]}

    def yes(ok: bool) -> str:
        return "Yes." if ok else "No."

    c19, chg, c24 = r["canopy_pct_2019_1924"], r["canopy_chg_pts_1924"], r["canopy_pct_2024"]
    leafy_cut, low_cut = cutoffs["leafy_canopy_2019_pct"], cutoffs["low_canopy_2024_pct"]
    leafy, loss = c19 >= leafy_cut, chg <= rules.protect_loss_max
    protect = [
        f"Leafy? Tree cover in 2019 was {c19:.1f}%. Leafy means {leafy_cut:.1f}% or more "
        f"(the leafiest {100 * (1 - rules.protect_leafy_pctile):.0f} percent of hexagons). {yes(leafy)}",
        f"Losing trees? Tree cover changed by {chg:+.1f} points from 2019 to 2024. The list needs a loss of "
        f"{_points(rules.protect_loss_max)} or more. {yes(loss)}",
    ]
    hot, low = o["heat_rank"] >= rules.plant_heat_min, c24 <= low_cut
    plant = [
        f"Hot? {_cap(heat_words(o['heat_rank']))}. Hot means hotter than "
        f"{100 * rules.plant_heat_min:.0f} percent of hexagons. {yes(hot)}",
        f"Few trees? Tree cover in 2024 was {c24:.1f}%. Few trees means {low_cut:.1f}% or less "
        f"(the barest {100 * rules.plant_canopy_pctile:.0f} percent of hexagons). {yes(low)}",
    ]
    if o["list"] == "protect":
        protect.append(TIER_WORDS[o["tier"]])
    if o["list"] == "plant":
        plant.append(TIER_WORDS[o["tier"]])
    return {"screened": True, "protect_on": o["list"] == "protect", "plant_on": o["list"] == "plant",
            "protect": protect, "plant": plant}


# ---------------------------------------------------------------- checks
def check_lists(out: pd.DataFrame, df: pd.DataFrame) -> list[str]:
    """Checks that must pass. Raises RuntimeError listing every failure."""
    errors, passed = [], []

    def check(ok: bool, msg: str) -> None:
        (passed if ok else errors).append(msg)

    listed = out["list"].isin(["protect", "plant", "both"])
    check(not (out["list"] == "both").any() and not (list_ids(out, "protect") & list_ids(out, "plant")),
          "the protect and plant lists share no hexagons")
    check(bool(df.loc[listed, "in_analysis"].astype(bool).all()), "every listed hexagon is in_analysis")
    check(bool((out.loc[listed, "reason"].str.len() > 0).all()), "every listed hexagon has a reason")
    words = out.loc[listed, "reason"].str.split().str.len()
    check(bool((words < REASON_MAX_WORDS).all()), f"every reason is under {REASON_MAX_WORDS} words (max {words.max()})")
    check(not out.loc[listed, "reason"].str.contains(r"rank|\d\.\d\d", regex=True).any(),
          "no reason quotes a raw rank")
    check(bool((out.loc[~listed, "reason"] == "").all()), "unlisted hexagons have no reason")
    check(bool(out.loc[out["list"] == "protect", "tier"].isin(["A", "B"]).all()), "protect tiers are A or B")
    check(bool(out.loc[out["list"] == "plant", "tier"].isin(["1", "2", "3"]).all()), "plant tiers are 1, 2 or 3")
    for name in LISTS:
        o = out.loc[out["list"] == name, "order"]
        check(sorted(o.tolist()) == list(range(1, len(o) + 1)), f"{name} order runs 1 to {len(o)} with no gaps")
    ia = df["in_analysis"].astype(bool)
    check(bool((out.loc[ia, "satellite_status"] != "").all() and (out.loc[~ia, "satellite_status"] == "").all()),
          "satellite status is set for analysis hexagons only")
    if errors:
        raise RuntimeError("List checks FAILED:\n  - " + "\n  - ".join(errors))
    return passed


# ---------------------------------------------------------------- sensitivity
def sensitivity(df: pd.DataFrame, base: Rules = BASELINE, scenarios: dict = SCENARIOS
                ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """One rule changed at a time. Returns (scenario table, per-hexagon stability).

    Stability = share of that list's scenarios that keep a baseline-listed hexagon on the list.
    Core = missed by at most base.core_max_misses of that list's scenarios.
    """
    b = build_lists(df, base)
    base_sets = {n: list_ids(b, n) for n in LISTS}
    keep = {n: pd.Series(0, index=sorted(base_sets[n]), dtype=float) for n in LISTS}
    n_sc = {n: 0 for n in LISTS}
    rows = []
    for name, sc in scenarios.items():
        out = build_lists(df, base.with_(**sc["changes"]))
        row = {"scenario": name, "changes list": sc["list"]}
        for n in LISTS:
            s = list_ids(out, n)
            bs = base_sets[n]
            union = s | bs
            row[f"{n}_size"] = len(s)
            row[f"{n}_jaccard"] = len(s & bs) / len(union) if union else 1.0
            row[f"{n}_added"] = ", ".join(sorted(s - bs))
            row[f"{n}_dropped"] = ", ".join(sorted(bs - s))
            row[f"{n}_n_added"] = len(s - bs)
            row[f"{n}_n_dropped"] = len(bs - s)
            if sc["list"] == n:
                keep[n] += keep[n].index.isin(list(s))
        n_sc[sc["list"]] += 1
        if sc["list"] == "plant":
            pl = out[out["list"] == "plant"]
            for t in ("1", "2", "3"):
                row[f"plant_tier_{t}"] = int((pl["tier"] == t).sum())
        rows.append(row)
    table = pd.DataFrame(rows)
    stab = []
    for n in LISTS:
        st = keep[n] / max(n_sc[n], 1)
        misses = n_sc[n] - keep[n]
        stab.append(pd.DataFrame({"list": n, "stability": st, "n_scenarios": n_sc[n],
                                  "n_kept": keep[n].astype(int),
                                  "stability_label": np.where(misses <= base.core_max_misses, "core", "borderline")}))
    stability = pd.concat(stab)
    stability.index.name = "hex_id"
    return table, stability
