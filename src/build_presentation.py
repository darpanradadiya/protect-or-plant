"""Build the final presentation (16:9 PowerPoint, Theme A) and the speaker script from one slide spec.

Run after slide_figures.py and tests/e2e/demo_shots.py:  .venv/bin/python -I src/build_presentation.py

Theme A (picked by the group on 2026-12-08, from src/theme_samples.py): white slides, dark gray text, Arial only,
an action title with a slim gray accent bar under it, and a thin footer. Body text is 20 pt or more on the main
slides. Green and red appear in design elements only for the protect and plant lists. Data figures keep the
plot_style palettes the report uses. Tiers carry text labels, never color alone.

The talk runs 20:00 in four parts of 5:00. Any group member can present any part, so the notes say "we" and name no
presenter. Each part opens with a divider ("Part 2 of 4") and ends with a one-sentence transition. Notes are written
for about 130 words a minute. Lines in [square brackets] are actions, not speech; a demo action ends with its time,
for example "(3 s)". check_presentation.py checks the numbers, words, sentence length, timing, citations and layout.

Writes:
- presentation/protect_or_plant_presentation.pptx   24 main slides, a Backup divider, then backup slides
- presentation/speaker_script.md                     the notes by part, with target times and a running clock
- presentation/figures/qr_app.png, qr_code.png       QR codes for the live app and the repository
"""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import qrcode  # noqa: E402
from lxml import etree  # noqa: E402
from PIL import Image  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN  # noqa: E402
from pptx.oxml.ns import qn  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

from src import plot_style as ps  # noqa: E402
from src.common import PROCESSED  # noqa: E402

OUT = ROOT / "presentation"
FIG = OUT / "figures"
DECK = OUT / "protect_or_plant_presentation.pptx"
SCRIPT = OUT / "speaker_script.md"
TEX = ROOT / "report" / "protect_or_plant_report.tex"
APP_URL = "https://protect-or-plant.streamlit.app"
REPO_URL = "https://github.com/darpanradadiya/protect-or-plant"
GROUP = "Project Group 2"
NAMES = "Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen"
WPM = 130                       # speaking rate the notes are written for

W, H = 13.333, 7.5
X0, X1 = 0.6, 12.733            # body margins (inches)
Y0, Y1 = 1.65, 6.5              # body top and bottom (the source line sits below 6.5, the footer below 6.98)
FONT = "Arial"
INK, MUTED, RULE, CARD = "222222", "6b6b6b", "d0d0d0", "f3f3f3"
ACCENT = ps.UI_ACCENT.lstrip("#")  # neutral gray, the dashboard accent
GREEN = ps.LIST_COLOR["protect_dark"].lstrip("#")
RED = ps.LIST_COLOR["plant_dark"].lstrip("#")
BODY = 20                       # minimum body size on the main slides (pt)
# The four parts: name, one line for the divider, one line for the agenda.
PARTS = [("The question", "Why heat and tree cover matter, and who will use the tool", "Why heat and trees matter"),
         ("Data and method", "How we checked the data, ranked heat and built two lists", "Data checks and six steps"),
         ("Results", "Two short lists, checked from space and tested for stability", "Two lists, checked and tested"),
         ("Demo and advice", "The live dashboard, the limits and where to start", "Live dashboard and advice")]
PART_SECONDS = 300
TIER_A = "lost at least 1 point in both periods"
TIER_B = "lost at least 1 point from 2019 to 2024, but not also from 2014 to 2019"


# ---------------------------------------------------------------- low level helpers
def rgb(hex_: str) -> RGBColor:
    return RGBColor.from_string(hex_.lstrip("#").upper())


def _run(p, text: str, size: float, bold=False, italic=False, color=INK) -> None:
    r = p.add_run()
    r.text = text
    f = r.font
    f.name, f.size, f.bold, f.italic = FONT, Pt(size), bold, italic
    f.color.rgb = rgb(color)


def _hang(p, indent: float) -> None:
    """Hanging indent with no automatic mark."""
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(Inches(indent))))
    pPr.set("indent", str(-int(Inches(indent))))
    etree.SubElement(pPr, qn("a:buNone"))


DOT_INDENT = 0.5  # a typed bullet and a tab: PowerPoint tabs to the indent, Quick Look to its 0.5 in default stop


def text(slide, name: str, x, y, w, h, paras, size=BODY, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, space=8, bullet=None, indent=0.35, line=1.0):
    """paras: list of paragraphs. A paragraph is a string, or a list of (text, {bold, italic, color, size}) runs.
    **bold** inside a string makes that part bold."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space)
        p.line_spacing = line
        if bullet == "hang":
            _hang(p, indent)
        elif bullet == "dot":
            _hang(p, DOT_INDENT)
        runs = para
        if isinstance(para, str):
            parts = re.split(r"(\*\*[^*]+\*\*)", para)
            runs = [(s[2:-2], {"bold": True}) if s.startswith("**") else (s, {}) for s in parts if s]
        if bullet == "num":  # plain text numbers: auto numbers render differently across apps
            runs = [(f"{i + 1}.  ", {"bold": True, "color": MUTED})] + list(runs)
        elif bullet == "dot":
            runs = [("\u2022\t", {"color": MUTED})] + list(runs)
        for t, st in runs:
            _run(p, t, st.get("size", size), st.get("bold", bold), st.get("italic", False), st.get("color", color))
    return tb


def rect(slide, name, x, y, w, h, fill=CARD, line=None):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.name = name
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fill)
    if line:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(1.25)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def picture(slide, path: Path, x, y, w, h, name="Figure", align="center"):
    """Fit an image inside the box, keeping its shape."""
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    px = x + (w - pw) / 2 if align == "center" else x
    py = y + (h - ph) / 2
    pic = slide.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))
    pic.name = f"{name}: {path.name}"
    return pic


def arrow(slide, x1, y1, x2, y2, color=MUTED):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.name = "Arrow"
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(2.25)
    ln = c.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn("a:tailEnd"))
    tail.set("type", "triangle")
    tail.set("w", "med")
    tail.set("h", "med")
    return c


def callout(slide, x, y, w, number: str, label: str, color=INK, size=44, h=1.45):
    """A big number with a plain label under it."""
    return text(slide, "Callout", x, y, w, h,
                [[(number, {"bold": True, "size": size, "color": color})], [(label, {"size": BODY})]], space=2)


def card(slide, x, y, w, h, heading, body, color=INK, size=24):
    rect(slide, "Card background", x, y, w, h)
    rect(slide, "Card bar", x, y, 0.12, h, fill=color)
    text(slide, "Card text", x + 0.35, y + 0.22, w - 0.6, h - 0.35,
         [[(heading, {"bold": True, "color": color, "size": size + 4})], body], size=size, space=10)


TABLE_SCALE = 0.97


def table(slide, x, y, w, col_w, header, rows, size=20, row_h=0.46, name="Table"):
    """header=None for a table with no header row."""
    if header is None:
        header, rows, plain = rows[0], rows[1:], True
    else:
        plain = False
    n_r, n_c = len(rows) + 1, len(header)
    # Quick Look draws tables about 3 percent wider than their columns, so shrink them to stay inside the margin.
    col_w = [cw * TABLE_SCALE for cw in col_w]
    w = sum(col_w)
    gf = slide.shapes.add_table(n_r, n_c, Inches(x), Inches(y), Inches(w), Inches(row_h * n_r))
    gf.name = name
    t = gf.table
    t.first_row = not plain  # a table with no header row gets no bold first row
    t.horz_banding = False
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i in range(n_r):
        t.rows[i].height = Inches(row_h)
        for j in range(n_c):
            cell = t.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb("e8e8e8" if i == 0 and not plain else "ffffff")
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            val = header[j] if i == 0 else rows[i - 1][j]
            _run(p, str(val), size, bold=(i == 0 and not plain) or (plain and j == 0))
    return gf


def tracker(slide, y: float, here: int | None, subs: list[str] | None = None) -> None:
    """The four parts as four gray segments. The current part is marked by weight, not color."""
    gap = 0.25
    seg = (X1 - X0 - gap * 3) / 4
    for i, (name, _, sub) in enumerate(PARTS, start=1):
        x = X0 + (i - 1) * (seg + gap)
        on = here is None or i == here
        rect(slide, "Part bar", x, y, seg, 0.1 if here == i else 0.05, fill=ACCENT if on else RULE)
        paras = [[(f"{i}  ", {"bold": True}), (name, {"bold": here == i or here is None})]]
        if subs:
            paras.append([(subs[i - 1], {"color": MUTED})])
        text(slide, "Part label" if here else "Agenda", x, y + 0.25, seg, 2.6 if subs else 0.9, paras,
             size=24 if subs else 20, color=INK if on else MUTED, space=10)


def agenda(slide) -> None:
    """The four parts in four columns: a gray bar, the part number, its name and one line on what it covers."""
    gap = 0.25
    seg = (X1 - X0 - gap * 3) / 4
    for i, (name, _, sub) in enumerate(PARTS, start=1):
        x = X0 + (i - 1) * (seg + gap)
        rect(slide, "Part bar", x, 2.2, seg, 0.07, fill=ACCENT)
        text(slide, "Agenda", x, 2.45, seg, 1.15, [str(i)], size=60, bold=True, color=ACCENT, space=0)
        text(slide, "Agenda", x, 3.65, seg, 1.05, [name], size=28, bold=True, space=0)
        text(slide, "Agenda", x, 4.8, seg, 1.2, [sub], size=22, color=MUTED, space=0)


# ---------------------------------------------------------------- slide frame
class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(W), Inches(H)
        self.meta: list[dict] = []

    def slide(self, title: str, *, kind="main", part=None, seconds=0, source=None, notes=""):
        """kind: title, main, agenda, part (a part divider), divider (the Backup divider) or backup."""
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        n = len(self.prs.slides)
        if kind in ("main", "agenda", "backup"):
            text(s, "Title", X0, 0.3, X1 - X0, 1.02, [title], size=30, bold=True, anchor=MSO_ANCHOR.BOTTOM, space=0)
            rect(s, "Title rule", X0, 1.42, X1 - X0, 0.015, fill=RULE)
            rect(s, "Title accent", X0, 1.39, 1.1, 0.07, fill=ACCENT)
            rect(s, "Footer rule", X0, 6.98, X1 - X0, 0.01, fill=RULE)
            text(s, "Footer", X0, 7.03, 8.0, 0.32, [f"Protect or Plant  |  {GROUP}"], size=12, color=MUTED,
                 space=0)
        elif kind in ("part", "divider"):
            rect(s, "Divider accent", X0, 1.55, 0.07, 2.6, fill=ACCENT)
            label = f"PART {part} OF {len(PARTS)}" if kind == "part" else "AFTER THE TALK"
            text(s, "Part label", 0.95, 1.55, X1 - 0.95, 0.5, [label], size=20, bold=True, color=MUTED, space=0)
            text(s, "Title", 0.95, 2.1, X1 - 0.95, 1.0, [title], size=48, bold=True, space=0)
            blurb = PARTS[part - 1][1] if kind == "part" else "Use these slides only to answer questions"
            text(s, "Blurb", 0.95, 3.15, X1 - 0.95, 0.9, [blurb], size=24, color=MUTED, space=0)
            if kind == "part":
                tracker(s, 5.45, part)
        if source:
            text(s, "Source", X0, 6.5, X1 - X0, 0.45, [source], size=12, color=MUTED, anchor=MSO_ANCHOR.BOTTOM,
                 space=0)
        if kind != "title":
            text(s, "Slide number", X1 - 1.0, 7.03, 1.0, 0.32, [str(n)], size=12, color=MUTED, align=PP_ALIGN.RIGHT,
                 space=0)
        self.meta.append({"n": n, "title": title, "kind": kind, "part": part, "seconds": seconds,
                          "source": source or "", "notes": notes.strip(), "slide": s})
        return s


def qr_png(url: str, name: str) -> Path:
    FIG.mkdir(parents=True, exist_ok=True)
    img = qrcode.make(url, box_size=16, border=2)
    path = FIG / name
    img.save(path)
    return path


def clock(sec: int) -> str:
    return f"{sec // 60}:{sec % 60:02d}"


# ---------------------------------------------------------------- speech and actions in the notes
ACTION = re.compile(r"\[[^\]]*\]")
ACTION_TIME = re.compile(r"\((\d+) s\)")


def spoken(notes: str) -> str:
    """The notes without the [actions]: the words a presenter says."""
    return ACTION.sub(" ", notes)


def action_seconds(notes: str) -> int:
    return sum(int(t) for a in ACTION.findall(notes) for t in ACTION_TIME.findall(a))


def spoken_words(notes: str) -> int:
    return len([w for w in spoken(notes).split() if re.search(r"[A-Za-z0-9]", w)])


# ---------------------------------------------------------------- references (exact copies from the report)
def report_references() -> dict[tuple[str, str], list[tuple[str, dict]]]:
    """APA references from the report, as runs (italic where the report uses \\textit). Key: (author, year)."""
    tex = TEX.read_text(encoding="utf-8")
    block = tex.split(r"\begin{apareferences}")[1].split(r"\end{apareferences}")[0]
    refs = {}
    for item in re.split(r"\n\\item ", "\n" + block.strip()):
        item = item.strip()
        if not item:
            continue
        s = item.replace(r"\&", "&").replace("--", "\u2013").replace(r"\allowbreak{}", "").replace(r"\_", "_")
        s = re.sub(r"\\url\{([^}]*)\}", r"\1", s)
        runs, pos = [], 0
        for m in re.finditer(r"\\textit\{([^}]*)\}", s):
            runs.append((s[pos:m.start()], {}))
            runs.append((m.group(1), {"italic": True}))
            pos = m.end()
        runs.append((s[pos:], {}))
        m = re.match(r"(.+?)\. \((\d{4}[a-z]?|n\.d\.)\)", s)
        refs[(m.group(1), m.group(2))] = [(t, st) for t, st in runs if t]
    return refs


CITE = re.compile(r"([A-Z][\w.]*(?:(?:,? |, )(?:[A-Z][\w.]*|of|and|et|al\.|&))*) \((\d{4}[a-z]?|n\.d\.)\)")


def cited_keys(texts: list[str], refs: dict) -> list[tuple[str, str]]:
    """Report references cited in the deck, in order of first use."""
    out = []
    for t in texts:
        for m in CITE.finditer(t):
            author = re.sub(r" et al\.$| and .*$| & .*$", "", m.group(1)).strip()
            hits = [k for k in refs if k[1] == m.group(2) and k[0].startswith(author)]
            if len(hits) == 1 and hits[0] not in out:
                out.append(hits[0])
    return out


# ---------------------------------------------------------------- data for the backup tables
def top10_tables():
    plant = pd.read_csv(PROCESSED / "plant_list.csv").sort_values("order").head(10)
    prot = pd.read_csv(PROCESSED / "protect_list.csv", dtype={"tier": str}).sort_values("order").head(10)
    p_rows = [[int(r.order), r.hex_id, r.neighborhood, f"{math.floor(100 * r.heat_rank)}%",
               f"{r.canopy_2024_pct:.1f}%", f"{r.population:,.0f}"] for r in plant.itertuples()]
    q_rows = [[int(r.order), r.hex_id, r.neighborhood, f"{r.canopy_2019_pct:.1f}%",
               f"{r.change_2019_2024_pts:.1f}", f"{r.acres_lost:.1f}"] for r in prot.itertuples()]
    return plant, prot, p_rows, q_rows


# ---------------------------------------------------------------- the deck
def build() -> Deck:
    d = Deck()
    qr_app, qr_code = qr_png(APP_URL, "qr_app.png"), qr_png(REPO_URL, "qr_code.png")
    canopy = "City of Boston Parks and Recreation (2026b)"
    heatwatch = "Museum of Science, Boston (2019)"

    # ============================================================ Part 1: The question (0:00 to 5:00)
    # 1. Title
    s = d.slide("Protect or Plant", kind="title", part=1, seconds=30, notes="""
Hello everyone. We are Project Group 2, and this is Protect or Plant. It is our ALY6980 capstone. Prof. Roy Wada acted as our sponsor. The project is a screening tool for Boston's tree canopy and summer heat. It tells city planners where to look first, and why. The QR code opens the live dashboard. You can follow along on your phone during the demo.""")
    text(s, "Title", X0, 1.8, 8.7, 1.0, ["Protect or Plant"], size=54, bold=True, anchor=MSO_ANCHOR.BOTTOM, space=0)
    text(s, "Subtitle", X0, 2.9, 8.7, 0.6, ["A screening tool for Boston's tree canopy and heat"], size=26,
         color=MUTED, space=0)
    rect(s, "Title accent", X0, 3.75, 1.6, 0.07, fill=ACCENT)
    text(s, "Authors", X0, 4.1, 8.6, 2.3, [
        [(GROUP, {"bold": True, "size": 24})], [(NAMES, {"size": 20})],
        [("ALY6980 Capstone, Fall 2026  |  Sponsor: Prof. Roy Wada", {"size": 20, "color": MUTED})],
        [("December 2026", {"size": 20, "color": MUTED})]], space=10)
    picture(s, qr_app, 9.45, 1.9, 3.2, 3.2, name="QR code")
    text(s, "QR caption", 9.3, 5.3, 3.5, 0.9, ["Scan for the live dashboard", "protect-or-plant.streamlit.app"],
         size=16, color=MUTED, align=PP_ALIGN.CENTER, space=2)

    # 2. Agenda
    s = d.slide("Four parts, about 5 minutes each, ending with a live demo", kind="agenda", part=1, seconds=20,
                notes="""
The talk has four parts of about 5 minutes each. Part 1 is the question and why it matters. Part 2 shows our data and method. Part 3 gives the results. Part 4 is a live demo and our advice. Questions come at the end.""")
    agenda(s)

    # 3. Part 1 divider
    d.slide(PARTS[0][0], kind="part", part=1, seconds=10, notes="""
Part 1 is the question. Why do heat and tree cover matter to Boston? And who will use this tool?""")

    # 4. Heat
    s = d.slide("Boston is getting hotter, and the heat is uneven", part=1, seconds=80,
                source="Sources: City of Boston (2022). Tree cooling: Alonzo et al. (2021).", notes="""
Boston summers are getting hotter. The city has averaged about 10 days over 90°F a year. The heat plan expects up to 46 such days by the 2070s. Both numbers come from the city's heat plan, City of Boston (2022). Heat is also uneven across the city. The plan names five focus neighborhoods that carry the most heat. They are Chinatown, Dorchester, East Boston, Mattapan and Roxbury.
Why does this matter for trees? Trees are one of the city's main tools against heat. Alonzo et al. (2021) measured tree cooling from cars in Washington, DC. Canopy cooled the air before dawn, in the afternoon and in the evening. The biggest effect came in the afternoon, about 1.8°C.
The heat plan works alongside the Urban Forest Plan to protect and plant trees. But the city cannot act everywhere at once. Crews, budgets and planting space are limited. So planners need to know where to look first. They also need a reason they can defend for each place. That is the gap our tool fills.""")
    rect(s, "Card background", X0, 1.8, 5.85, 2.3)
    callout(s, X0 + 0.35, 1.95, 5.3, "About 10 days", "over 90°F in a typical year", size=48, h=2.0)
    rect(s, "Card background", 6.88, 1.8, 5.85, 2.3)
    callout(s, 7.23, 1.95, 5.3, "Up to 46 days", "expected by the 2070s", size=48, h=2.0)
    text(s, "Body", X0, 4.45, X1 - X0, 2.0,
         ["Five focus neighborhoods carry the most heat:",
          "**Chinatown, Dorchester, East Boston, Mattapan and Roxbury**"], size=26, space=12)

    # 5. Two jobs
    s = d.slide("Two jobs: protect trees, and plant where cover is thin", part=1, seconds=70,
                source="Source: City of Boston Parks and Recreation (2026a).", notes="""
So the city has two different jobs. The first is to protect the trees it already has. From 2014 to 2019, Boston gained 909 acres of canopy. But it lost 920 acres in the same years. So planting alone does not grow cover. The next five years tell a similar story. From 2019 to 2024, public land gained over 150 acres. But private land, home to over a third of the trees, lost cover.
The second job is to plant where cover is thin and heat is high. That gives our business question, in two parts. Which hexagons should planners check first to protect or plant trees? And are those places still hot today, not just in July 2019?
A long list would not help a small crew. So the answer must be a short list, with a reason for each place. Each reason fits in one sentence that a planner can read.""")
    card(s, X0, 1.8, 5.85, 3.0, "Protect", "Which leafy places are losing trees?", color=GREEN, size=26)
    card(s, 6.88, 1.8, 5.85, 3.0, "Plant", "Which hot places have few trees, and are they still hot today?",
         color=RED, size=26)
    text(s, "Body", X0, 5.15, X1 - X0, 1.2, ["2014 to 2019: Boston gained 909 acres of canopy and lost 920."],
         size=24)

    # 6. Audiences
    s = d.slide("Each audience finds its answer on one dashboard page", part=1, seconds=40,
                source="Personas: Roux Institute (n.d.), Analytical LEAP framework.", notes="""
We planned for five audiences, using the Analytical LEAP framework. Each one finds its answer on one dashboard page. Senior leaders read the key numbers and the map on Explore. Urban forestry planners use both lists, the hexagon cards and the CSV downloads. Planners are the main users, because they plan the site visits. The city data team uses the About page for sources, dates and data issues. Analysts use the Rules lab, the code and the tests. City staff get a plain card for any hexagon.""")
    table(s, X0, 1.85, X1 - X0, [4.2, X1 - X0 - 4.2], None,
          [["Senior leaders", "Explore: key numbers, map"],
           ["Planners", "Explore: lists, cards, CSV files"],
           ["Data team", "About: sources, data issues"],
           ["Analysts", "Rules lab, code, tests"],
           ["City staff", "Selected hexagon card"]], size=24, row_h=0.8)

    # 7. Data
    s = d.slide("553 of 682 hexagons had data good enough to screen", part=1, seconds=50,
                source=f"Data: {canopy}; {heatwatch}; Earth Resources Observation and Science Center (2020); "
                       "Boston Maps (2017).", notes="""
The unit of analysis is the hexagon. Boston is split into 682 of them. A full hexagon is about 62 acres, or 25 hectares. The core data is the city's tree canopy package. It has tree cover for 2014, 2019 and 2024. It also carries air temperature from the July 2019 Heat Watch campaign. Volunteers drove sensors through the city at 6 am, 3 pm and 7 pm. We added Landsat satellite heat from the summers of 2024 and 2025. Income data and priority zones are context only. After cleaning, 553 hexagons are screened. The light gray ones on the map are left out.
[Transition]
Next, Part 2 shows how we checked this data and built the lists.""")
    picture(s, FIG / "slide_analysis_set.png", X0, Y0, 6.2, Y1 - Y0, align="left")
    text(s, "Body", 7.1, 1.8, 5.6, 0.9, ["A hexagon is a 62-acre tile."], size=26, bold=True)
    text(s, "Body list", 7.1, 2.75, 5.6, 3.6,
         ["Tree cover: 2014, 2019, 2024", "Air temperature: July 2019, three times of day",
          "Satellite heat: summers 2024 and 2025", "Income and priority zones: context only"],
         size=22, bullet="dot", space=14)

    # ============================================================ Part 2: Data and method (5:00 to 10:00)
    d.slide(PARTS[1][0], kind="part", part=2, seconds=10, notes="""
Part 2 is data and method. We show how we checked the data, ranked heat and built two lists.""")

    # 9. Data checks
    s = d.slide("We checked the data before trusting it", part=2, seconds=65,
                source="Source: project findings log, 59 issues, each with evidence and a fix.", notes="""
Before ranking anything, we checked the data. We logged 59 issues in a findings log, each with evidence and a fix. Five issues shaped the results most.
First, the data dictionary says acres, but the values are square feet. Read as square feet, Boston's land adds up to 30,840 acres. That matches the city's real land area. Second, the two fields labeled average heat are really 3 pm readings. Third, a heat value of zero means missing, not cool. In all, 37 hexagons read zero, mostly on the Harbor Islands. Fourth, Boston has two different heat maps from July 2019. We use the car campaign and never mix in the other model. Fifth, we left out Logan Airport, the Harbor Islands and tiny edge pieces. Each fix is logged, so others can check our choices.""")
    text(s, "Body list", X0, 1.8, X1 - X0, 4.6,
         ["**Area unit:** square feet, not acres", "**\u201cAverage\u201d heat fields:** 3 pm readings",
          "**Zero heat means missing:** 37 hexagons", "**Two July 2019 heat maps:** never mixed",
          "**Left out:** Logan Airport, Harbor Islands"], size=28, bullet="num", indent=0.5, space=22)

    # 10. Method
    s = d.slide("Six steps turn open city data into two short lists", part=2, seconds=65,
                source="Source: project code (src folder) and outputs. All cutoffs live in src/rules.py.", notes="""
The method has six steps. It ranks and flags places. It is not a prediction model. The heat values already come from a model built on land cover. Predicting them again from land cover would mostly copy that model.
Step 1 cleans and joins the data, and keeps 553 hexagons. Step 2 ranks air temperature at 6 am, 3 pm and 7 pm. We average the three ranks and rank that average again. Step 3 builds the two lists with plain rules. Step 4 checks the plant list against recent satellite heat. Step 5 changes one rule at a time to test the lists. Step 6 writes a one-sentence reason for every flag. The dashboard runs the same rule code, so its lists always match the report.""")
    steps = [("1. Clean and join", "553 of 682 kept"), ("2. Rank heat", "three times of day"),
             ("3. Build two lists", ""), ("4. Check heat now", "Landsat 2024, 2025"),
             ("5. Test the rules", "10 scenarios"), ("6. Write reasons", "")]
    bw, bh, gx, gy = 2.75, 1.6, 0.4, 0.8
    for i, (head, sub) in enumerate(steps):
        r, c = divmod(i, 3)
        if r == 1:
            c = 2 - c  # snake: 4 sits under 3
        x, y = X0 + c * (bw + gx), 1.95 + r * (bh + gy)
        rect(s, "Step box", x, y, bw, bh, fill="ffffff", line="9a9a9a")
        text(s, "Step text", x + 0.12, y + 0.14, bw - 0.24, bh - 0.2,
             [[(head, {"bold": True})]] + ([[(sub, {"color": MUTED})]] if sub else []), size=20,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, space=4)
    y_mid0, y_mid1 = 1.95 + bh / 2, 1.95 + bh + gy + bh / 2
    for c in (0, 1):
        arrow(s, X0 + c * (bw + gx) + bw + 0.05, y_mid0, X0 + (c + 1) * (bw + gx) - 0.05, y_mid0)
    xr = X0 + 2 * (bw + gx) + bw / 2
    arrow(s, xr, 1.95 + bh + 0.05, xr, 1.95 + bh + gy - 0.05)
    for c in (2, 1):
        arrow(s, X0 + c * (bw + gx) - 0.05, y_mid1, X0 + (c - 1) * (bw + gx) + bw + 0.05, y_mid1)
    ox = X0 + 3 * bw + 2 * gx + 0.35
    ow = X1 - ox
    card(s, ox, 1.95, ow, bh, "Protect", "35 hexagons", color=GREEN, size=20)
    card(s, ox, 1.95 + bh + gy, ow, bh, "Plant", "66 hexagons", color=RED, size=20)

    # 11. Canopy and heat maps
    s = d.slide("Tree cover and heat mirror each other across Boston", part=2, seconds=50,
                source=f"Data: {canopy}; {heatwatch}.", notes="""
On the left is tree cover in 2024. Darker green means more cover. The southwest is leafy, and the harbor edge and downtown are bare. Median cover is 24.7 percent across the 553 hexagons.
On the right is our final heat rank from July 2019. Darker red means hotter. A value of 80 means hotter than 80 percent of hexagons. The pattern is almost the reverse of tree cover. The hottest places sit near the harbor and downtown. The coolest are in the leafy southwest. So where trees are thin, heat tends to be high. This is what the two lists build on.""")
    for x, head, fig in [(X0, "Tree cover, 2024", "slide_canopy_map.png"),
                         (6.88, "Heat rank, July 2019", "slide_heat_map.png")]:
        text(s, "Caption", x, 1.6, 5.85, 0.5, [head], size=22, bold=True, align=PP_ALIGN.CENTER)
        picture(s, FIG / fig, x, 2.1, 5.85, Y1 - 2.1)

    # 12. Clusters
    s = d.slide("Heat clusters around the harbor", part=2, seconds=50,
                source=f"Data: {heatwatch}. Methods: Anselin (1995); Benjamini and Hochberg (1995).", notes="""
Heat is not scattered at random. It clusters. Moran's I measures how alike neighbors are. A value near 1 means neighbors are very alike. For our heat rank it is 0.917, which is very strong.
Local Moran's I then finds the clusters, following Anselin (1995). Red hexagons are hot spots, which are hot places with hot neighbors. They run along the harbor, through South Boston, East Boston and Charlestown. Blue cool spots fill the southwest. We applied a false discovery rate correction, and 120 hot spots remain. The correction removes likely chance hits. And 62 of the 66 plant hexagons sit inside a hot spot.""")
    picture(s, FIG / "slide_lisa.png", X0, Y0, 6.9, Y1 - Y0, align="left")
    callout(s, 7.9, 1.85, 4.8, "0.917", "Moran's I. Near 1 means neighbors are very alike.", h=1.7)
    callout(s, 7.9, 3.75, 4.8, "62 of 66", "plant hexagons sit in a hot spot", h=1.7)

    # 13. Income
    s = d.slide("Lower income areas have less shade and more heat", part=2, seconds=60,
                source=f"Data: Boston Maps (2017); U.S. Census Bureau (n.d.); {canopy}; {heatwatch}.", notes="""
Next, we looked at income. We split the 482 hexagons with residents into five equal groups, Q1 to Q5. Q1 has the smallest low income share, and Q5 the largest. Median cover falls from 34.6 percent in Q1 to 21.2 percent in Q5. The median heat rank rises from 0.24 to 0.66. So lower income areas have less shade and more heat. But the groups overlap a lot, so this is a tendency, not a rule.
Here is the key point for later. Q5 runs hotter than average. But most of it sits below the plant cutoff of 0.80. Only 12 of its 97 hexagons make the plant list. Keep this in mind for the results.
[Transition]
Next, Part 3 shows the two lists and how well they hold up.""")
    picture(s, FIG / "slide_income.png", X0, Y0, X1 - X0, 4.05)
    text(s, "Body", X0, 5.8, X1 - X0, 0.7,
         ["Q5, the highest low income group: heat rank 0.66, but only 12 of 97 on the plant list."], size=22)

    # ============================================================ Part 3: Results (10:00 to 15:00)
    d.slide(PARTS[2][0], kind="part", part=3, seconds=10, notes="""
Part 3 is the results. We show two short lists and check them from space. Then we test how stable they are.""")

    # 15. Rules
    s = d.slide("Two plain rules decide each list", part=3, seconds=60,
                source="Source: project rules file, src/rules.py. Cutoffs are percentiles of the 553 hexagons.", notes="""
Here are the rules in plain words. All cutoffs live in one rules file. The protect list wants leafy places that are losing trees. Leafy means 2019 cover in the top third, 31.5 percent or more. Losing means a drop of at least 1 point by 2024. Smaller changes count as noise. Tier A also lost at least 1 point from 2014 to 2019. So Tier A comes first. Tier B lost at least 1 point from 2019 to 2024. But Tier B did not also lose 1 point from 2014 to 2019.
The plant list wants hot places with few trees. Hot means hotter than 80 percent of hexagons. Few trees means 2024 cover in the barest fifth, 13 percent or less. Then the satellite check sets the plant tiers. Income and priority zones never enter a rule.""")
    for i, (head, body, color) in enumerate([
            ("Protect", "Leafy in 2019, and lost 1 point or more by 2024", GREEN),
            ("Plant", "Hotter than 80% of hexagons, with 13% cover or less", RED),
            ("Plant tiers", "1 still hot, 2 mixed or shore, 3 not confirmed", INK)]):
        y = 1.75 + i * 1.58
        rect(s, "Card background", X0, y, X1 - X0, 1.38)
        rect(s, "Card bar", X0, y, 0.12, 1.38, fill=color)
        text(s, "Card text", X0 + 0.4, y, 2.5, 1.38, [head], size=28, bold=True, color=color,
             anchor=MSO_ANCHOR.MIDDLE)
        text(s, "Card text", 3.6, y, X1 - 3.8, 1.38, [body], size=26, anchor=MSO_ANCHOR.MIDDLE)

    # 16. Lists map
    s = d.slide("Protect 35 places in the leafy south, plant 66 by the harbor", part=3, seconds=50,
                source=f"Data: {canopy}; {heatwatch}.", notes="""
Here are both lists on one map. Green shows the protect list, with 35 hexagons. Dark green is Tier A, which lost at least 1 point in both periods. Light green is Tier B, with no such loss from 2014 to 2019. Hyde Park has 17, Mattapan 8 and West Roxbury 5. The top one is P-28 in Hyde Park. It lost 3.0 points of cover by 2024, about 1.9 acres.
Red and orange show the plant list, with 66 hexagons. South Boston and the South Boston Waterfront have 12 each. Charlestown has 9 and East Boston has 8. The top one is X-13 in South Boston. It is hotter than 99 percent of hexagons, with 2.9 percent cover.""")
    picture(s, FIG / "slide_lists_map.png", X0, Y0, 6.6, Y1 - Y0, align="left")
    x, w = 7.65, X1 - 7.65
    rect(s, "List bar", x, 1.8, 0.07, 2.85, fill=GREEN)
    text(s, "List key", x + 0.3, 1.7, w - 0.3, 3.05, [
        [("35 protect", {"bold": True, "size": 40, "color": GREEN})],
        [("A: ", {"bold": True}), (TIER_A, {})],
        [("B: ", {"bold": True}), (TIER_B, {})]], size=20, space=8)
    rect(s, "List bar", x, 4.95, 0.07, 1.4, fill=RED)
    text(s, "List key", x + 0.3, 4.85, w - 0.3, 1.6, [
        [("66 plant", {"bold": True, "size": 40, "color": RED})],
        [("Tiers from the satellite check", {})]], size=20, space=8)

    # 17. Satellite check
    s = d.slide("47 of 66 plant hexagons are still hot from space", part=3, seconds=60,
                source="Data: Earth Resources Observation and Science Center (2020), read through "
                       "Microsoft Open Source et al. (2022).", notes="""
The heat data is from 2019. So are these places still hot? We used Landsat surface heat from six clear summer scenes in 2024 and 2025. We ranked it the same way as the 2019 heat. Of the 111 hexagons hot in 2019, 78 still look hot from space.
On the plant list, 47 are still hot. They form Tier 1. Another 16 are mixed, or sit on the shore. There the satellite blurs water and land. They form Tier 2. Only 3 are not confirmed: AA-10, Y-9 and Y-10. All three are dense blocks near downtown. Our hypothesis is street level versus rooftop. Heat Watch measured air from a car, and Landsat sees roofs. A field visit could test that.""")
    gap = 0.4
    cw = (X1 - X0 - 2 * gap) / 3
    for i, (num, tier, label) in enumerate([("47", "Tier 1", "Still hot from space"),
                                            ("16", "Tier 2", "Mixed, or on the shore"),
                                            ("3", "Tier 3", "Near downtown, for a field check")]):
        x = X0 + i * (cw + gap)
        y, h = 1.85, 3.3
        rect(s, "Number card", x, y, cw, h, fill="ffffff", line=RULE)
        rect(s, "Card bar", x, y, 0.07, h, fill=RED)
        text(s, "Number", x + 0.35, y + 0.2, cw - 0.6, 1.4, [num], size=80, bold=True, anchor=MSO_ANCHOR.BOTTOM,
             space=0)
        text(s, "Card text", x + 0.35, y + 1.75, cw - 0.6, 1.45,
             [[(tier, {"bold": True, "color": RED})], [(label, {})]], size=22, space=4)
    text(s, "Body", X0, 5.45, X1 - X0, 0.6, ["Of 111 hexagons hot in 2019, 78 are still hot."], size=24, color=MUTED)

    # 18. Sensitivity
    s = d.slide("The plant list holds up; the protect list is less stable", part=3, seconds=55,
                source="Source: project sensitivity test, 10 scenarios, one rule changed at a time.", notes="""
Do the lists hold up? We changed one rule at a time, in 10 scenarios. Each bar on the chart is one scenario. An overlap of 1 means the same list as the official one.
The plant list is steady. Its overlap stays between 0.75 and 0.88. In all, 52 of 66 plant hexagons are core. Core means kept in at least 5 of 6 plant scenarios. For protect, core means at least 3 of 4 scenarios.
The protect list is less stable, and we want to say that plainly. Its overlap runs from 0.54 to 0.81. A stricter loss cutoff of 1.5 points drops 16 hexagons. Many leafy places lost close to 1 point. Still, 28 of 35 protect hexagons are core.""")
    picture(s, FIG / "slide_sensitivity.png", X0, Y0, 7.4, Y1 - Y0, align="left")
    callout(s, 8.5, 1.8, 4.2, "52 of 66", "plant hexagons are core", color=RED, h=1.5)
    callout(s, 8.5, 3.4, 4.2, "28 of 35", "protect hexagons are core", color=GREEN, h=1.5)
    text(s, "Body", 8.5, 5.1, 4.2, 1.35, ["Core: kept in at least 5 of 6 plant or 3 of 4 protect scenarios."],
         size=20, color=MUTED)

    # 19. Priority zones and equity
    s = d.slide("The tool agrees with priority zones and adds 40 new places", part=3, seconds=65,
                source="Data: City of Boston Department of Innovation and Technology (2025); Boston Maps (2017). "
                       "Context: Hoffman et al. (2020).", notes="""
The Urban Forest Plan marks priority zones for trees. We never used them in a rule. We compared the lists with them afterward. In all, 39 percent of plant hexagons sit in a zone. That compares with 18 percent of all hexagons. So the tool agrees with the city's own priorities. It also finds 40 plant hexagons outside the zones. Those are new places to look.
Now the equity finding. Hoffman et al. (2020) showed that housing history shaped where heat falls. In Boston, lower income hexagons do run hotter than average. Take Q5, the highest low income group. Only 12 of its 97 hexagons make the list. So a strict heat cutoff can skip hot, lower income places. That is why equity stays as context, with an equity lens in the app. Read the plant list next to the priority zones.
[Transition]
Next, in Part 4, we show the live dashboard and our advice.""")
    picture(s, FIG / "slide_priority.png", X0, Y0, 6.4, 4.0, align="left")
    callout(s, 7.4, 1.65, 5.3, "39% vs 18%", "in a priority zone: plant list vs all", color=RED, h=1.5)
    callout(s, 7.4, 3.2, 5.3, "40", "new places outside the zones", h=1.5)
    rect(s, "Card background", X0, 5.75, X1 - X0, 0.7)
    text(s, "Body", X0 + 0.25, 5.75, X1 - X0 - 0.5, 0.7,
         ["**Equity:** a strict heat cutoff can skip hot, lower income places."],
         size=24, anchor=MSO_ANCHOR.MIDDLE, space=0)

    # ============================================================ Part 4: Demo and advice (15:00 to 20:00)
    d.slide(PARTS[3][0], kind="part", part=4, seconds=10, notes="""
Part 4 is the demo and our advice. We show the live dashboard, then the limits and where to start.""")

    # 21. Live demo (notes filled in below, once the backup slide numbers are known)
    demo = d.slide("Live demo: where to look first, and why", part=4, seconds=180, notes="DEMO")
    picture(demo, FIG / "demo_1_explore.png", X0, Y0, 8.7, Y1 - Y0, align="left", name="Screenshot")
    picture(demo, qr_app, 9.85, 1.75, 2.6, 2.6, name="QR code")
    text(demo, "Body", 9.4, 4.5, 3.4, 1.4, ["protect-or-plant", ".streamlit.app"], size=20, align=PP_ALIGN.CENTER,
         space=0)  # split at the dot, not at the hyphen

    # 22. Limitations
    s = d.slide("Six limits shape how planners should read the lists", part=4, seconds=45,
                source="Block scale: Ziter et al. (2019).", notes="""
The tool has six main limits. First, the heat comes from one campaign in July 2019. The satellite check helps, but it measures surfaces, not air. Second, the social data is from 2008 to 2012. That is one reason it never moves a list. Third, each hexagon is about 62 acres. Ziter et al. (2019) found the most cooling at city block scale. So the tool flags areas, and site visits pick the blocks. Fourth, shore pixels mix water and land. Fifth, a loss of 1 point sits close to the noise between assessments. Sixth, the tool does not know where a tree can fit.""")
    lims = [("One heat campaign", "July 2019"), ("Old social data", "2008 to 2012"), ("Large tiles", "62 acres each"),
            ("Blurry at the shore", "coarse pixels"), ("Noisy small changes", "near 1 point"),
            ("No planting space data", "")]
    for i, (head, sub) in enumerate(lims):
        r, c = divmod(i, 2)
        x, y = X0 + c * 6.18, 1.7 + r * 1.6
        rect(s, "Card background", x, y, 5.95, 1.4)
        text(s, "Card text", x + 0.3, y + 0.12, 5.4, 1.16,
             [[(head, {"bold": True})]] + ([[(sub, {"color": MUTED})]] if sub else []),
             size=24, space=2, anchor=MSO_ANCHOR.MIDDLE)

    # 23. Recommendations
    s = d.slide("Start site visits where the flags are strongest", part=4, seconds=50,
                source="Source: project lists, satellite check and priority zone comparison.", notes="""
Our main advice is simple. The tool flags places to look, not places to plant. So start site visits in the 47 Tier 1 plant hexagons. Check the 15 Tier A protect hexagons at the same time. They lost at least 1 point in both periods. Run a field check in AA-10, Y-9 and Y-10 to test the satellite gap. Read the plant list next to the priority zones. The 26 plant hexagons inside a zone have support from both. Add a plantable space layer before any planting plan. Rerun the tool after each new canopy assessment or heat campaign. Next, we would gather planner feedback on the live dashboard.""")
    text(s, "Body list", X0, 1.8, X1 - X0, 4.6,
         ["Visit the **47 Tier 1** plant hexagons first", "Check the **15 Tier A** protect hexagons",
          "Field check **AA-10, Y-9 and Y-10**", "Read the plant list with the priority zones",
          "Add a plantable space layer"], size=28, bullet="num", indent=0.55, space=20)

    # 24. Thank you
    s = d.slide("Thank you. Questions?", part=4, seconds=15, notes="""
Thank you for listening. The live app and the code are both public. The QR codes open them. Please try the dashboard after class. We are happy to take your questions.""")
    for x, img, head, url in [(1.6, qr_app, "Live app", ["protect-or-plant.streamlit.app"]),
                              (7.6, qr_code, "Code", ["github.com/darpanradadiya", "/protect-or-plant"])]:
        picture(s, img, x + 0.6, 1.8, 3.0, 3.0, name="QR code")
        text(s, "Body", x - 0.8, 4.95, 5.8, 1.4, [[(head, {"bold": True})]] + url, size=22, align=PP_ALIGN.CENTER,
             space=4)

    # ------------------------------------------------------------ backup
    d.slide("Backup", kind="divider", notes="Backup slides. Use them only to answer questions.")
    plant, prot, p_rows, q_rows = top10_tables()
    s = d.slide("All ten top plant hexagons are Tier 1 and core", kind="backup", source=f"Data: {canopy}; {heatwatch}.",
                notes="Backup. The first ten plant hexagons in list order.")
    table(s, X0, 1.7, X1 - X0, [0.7, 1.6, 4.4, 2.0, 1.85, X1 - X0 - 10.55],
          ["#", "Hexagon", "Neighborhood", "Hotter than", "Tree cover", "Residents"], p_rows, size=20, row_h=0.42)
    s = d.slide("All ten top protect hexagons are Tier A", kind="backup", source=f"Data: {canopy}.",
                notes="Backup. The first ten protect hexagons in list order.")
    table(s, X0, 1.7, X1 - X0, [0.7, 1.6, 3.6, 2.2, 2.4, X1 - X0 - 10.5],
          ["#", "Hexagon", "Neighborhood", "Cover 2019", "Points lost", "Acres lost"],
          [r[:4] + [r[4].lstrip("-"), r[5]] for r in q_rows], size=20, row_h=0.42)
    s = d.slide("Most plant hexagons are still hot in the satellite data", kind="backup",
                source="Data: Earth Resources Observation and Science Center (2020); Museum of Science, Boston (2019).",
                notes="Backup. Each dot is a plant hexagon: 2019 heat rank against the satellite rank.")
    picture(s, FIG / "slide_satellite.png", X0, Y0, X1 - X0, Y1 - Y0)
    s = d.slide("Key data issues and how we handled them", kind="backup",
                source="Source: project findings log, 59 issues.", notes="Backup. Six of the 59 findings log issues.")
    table(s, X0, 1.7, X1 - X0, [3.0, 5.4, X1 - X0 - 8.4], ["Issue", "Evidence", "How we handled it"],
          [["Area unit", "Land sums to 30,840 acres only as square feet", "Treat as square feet"],
           ["\u201cAverage\u201d heat fields", "Match the 3 pm readings", "Labeled as 3 pm"],
           ["Zero heat", "37 hexagons, 34 on the Harbor Islands", "Missing, never cool"],
           ["Two heat products", "Car campaign versus the heat plan model", "Never mixed"],
           ["2019 cover differs", "Up to 19.4 points between assessments", "Each period uses its own change"],
           ["Clipped and special areas", "65 tiny, 51 Harbor Islands, 34 airport", "Left out, partial ones flagged"]],
          size=18, row_h=0.66)
    s = d.slide("Every rank is a share of the 553 screened hexagons", kind="backup", notes="""
Backup. Each time of day is ranked inside the 553 hexagons. The three ranks are averaged, then ranked again. So 0.80 means hotter than 80 percent of hexagons. The satellite rank works the same way, with a median over six scenes.""")
    text(s, "Body list", X0, 1.8, X1 - X0, 2.1,
         ["Rank air temperature at 6 am, 3 pm and 7 pm, inside the 553", "Average the three ranks",
          "Rank the average again: 0.80 means hotter than 80% of hexagons"], size=24, bullet="num", indent=0.5,
         space=16)
    text(s, "Body", X0, 4.1, X1 - X0, 1.0,
         ["**Satellite:** rank each of the six scenes, take the median, then rank again."], size=24)
    s = d.slide("Moran's I asks whether neighbors are alike", kind="backup",
                source="Methods: Anselin (1995); Benjamini and Hochberg (1995).", notes="""
Backup. Moran's I is one number for the whole map. Near 1 means neighbors are very alike. Local Moran's I finds the hot spots and cool spots.""")
    text(s, "Body list", X0, 1.8, X1 - X0, 4.6,
         ["**Global Moran's I:** one number for the whole map", "Near 1: neighbors very alike. Near 0: no pattern.",
          "Heat rank: **0.917**. Tree cover change 2019 to 2024: **0.27**",
          "**Local Moran's I:** finds hot spots and cool spots",
          "A false discovery rate correction drops likely chance hits"], size=24, bullet="dot", space=16)
    shots = [("Explore opens on both lists and the plant list", "demo_1_explore.png"),
             ("The Heat layer shows the hottest places by the harbor", "demo_2_heat.png"),
             ("The tree cover change layer shows where trees were lost", "demo_3_change.png"),
             ("With Street map off, the plain map works with no internet", "demo_4_plain_map.png"),
             ("A list row click outlines the hexagon and shows its reason", "demo_5_x13_row.png"),
             ("The Protect list tab ranks Tier A first", "demo_6_protect_tab.png"),
             ("The Selected hexagon card shows each rule with a yes or no", "demo_7_p28_card.png"),
             ("Raising the hot cutoff to 85 percent drops 13 plant hexagons", "demo_8_rules_85.png"),
             ("About explains the rules, sources, data issues and limits", "demo_9_about.png")]
    first_shot = len(d.prs.slides) + 1
    for head, fig in shots:
        s = d.slide(head, kind="backup", notes="Backup screenshot of the live app, in demo order.")
        picture(s, FIG / fig, X0, 1.6, X1 - X0, 4.85, name="Screenshot")
    last_shot = len(d.prs.slides)

    # References: exact APA entries from the report, for every source the deck cites. Slides of at most 8.
    refs = report_references()
    demo_meta = next(m for m in d.meta if m["slide"] is demo)
    demo_meta["notes"] = DEMO.format(first=first_shot, last=last_shot).strip()
    texts = [m["source"] for m in d.meta] + [m["notes"] for m in d.meta]
    keys = sorted(cited_keys(texts, refs), key=lambda k: k[0].lower())
    n_ref = math.ceil(len(keys) / 8)
    per = math.ceil(len(keys) / n_ref)
    for part, i in enumerate(range(0, len(keys), per), start=1):
        s = d.slide(f"References ({part} of {n_ref})", kind="backup", notes="Backup. APA 7 references for the slides.")
        text(s, "References", X0, 1.65, X1 - X0, 4.85, [refs[k] for k in keys[i:i + per]], size=14, bullet="hang",
             indent=0.45, space=7)
    d.refs_used = keys
    write_notes(d)
    return d


DEMO = """
[Before the talk: open the live app 10 minutes early, at full screen.]
Here is the live dashboard.
[Switch to the browser tab with the app. (3 s)]
Step 1, Explore. The top line says what the page is for: find places to check first. Above the map are four numbers. 553 hexagons are screened. 35 are on the protect list and 66 on the plant list. About 89,021 people live in the listed hexagons.
[Point at the four numbers. (3 s)]
Step 2, layers.
[Click Heat in the map layer bar. (3 s)]
The harbor lights up in dark red.
[Click Tree cover change. (3 s)]
Brown lost cover, and green gained. This is the protect list's key input.
[Click Lists to go back. (2 s)]
Step 3, the Street map switch, above the map.
[Turn Street map off. (4 s)]
The street tiles go away, but the hexagons and labels stay. This plain map is what the app shows with no internet.
[Turn Street map back on. (3 s)]
Step 4, the plant list. The Plant list tab is open.
[Click the first row, X-13. (4 s)]
The map outlines X-13 in South Boston. Its full reason shows under the table. It is hotter than 9 in 10 hexagons, with only 3 percent tree cover. It is also still hot in the satellite data.
Step 5, a protect hexagon.
[Click P-28 on the map, in Hyde Park near the bottom. (5 s)]
The Selected hexagon tab opens. Each rule has a line with a yes or a no. Leafy in 2019: yes, with 34.3 percent cover. Losing trees: yes, down 3.0 points. It also lost at least 1 point from 2014 to 2019. So it is Tier A. Both plant rules say no. Anyone can see why it is listed.
Step 6, the Rules lab.
[Click Rules lab in the top bar. (3 s)]
[Move the hot cutoff slider to 85 percent. (5 s)]
The plant list drops from 66 to 53. The 13 dropped hexagons show in white with a dark edge. None are added.
[Press Reset to the official cutoffs. (3 s)]
The official lists never change here.
Step 7, About.
[Click About in the top bar. (3 s)]
About holds the rules, the sources, the data issues and the limits. So a planner can see where to look first, and why.
[If the app is slow: wait no more than 20 seconds. Say that free apps can be slow to wake.]
[Then switch to the backup screenshots on slides {first} to {last}. They show the same steps in order.]
"""


def write_notes(d: Deck) -> None:
    """Notes: a header line with the target time and the running clock, then the words to say."""
    t = 0
    for m in d.meta:
        if m["kind"] in ("divider", "backup"):
            m["start"] = None
            if m["notes"]:
                m["slide"].notes_slide.notes_text_frame.text = m["notes"]
            continue
        m["start"] = t
        head = f"Target time: {clock(m['seconds'])}. Starts at {clock(t)}."
        if m["kind"] == "title" or m["kind"] == "part" and m["part"] > 1:
            head = f"Part {m['part']} starts at {clock(t)}: {PARTS[m['part'] - 1][0]}.\n" + head
        m["slide"].notes_slide.notes_text_frame.text = head + "\n" + m["notes"]
        t += m["seconds"]


def write_script(d: Deck) -> None:
    main = [m for m in d.meta if m["start"] is not None]
    total = sum(m["seconds"] for m in main)
    demo = next(m for m in main if m["title"].startswith("Live demo"))
    first_backup = next(m["n"] for m in d.meta if m["kind"] == "divider")
    lines = ["# Protect or Plant: speaker script", "",
             "**Open the live app 10 minutes before the talk:** " + APP_URL + ". Free Streamlit apps sleep when "
             "nobody uses them. Waking one can take a minute. Leave it open on Explore, at full screen, in its "
             "own browser tab.", "",
             f"{GROUP}. ALY6980 Capstone, sponsor Prof. Roy Wada, December 2026.", "",
             f"Planned time: {clock(total)} in four parts of {clock(PART_SECONDS)}, on {len(main)} main slides. "
             f"Any group member can present any part. The live demo takes {clock(demo['seconds'])} on slide "
             f"{demo['n']}. Backup slides start at slide {first_backup}.", "",
             f"How to read it: the notes are written for about {WPM} words a minute. Lines in [square brackets] are "
             "actions, not speech. A demo action ends with its time, for example (3 s). Each part ends with a "
             "transition sentence into the next part.", "",
             "Built from the slide notes by `src/build_presentation.py`. Do not edit this file by hand. Edit the "
             "notes in the build script, then rebuild.", "",
             "## Timing by part", "", "| Part | Slides | Starts at | Target | Speech | Actions |", "|---|---|---|---|---|---|"]
    for p, (name, _, _) in enumerate(PARTS, start=1):
        ms = [m for m in main if m["part"] == p]
        words = sum(spoken_words(m["notes"]) for m in ms)
        acts = sum(action_seconds(m["notes"]) for m in ms)
        lines.append(f"| {p}. {name} | {ms[0]['n']} to {ms[-1]['n']} | {clock(ms[0]['start'])} | "
                     f"{clock(sum(m['seconds'] for m in ms))} | {words} words | {clock(acts)} |")
    lines += [f"| Total | 1 to {main[-1]['n']} | | {clock(total)} | "
              f"{sum(spoken_words(m['notes']) for m in main)} words | "
              f"{clock(sum(action_seconds(m['notes']) for m in main))} |", "",
              "## Timing by slide", "", "| Slide | Part | Title | Target | Starts at |", "|---|---|---|---|---|"]
    for m in main:
        lines.append(f"| {m['n']} | {m['part']} | {m['title']} | {clock(m['seconds'])} | {clock(m['start'])} |")
    lines.append("")
    for p, (name, _, _) in enumerate(PARTS, start=1):
        ms = [m for m in main if m["part"] == p]
        lines += [f"## Part {p}: {name}", "",
                  f"Part {p} starts at {clock(ms[0]['start'])} and runs {clock(sum(m['seconds'] for m in ms))}, "
                  f"slides {ms[0]['n']} to {ms[-1]['n']}.", ""]
        for m in ms:
            lines += [f"### Slide {m['n']}: {m['title']}", "",
                      f"Target time: {clock(m['seconds'])}. Starts at {clock(m['start'])}.", ""]
            for para in m["notes"].split("\n"):
                lines += [para, ""]
    SCRIPT.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main() -> None:
    d = build()
    OUT.mkdir(parents=True, exist_ok=True)
    cp = d.prs.core_properties  # replace the python-pptx template's file properties
    group = "Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen"
    cp.title, cp.subject = "Protect or Plant", "ALY6980 final presentation to the sponsor"
    cp.author = cp.last_modified_by = group
    cp.comments = cp.keywords = cp.category = ""
    d.prs.save(DECK)
    write_script(d)
    main_n = sum(m["start"] is not None for m in d.meta)
    total = sum(m["seconds"] for m in d.meta if m["start"] is not None)
    print(f"{DECK.relative_to(ROOT)}: {len(d.prs.slides)} slides ({main_n} main), planned {clock(total)}")
    print(f"references used: {len(d.refs_used)}")
    print(SCRIPT.relative_to(ROOT))


if __name__ == "__main__":
    main()
