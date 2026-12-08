"""Build the final presentation (16:9 PowerPoint) and the speaker script from one slide spec.

Run after slide_figures.py and tests/e2e/demo_shots.py:  .venv/bin/python -I src/build_presentation.py

Design: white background, dark gray text, Arial only (on every PowerPoint), body text 20 pt or more on the main
slides. Green and red appear in design elements only for the protect and plant lists. Data figures keep the
plot_style palettes the report uses. Every number comes from the project outputs or the report; check_presentation.py
checks that, plus the words per slide, sentence length in the notes, citations and timing.

Writes:
- presentation/protect_or_plant_presentation.pptx   19 main slides, a Backup divider, then backup slides
- presentation/speaker_script.md                     the notes in slide order, with times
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
from pptx.util import Emu, Inches, Pt  # noqa: E402

from src import plot_style as ps  # noqa: E402
from src.common import PROCESSED  # noqa: E402

OUT = ROOT / "presentation"
FIG = OUT / "figures"
DECK = OUT / "protect_or_plant_presentation.pptx"
SCRIPT = OUT / "speaker_script.md"
TEX = ROOT / "report" / "protect_or_plant_report.tex"
APP_URL = "https://protect-or-plant.streamlit.app"
REPO_URL = "https://github.com/darpanradadiya/protect-or-plant"

W, H = 13.333, 7.5
X0, X1 = 0.6, 12.733            # body margins (inches)
Y0, Y1 = 1.5, 6.8               # body top and bottom
FONT = "Arial"
INK, MUTED, RULE, CARD = "222222", "6b6b6b", "d0d0d0", "f3f3f3"
GREEN = ps.LIST_COLOR["protect_dark"].lstrip("#")
RED = ps.LIST_COLOR["plant_dark"].lstrip("#")
BODY = 20                       # minimum body size on the main slides (pt)


# ---------------------------------------------------------------- low level helpers
def rgb(hex_: str) -> RGBColor:
    return RGBColor.from_string(hex_.lstrip("#").upper())


def _run(p, text: str, size: float, bold=False, italic=False, color=INK) -> None:
    r = p.add_run()
    r.text = text
    f = r.font
    f.name, f.size, f.bold, f.italic = FONT, Pt(size), bold, italic
    f.color.rgb = rgb(color)


def _bullet(p, kind: str, indent: float) -> None:
    """kind: 'dot' for a bullet, 'num' for 1. 2. 3., 'hang' for a hanging indent with no mark."""
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(Inches(indent))))
    pPr.set("indent", str(-int(Inches(indent))))
    if kind == "dot":
        font = etree.SubElement(pPr, qn("a:buFont"))
        font.set("typeface", FONT)
        etree.SubElement(pPr, qn("a:buChar")).set("char", "\u2022")
    elif kind == "num":
        font = etree.SubElement(pPr, qn("a:buFont"))
        font.set("typeface", FONT)
        etree.SubElement(pPr, qn("a:buAutoNum")).set("type", "arabicPeriod")
    else:
        etree.SubElement(pPr, qn("a:buNone"))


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
        if bullet in ("dot", "hang"):
            _bullet(p, bullet, indent)
        runs = para
        if isinstance(para, str):
            parts = re.split(r"(\*\*[^*]+\*\*)", para)
            runs = [(s[2:-2], {"bold": True}) if s.startswith("**") else (s, {}) for s in parts if s]
        if bullet == "num":  # plain text numbers: auto numbers render differently across apps
            runs = [(f"{i + 1}.  ", {"bold": True, "color": MUTED})] + list(runs)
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


def table(slide, x, y, w, col_w, header, rows, size=20, row_h=0.46, name="Table"):
    """header=None for a table with no header row."""
    if header is None:
        header, rows, plain = rows[0], rows[1:], True
    else:
        plain = False
    n_r, n_c = len(rows) + 1, len(header)
    gf = slide.shapes.add_table(n_r, n_c, Inches(x), Inches(y), Inches(w), Inches(row_h * n_r))
    gf.name = name
    t = gf.table
    t.first_row = True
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


# ---------------------------------------------------------------- slide frame
class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(W), Inches(H)
        self.meta: list[dict] = []

    def slide(self, title: str, *, kind="main", seconds=0, source=None, notes="", big_title=False):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        n = len(self.prs.slides)
        if big_title:
            pass
        elif kind == "divider":
            text(s, "Title", X0, 2.9, X1 - X0, 1.4, [title], size=54, bold=True, align=PP_ALIGN.CENTER,
                 anchor=MSO_ANCHOR.MIDDLE)
        else:
            text(s, "Title", X0, 0.32, X1 - X0, 1.0, [title], size=30, bold=True, anchor=MSO_ANCHOR.BOTTOM, space=0)
            line = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(X0), Inches(1.38), Inches(X1), Inches(1.38))
            line.name = "Title rule"
            line.line.color.rgb = rgb(RULE)
            line.line.width = Pt(1)
        if source:
            text(s, "Source", X0, 6.84, 11.2, 0.5, [source], size=12, color=MUTED, anchor=MSO_ANCHOR.BOTTOM, space=0)
        text(s, "Slide number", 12.0, 6.98, X1 - 12.0, 0.36, [str(n)], size=12, color=MUTED, align=PP_ALIGN.RIGHT,
             anchor=MSO_ANCHOR.BOTTOM, space=0)
        if notes:
            body = notes.strip()
            if kind == "main":
                body = f"Target time: {seconds // 60}:{seconds % 60:02d}\n" + body
            s.notes_slide.notes_text_frame.text = body
        self.meta.append({"n": n, "title": title, "kind": kind, "seconds": seconds, "source": source or "",
                          "notes": notes.strip()})
        return s


def qr_png(url: str, name: str) -> Path:
    FIG.mkdir(parents=True, exist_ok=True)
    img = qrcode.make(url, box_size=16, border=2)
    path = FIG / name
    img.save(path)
    return path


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

    # 1. Title
    s = d.slide("Protect or Plant: A Screening Tool for Boston's Tree Canopy and Heat", seconds=30, big_title=True,
                notes="""
Hi everyone, I am Darpan Radadiya. This is my ALY6980 capstone, Protect or Plant. Prof. Roy Wada acted as my sponsor. The project is a screening tool for Boston's tree canopy and summer heat. It tells city planners where to look first, and why. The QR code opens the live dashboard. You can follow along on your phone during the demo.""")
    text(s, "Title", X0, 1.5, 8.4, 2.6, ["Protect or Plant: A Screening Tool for Boston's Tree Canopy and Heat"],
         size=40, bold=True, anchor=MSO_ANCHOR.BOTTOM, space=0)
    rect(s, "Title accent", X0, 4.35, 2.2, 0.08, fill=ps.UI_ACCENT)
    text(s, "Subtitle", X0, 4.65, 8.4, 1.9,
         ["**Darpan Radadiya**", "ALY6980 Capstone, sponsor Prof. Roy Wada", "December 2026"], size=24, space=6)
    picture(s, qr_app, 9.55, 1.55, 3.0, 3.0, name="QR code")
    text(s, "QR caption", 9.2, 4.65, 3.7, 0.9, ["Live app:", "protect-or-plant.streamlit.app"], size=16,
         color=MUTED, align=PP_ALIGN.CENTER, space=0)

    # 2. Heat
    s = d.slide("Boston is getting hotter, and the heat is uneven", seconds=50, source="Source: City of Boston (2022).",
                notes="""
Boston summers are getting hotter. The city has averaged about 10 days over 90°F a year. The heat plan expects up to 46 such days by the 2070s. The source is the city's heat plan, City of Boston (2022). Heat is also uneven across the city. The plan names five focus neighborhoods that carry the most heat. They are Chinatown, Dorchester, East Boston, Mattapan and Roxbury. Trees are one of the city's main tools against heat. The heat plan works alongside the Urban Forest Plan to protect and plant trees. But the city cannot act everywhere at once. So it needs to know where to look first.""")
    rect(s, "Card background", X0, 1.75, 5.85, 2.45)
    callout(s, X0 + 0.35, 1.95, 5.3, "About 10 days", "over 90°F in a typical year", size=48, h=2.0)
    rect(s, "Card background", 6.88, 1.75, 5.85, 2.45)
    callout(s, 7.23, 1.95, 5.3, "Up to 46 days", "expected by the 2070s", size=48, h=2.0)
    text(s, "Body", X0, 4.65, X1 - X0, 2.0,
         ["Five focus neighborhoods carry the most heat:",
          "**Chinatown, Dorchester, East Boston, Mattapan and Roxbury**"], size=26, space=12)

    # 3. Two jobs
    s = d.slide("Two jobs: protect the trees we have, and plant where cover is thin", seconds=50,
                source="Source: City of Boston Parks and Recreation (2026a).", notes="""
So the city has two different jobs. The first is to protect the trees it already has. From 2014 to 2019, Boston gained 909 acres of canopy. But it lost 920 acres in the same years. So planting alone does not grow cover. The second job is to plant where cover is thin. That gives my business question, in two parts. Which hexagons should planners check first to protect or plant trees? And are those places still hot today, not just in July 2019? Crews, budgets and planting space are limited. So the answer must be a short list, with a reason for each place.""")
    card(s, X0, 1.75, 5.85, 3.3, "Protect", "Which leafy places are losing trees?", color=GREEN, size=26)
    card(s, 6.88, 1.75, 5.85, 3.3, "Plant", "Which hot places have few trees, and are they still hot today?",
         color=RED, size=26)
    text(s, "Body", X0, 5.45, X1 - X0, 1.2, ["2014 to 2019: Boston gained 909 acres of canopy and lost 920."],
         size=24)

    # 4. Audiences
    s = d.slide("Each audience finds its answer on one dashboard page", seconds=45,
                source="Personas: Roux Institute (n.d.), Analytical LEAP framework.", notes="""
I planned for five audiences, using the Analytical LEAP framework. Each one needs something different. Senior leaders need budget choices they can defend. They read the key numbers and the map on Explore. Urban forestry planners are the consumers. They need to know where to look first. They use both lists, the hexagon cards and the CSV downloads. The city data team are the curators. They need clean, documented data. The About page gives sources, dates and data issues. Analysts are the practitioners. They use the Rules lab, the code and the tests. City staff who read dashboards get a plain card for any hexagon.""")
    table(s, X0, 1.85, X1 - X0, [4.2, X1 - X0 - 4.2], None,
          [["Senior leaders", "Explore: key numbers, map"],
           ["Planners", "Explore: lists, cards, CSV files"],
           ["Data team", "About: sources, data issues"],
           ["Analysts", "Rules lab, code, tests"],
           ["City staff", "Selected hexagon card"]], size=24, row_h=0.8)

    # 5. Data
    s = d.slide("553 of Boston's 682 hexagons had data good enough to screen", seconds=50,
                source=f"Data: {canopy}; {heatwatch}; Earth Resources Observation and Science Center (2020); "
                       "Boston Maps (2017).", notes="""
The unit of analysis is the hexagon. Boston is split into 682 of them. Each one is a tile of about 62 acres, or 25 hectares. Every file joins on the same hexagon key. The core data is the city's tree canopy package. It has tree cover for 2014, 2019 and 2024. It also carries air temperature from the July 2019 Heat Watch campaign. Volunteers drove sensors through the city at 6 am, 3 pm and 7 pm. I added Landsat satellite heat from the summers of 2024 and 2025. Income data and priority zones are context only. After cleaning, 553 hexagons are screened. The light gray ones are left out.""")
    picture(s, FIG / "slide_analysis_set.png", X0, Y0, 6.2, Y1 - Y0, align="left")
    text(s, "Body", 7.1, 1.75, 5.6, 1.0, ["A hexagon is a 62-acre tile."], size=26, bold=True)
    text(s, "Body list", 7.1, 2.75, 5.6, 3.9,
         ["Tree cover: 2014, 2019, 2024", "Air temperature: July 2019, three times of day",
          "Satellite heat: summers 2024 and 2025", "Income and priority zones: context only"],
         size=22, bullet="dot", space=14)

    # 6. Data checks
    s = d.slide("I checked the data before trusting it", seconds=60,
                source="Source: project findings log, 59 issues, each with evidence and a fix.", notes="""
Before ranking anything, I checked the data. I logged 59 issues in a findings log, each with evidence and a fix. Five issues shaped the results most. First, the data dictionary says acres, but the values are square feet. Read as square feet, Boston's land adds up to 30,840 acres. That matches the city's real land area. Second, the field labeled average heat is really the 3 pm reading. Third, a heat value of zero means missing, not cool. In all, 37 hexagons read zero, mostly on the Harbor Islands. Fourth, Boston has two different heat maps from July 2019. I use the car campaign and never mix in the other model. Fifth, I left out Logan Airport, the Harbor Islands and tiny edge pieces.""")
    text(s, "Body list", X0, 1.8, X1 - X0, 4.9,
         ["**Area unit:** square feet, not acres", "**\u201cAverage\u201d heat field:** the 3 pm reading",
          "**Zero heat means missing:** 37 hexagons", "**Two July 2019 heat maps:** never mixed",
          "**Left out:** Logan Airport, Harbor Islands"], size=28, bullet="num", indent=0.5, space=22)

    # 7. Method
    s = d.slide("Six steps turn open city data into two short lists", seconds=60,
                source="Source: project code (src folder) and outputs. All cutoffs live in src/rules.py.", notes="""
The method has six steps. It ranks and flags places. It is not a prediction model. The heat values already come from a model built on land cover. Predicting them again from land cover would mostly copy that model. Step 1 cleans and joins the data, and keeps 553 hexagons. Step 2 ranks air temperature at 6 am, 3 pm and 7 pm. I average the three ranks and rank that average again. Step 3 builds the two lists with plain rules. Step 4 checks the plant list against recent satellite heat. Step 5 changes one rule at a time to test the lists. Step 6 writes a one-sentence reason for every flag. The dashboard runs the same rule code.""")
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

    # 8. Canopy and heat maps
    s = d.slide("Tree cover and heat mirror each other across Boston", seconds=50,
                source=f"Data: {canopy}; {heatwatch}.", notes="""
On the left is tree cover in 2024. Darker green means more cover. The southwest is leafy. The harbor edge and downtown are bare. Median cover is 24.7 percent across the 553 hexagons. On the right is my final heat rank from July 2019. Darker red means hotter. A value of 80 means hotter than 80 percent of hexagons. The pattern is almost the reverse of tree cover. The hottest places sit near the harbor and downtown. The coolest are in the leafy southwest. So one map shows where trees are, and the other where heat is.""")
    for x, head, fig in [(X0, "Tree cover, 2024", "slide_canopy_map.png"),
                         (6.88, "Heat rank, July 2019", "slide_heat_map.png")]:
        text(s, "Caption", x, 1.5, 5.85, 0.5, [head], size=22, bold=True, align=PP_ALIGN.CENTER)
        picture(s, FIG / fig, x, 2.0, 5.85, 4.85)

    # 9. Clusters
    s = d.slide("Heat clusters around the harbor", seconds=50,
                source=f"Data: {heatwatch}. Methods: Anselin (1995); Benjamini and Hochberg (1995).", notes="""
Heat is not scattered at random. It clusters. Moran's I measures how alike neighbors are. A value near 1 means neighbors are very alike. For my heat rank it is 0.917, which is very strong. Local Moran's I then finds the clusters, following Anselin (1995). Red hexagons are hot spots, which are hot places with hot neighbors. They run along the harbor, through South Boston, East Boston and Charlestown. Blue cool spots fill the southwest. I applied a false discovery rate correction, and 120 hot spots remain. And 62 of the 66 plant hexagons sit inside a hot spot.""")
    picture(s, FIG / "slide_lisa.png", X0, Y0, 6.9, Y1 - Y0, align="left")
    callout(s, 7.9, 1.85, 4.8, "0.917", "Moran's I. Near 1 means neighbors are very alike.", h=1.7)
    callout(s, 7.9, 3.75, 4.8, "62 of 66", "plant hexagons sit in a hot spot", h=1.7)

    # 10. Income
    s = d.slide("Lower income areas have less shade and more heat", seconds=60,
                source=f"Data: Boston Maps (2017); U.S. Census Bureau (n.d.); {canopy}; {heatwatch}.", notes="""
Next, I looked at income. I split the 482 hexagons with residents into five equal groups. Group 1 has the smallest low income share, and group 5 the largest. Median cover falls from 34.6 percent to 21.2 percent across the groups. The median heat rank rises from 0.24 to 0.66. So lower income areas have less shade and more heat. But the groups overlap a lot, so this is a tendency, not a rule. Here is the key point for later. Group 5 runs hotter than average. But most of it sits below the 0.80 cutoff. Only 12 of its 97 hexagons make the plant list. I come back to this on slide 15.""")
    picture(s, FIG / "slide_income.png", X0, Y0, X1 - X0, 4.45)
    text(s, "Body", X0, 6.05, X1 - X0, 0.75,
         ["Highest low income group: median heat rank 0.66, but only 12 of 97 on the plant list."], size=22)

    # 11. Rules
    s = d.slide("Two plain rules decide each list", seconds=60,
                source="Source: project rules file, src/rules.py. Cutoffs are percentiles of the 553 hexagons.", notes="""
Here are the rules in plain words. All cutoffs live in one rules file. The protect list wants leafy places that are losing trees. Leafy means 2019 cover in the top third, 31.5 percent or more. Losing means a drop of at least 1 point by 2024. Smaller changes count as noise. Tier A also lost cover from 2014 to 2019, so it comes first. The plant list wants hot places with few trees. Hot means hotter than 80 percent of hexagons. Few trees means 2024 cover in the barest fifth, 13 percent or less. Then the satellite check sets the plant tiers. Income and priority zones never enter a rule.""")
    for i, (head, body, color) in enumerate([
            ("Protect", "Leafy in 2019, and lost 1 point or more by 2024", GREEN),
            ("Plant", "Hotter than 80% of hexagons, with 13% cover or less", RED),
            ("Plant tiers", "1 still hot, 2 mixed or shore, 3 not confirmed", INK)]):
        y = 1.75 + i * 1.7
        rect(s, "Card background", X0, y, X1 - X0, 1.45)
        rect(s, "Card bar", X0, y, 0.12, 1.45, fill=color)
        text(s, "Card text", X0 + 0.4, y, 2.5, 1.45, [head], size=28, bold=True, color=color,
             anchor=MSO_ANCHOR.MIDDLE)
        text(s, "Card text", 3.6, y, X1 - 3.8, 1.45, [body], size=26, anchor=MSO_ANCHOR.MIDDLE)

    # 12. Lists map
    s = d.slide("35 places to protect in the leafy south, 66 to plant by the harbor", seconds=50,
                source=f"Data: {canopy}; {heatwatch}.", notes="""
Here are both lists on one map. They share no hexagons. Green is the protect list, with 35 hexagons. Most sit in Hyde Park, Mattapan and West Roxbury. The top one is P-28 in Hyde Park. It lost 3.0 points of cover by 2024, about 1.9 acres. Red and orange is the plant list, with 66 hexagons. They hug the harbor. South Boston and the South Boston Waterfront have 12 each. Charlestown has 9 and East Boston has 8. The top one is X-13 in South Boston. It is hotter than 99 percent of hexagons, with 2.9 percent cover.""")
    picture(s, FIG / "slide_lists_map.png", X0, Y0, 6.6, Y1 - Y0, align="left")
    callout(s, 7.6, 1.75, 5.1, "35 protect", "Hyde Park 17, Mattapan 8, West Roxbury 5", color=GREEN, h=1.9)
    callout(s, 7.6, 3.95, 5.1, "66 plant", "South Boston 12, Waterfront 12, Charlestown 9, East Boston 8",
            color=RED, h=1.9)

    # 13. Satellite check
    s = d.slide("Most plant list hexagons are still hot from space", seconds=60,
                source="Data: Earth Resources Observation and Science Center (2020), read through "
                       "Microsoft Open Source et al. (2022).", notes="""
The heat data is from 2019. So are these places still hot? I used Landsat surface heat from six clear summer scenes in 2024 and 2025. I ranked it the same way as the 2019 heat. Of the 111 hexagons hot in 2019, 78 still look hot from space. On the plant list, 47 are still hot. They form Tier 1. Another 16 are mixed or sit on the shore. There the satellite blurs water and land. They form Tier 2. Only 3 are not confirmed: AA-10, Y-9 and Y-10. All three are dense downtown blocks. My hypothesis is street level versus rooftop. Heat Watch measured air from a car, and Landsat sees roofs. A field visit could test that.""")
    picture(s, FIG / "slide_satellite.png", X0, Y0, 6.2, Y1 - Y0, align="left")
    callout(s, 7.3, 1.65, 5.4, "78 of 111", "hot hexagons from 2019 are still hot", h=1.55)
    callout(s, 7.3, 3.25, 5.4, "47, 16, 3", "plant hexagons in Tiers 1, 2 and 3", h=1.55)
    callout(s, 7.3, 4.85, 5.4, "AA-10, Y-9, Y-10", "downtown, for a field check", size=36, h=1.55)

    # 14. Sensitivity
    s = d.slide("The plant list holds up; the protect list is less stable", seconds=50,
                source="Source: project sensitivity test, 10 scenarios, one rule changed at a time.", notes="""
Do the lists hold up? I changed one rule at a time, in 10 scenarios. An overlap of 1 means the same list. The plant list is steady. Its overlap stays between 0.75 and 0.88. In all, 52 of 66 plant hexagons are core. Core means kept in all of that list's scenarios but one. The protect list is less stable, and I want to say that plainly. Its overlap runs from 0.54 to 0.81. A stricter loss cutoff of 1.5 points drops 16 hexagons. Many leafy places lost close to 1 point. Still, 28 of 35 protect hexagons are core.""")
    picture(s, FIG / "slide_sensitivity.png", X0, Y0, 7.4, Y1 - Y0, align="left")
    callout(s, 8.5, 1.8, 4.2, "52 of 66", "plant hexagons are core", color=RED, h=1.5)
    callout(s, 8.5, 3.4, 4.2, "28 of 35", "protect hexagons are core", color=GREEN, h=1.5)
    text(s, "Body", 8.5, 5.1, 4.2, 1.6, ["Core: kept in all of its list's scenarios but one."], size=20,
         color=MUTED)

    # 15. Priority zones and equity
    s = d.slide("The tool agrees with the city's priority zones and adds 40 new places", seconds=60,
                source="Data: City of Boston Department of Innovation and Technology (2025); Boston Maps (2017). "
                       "Context: Hoffman et al. (2020).", notes="""
The Urban Forest Plan marks priority zones for trees. I never used them in a rule. I compared the lists with them afterward. The plant list overlaps the zones about twice as much as the city does. That is 39 percent against 18 percent. So the tool agrees with the city. It also finds 40 plant hexagons outside the zones. Those are new places to look. Now the equity finding. Hoffman et al. (2020) showed that housing history shaped where heat falls. In Boston, lower income hexagons do run hotter than average. But in the highest low income group, only 12 of 97 make the list. So a strict heat cutoff can skip hot, lower income places. That is why equity stays as context, with an equity lens in the app. Read the plant list next to the priority zones.""")
    picture(s, FIG / "slide_priority.png", X0, Y0, 6.4, 4.4, align="left")
    callout(s, 7.4, 1.6, 5.3, "39% vs 18%", "in a priority zone: plant list vs all", color=RED, h=1.5)
    callout(s, 7.4, 3.15, 5.3, "40", "new places outside the zones", h=1.5)
    rect(s, "Card background", X0, 5.95, X1 - X0, 0.85)
    text(s, "Body", X0 + 0.25, 5.95, X1 - X0 - 0.5, 0.85,
         ["**Equity:** a strict heat cutoff can skip hot, lower income places."],
         size=24, anchor=MSO_ANCHOR.MIDDLE, space=0)

    # 16. Live demo (notes filled in below, once the backup slide numbers are known)
    demo = d.slide("Live demo: where to look first, and why", seconds=180, notes="DEMO")
    picture(demo, FIG / "demo_1_explore.png", X0, Y0, 8.7, Y1 - Y0, align="left", name="Screenshot")
    picture(demo, qr_app, 9.85, 1.75, 2.6, 2.6, name="QR code")
    text(demo, "Body", 9.4, 4.5, 3.4, 1.4, ["protect-or-plant", ".streamlit.app"], size=20, align=PP_ALIGN.CENTER,
         space=0)  # split at the dot, not at the hyphen

    # 17. Limitations
    s = d.slide("Six limits shape how planners should read the lists", seconds=50,
                source="Block scale: Ziter et al. (2019).", notes="""
The tool has six main limits. First, the heat comes from one campaign in July 2019. The satellite check helps, but it measures surfaces, not air. Second, the social data is from 2008 to 2012. That is one reason it never moves a list. Third, each hexagon is about 62 acres. Ziter et al. (2019) found the most cooling at city block scale. So the tool flags areas, and site visits pick the blocks. Fourth, the satellite heat band is coarse, so shore pixels mix water and land. Fifth, a loss of 1 point sits close to the noise between assessments. Sixth, the tool does not know where a tree can fit.""")
    lims = [("One heat campaign", "July 2019"), ("Old social data", "2008 to 2012"), ("Large tiles", "62 acres each"),
            ("Blurry at the shore", "coarse pixels"), ("Noisy small changes", "near 1 point"),
            ("No planting space data", "")]
    for i, (head, sub) in enumerate(lims):
        r, c = divmod(i, 2)
        x, y = X0 + c * 6.18, 1.75 + r * 1.68
        rect(s, "Card background", x, y, 5.95, 1.45)
        text(s, "Card text", x + 0.3, y + 0.15, 5.4, 1.2,
             [[(head, {"bold": True})]] + ([[(sub, {"color": MUTED})]] if sub else []),
             size=24, space=2, anchor=MSO_ANCHOR.MIDDLE)

    # 18. Recommendations
    s = d.slide("Start site visits where the flags are strongest", seconds=50,
                source="Source: project lists, satellite check and priority zone comparison.", notes="""
My main advice is simple. The tool flags places to look, not places to plant. So start site visits in the 47 Tier 1 plant hexagons. Check the 15 Tier A protect hexagons at the same time. They lost cover in both periods. Run a field check in AA-10, Y-9 and Y-10 to test the satellite gap. Read the plant list next to the priority zones. The 26 plant hexagons inside a zone have support from both. Add a plantable space layer before any planting plan. Rerun the tool after each new canopy assessment or heat campaign. And next, I would gather planner feedback on the live dashboard.""")
    text(s, "Body list", X0, 1.8, X1 - X0, 4.9,
         ["Visit the **47 Tier 1** plant hexagons first", "Check the **15 Tier A** protect hexagons",
          "Field check **AA-10, Y-9 and Y-10**", "Read the plant list with the priority zones",
          "Add a plantable space layer"], size=28, bullet="num", indent=0.55, space=20)

    # 19. Thank you
    s = d.slide("Thank you. Questions?", seconds=15, notes="""
Thank you for listening. The live app and the code are both public. The QR codes open them. Please try the dashboard after class. I am happy to take your questions.""")
    for x, img, head, url in [(1.6, qr_app, "Live app", "protect-or-plant.streamlit.app"),
                              (7.6, qr_code, "Code", "github.com/darpanradadiya/protect-or-plant")]:
        picture(s, img, x + 0.6, 1.8, 3.0, 3.0, name="QR code")
        text(s, "Body", x - 0.8, 4.95, 5.8, 1.3, [[(head, {"bold": True})], url], size=22, align=PP_ALIGN.CENTER,
             space=4)

    # ------------------------------------------------------------ backup
    d.slide("Backup", kind="divider", notes="Backup slides. Use them only to answer questions.")
    plant, prot, p_rows, q_rows = top10_tables()
    s = d.slide("All ten top plant hexagons are Tier 1 and core", kind="backup", source=f"Data: {canopy}; {heatwatch}.",
                notes="Backup. The first ten plant hexagons in list order.")
    table(s, X0, 1.6, X1 - X0, [0.7, 1.6, 4.4, 2.0, 1.85, X1 - X0 - 10.55],
          ["#", "Hexagon", "Neighborhood", "Hotter than", "Tree cover", "Residents"], p_rows, size=20, row_h=0.46)
    s = d.slide("All ten top protect hexagons are Tier A", kind="backup", source=f"Data: {canopy}.",
                notes="Backup. The first ten protect hexagons in list order.")
    table(s, X0, 1.6, X1 - X0, [0.7, 1.6, 3.6, 2.2, 2.4, X1 - X0 - 10.5],
          ["#", "Hexagon", "Neighborhood", "Cover 2019", "Points lost", "Acres lost"],
          [r[:4] + [r[4].lstrip("-"), r[5]] for r in q_rows], size=20, row_h=0.46)
    s = d.slide("Key data issues and how I handled them", kind="backup",
                source="Source: project findings log, 59 issues.", notes="Backup. Six of the 59 findings log issues.")
    table(s, X0, 1.6, X1 - X0, [3.0, 5.4, X1 - X0 - 8.4], ["Issue", "Evidence", "How I handled it"],
          [["Area unit", "Land sums to 30,840 acres only as square feet", "Treat as square feet"],
           ["\u201cAverage\u201d heat field", "Matches the 3 pm reading", "Labeled as 3 pm"],
           ["Zero heat", "37 hexagons, 34 on the Harbor Islands", "Missing, never cool"],
           ["Two heat products", "Car campaign versus the heat plan model", "Never mixed"],
           ["2019 cover differs", "Up to 19.4 points between assessments", "Each period uses its own change"],
           ["Clipped and special areas", "65 tiny, 51 Harbor Islands, 34 airport", "Left out, partial ones flagged"]],
          size=18, row_h=0.72)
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
    text(s, "Body list", X0, 1.8, X1 - X0, 4.9,
         ["**Global Moran's I:** one number for the whole map", "Near 1: neighbors very alike. Near 0: no pattern.",
          "Heat rank: **0.917**. Tree cover change 2019 to 2024: **0.27**",
          "**Local Moran's I:** finds hot spots and cool spots",
          "A false discovery rate correction drops likely chance hits"], size=24, bullet="dot", space=16)
    shots = [("Explore opens on both lists and the plant list", "demo_1_explore.png"),
             ("The Heat layer shows the hottest places by the harbor", "demo_2_heat.png"),
             ("The tree cover change layer shows the protect list's key input", "demo_3_change.png"),
             ("A list row click outlines the hexagon and shows its reason", "demo_4_x13_row.png"),
             ("The Protect list tab ranks Tier A first", "demo_5_protect_tab.png"),
             ("The Selected hexagon card shows each rule with a yes or no", "demo_6_p28_card.png"),
             ("Raising the hot cutoff to 85 percent drops 13 plant hexagons", "demo_7_rules_85.png"),
             ("About explains the rules, sources, data issues and limits", "demo_8_about.png")]
    first_shot = len(d.prs.slides) + 1
    for head, fig in shots:
        s = d.slide(head, kind="backup", notes="Backup screenshot of the live app, in demo order.")
        picture(s, FIG / fig, X0, 1.55, X1 - X0, 5.35, name="Screenshot")
    last_shot = len(d.prs.slides)

    # References: exact APA entries from the report, for every source the deck cites.
    refs = report_references()
    texts = [m["source"] for m in d.meta] + [m["notes"] for m in d.meta]
    keys = sorted(cited_keys(texts, refs), key=lambda k: k[0].lower())
    half = math.ceil(len(keys) / 2)
    for part, chunk in enumerate([keys[:half], keys[half:]], start=1):
        s = d.slide(f"References ({part} of 2)", kind="backup", notes="Backup. APA 7 references for the slides.")
        text(s, "References", X0, 1.6, X1 - X0, 5.25, [refs[k] for k in chunk], size=14, bullet="hang", indent=0.45,
             space=7)

    # Demo notes, with the backup slide numbers.
    demo_notes = DEMO.format(first=first_shot, last=last_shot).strip()
    demo.notes_slide.notes_text_frame.text = "Target time: 3:00\n" + demo_notes
    d.meta[15]["notes"] = demo_notes
    d.meta[15]["cited"] = []
    d.refs_used = keys
    return d


DEMO = """
Before the talk: open the live app 10 minutes early, on Explore, full screen.
Let me show you the live dashboard.
Step 1, Explore. Read the top line: find places to check first. Point at the four numbers. 553 hexagons are screened. 35 are on the protect list and 66 on the plant list. About 89,021 people live in the listed hexagons.
Step 2, layers. Click Heat in the map layer bar. The harbor lights up in dark red. Click Tree cover change. Brown lost cover, and green gained. This is the protect list's key input. Click Lists to go back.
Step 3, the plant list. The Plant list tab is open. Click the first row, X-13. The map outlines X-13 in South Boston. Its full reason shows under the table. It is hotter than 9 in 10 hexagons, with only 3 percent tree cover. It is also still hot from space.
Step 4, a protect hexagon. Click P-28 on the map, in Hyde Park near the bottom. The Selected hexagon tab opens. Each rule has a line with a yes or a no. Leafy in 2019: yes, with 34.3 percent cover. Losing trees: yes, down 3.0 points. It also lost cover from 2014 to 2019, so it is Tier A. Both plant rules say no. Anyone can see why it is listed.
Step 5, the Rules lab. Click Rules lab in the top bar. Move the hot cutoff slider to 85 percent. The plant list drops from 66 to 53. The 13 dropped hexagons show in white with a dark edge. None are added. Press Reset to the official cutoffs. The official lists never change here.
If the app is slow: wait no more than 20 seconds. Say that free apps can be slow to wake. Then switch to the backup screenshots on slides {first} to {last}. They show the same steps in the same order.
"""


def clock(sec: int) -> str:
    return f"{sec // 60}:{sec % 60:02d}"


def write_script(d: Deck) -> None:
    main = [m for m in d.meta if m["kind"] == "main"]
    total = sum(m["seconds"] for m in main)
    lines = ["# Protect or Plant: speaker script", "",
             "**Open the live app 10 minutes before the talk:** " + APP_URL + ". Free Streamlit apps sleep when "
             "nobody uses them. Waking one can take a minute. Leave it open on Explore, at full screen, in its "
             "own browser tab.", "",
             f"Planned time: {clock(total)} for {len(main)} main slides, including a {clock(180)} live demo "
             "(slide 16). Backup slides follow a Backup divider. If the app is slow during the demo, use the backup "
             "screenshots.", "",
             "Built from the same notes as the slides by `src/build_presentation.py`. Do not edit this file by "
             "hand. Edit the notes in the build script, then rebuild.", "",
             "| Slide | Title | Target | Starts at |", "|---|---|---|---|"]
    t = 0
    for m in main:
        lines.append(f"| {m['n']} | {m['title']} | {clock(m['seconds'])} | {clock(t)} |")
        t += m["seconds"]
    lines += [f"| | Total | {clock(total)} | |", ""]
    t = 0
    for m in main:
        lines += [f"## Slide {m['n']}: {m['title']}", "",
                  f"Target time: {clock(m['seconds'])}. Starts at {clock(t)}.", ""]
        for para in m["notes"].split("\n"):
            lines += [para, ""]
        t += m["seconds"]
    SCRIPT.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main() -> None:
    d = build()
    OUT.mkdir(parents=True, exist_ok=True)
    d.prs.save(DECK)
    write_script(d)
    main_n = sum(m["kind"] == "main" for m in d.meta)
    total = sum(m["seconds"] for m in d.meta if m["kind"] == "main")
    print(f"{DECK.relative_to(ROOT)}: {len(d.prs.slides)} slides ({main_n} main), planned {clock(total)}")
    print(f"references used: {len(d.refs_used)}")
    print(SCRIPT.relative_to(ROOT))


if __name__ == "__main__":
    main()
