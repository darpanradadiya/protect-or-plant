"""Rules lab: move the cutoffs and see how the lists change. Calls build_lists on every change."""

import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

import dash_common as dc  # noqa: E402

B = dc.BASELINE
MEASURES = {"Air temperature": "air", "Heat index": "hi"}
DEFAULTS = {
    "lab_heat": round(100 * B.plant_heat_min),
    "lab_canopy": round(100 * B.plant_canopy_pctile),
    "lab_measure": next(k for k, v in MEASURES.items() if v == B.heat_measure),
    "lab_leafy": round(100 * B.protect_leafy_pctile),
    "lab_loss": abs(B.protect_loss_max),
}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)


def reset() -> None:
    for key, value in DEFAULTS.items():
        st.session_state[key] = value


def jaccard(x: set, y: set) -> float:
    return len(x & y) / len(x | y) if (x | y) else 1.0


df = dc.load_hexes()
base, base_cut = dc.baseline()

st.title("Rules lab")
st.markdown("Move a cutoff and the lists are rebuilt at once with the same code as the official lists. "
            "**These sliders do not change the official lists on the other pages.**")

left, right = st.columns([1, 2.3], gap="large")
with left:
    st.markdown("##### Plant list")
    st.slider("Hot means hotter than this percent of hexagons", 60, 95, step=1, key="lab_heat",
              help=f"Baseline: {DEFAULTS['lab_heat']}.")
    st.slider("Few trees means among the barest this percent of hexagons", 5, 40, step=1, key="lab_canopy",
              help=f"Baseline: {DEFAULTS['lab_canopy']}.")
    st.radio("Heat measure", list(MEASURES), key="lab_measure", horizontal=True,
             help="The heat index adds humidity. Air temperature agrees better with the satellite data.")
    st.markdown("##### Protect list")
    st.slider("Leafy means tree cover at or above this percentile", 50, 90, step=1, key="lab_leafy",
              help=f"Baseline: {DEFAULTS['lab_leafy']} (the leafiest third).")
    st.slider("Losing trees means a loss of at least this many points", 0.25, 3.0, step=0.25, key="lab_loss",
              help=f"Baseline: {DEFAULTS['lab_loss']:g}. Tree cover is measured in percentage points of land.")
    st.button("Reset to the baseline", on_click=reset, key="lab_reset", icon=":material/restart_alt:")

rules = B.with_(plant_heat_min=st.session_state["lab_heat"] / 100,
                plant_canopy_pctile=st.session_state["lab_canopy"] / 100,
                heat_measure=MEASURES[st.session_state["lab_measure"]],
                protect_leafy_pctile=st.session_state["lab_leafy"] / 100,
                protect_loss_max=-float(st.session_state["lab_loss"]))
out, cut = dc.run_rules(rules)

sets = {n: (dc.list_ids(out, n), dc.list_ids(base, n)) for n in ("protect", "plant")}
with right:
    m = st.columns(4)
    for i, (n, label) in enumerate([("protect", "Protect list"), ("plant", "Plant list")]):
        now, was = sets[n]
        m[i].metric(label, f"{len(now)}", delta=f"{len(now) - len(was):+d} vs baseline" if now != was else "same as baseline",
                    delta_color="off", delta_arrow="auto" if len(now) != len(was) else "off")
        m[i + 2].metric(f"{label} overlap", f"{jaccard(now, was):.2f}",
                        help="Hexagons on both the new and the baseline list, divided by hexagons on either. "
                             "1.00 = the same hexagons.")
    st.caption(f"With these cutoffs: leafy = {cut['leafy_canopy_2019_pct']:.1f}% tree cover or more in 2019; "
               f"few trees = {cut['low_canopy_2024_pct']:.1f}% or less in 2024.")

    which = st.radio("Show changes for", ["Plant list", "Protect list"], key="lab_which", horizontal=True)
    n = "plant" if which == "Plant list" else "protect"
    now, was = sets[n]
    dark, light = dc.C[f"{n}_dark"], dc.C[f"{n}_light"]
    hover = dc.hover_text(df, out)
    fig = dc.new_map(560, width=650, legend_px=40)
    dc.add_excluded(fig, df, hover)
    dc.add_category(fig, sorted(now & was), dark, "Kept", hover)
    dc.add_category(fig, sorted(now - was), light, "Added", hover)
    dc.add_category(fig, sorted(was - now), "#ffffff", "Dropped", hover, line_color=dc.ps.INK, line_width=2.2)
    dc.add_outlines(fig)
    dc.show_map(fig, key="lab_map")
    st.caption("Dropped hexagons are white with a dark outline. Hover to see why a hexagon is or is not listed.")


def change_table(ids: set, o: pd.DataFrame) -> pd.DataFrame:
    ids = sorted(ids)
    return pd.DataFrame({"Hexagon": ids, "Neighborhood": df.loc[ids, "neighborhood"].values,
                         "Reason with these rules": o.loc[ids, "reason"].values})


e1, e2 = st.columns(2)
with e1.expander(f"Added to the {which.lower()} ({len(now - was)})"):
    st.table(change_table(now - was, out), hide_index=True)
with e2.expander(f"Dropped from the {which.lower()} ({len(was - now)})"):
    st.table(change_table(was - now, base), hide_index=True)
dc.screening_note()
