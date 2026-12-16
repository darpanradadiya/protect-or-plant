"""What if?: move the four rules and see which areas would join or leave a list. Calls build_lists on every change.

One screen: sliders on the left, each with a live plain sentence; the change map in the middle; the areas that
would join or leave on the right, each with a plain reason. The main lists on the Map page never change here.
Every visible word comes from app/labels.py.
"""

import sys
from html import escape
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

import streamlit as st  # noqa: E402

import dash_common as dc  # noqa: E402
import labels as L  # noqa: E402

B = dc.BASELINE
MEASURES = dict(zip(L.W_MEASURES, ["air", "hi"]))
DEFAULTS = {
    "w_heat": round(100 * B.plant_heat_min),
    "w_bare": round(100 * B.plant_canopy_pctile),
    "w_measure": next(k for k, v in MEASURES.items() if v == B.heat_measure),
    "w_leafy": round(100 * (1 - B.protect_leafy_pctile)),  # "the leafiest 33% of areas"
    "w_loss": abs(B.protect_loss_max),
    "w_which": L.LIST_SHORT["plant"],
}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)


def reset() -> None:
    for key, value in DEFAULTS.items():
        st.session_state[key] = value


def overlap(x: set, y: set) -> float:
    return len(x & y) / len(x | y) if (x | y) else 1.0


df = dc.load_hexes()
base, base_cut = dc.baseline()
ss = st.session_state
rules = B.with_(plant_heat_min=ss["w_heat"] / 100, plant_canopy_pctile=ss["w_bare"] / 100,
                heat_measure=MEASURES[ss["w_measure"] or DEFAULTS["w_measure"]],
                protect_leafy_pctile=round(1 - ss["w_leafy"] / 100, 2), protect_loss_max=-float(ss["w_loss"]))
out, cut = dc.run_rules(rules)
sets = {n: (dc.list_ids(out, n), dc.list_ids(base, n)) for n in ("plant", "protect")}

dc.header(L.PAGE_WHATIF)

with st.container(key="pp_body"):
    left, mid, right = st.columns([1.05, 1.7, 1.25], gap="medium")

# ---------------------------------------------------------------- the four rules, each with a live sentence
with left.container(key="lab_left", gap="small"):
    st.html(f'<p class="pp-sec">{L.W_PLANT_HEAD}</p>')
    st.slider(L.W_HEAT, 60, 95, step=1, key="w_heat", persist_state="session", format=L.FMT["heat_slider"],
              help=L.W_HEAT_HELP.format(main=DEFAULTS["w_heat"]))
    st.html(f'<p class="pp-live">{L.W_HEAT_LIVE.format(v=ss["w_heat"])}</p>')
    st.slider(L.W_BARE, 5, 40, step=1, key="w_bare", persist_state="session", format=L.FMT["pct_slider"],
              help=L.W_BARE_HELP.format(main=DEFAULTS["w_bare"]))
    st.html(f'<p class="pp-live">{L.W_BARE_LIVE.format(v=ss["w_bare"], cut=cut["low_canopy_2024_pct"])}</p>')
    st.segmented_control(L.W_MEASURE, L.W_MEASURES, key="w_measure", required=True, persist_state="session",
                         help=L.W_MEASURE_HELP)
    st.html(f'<p class="pp-sec">{L.W_PROTECT_HEAD}</p>')
    st.slider(L.W_LEAFY, 10, 50, step=1, key="w_leafy", persist_state="session", format=L.FMT["pct_slider"],
              help=L.W_LEAFY_HELP.format(main=DEFAULTS["w_leafy"]))
    st.html(f'<p class="pp-live">{L.W_LEAFY_LIVE.format(v=ss["w_leafy"], cut=cut["leafy_canopy_2019_pct"])}</p>')
    st.slider(L.W_LOSS, 0.25, 3.0, step=0.25, key="w_loss", persist_state="session", format=L.FMT["loss_slider"],
              help=L.W_LOSS_HELP.format(main=DEFAULTS["w_loss"]))
    st.html(f'<p class="pp-live">{L.W_LOSS_LIVE.format(pts=L.points(ss["w_loss"]), to=30 - ss["w_loss"])}</p>')
    st.html(f'<p class="pp-note">{L.W_NOTE.format(prior=abs(B.protect_prior_loss_max))}</p>')
    st.button(L.W_RESET, on_click=reset, key="w_reset", icon=":material/restart_alt:", help=L.W_RESET_HELP)

# ---------------------------------------------------------------- numbers and the change map
with mid.container(key="lab_mid", gap="small"):
    which = st.segmented_control(L.W_WHICH, list(L.LIST_SHORT.values()), key="w_which", required=True,
                                 persist_state="session", help=L.W_WHICH_HELP) or DEFAULTS["w_which"]
    n = "plant" if which == L.LIST_SHORT["plant"] else "protect"
    now, was = sets[n]
    metrics = []
    for lst, label in [("plant", L.W_M_PLANT), ("protect", L.W_M_PROTECT)]:
        metrics.append((label, f"{len(sets[lst][0])}", L.W_M_COUNT_HELP.format(was=len(sets[lst][1]))))
    metrics.append((L.W_M_OVERLAP, f"{100 * overlap(now, was):.0f}%",
                    L.W_M_OVERLAP_HELP.format(name=L.LIST_SHORT[n].lower())))
    dc.numbers(metrics)
    changes = {"kept": sorted(now & was), "added": sorted(now - was), "dropped": sorted(was - now), "list": n}
    st.html(dc.legend_changes(n, {k: len(changes[k]) for k in ("kept", "added", "dropped")}))
    plain = not dc.use_street_map()
    fig = dc.map_figure(df, out, dc.hover_for(rules), changes=changes, plain=plain)
    st.plotly_chart(fig, height="stretch", key="w_map", config=dc.MAP_CONFIG, alt=L.W_MAP_ALT)


# ---------------------------------------------------------------- the areas that would join or leave
def facts(h: str) -> dict:
    o, b = out.loc[h], base.loc[h]
    now_ok = dc.rule_checks(o, rules, cut)
    was_ok = dc.rule_checks(b, B, base_cut)
    return {"was_hot": was_ok[0], "was_bare": was_ok[1], "was_leafy": was_ok[2], "was_losing": was_ok[3],
            "now_hot": now_ok[0], "now_bare": now_ok[1], "now_leafy": now_ok[2], "now_losing": now_ok[3],
            "heat_new": o["heat_rank"], "cover24": o["canopy_pct_2024"], "cover19": o["canopy_pct_2019_1924"],
            "change": o["canopy_chg_pts_1924"], "heat_min": ss["w_heat"], "bare_cut": cut["low_canopy_2024_pct"],
            "leafy_cut": cut["leafy_canopy_2019_pct"], "loss": float(ss["w_loss"])}


def items(ids: list, join: bool) -> str:
    if not ids:
        return f'<p class="pp-note">{L.W_NONE}</p>'
    rows = []
    for h in sorted(ids, key=lambda x: (df.at[x, "neighborhood"], x)):
        why = (L.join_reason if join else L.leave_reason)(n, facts(h)) or L.W_BOTH
        rows.append(f'<li><b>{escape(df.at[h, "neighborhood"])}</b> <span class="pp-id">{h}</span><br>'
                    f"{escape(why)}</li>")
    return f'<ul class="pp-items">{"".join(rows)}</ul>'


with right.container(key="lab_right", gap="small"):
    st.html(f'<p class="pp-sec">{L.W_JOIN_HEAD.format(n=L.areas(len(changes["added"])))}</p>')
    with st.container(key="w_join", gap=None):
        st.html(items(changes["added"], join=True))
    st.html(f'<p class="pp-sec">{L.W_LEAVE_HEAD.format(n=L.areas(len(changes["dropped"])))}</p>')
    with st.container(key="w_leave", gap=None):
        st.html(items(changes["dropped"], join=False))

dc.footer()
