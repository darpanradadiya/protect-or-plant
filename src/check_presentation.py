"""Checks for the final presentation, the speaker script and the Q&A notes, in the style of check_report.py.

Run after build_presentation.py:  .venv/bin/python -I src/check_presentation.py
The default is the presenter deck (main and reference slides). Add --with-backup to check the full deck instead.

Checks:
1. No em dashes anywhere. En dashes only in the APA references (page ranges). No spaced hyphens as dashes.
2. Main slides: at most 35 words outside the title (list numbers not counted), body text 20 pt or more, Arial only,
   except on a results slide with a plain reading line (a shape named Explain, 18 pt or more): at most 45 words,
   a takeaway title (4 to 15 words, no topic labels) on every content slide, a slide number on every slide but the
   title slide, and a source line on every slide that shows data.
3. Structure: a title slide with Project Group 2, the four names in order, the course, the sponsor, the date and a
   QR code; an agenda slide that shows the four parts; a divider before each part ("Part 2 of 4"); the parts in
   order. No presenter names on the dividers, in the notes or in the script. The presenter deck has no Backup
   divider: only reference slides follow the main slides, and no note or script line points to a backup slide or
   to a slide number the deck does not have.
4. Voice: "we", never "I", "my" or "me", in the slides, notes, script and Q&A.
5. Notes on every main slide, starting with the target time and the running clock. Every sentence in the notes,
   the script and the Q&A has 14 words or fewer. The last slide of parts 1 to 3 ends with a transition.
6. Timing: 20:00 in four parts of 5:00, with a 3:00 demo. Each slide's speech at 130 words a minute, plus its
   timed [actions], is within 15 percent of its target.
7. Numbers: every number in the slides, notes, script and Q&A is a project output (the check_report registry), a
   cited fact the report allows, or a slide, step or time number. Key numbers are checked against check_report's
   computed claims, slide by slide.
8. Citations: every citation matches a report reference, and the reference slides hold exactly those references.
9. Layout: every shape inside the slide, no text box overlapping a figure or another text box, text that fits its
   box (estimated with Arial metrics), nothing in the source line or footer band, and figures at 150 dpi or more.

Writes reports/tables/step11_presentation_checks.json, step11_timing.csv and step11_slides.csv (the full deck:
the same names ending in _with_backup).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
from PIL import ImageFont  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.util import Emu  # noqa: E402

from src import build_presentation as bp  # noqa: E402
from src import check_report as cr  # noqa: E402
from src.common import PROCESSED  # noqa: E402

DECK, SCRIPT = bp.DECK, bp.SCRIPT
QA = ROOT / "presentation" / "qa_prep.md"
TAB = ROOT / "reports" / "tables"
WPM = bp.WPM
MAX_WORDS = 35
MAX_WORDS_EXPLAINED = 45      # a results slide with a plain reading line (shape "Explain")
EXPLAIN_PT = 18
TOL = 0.15                     # each slide's estimate within 15 percent of its target
SMALL_OK = {"Source", "Slide number", "QR caption", "Footer"}
NOT_BODY = {"Title", "Source", "Slide number", "QR caption", "Footer"}
BODY_BOTTOM = 6.5              # the source line starts here; the footer rule sits at 6.98
HEX_ID = re.compile(r"\b[A-Z]{1,2}-\d{1,2}\b")
FIRST_PERSON = re.compile(r"\b(I|I'm|I've|my|My|me|mine)\b")
MEMBERS = ["Darpan", "Radadiya", "Hyun Jin", "Jierong", "Kuan-Yu"]
FONT_FILES = {(False, False): "Arial.ttf", (True, False): "Arial Bold.ttf", (False, True): "Arial Italic.ttf",
              (True, True): "Arial Bold Italic.ttf"}
FONT_DIR = Path("/System/Library/Fonts/Supplemental")


def emu_in(v) -> float:
    return Emu(v).inches


def sentences(text: str) -> list[str]:
    out = []
    for line in text.split("\n"):
        if line.lstrip().startswith("#"):  # markdown headings are titles and questions, not sentences
            continue
        line = line.strip().lstrip("*|- ").strip()
        if line:
            out += cr.sentences([line])
    return out


def long_ones(text: str) -> list[dict]:
    bad = []
    for s in sentences(text):
        if s.startswith("Target time") or s.startswith("|"):
            continue
        n = len(cr.words(re.sub(cr.CIT, "", s)))
        if n > 14:
            bad.append({"words": n, "sentence": s})
    return bad


def first_person(text: str) -> list[str]:
    t = text.replace("Moran's I", "Moran's")
    return sorted({m.group(0) for m in FIRST_PERSON.finditer(t)})


# ---------------------------------------------------------------- reading the deck
def shape_texts(slide):
    for sh in slide.shapes:
        if sh.has_text_frame:
            yield sh, sh.text_frame.text, [r for p in sh.text_frame.paragraphs for r in p.runs]
        elif getattr(sh, "has_table", False) and sh.has_table:
            cells = [c for row in sh.table.rows for c in row.cells]
            yield sh, "\n".join(c.text_frame.text for c in cells), \
                [r for c in cells for p in c.text_frame.paragraphs for r in p.runs]


def notes_of(slide) -> str:
    return slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""


def kind_of(i: int, slide, title: str, n_main: int, divider: bool) -> str:
    names = {sh.name for sh in slide.shapes}
    if i == n_main and divider:
        return "divider"
    if i >= n_main:
        return "backup"
    if i == 0:
        return "title"
    if "Agenda" in names:
        return "agenda"
    if "Part label" in names:
        return "part"
    return "main"


# ---------------------------------------------------------------- text fit
_fonts: dict = {}


def text_width_in(text: str, size: float, bold: bool, italic: bool) -> float:
    key = (bold, italic)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(str(FONT_DIR / FONT_FILES[key]), 1000)
    return _fonts[key].getlength(text) / 1000 * size / 72


def para_lines(runs, width: float) -> int:
    """Greedy word wrap of one paragraph across its runs."""
    words = []
    for r in runs:
        size = r.font.size.pt if r.font.size else 18
        for w in re.findall(r"\S+\s*", r.text):
            words.append((w, size, bool(r.font.bold), bool(r.font.italic)))
    if not words:
        return 1
    lines, cur = 1, 0.0
    for w, size, b, i in words:
        ww = text_width_in(w, size, b, i)
        if cur and cur + text_width_in(w.rstrip(), size, b, i) > width:
            lines += 1
            cur = ww
        else:
            cur += ww
    return lines


def fit(sh) -> dict:
    tf = sh.text_frame
    width = emu_in(sh.width) - emu_in(tf.margin_left) - emu_in(tf.margin_right)
    height = emu_in(sh.height) - emu_in(tf.margin_top) - emu_in(tf.margin_bottom)
    need = 0.0
    for p in tf.paragraphs:
        pPr = p._p.pPr
        indent = emu_in(int(pPr.get("marL"))) if pPr is not None and pPr.get("marL") else 0.0
        size = max((r.font.size.pt for r in p.runs if r.font.size), default=18)
        n = para_lines(p.runs, width - indent)
        need += n * size * 1.2 / 72 + (p.space_after.pt / 72 if p.space_after else 0)
    return {"need_in": round(need, 2), "have_in": round(height, 2), "fits": need <= height + 0.05}


def overlap(a, b) -> bool:
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w > 0.02 and h > 0.02


def box(sh) -> tuple:
    x, y = emu_in(sh.left), emu_in(sh.top)
    return (x, y, x + emu_in(sh.width), y + emu_in(sh.height))


# ---------------------------------------------------------------- numbers and claims
def deck_values() -> dict[str, str]:
    prot = pd.read_csv(PROCESSED / "protect_list.csv")
    plant = pd.read_csv(PROCESSED / "plant_list.csv")
    sens = pd.read_csv(TAB / "tab_s4_sensitivity.csv").set_index("scenario").loc["plant heat cutoff 0.85"]
    demo = json.loads((TAB / "step9_demo.json").read_text(encoding="utf-8"))
    return {"Residents in listed hexagons": f"{prot['population'].sum() + plant['population'].sum():,.0f}",
            "Plant list at a hot cutoff of 0.85": str(int(sens["scenario_size"])),
            "Dropped at a hot cutoff of 0.85": str(int(sens["n_dropped"])),
            "Added at a hot cutoff of 0.85": str(int(sens["n_added"])),
            "Live demo rehearsal, plant list at 85": str(demo["rules_85"]["plant_hexagons"])}


# (slide, claim name in check_report.claims() or deck_values(), value as written on the slide or in its notes)
CLAIMS = [
    (7, "Hexagons, all", "682"), (7, "Hexagons in the analysis", "553"), (7, "Acres per full hexagon", "62"),
    (9, "Findings log rows", "59"), (9, "Left out: no heat", "37"),
    (10, "Hexagons in the analysis", "553"), (10, "Scenarios", "10"), (10, "Protect list size", "35"),
    (10, "Plant list size", "66"),
    (11, "Median canopy, analysis hexagons (%)", "24.7"),
    (12, "Final heat rank Moran's I", "0.917"), (12, "Final hot spots after FDR", "120"),
    (12, "Plant hexagons in final hot spots", "62"),
    (13, "Hexagons with residents, income chart", "482"), (13, "Median canopy, group 1, income chart (%)", "34.6"),
    (13, "Median canopy, group 5, income chart (%)", "21.2"), (13, "Median final heat rank, group 1", "0.24"),
    (13, "Median final heat rank, group 5", "0.66"), (13, "Group 5 on the plant list", "12"),
    (13, "Hexagons in group 5", "97"), (13, "Plant list heat cutoff", "0.80"),
    (15, "Leafy cutoff (%)", "31.5"), (15, "Low canopy cutoff (%)", "13"),
    (16, "Protect list size", "35"), (16, "Plant list size", "66"), (16, "Protect: Hyde Park", "17"),
    (16, "Protect: Mattapan", "8"), (16, "Protect: West Roxbury", "5"), (16, "Plant: South Boston", "12"),
    (16, "Plant: South Boston Waterfront", "12"), (16, "Plant: Charlestown", "9"), (16, "Plant: East Boston", "8"),
    (17, "Hexagons hot in 2019", "111"), (17, "Hot in 2019 and still hot", "78"), (17, "Plant Tier 1", "47"),
    (17, "Plant Tier 2", "16"), (17, "Plant Tier 3", "3"),
    (18, "Scenarios", "10"), (18, "Plant overlap, lowest", "0.75"), (18, "Plant overlap, highest", "0.88"),
    (18, "Plant core", "52"), (18, "Protect overlap, lowest", "0.54"), (18, "Protect overlap, highest", "0.81"),
    (18, "Loss cutoff 1.5: dropped", "16"), (18, "Protect core", "28"),
    (19, "Plant in priority zone (%)", "39"), (19, "All hexagons in priority zone (%)", "18"),
    (19, "Plant outside the zone", "40"), (19, "Group 5 on the plant list", "12"), (19, "Hexagons in group 5", "97"),
    (21, "Plant list size", "66"), (21, "Protect Tier B", "20"), (21, "Plant list at a hot cutoff of 0.85", "53"), (21, "Dropped at a hot cutoff of 0.85", "13"),
    (21, "Live demo rehearsal, plant list at 85", "53"),
    (23, "Plant Tier 1", "47"), (23, "Protect Tier A", "15"), (23, "Plant in priority zone", "26"),
]


def same(a: str, b: str) -> bool:
    try:
        return abs(float(a.replace(",", "")) - float(b.replace(",", ""))) < 1e-9
    except ValueError:
        return a == b


def number_scan(text: str, allowed: set[str]) -> list[dict]:
    t = HEX_ID.sub(" ", text)
    t = re.sub(r"\b\d+:\d\d\b", " ", t)  # times like 1:00
    t = re.sub(r"https?://\S+|\S+\.(?:app|com)\S*", " ", t)
    bad = []
    for m in re.finditer(r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?", t):
        tok = m.group(0).rstrip(",").lstrip("-")
        if tok not in allowed:
            bad.append({"number": tok, "context": re.sub(r"\s+", " ", t[max(0, m.start() - 50):m.end() + 30])})
    return bad


def clock_s(m: re.Match, k: int = 1) -> int:
    return int(m.group(k)) * 60 + int(m.group(k + 1))


# ---------------------------------------------------------------- main
def main() -> None:
    full = "--with-backup" in sys.argv[1:]
    deck, tag = (bp.DECK_FULL, "_with_backup") if full else (DECK, "")
    prs = Presentation(deck)
    slides = list(prs.slides)
    W, H = emu_in(prs.slide_width), emu_in(prs.slide_height)
    titles = [next((t for sh, t, _ in shape_texts(s) if sh.name == "Title"), "") for s in slides]
    refs_at = [i for i, t in enumerate(titles) if t.startswith("References")]
    divider = "Backup" in titles
    n_main = titles.index("Backup") if divider else refs_at[0]  # main slides end at the divider or the references
    kinds = [kind_of(i, s, titles[i], n_main, divider) for i, s in enumerate(slides)]
    res: dict = {"deck": deck.name, "slides": len(slides), "main_slides": n_main, "divider": divider,
                 "backup_slides": len(slides) - n_main - divider, "reference_slides": len(refs_at),
                 "per_slide": [], "failures": []}
    fail = res["failures"].append
    if full and not divider:
        fail("the full deck has no Backup divider")
    if not full and (divider or any(i not in refs_at for i in range(n_main, len(slides)))):
        fail("the presenter deck holds backup slides other than the references")

    claims = {c["claim"]: c["output"] for c in cr.claims()}
    claims.update(deck_values())
    registry = cr.registry() | {v for vs in cr.ALLOWED.values() for v in vs}
    registry |= {str(i) for i in range(0, len(slides) + 1)} | set(claims.values())
    deck_allowed = {"20": "talk length in minutes; demo fallback: wait no more than 20 seconds",
                    "10": "open the app 10 minutes early", "130": "words a minute the notes are written for",
                    "12": "number of Q&A"}
    registry |= set(deck_allowed)
    refs = bp.report_references()
    script = SCRIPT.read_text(encoding="utf-8")
    qa = QA.read_text(encoding="utf-8") if QA.exists() else ""
    timing = []
    all_text = []
    clock_t = 0

    for i, s in enumerate(slides):
        n = i + 1
        kind = kinds[i]
        main = i < n_main
        texts = list(shape_texts(s))
        notes = notes_of(s)
        body = [(sh, t, runs) for sh, t, runs in texts if sh.name not in NOT_BODY]
        body_words = sum(len(cr.words(re.sub(r"(?m)^\s*(\d+\.|\u2022)\s+", "", t))) for _, t, _ in body)  # no list marks
        info = {"slide": n, "kind": kind, "title": titles[i], "body_words": body_words}
        slide_text = "\n".join(t for _, t, _ in texts)
        if i not in refs_at:
            all_text.append((n, slide_text + "\n" + notes))

        # 1 dashes
        for where, t in [("slide", slide_text), ("notes", notes)]:
            if "—" in t:
                fail(f"slide {n}: em dash in {where}")
            if "–" in t and i not in refs_at:
                fail(f"slide {n}: en dash in {where}")
            if re.search(r"\s--?\s", t):
                fail(f"slide {n}: spaced hyphen used as a dash in {where}")
        # 4 voice
        if i not in refs_at:
            for where, t in [("slide", slide_text), ("notes", notes)]:
                if first_person(t):
                    fail(f"slide {n}: first person {first_person(t)} in {where}")
        # 3 no presenter names outside the title slide
        if kind != "title":
            for who in MEMBERS:
                if who in slide_text or who in notes:
                    fail(f"slide {n}: names {who!r}")
        # 2 fonts and sizes
        for sh, t, runs in texts:
            for r in runs:
                if not r.text.strip():
                    continue
                if r.font.name != bp.FONT:
                    fail(f"slide {n}: font {r.font.name} in {sh.name}")
                size = r.font.size.pt if r.font.size else 18
                low = 12 if sh.name in SMALL_OK else (EXPLAIN_PT if sh.name == "Explain" else (bp.BODY if main else 14))
                if size < low:
                    fail(f"slide {n}: {size:g} pt text in {sh.name} ({r.text[:30]!r})")
        # slide number
        num = [t for sh, t, _ in texts if sh.name == "Slide number"]
        if num != ([] if kind == "title" else [str(n)]):
            fail(f"slide {n}: slide number {num}")
        source = next((t for sh, t, _ in texts if sh.name == "Source"), "")
        info["source"] = source
        content = kind == "main" and not titles[i].startswith(("Live demo", "Thank you"))
        explained = any(sh.name == "Explain" for sh in s.shapes)
        info["explain_line"] = explained
        if main:
            cap = MAX_WORDS_EXPLAINED if explained else MAX_WORDS
            if body_words > cap:
                fail(f"slide {n}: {body_words} words outside the title (at most {cap})")
            tw = len(cr.words(titles[i]))
            if (content or kind == "agenda") and not (4 <= tw <= 15):
                fail(f"slide {n}: title has {tw} words")
            if titles[i].endswith(":"):
                fail(f"slide {n}: title ends with a colon")
            if content and not source:
                fail(f"slide {n}: no source line")
            # 5 notes and 6 timing
            head = "\n".join(notes.split("\n")[:2])
            m = re.search(r"Target time: (\d+):(\d\d)\. Starts at (\d+):(\d\d)\.", head)
            if not m:
                fail(f"slide {n}: notes do not start with the target time and start time")
                target, start = 0, -1
            else:
                target, start = clock_s(m, 1), clock_s(m, 3)
            if start != clock_t:
                fail(f"slide {n}: notes say it starts at {bp.clock(max(start, 0))}, the clock says {bp.clock(clock_t)}")
            body_notes = notes.split(m.group(0), 1)[1] if m else notes
            words = bp.spoken_words(body_notes)
            acts = bp.action_seconds(body_notes)
            est = round(words / WPM * 60) + acts
            timing.append({"slide": n, "part": None, "kind": kind, "title": titles[i], "start_s": start,
                           "target_s": target, "spoken_words": words, "action_s": acts, "estimated_s": est})
            if target and not ((1 - TOL) * target <= est <= (1 + TOL) * target):
                fail(f"slide {n}: notes take about {est} s for a {target} s target")
            for b in long_ones(notes):
                fail(f"slide {n} notes: {b['words']}-word sentence: {b['sentence']}")
            clock_t += target
        # 9 layout
        boxes = []
        for sh in s.shapes:
            b = box(sh)
            if b[0] < -0.01 or b[1] < -0.01 or b[2] > W + 0.01 or b[3] > H + 0.01:
                fail(f"slide {n}: {sh.name} outside the slide {tuple(round(v, 2) for v in b)}")
            if sh.shape_type == 13:  # picture
                px = sh.image.size[0]
                dpi = px / emu_in(sh.width)
                if dpi < 150:
                    fail(f"slide {n}: {sh.name} at {dpi:.0f} dpi")
                if b[3] > BODY_BOTTOM + 0.01:
                    fail(f"slide {n}: {sh.name} runs into the source line ({b[3]:.2f} in)")
                boxes.append(("picture", sh.name, b))
            elif sh.has_text_frame and sh.text_frame.text.strip() and not sh.name.startswith("Card background"):
                f = fit(sh)
                if not f["fits"]:
                    fail(f"slide {n}: text may overflow {sh.name} (needs {f['need_in']} in, has {f['have_in']} in)")
                if sh.name not in NOT_BODY and b[3] > BODY_BOTTOM + 0.01 and kind not in ("title", "part", "divider"):
                    fail(f"slide {n}: {sh.name} runs into the source line ({b[3]:.2f} in)")
                boxes.append(("text", sh.name, b))
            elif getattr(sh, "has_table", False) and sh.has_table:
                rows_h = 0.0
                for row in sh.table.rows:
                    need = max(para_lines([r for p in c.text_frame.paragraphs for r in p.runs],
                                          emu_in(sh.table.columns[j].width) - 0.16) for j, c in enumerate(row.cells))
                    size = max((r.font.size.pt for c in row.cells for p in c.text_frame.paragraphs for r in p.runs),
                               default=18)
                    rows_h += max(emu_in(row.height), need * size * 1.2 / 72 + 0.06)
                if b[1] + rows_h > BODY_BOTTOM + 0.01:
                    fail(f"slide {n}: table grows to {b[1] + rows_h:.2f} in, into the source line")
                boxes.append(("text", sh.name, (b[0], b[1], b[2], b[1] + rows_h)))
        for a in range(len(boxes)):
            for c in range(a + 1, len(boxes)):
                (ka, na, ba), (kc, nc, bc) = boxes[a], boxes[c]
                if (ka, kc) == ("picture", "picture"):
                    continue
                if overlap(ba, bc):
                    fail(f"slide {n}: {na} overlaps {nc}")
        res["per_slide"].append(info)

    # 3 structure
    title_text = "\n".join(t for _, t, _ in shape_texts(slides[0]))
    for want in [bp.GROUP, bp.NAMES, "ALY6980 Capstone", "Sponsor: Prof. Roy Wada", "December 2026"]:
        if want not in title_text:
            fail(f"title slide: {want!r} missing")
    if not any(sh.shape_type == 13 and sh.name.startswith("QR code") for sh in slides[0].shapes):
        fail("title slide: no QR code")
    if kinds[1] != "agenda":
        fail("slide 2 is not the agenda")
    else:
        agenda = "\n".join(t for _, t, _ in shape_texts(slides[1]))
        for p, (name, _, _) in enumerate(bp.PARTS, start=1):
            if f"\n{name}\n" not in f"\n{agenda}\n" or f"\n{p}\n" not in f"\n{agenda}\n":
                fail(f"agenda: part {p} {name!r} missing")
    parts_at = [i for i, k in enumerate(kinds) if k == "part"]
    res["parts"] = []
    if len(parts_at) != 4:
        fail(f"{len(parts_at)} part dividers, not 4")
    for p, i in enumerate(parts_at, start=1):
        label = next((t for sh, t, _ in shape_texts(slides[i]) if sh.name == "Part label" and t.startswith("PART")), "")
        if label != f"PART {p} OF 4" or titles[i] != bp.PARTS[p - 1][0]:
            fail(f"slide {i + 1}: divider reads {label!r} {titles[i]!r}, not part {p}")
    # parts: slide ranges, start times and lengths
    bounds = [0] + parts_at[1:] + [n_main]
    for p in range(1, 5):
        rows = [t for t in timing if bounds[p - 1] < t["slide"] <= bounds[p]]
        for t in rows:
            t["part"] = p
        secs = sum(t["target_s"] for t in rows)
        start = rows[0]["start_s"] if rows else -1
        res["parts"].append({"part": p, "name": bp.PARTS[p - 1][0], "slides": f"{rows[0]['slide']} to {rows[-1]['slide']}",
                             "starts": bp.clock(max(start, 0)), "target_s": secs,
                             "spoken_words": sum(t["spoken_words"] for t in rows),
                             "action_s": sum(t["action_s"] for t in rows),
                             "estimated_s": sum(t["estimated_s"] for t in rows)})
        if secs != bp.PART_SECONDS:
            fail(f"part {p} adds up to {bp.clock(secs)}, not 5:00")
        if start != (p - 1) * bp.PART_SECONDS:
            fail(f"part {p} starts at {bp.clock(max(start, 0))}")
        first = notes_of(slides[rows[0]["slide"] - 1])
        if not first.startswith(f"Part {p} starts at {bp.clock((p - 1) * bp.PART_SECONDS)}: "):
            fail(f"part {p}: its first slide does not say when the part starts")
        if p < 4:
            last = notes_of(slides[rows[-1]["slide"] - 1]).rstrip().split("\n")
            if len(last) < 2 or last[-2] != "[Transition]" or not last[-1].startswith("Next") \
                    or f"Part {p + 1}" not in last[-1]:
                fail(f"part {p}: no transition into part {p + 1} at the end of slide {rows[-1]['slide']}")

    # 6 total time
    total = sum(t["target_s"] for t in timing)
    demo = next((t for t in timing if t["title"].startswith("Live demo")), {})
    res["timing"] = {"total_target_s": total, "total_target": bp.clock(total), "demo_target_s": demo.get("target_s"),
                     "estimated_s": sum(t["estimated_s"] for t in timing),
                     "spoken_words": sum(t["spoken_words"] for t in timing),
                     "action_s": sum(t["action_s"] for t in timing), "wpm": WPM}
    if total != 4 * bp.PART_SECONDS:
        fail(f"main slides add up to {bp.clock(total)}, not 20:00")
    if demo.get("target_s") != 180:
        fail("the demo slide is not 3:00")
    if n_main != 24:
        fail(f"{n_main} main slides, not 24")

    # 3b slide pointers: every "slide N" or "slides N to M" in the notes and the script names a slide of this deck,
    # and with no backup slides nothing points to one
    pointers = [(f"slide {i + 1} notes", notes_of(s)) for i, s in enumerate(slides)] + [("speaker_script.md", script)]
    for where, t in pointers:
        t = re.sub(r"(?m)^#+ Slide \d+:.*$|^\|.*$", "", t)  # script headings and timing tables come from the deck
        for m in re.finditer(r"\bslides? (\d+)(?:(?: to | and |-)(\d+))?", t, flags=re.I):
            for v in filter(None, m.groups()):
                if not 1 <= int(v) <= len(slides):
                    fail(f"{where}: points to slide {v}, but the deck has {len(slides)} slides")
        if not divider and re.search(r"\bbackup\b", t, flags=re.I):
            fail(f"{where}: mentions backup slides, but the presenter deck has none")

    # 5 script and Q&A
    for name, t in [("speaker_script.md", script), ("qa_prep.md", qa)]:
        if not t:
            fail(f"{name} missing")
            continue
        if "—" in t or "–" in t:
            fail(f"{name}: em or en dash")
        for b in long_ones(re.sub(r"^\|.*$", "", t, flags=re.M)):
            fail(f"{name}: {b['words']}-word sentence: {b['sentence']}")
        if first_person(t):
            fail(f"{name}: first person {first_person(t)}")
        for who in MEMBERS:
            if who in t:
                fail(f"{name}: names {who!r}")
        all_text.append((name, re.sub(r"^\|.*$", "", t, flags=re.M)))  # tables are built from the deck itself
    if not script.lstrip("# ").split("\n", 3)[2].startswith("**Open the live app 10 minutes before"):
        fail("speaker_script.md does not start with the reminder to open the app early")
    for p, (name, _, _) in enumerate(bp.PARTS, start=1):
        if f"## Part {p}: {name}" not in script:
            fail(f"speaker_script.md: no heading for part {p}")
    if qa:
        res["qa_questions"] = len(re.findall(r"^## ", qa, flags=re.M))
        if res["qa_questions"] != 12:
            fail(f"qa_prep.md has {res['qa_questions']} questions, not 12")

    # 7 numbers and claims
    unmatched = []
    for where, t in all_text:
        for u in number_scan(t, registry):
            unmatched.append({"where": where, **u})
    res["number_scan"] = {"unmatched": unmatched, "deck_allowed": deck_allowed}
    for u in unmatched:
        fail(f"{u['where']}: number {u['number']} is not a project output ({u['context']})")
    checked = []
    for n, name, written in CLAIMS:
        out = claims.get(name)
        text_n = next(t for w, t in all_text if w == n)
        ok = out is not None and same(written, out) and re.search(rf"(?<![\d.]){re.escape(written)}(?![\d])", text_n)
        checked.append({"slide": n, "claim": name, "written": written, "output": out, "match": bool(ok)})
        if not ok:
            fail(f"slide {n}: claim {name!r} written {written}, output {out}")
    res["claims"] = {"checked": len(checked), "mismatches": [c for c in checked if not c["match"]]}
    plant = pd.read_csv(PROCESSED / "plant_list.csv").set_index("hex_id")
    prot = pd.read_csv(PROCESSED / "protect_list.csv").set_index("hex_id")
    ids = {"X-13": plant.loc["X-13", "order"] == 1, "P-28": prot.loc["P-28", "order"] == 1,
           **{h: bool(plant.loc[h, "field_check"]) for h in ["AA-10", "Y-9", "Y-10"]}}
    res["hexagon_ids"] = {k: bool(v) for k, v in ids.items()}
    for k, v in ids.items():
        if not v:
            fail(f"hexagon {k} is not what the slides say")

    # 8 citations
    found = []
    for where, t in all_text + [(n + 1, next(tt for sh, tt, _ in shape_texts(s) if sh.name == "Source"))
                                for n, s in enumerate(slides) if any(sh.name == "Source" for sh in s.shapes)]:
        for m in bp.CITE.finditer(t):
            author = re.sub(r" et al\.$| and .*$| & .*$", "", m.group(1)).strip()
            hits = [k for k in refs if k[1] == m.group(2) and k[0].startswith(author)]
            found.append({"where": where, "citation": m.group(0), "references": len(hits)})
            if len(hits) != 1:
                fail(f"{where}: citation {m.group(0)!r} matches {len(hits)} report references")
    cited = {k for t in [x["citation"] for x in found] for k in bp.cited_keys([t], refs)}
    on_slides = "\n".join(next(t for sh, t, _ in shape_texts(slides[i]) if sh.name == "References") for i in refs_at)
    listed = {k for k, runs in refs.items() if "".join(t for t, _ in runs) in on_slides}
    res["citations"] = {"cited": sorted(f"{a} ({y})" for a, y in cited), "listed": len(listed),
                        "cited_not_listed": sorted(f"{a} ({y})" for a, y in cited - listed),
                        "listed_not_cited": sorted(f"{a} ({y})" for a, y in listed - cited)}
    if cited != listed:
        fail(f"reference slides do not match the citations: {res['citations']}")

    pd.DataFrame(timing).to_csv(TAB / f"step11_timing{tag}.csv", index=False)
    pd.DataFrame(res["per_slide"]).to_csv(TAB / f"step11_slides{tag}.csv", index=False)
    res["passed"] = not res["failures"]
    (TAB / f"step11_presentation_checks{tag}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    tm = res["timing"]
    print(f"{deck.name}: {len(slides)} slides ({n_main} main, {res['backup_slides']} after them). Planned {tm['total_target']}: {tm['spoken_words']} spoken words at "
          f"{WPM} a minute plus {tm['action_s']} s of demo actions = {bp.clock(tm['estimated_s'])}.")
    for p in res["parts"]:
        print(f"  part {p['part']} {p['name']}: slides {p['slides']}, starts {p['starts']}, "
              f"target {bp.clock(p['target_s'])}, estimate {bp.clock(p['estimated_s'])}")
    print(f"claims: {len(checked)} checked, {len(res['claims']['mismatches'])} mismatches. Numbers unmatched: "
          f"{len(unmatched)}. Citations: {len(found)} found, {len(cited)} references.")
    print("main slide words:", {p["slide"]: p["body_words"] for p in res["per_slide"] if p["slide"] <= n_main})
    for f in res["failures"]:
        print("FAIL", f)
    print("PASS" if res["passed"] else f"{len(res['failures'])} failures")
    sys.exit(0 if res["passed"] else 1)


if __name__ == "__main__":
    main()
