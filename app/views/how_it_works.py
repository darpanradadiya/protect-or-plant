"""How it works: plain steps with small pictures, then the limits and a glossary.

Tabs: what an area is, the data and its dates, the two rules, the satellite check, limits, and the glossary.
Every visible word comes from app/labels.py. Numbers come from the data and src/rules.py at run time.
"""

import base64
import math
import sys
from html import escape
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

import streamlit as st  # noqa: E402

import dash_common as dc  # noqa: E402
import labels as L  # noqa: E402

df = dc.load_hexes()
out, cut = dc.baseline()
R = dc.BASELINE
log = dc.data_log()
checked = df["in_analysis"]
reason_counts = (df.loc[~checked, "exclusion_reason"].str.split(";").explode().value_counts()
                 .reindex(["tiny", "harbor_islands", "heat_missing", "airport", "water"]).dropna().astype(int))
NUMS = {"heat": round(100 * R.plant_heat_min), "bare": round(100 * R.plant_canopy_pctile),
        "leafy": round(100 * (1 - R.protect_leafy_pctile)), "loss": abs(R.protect_loss_max),
        "hot": round(10 * R.sat_hot_min), "mixed": round(10 * R.sat_mixed_min)}


def para(text: str) -> str:
    return f'<p class="pp-text">{escape(text)}</p>'


def hex_picture() -> str:
    """A small honeycomb with one area picked out, as an image with a text name."""
    size, cells = 15.0, []
    w, h = math.sqrt(3) * size, 1.5 * size
    for row in range(4):
        for col in range(7):
            cx = 14 + col * w + (w / 2 if row % 2 else 0)
            cy = 18 + row * h
            pts = " ".join(f"{cx + size * math.cos(math.radians(60 * k - 30)):.1f},"
                           f"{cy + size * math.sin(math.radians(60 * k - 30)):.1f}" for k in range(6))
            pick = (row, col) == (1, 3)
            cells.append(f'<polygon points="{pts}" fill="{"#4d4d4d" if pick else "#ececec"}" '
                         f'stroke="#9a9a9a" stroke-width="1"/>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 104" width="200" height="104">'
           f'{"".join(cells)}</svg>')
    # st.html drops inline SVG, so the picture is an image with a text name.
    src = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
    return (f'<figure class="pp-fig"><img src="{src}" alt="{escape(L.HOW_AREA_PICTURE)}" width="250" height="130">'
            f"<figcaption>{escape(L.HOW_AREA_PICTURE)}</figcaption></figure>")


def timeline() -> str:
    items = "".join(f"<li><b>{escape(y)}</b><span>{escape(t)}</span></li>" for y, t in L.HOW_TIMELINE)
    return f'<ol class="pp-time" aria-label="{escape(L.HOW_TIMELINE_ALT)}">{items}</ol>'


def source_rows() -> str:
    rows = []
    for name, use, when, pattern in L.HOW_SOURCES:
        hit = log[log["dataset"].map(lambda d: any(part in d for part in pattern.split("|")))]
        dates = ", ".join(sorted(hit["download_date"].astype(str).unique()))
        rows.append(f"<tr><th scope='row'>{escape(name)}</th><td>{escape(use)}</td><td>{escape(when)}</td>"
                    f"<td>{escape(dates)}</td></tr>")
    head = "".join(f"<th scope='col'>{escape(c)}</th>" for c in L.HOW_SOURCES_COLS)
    return f'<table class="pp-facts pp-wide"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table>'


def rule_cards() -> str:
    cards = []
    for lst, (head, r1, d1, r2, d2) in L.HOW_RULE_CARDS.items():
        c = cut["low_canopy_2024_pct"] if lst == "plant" else cut["leafy_canopy_2019_pct"]
        fmt = {**NUMS, "cut": c}
        groups = [k for k in dc.GROUPS if k.startswith(lst)]
        key = "".join(f"<p>{dc.group_swatch(k)} <b>{dc.group(k).name}</b>: {escape(dc.group(k).meaning)}</p>"
                      for k in groups)
        cards.append(f'<div class="pp-card"><h4>{dc.group_swatch(groups[0])}{escape(head)}</h4>'
                     f"<p><b>{escape(r1)}:</b> {escape(d1.format(**fmt))}</p>"
                     f"<p><b>{escape(r2)}:</b> {escape(d2.format(**fmt))}</p>{key}</div>")
    return f'<div class="pp-cards">{"".join(cards)}</div>'


def sat_rows() -> str:
    rows = "".join(f"<tr><th scope='row'>{dc.group_swatch(f'{lst}:{t}')} {escape(dc.group(f'{lst}:{t}').name)}</th>"
                   f"<td><b>{escape(name)}</b></td><td>{escape(text.format(**NUMS))}</td></tr>"
                   for lst, t, name, text in L.HOW_SAT_ROWS)
    return f'<table class="pp-facts pp-wide"><tbody>{rows}</tbody></table>'


def bullets(lines: list[str]) -> str:
    return '<ul class="pp-bullets">' + "".join(f"<li>{escape(x)}</li>" for x in lines) + "</ul>"


dc.header(L.PAGE_HOW)

with st.container(key="how_box"):
    tabs = st.tabs(L.HOW_TABS, key="how_tab", height="stretch")

with tabs[0]:
    reasons = ", ".join(f"{L.LEFT_OUT_SHORT[k]} ({v})" for k, v in reason_counts.items())
    st.html(hex_picture() + para(L.HOW_AREA[0]) + para(L.HOW_AREA[1])
            + para(L.HOW_AREA[2].format(n_in=int(checked.sum()), n_out=int((~checked).sum()), reasons=reasons))
            + para(L.HOW_AREA[3]) + para(L.POINTS_WORDS))

with tabs[1]:
    st.html(para(L.HOW_DATA_INTRO) + timeline() + para(L.HOW_CENSUS) + source_rows()
            + para(L.HOW_CREDITS_DATA) + f'<p class="pp-sec">{L.HOW_LICENSES_HEAD}</p>' + bullets(L.HOW_LICENSES))

with tabs[2]:
    st.html(para(L.HOW_RULES_INTRO) + rule_cards()
            + bullets([t.format(**NUMS) for t in L.HOW_RULES_MORE]))

with tabs[3]:
    st.html(para(L.HOW_SAT_INTRO) + sat_rows() + para(L.HOW_SAT_NOTE))

with tabs[4]:
    cards = "".join(f'<div class="pp-card"><h4>{escape(t)}</h4><p>{escape(d.format(**NUMS))}</p></div>'
                    for t, d in L.HOW_LIMITS)
    st.html(f'<div class="pp-cards">{cards}</div><p class="pp-sec">{L.HOW_ISSUES_HEAD}</p>'
            + bullets(L.HOW_ISSUES)
            + f'<p class="pp-text"><a href="{dc.FINDINGS_URL}" target="_blank" rel="noopener">{L.HOW_ISSUES_LINK}</a>'
            f'. <a href="{dc.REPO_URL}" target="_blank" rel="noopener">{L.HOW_REPORT_LINK}</a>.</p>'
            + f'<p class="pp-note">{escape(L.CREDITS)}</p>')

with tabs[5]:
    rows = "".join(f"<tr><th scope='row'>{escape(w)}</th><td>{escape(m)}</td></tr>" for w, m in L.GLOSSARY)
    head = "".join(f"<th scope='col'>{escape(c)}</th>" for c in L.GLOSSARY_COLS)
    st.html(f'<table class="pp-facts pp-wide pp-glossary"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody>'
            "</table>")

dc.footer()
