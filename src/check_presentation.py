"""Checks for the final presentation, the speaker script and the Q&A notes, in the style of check_report.py.

Run after build_presentation.py:  .venv/bin/python -I src/check_presentation.py

Checks:
1. No em dashes anywhere. En dashes only in the APA references (page ranges). No spaced hyphens as dashes.
2. Main slides: at most about 30 words outside the title (fails above 35), body text 20 pt or more, Arial only,
   a takeaway title (4 to 15 words, no topic labels), a slide number, and a source line on every slide that shows
   data (all main slides but the title, demo and thank you slides).
3. Speaker notes on every main slide, starting with the target time. Every sentence in the notes, the script and
   the Q&A has 14 words or fewer.
4. Timing: main slide targets add up to 18:00, with a 3:00 demo. Notes run about 120 to 150 words a minute.
5. Numbers: every number in the slides, notes, script and Q&A is a project output (the check_report registry), a
   cited fact the report allows, or a slide, step or time number. Key numbers are checked against check_report's
   computed claims, slide by slide.
6. Citations: every citation matches a report reference, and the reference slides hold exactly those references.
7. Layout: every shape inside the slide, no text box overlapping a figure or another text box, text that fits its
   box (estimated with Arial metrics), and figures at 150 dpi or more.

Writes reports/tables/step9_presentation_checks.json, step9_timing.csv and step9_slides.csv.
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
WPM = 135                      # speaking rate used for the time estimate
MAX_WORDS, GOAL_WORDS = 35, 30
SMALL_OK = {"Source", "Slide number", "QR caption"}
NOT_BODY = {"Title", "Source", "Slide number", "QR caption"}
NO_SOURCE_NEEDED = {1, 16, 19}  # title, live demo, thank you
HEX_ID = re.compile(r"\b[A-Z]{1,2}-\d{1,2}\b")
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
    (5, "Hexagons, all", "682"), (5, "Hexagons in the analysis", "553"), (5, "Acres per full hexagon", "62"),
    (6, "Findings log rows", "59"), (6, "Left out: no heat", "37"),
    (7, "Hexagons in the analysis", "553"), (7, "Scenarios", "10"), (7, "Protect list size", "35"),
    (7, "Plant list size", "66"),
    (8, "Median canopy, analysis hexagons (%)", "24.7"),
    (9, "Final heat rank Moran's I", "0.917"), (9, "Final hot spots after FDR", "120"),
    (9, "Plant hexagons in final hot spots", "62"),
    (10, "Hexagons with residents, income chart", "482"), (10, "Median canopy, group 1, income chart (%)", "34.6"),
    (10, "Median canopy, group 5, income chart (%)", "21.2"), (10, "Median final heat rank, group 1", "0.24"),
    (10, "Median final heat rank, group 5", "0.66"), (10, "Group 5 on the plant list", "12"),
    (10, "Hexagons in group 5", "97"), (10, "Plant list heat cutoff", "0.80"),
    (11, "Leafy cutoff (%)", "31.5"), (11, "Low canopy cutoff (%)", "13"),
    (12, "Protect list size", "35"), (12, "Plant list size", "66"), (12, "Protect: Hyde Park", "17"),
    (12, "Protect: Mattapan", "8"), (12, "Protect: West Roxbury", "5"), (12, "Plant: South Boston", "12"),
    (12, "Plant: South Boston Waterfront", "12"), (12, "Plant: Charlestown", "9"), (12, "Plant: East Boston", "8"),
    (12, "P-28 loss (points)", "3.0"), (12, "P-28 loss (acres)", "1.9"), (12, "X-13 hotter than (%)", "99"),
    (12, "X-13 cover 2024 (%)", "2.9"),
    (13, "Hexagons hot in 2019", "111"), (13, "Hot in 2019 and still hot", "78"), (13, "Plant Tier 1", "47"),
    (13, "Plant Tier 2", "16"), (13, "Plant Tier 3", "3"),
    (14, "Scenarios", "10"), (14, "Plant overlap, lowest", "0.75"), (14, "Plant overlap, highest", "0.88"),
    (14, "Plant core", "52"), (14, "Protect overlap, lowest", "0.54"), (14, "Protect overlap, highest", "0.81"),
    (14, "Loss cutoff 1.5: dropped", "16"), (14, "Protect core", "28"),
    (15, "Plant in priority zone (%)", "39"), (15, "All hexagons in priority zone (%)", "18"),
    (15, "Plant outside the zone", "40"), (15, "Group 5 on the plant list", "12"), (15, "Hexagons in group 5", "97"),
    (16, "Hexagons in the analysis", "553"), (16, "Residents in listed hexagons", "89,021"),
    (16, "Plant list at a hot cutoff of 0.85", "53"), (16, "Dropped at a hot cutoff of 0.85", "13"),
    (16, "Live demo rehearsal, plant list at 85", "53"),
    (18, "Plant Tier 1", "47"), (18, "Protect Tier A", "15"), (18, "Plant in priority zone", "26"),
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


# ---------------------------------------------------------------- main
def main() -> None:
    prs = Presentation(DECK)
    slides = list(prs.slides)
    W, H = emu_in(prs.slide_width), emu_in(prs.slide_height)
    titles = [next((t for sh, t, _ in shape_texts(s) if sh.name == "Title"), "") for s in slides]
    divider = next(i for i, t in enumerate(titles) if t == "Backup")
    n_main = divider
    refs_at = [i for i, t in enumerate(titles) if t.startswith("References")]
    res: dict = {"slides": len(slides), "main_slides": n_main, "backup_slides": len(slides) - n_main - 1,
                 "per_slide": [], "failures": []}
    fail = res["failures"].append

    claims = {c["claim"]: c["output"] for c in cr.claims()}
    claims.update(deck_values())
    registry = cr.registry() | {v for vs in cr.ALLOWED.values() for v in vs}
    registry |= {str(i) for i in range(0, len(slides) + 1)} | set(claims.values())
    deck_allowed = {"20": "demo fallback: wait no more than 20 seconds", "10": "open the app 10 minutes early",
                    "18": "planned minutes", "15": "the slide where the equity point returns", "12": "number of Q&A"}
    registry |= set(deck_allowed)
    refs = bp.report_references()
    script = SCRIPT.read_text(encoding="utf-8")
    qa = QA.read_text(encoding="utf-8") if QA.exists() else ""
    timing = []
    all_text = []

    for i, s in enumerate(slides):
        n = i + 1
        kind = "main" if i < n_main else ("divider" if i == divider else "backup")
        texts = list(shape_texts(s))
        notes = notes_of(s)
        body = [(sh, t, runs) for sh, t, runs in texts if sh.name not in NOT_BODY]
        body_words = sum(len(cr.words(re.sub(r"(?m)^\s*\d+\.\s+", "", t))) for _, t, _ in body)  # no list marks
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
        # 2 fonts and sizes
        for sh, t, runs in texts:
            for r in runs:
                if not r.text.strip():
                    continue
                if r.font.name != bp.FONT:
                    fail(f"slide {n}: font {r.font.name} in {sh.name}")
                size = r.font.size.pt if r.font.size else 18
                low = 12 if sh.name in SMALL_OK else (bp.BODY if kind == "main" else 14)
                if size < low:
                    fail(f"slide {n}: {size:g} pt text in {sh.name} ({r.text[:30]!r})")
        # slide number
        num = [t for sh, t, _ in texts if sh.name == "Slide number"]
        if num != [str(n)]:
            fail(f"slide {n}: slide number {num}")
        source = next((t for sh, t, _ in texts if sh.name == "Source"), "")
        info["source"] = source
        if kind == "main":
            if body_words > MAX_WORDS:
                fail(f"slide {n}: {body_words} words outside the title (about {GOAL_WORDS} is the goal)")
            tw = len(cr.words(titles[i]))
            if n not in NO_SOURCE_NEEDED and not (4 <= tw <= 15):
                fail(f"slide {n}: title has {tw} words")
            if titles[i].endswith(":"):
                fail(f"slide {n}: title ends with a colon")
            if n not in NO_SOURCE_NEEDED and not source:
                fail(f"slide {n}: no source line")
            # 3 notes and 4 timing
            m = re.match(r"Target time: (\d+):(\d\d)\n", notes)
            if not m:
                fail(f"slide {n}: notes do not start with a target time")
                target = 0
            else:
                target = int(m.group(1)) * 60 + int(m.group(2))
            words = len(cr.words(notes.split("\n", 1)[1] if m else notes))
            est = round(words / WPM * 60)
            timing.append({"slide": n, "title": titles[i], "target_s": target, "note_words": words,
                           "estimated_s": est, "words_per_target_minute": round(words / target * 60) if target else 0})
            if n != 16 and target and not (0.75 * target <= est <= 1.3 * target):
                fail(f"slide {n}: notes take about {est} s for a {target} s target")
            for b in long_ones(notes):
                fail(f"slide {n} notes: {b['words']}-word sentence: {b['sentence']}")
        # 7 layout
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
                boxes.append(("picture", sh.name, b))
            elif sh.has_text_frame and sh.text_frame.text.strip() and not sh.name.startswith("Card background"):
                f = fit(sh)
                if not f["fits"]:
                    fail(f"slide {n}: text may overflow {sh.name} (needs {f['need_in']} in, has {f['have_in']} in)")
                boxes.append(("text", sh.name, b))
            elif getattr(sh, "has_table", False) and sh.has_table:
                rows_h = 0.0
                for row in sh.table.rows:
                    need = max(para_lines([r for p in c.text_frame.paragraphs for r in p.runs],
                                          emu_in(sh.table.columns[j].width) - 0.16) for j, c in enumerate(row.cells))
                    size = max((r.font.size.pt for c in row.cells for p in c.text_frame.paragraphs for r in p.runs),
                               default=18)
                    rows_h += max(emu_in(row.height), need * size * 1.2 / 72 + 0.06)
                if b[1] + rows_h > 6.95:
                    fail(f"slide {n}: table grows to {b[1] + rows_h:.2f} in, into the footer")
                boxes.append(("text", sh.name, (b[0], b[1], b[2], b[1] + rows_h)))
        for a in range(len(boxes)):
            for c in range(a + 1, len(boxes)):
                (ka, na, ba), (kc, nc, bc) = boxes[a], boxes[c]
                if (ka, kc) == ("picture", "picture"):
                    continue
                if overlap(ba, bc):
                    fail(f"slide {n}: {na} overlaps {nc}")
        res["per_slide"].append(info)

    # 4 total time
    total = sum(t["target_s"] for t in timing)
    demo = next((t for t in timing if t["slide"] == 16), {})
    res["timing"] = {"total_target_s": total, "total_target": bp.clock(total), "demo_target_s": demo.get("target_s"),
                     "estimated_speaking_s": sum(t["estimated_s"] for t in timing), "wpm": WPM}
    if total != 18 * 60:
        fail(f"main slides add up to {bp.clock(total)}, not 18:00")
    if demo.get("target_s") != 180:
        fail("the demo slide is not 3:00")
    if n_main != 19:
        fail(f"{n_main} main slides, not 19")

    # 3 script and Q&A
    for name, t in [("speaker_script.md", script), ("qa_prep.md", qa)]:
        if not t:
            fail(f"{name} missing")
            continue
        if "—" in t or "–" in t:
            fail(f"{name}: em or en dash")
        for b in long_ones(re.sub(r"^\|.*$", "", t, flags=re.M)):
            fail(f"{name}: {b['words']}-word sentence: {b['sentence']}")
        all_text.append((name, t))
    if not script.lstrip("# ").split("\n", 3)[2].startswith("**Open the live app 10 minutes before"):
        fail("speaker_script.md does not start with the reminder to open the app early")
    if qa:
        res["qa_questions"] = len(re.findall(r"^## ", qa, flags=re.M))
        if res["qa_questions"] != 12:
            fail(f"qa_prep.md has {res['qa_questions']} questions, not 12")

    # 5 numbers and claims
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

    # 6 citations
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

    pd.DataFrame(timing).to_csv(TAB / "step9_timing.csv", index=False)
    pd.DataFrame(res["per_slide"]).to_csv(TAB / "step9_slides.csv", index=False)
    res["passed"] = not res["failures"]
    (TAB / "step9_presentation_checks.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"{len(slides)} slides ({n_main} main). Planned {res['timing']['total_target']}, notes estimate "
          f"{bp.clock(res['timing']['estimated_speaking_s'])} at {WPM} words a minute.")
    print(f"claims: {len(checked)} checked, {len(res['claims']['mismatches'])} mismatches. Numbers unmatched: "
          f"{len(unmatched)}. Citations: {len(found)} found, {len(cited)} references.")
    print("main slide words:", {p["slide"]: p["body_words"] for p in res["per_slide"] if p["kind"] == "main"})
    for f in res["failures"]:
        print("FAIL", f)
    print("PASS" if res["passed"] else f"{len(res['failures'])} failures")
    sys.exit(0 if res["passed"] else 1)


if __name__ == "__main__":
    main()
