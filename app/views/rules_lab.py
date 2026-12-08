"""Rules lab: move the cutoffs and see how the lists change. Calls build_lists on every change.

One screen: sliders on the left, the change map in the middle, added and dropped hexagons on the right.
The official lists on the Explore page never change here.
"""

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
    "lab_which": "Plant list",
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
rules = B.with_(plant_heat_min=st.session_state["lab_heat"] / 100,
                plant_canopy_pctile=st.session_state["lab_canopy"] / 100,
                heat_measure=MEASURES[st.session_state["lab_measure"] or DEFAULTS["lab_measure"]],
                protect_leafy_pctile=st.session_state["lab_leafy"] / 100,
                protect_loss_max=-float(st.session_state["lab_loss"]))
out, cut = dc.run_rules(rules)
sets = {n: (dc.list_ids(out, n), dc.list_ids(base, n)) for n in ("plant", "protect")}

metrics = []
for n, label in [("plant", "Plant list"), ("protect", "Protect list")]:
    now, was = sets[n]
    diff = len(now) - len(was)
    metrics.append((f"{label}, hexagons", f"{len(now)}",
                    f"Hexagons on the {label.lower()} with these cutoffs. The official list has {len(was)} "
                    f"({'same count' if diff == 0 else f'{diff:+d} here'})."))
for n, label in [("plant", "Plant list"), ("protect", "Protect list")]:
    now, was = sets[n]
    metrics.append((f"{label}, same as official", f"{100 * jaccard(now, was):.0f}%",
                    "Hexagons on both this list and the official list, as a share of hexagons on either. 100% = "
                    "exactly the same hexagons."))
dc.header("Rules lab", metrics=metrics)

with st.container(key="pp_body"):
    left, mid, right = st.columns([1, 1.7, 1.25], gap="medium")

with left.container(key="lab_left", gap="small"):
    st.markdown("**Plant list cutoffs**")
    st.slider("Hot means hotter than this share of hexagons (%)", 60, 95, step=1, key="lab_heat",
              persist_state="session", format="%d%%",
              help=f"Official cutoff: {DEFAULTS['lab_heat']}%. Higher = fewer, hotter places.")
    st.slider("Few trees means among the barest this share of hexagons (%)", 5, 40, step=1, key="lab_canopy",
              persist_state="session", format="%d%%",
              help=f"Official cutoff: {DEFAULTS['lab_canopy']}%. With this setting, few trees = "
                   f"{cut['low_canopy_2024_pct']:.1f}% tree cover or less in 2024.")
    st.segmented_control("Heat measure", list(MEASURES), key="lab_measure", required=True, persist_state="session",
                         help="Air temperature is the official measure. The heat index adds humidity. It agrees less "
                              "with the satellite data.")
    st.markdown("**Protect list cutoffs**")
    st.slider("Leafy means tree cover at or above this percentile", 50, 90, step=1, key="lab_leafy",
              persist_state="session",
              help=f"Official cutoff: {DEFAULTS['lab_leafy']} (the leafiest third). With this setting, leafy = "
                   f"{cut['leafy_canopy_2019_pct']:.1f}% tree cover or more in 2019.")
    st.slider("Losing trees means a loss of at least this many points", 0.25, 3.0, step=0.25, key="lab_loss",
              persist_state="session", format="%.2f points",
              help=f"Official cutoff: {DEFAULTS['lab_loss']:g} point. Tree cover is measured in percentage points "
                   "of land.")
    st.button("Reset to the official cutoffs", on_click=reset, key="lab_reset", icon=":material/restart_alt:",
              help="Put every slider back to the rule used for the official lists.")
    st.html('<p class="pp-note">These sliders never change the official lists on the Explore page. Tier A of the '
            'protect list keeps its own 1 point cutoff for 2014 to 2019.</p>')

with mid.container(key="lab_mid", gap="small"):
    which = st.segmented_control("Show changes for", ["Plant list", "Protect list"], key="lab_which", required=True,
                                 persist_state="session", help="Pick which list the map and the tables compare.")
    n = "plant" if which == "Plant list" else "protect"
    now, was = sets[n]
    changes = {"kept": sorted(now & was), "added": sorted(now - was), "dropped": sorted(was - now), "list": n}
    st.html(dc.legend_changes(n, {k: len(changes[k]) for k in ("kept", "added", "dropped")}))
    plain = not dc.use_street_map()
    fig = dc.map_figure(df, out, dc.hover_for(rules), changes=changes, plain=plain)
    st.plotly_chart(fig, height="stretch", key="lab_map", config=dc.MAP_CONFIG,
                    alt="Map of hexagons kept, added and dropped with these cutoffs. The tables on the right list "
                        "the added and dropped ones.")


def change_table(ids: list, o: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"Hexagon": ids, "Neighborhood": df.loc[ids, "neighborhood"].values,
                         "Reason": o.loc[ids, "reason"].values})


with right.container(key="lab_right", gap="small"):
    st.markdown(f"**Added to the {which.lower()}: {len(changes['added'])}**")
    st.dataframe(change_table(changes["added"], out), hide_index=True, height="stretch", key="lab_added",
                 row_height=56, placeholder="None", alt="Hexagons added with these cutoffs",
                 column_config={"Reason": st.column_config.TextColumn("Reason with these cutoffs", width="large")})
    st.markdown(f"**Dropped from the {which.lower()}: {len(changes['dropped'])}**")
    st.dataframe(change_table(changes["dropped"], base), hide_index=True, height="stretch", key="lab_dropped",
                 row_height=56, placeholder="None", alt="Hexagons dropped with these cutoffs",
                 column_config={"Reason": st.column_config.TextColumn("Official reason", width="large")})

dc.footer()
