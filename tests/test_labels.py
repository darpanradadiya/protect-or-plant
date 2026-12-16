"""The dashboard's words: no internal codes on screen, and a reading level of grade 8 or below.

1. Jargon scan: no visible text outside the glossary may use the report's internal terms (JARGON below). It checks
   app/labels.py and the text the running app shows on every page and tab (AppTest), plus every map hover and
   every reason.
2. Reading level: the Flesch-Kincaid grade (src/readability.py) of all visible text in app/labels.py, of its
   longer sentences alone, and of the 101 reasons. Target: grade 8 or below. The results go to
   reports/tables/step16_reading_after.json, with the before and after screen text scores from
   src/screen_text_stats.py when that file exists.
Run:  .venv/bin/python -m pytest tests/test_labels.py
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path

import pytest

os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "mpl"))
os.environ.setdefault("POP_BASEMAP", "street")

from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))

import dash_common as dc  # noqa: E402
import labels as L  # noqa: E402
from src.readability import grade, stats, syllables  # noqa: E402

JARGON = ["hexagon", "tier", "percentile", "rank", "Protect A", "Protect B", "Plant 1", "Plant 2", "Plant 3",
          "analysis set", "screened", "official", "lens", "LISA", "Moran"]
PATTERN = re.compile(r"\b(" + "|".join(re.escape(j) + ("s?" if " " not in j else "") for j in JARGON) + r")\b",
                     re.IGNORECASE)
TARGET_GRADE = 8.0
RESULTS = ROOT / "reports" / "tables" / "step16_reading_after.json"


def jargon_in(texts: list[str]) -> list[tuple[str, str]]:
    return [(m.group(0), t) for t in texts for m in PATTERN.finditer(t)]


def strip_html(html: str) -> str:
    """Text a person sees or hears: the words, plus alt text and screen reader names."""
    names = re.findall(r'(?:alt|aria-label)="([^"]*)"', html)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)) + " " + " ".join(names)


def rendered_text(at: AppTest) -> list[str]:
    """Every visible string AppTest can see on the current page, except the glossary table."""
    out = []
    for h in at.html:
        body = h.proto.body
        if "pp-glossary" in body:
            continue
        out.append(strip_html(body))
    for el in [*at.markdown, *at.caption]:
        out.append(el.value)
        out.append(getattr(el, "help", "") or "")
    for m in at.metric:
        out += [m.label, m.help or ""]
    for w in [*at.selectbox, *at.button_group, *at.toggle, *at.button, *at.download_button, *at.slider]:
        out += [w.label, w.help or ""]
        for o in getattr(w, "options", []) or []:
            out.append(str(o))
    out += [t.label for t in at.tabs]
    for d in at.dataframe:
        v = d.value
        out += [str(c) for c in v.columns]
        for c in v.columns:
            if v[c].dtype == object:
                out += [str(x) for x in v[c].dropna().unique()]
    return [t for t in out if t]


def all_rendered_text() -> list[str]:
    texts = []
    at = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=90).run()
    texts += rendered_text(at)  # Map page, with the Start here guide open on the first visit
    df = dc.load_hexes()
    out, _ = dc.baseline()
    unlisted = next(h for h in df.index[df["in_analysis"]] if not out.at[h, "list"])
    left_out = df.index[~df["in_analysis"]][0]
    for h in ("X-13", "AA-10", "P-28", unlisted, left_out):
        at.selectbox(key="sel_hex").set_value(h).run()
        texts += rendered_text(at)
    for layer in L.LAYERS[1:]:
        at.selectbox(key="layer").set_value(layer).run()
        texts += rendered_text(at)
    for page in ("views/what_if.py", "views/how_it_works.py"):
        at.switch_page(page).run()
        assert not at.exception, [e.value for e in at.exception]
        texts += rendered_text(at)
    at.switch_page("views/what_if.py").run()
    at.slider(key="w_heat").set_value(90).run()
    at.slider(key="w_bare").set_value(30).run()
    texts += rendered_text(at)
    return texts


# ---------------------------------------------------------------- 1. jargon scan
def test_jargon_pattern_catches_every_term():
    for term in JARGON:
        assert jargon_in([f"x {term} y"]), term
    assert jargon_in(["two hexagons"]) and jargon_in(["the tiers"]) and not jargon_in(["ranking-free text"])[1:]
    assert not jargon_in(["Plant trees: top priority", "Save trees: watch", "a planter's area"])


def test_no_jargon_in_labels_outside_the_glossary():
    found = jargon_in(L.visible_text(include_glossary=False))
    assert not found, found
    glossary = " ".join(t for row in L.GLOSSARY for t in row)
    assert re.search(r"\bhexagons\b", glossary) and "Tier" in glossary, "the glossary links to the report's words"


def test_no_jargon_on_screen():
    found = jargon_in(all_rendered_text())
    assert not found, found[:10]


def test_no_jargon_in_hovers_and_reasons():
    for layer in L.LAYERS:
        found = jargon_in(list(dc.hover_for(dc.BASELINE, layer)))
        assert not found, (layer, found[:3])
    assert not jargon_in(list(dc.reasons_for(dc.BASELINE)))


# ---------------------------------------------------------------- 2. reading level
SYLLABLES = {  # counted by hand from a dictionary; words the app uses
    "tree": 1, "trees": 1, "area": 3, "heat": 1, "hotter": 2, "satellite": 3, "priority": 4, "neighborhood": 3,
    "temperature": 4, "percentage": 3, "people": 2, "planted": 2, "lives": 1, "likely": 2, "plant": 1, "save": 1,
    "watch": 1, "cover": 2, "ground": 1, "street": 1, "summer": 2, "images": 3, "mixed": 1, "blurred": 1,
    "nearby": 2, "water": 2, "check": 1, "visit": 2, "income": 2, "residents": 3, "slider": 2, "rules": 1,
    "leafy": 2, "losing": 2, "points": 1, "acres": 2, "football": 2, "fields": 1, "boston": 2, "equal": 2,
    "sided": 2, "download": 2, "opens": 2, "filters": 2, "choose": 1, "background": 2, "zones": 1, "city": 2,
    "glossary": 3, "measured": 2, "compare": 2, "recently": 3, "twice": 1, "again": 2, "agree": 2, "reading": 2,
    "urgent": 2, "darker": 2, "colored": 2, "picked": 1, "explains": 2, "parking": 2, "school": 1, "protect": 2,
    "different": 3, "overlap": 3, "humidity": 4, "census": 2, "estimates": 3, "every": 2, "decide": 2,
    "decision": 3, "places": 2, "changes": 2, "cooler": 2, "airport": 2, "islands": 2, "smaller": 2, "study": 2,
    "area's": 3, "satellite's": 3,
}


def test_syllable_counter_matches_hand_counts():
    wrong = {w: (syllables(w), n) for w, n in SYLLABLES.items() if syllables(w) != n}
    assert len(wrong) <= len(SYLLABLES) // 20, wrong  # at least 95 percent right


def test_grade_formula():
    s = stats("The cat sat on the mat. It was hot.")
    assert (s["words"], s["sentences"], s["syllables"]) == (9, 2, 9)
    assert s["grade"] == round(0.39 * 9 / 2 + 11.8 * 9 / 9 - 15.59, 1)
    assert stats("62 acres, X-13.")["words"] == 1, "numbers and IDs are not words"


def reading() -> dict:
    texts = L.visible_text()
    prose = [t for t in texts if len(t.split()) >= 6]
    reasons = list(dc.reasons_for(dc.BASELINE).replace("", float("nan")).dropna())
    return {"all_labels": stats("\n".join(texts)), "labels_prose": stats("\n".join(prose)),
            "reasons": stats("\n".join(reasons)), "n_strings": len(texts), "n_prose": len(prose),
            "n_reasons": len(reasons)}


def test_reading_level_grade_8_or_below():
    r = reading()
    out = {"target_grade": TARGET_GRADE, "after": r}
    screen = ROOT / "reports" / "tables" / "step16_screen_text_stats.json"  # from src/screen_text_stats.py
    if screen.exists():
        s = json.loads(screen.read_text())
        out["screen_before"] = s["before"]["all_pages"]
        out["screen_after"] = s["after"]["all_pages"]
    RESULTS.write_text(json.dumps(out, indent=1))
    for k in ("all_labels", "labels_prose", "reasons"):
        assert r[k]["grade"] <= TARGET_GRADE, (k, r[k])


@pytest.mark.parametrize("name", ["INTRO_STEPS", "HOW_LIMITS", "HOW_RULES_MORE", "HOW_ISSUES"])
def test_each_help_block_reads_at_grade_8(name: str):
    block = getattr(L, name)
    text = "\n".join(t if isinstance(t, str) else " ".join(t) for t in block)
    assert grade(text.format(heat=80, loss=1.0)) <= TARGET_GRADE


def test_sentences_are_short():
    """Plain language: most sentences under 15 words, none over 22 (numbers count as words here)."""
    sentences = [s for t in L.visible_text() for s in re.split(r"(?<=[.!?])\s+", t) if len(s.split()) > 1]
    long = [s for s in sentences if len(s.split()) >= 15]
    assert len(long) <= len(sentences) // 10, long
    assert all(len(s.split()) <= 22 for s in sentences), [s for s in sentences if len(s.split()) > 22]


def test_no_dashes_as_punctuation():
    for t in L.visible_text(include_glossary=True):
        assert "—" not in t and "–" not in t and " - " not in t, t
