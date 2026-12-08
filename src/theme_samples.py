"""Two theme samples for the final sponsor presentation (assignment 14.2), so the group can pick one.

Run:  .venv/bin/python -I src/theme_samples.py   (rendering uses macOS Quick Look, outside a sandbox)
      Add --no-render to build only the .pptx.

Theme A, "Light": white slides, dark gray text, a slim gray accent under each action title, a thin footer.
Theme B, "Bold": a dark slate title band, white body, full dark title and section slides.
Both: 16:9, Arial, action titles (a full-sentence claim on every content slide), one 12-column grid with
0.6 inch margins, body text 20 pt or more, footers 12 pt, few colors. Green and red appear only for the protect
and plant lists. Figures keep the report's plot_style colors. Tiers carry text labels, never color alone.

Four slides per theme: title (group, course, sponsor, date, QR code to the live app), a section divider
("Part 2 of 4"), a chart slide (the lists map) and a number slide (the satellite check).

Writes, in submissions/14.2_Final_Presentation_to_Sponsor/ (not tracked):
- theme_samples.pptx   the eight slides, A1 to A4 then B1 to B4
- theme_samples.pdf    the renders, Theme A and Theme B side by side: an overview page, then one page per slide
Copies of the renders and of the PDF pages go to reports/figures/step10/ for the review PDF.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

from src import plot_style as ps  # noqa: E402

OUT = ROOT / "submissions" / "14.2_Final_Presentation_to_Sponsor"
DECK = OUT / "theme_samples.pptx"
PDF = OUT / "theme_samples.pdf"
SHOTS = ROOT / "reports" / "figures" / "step10"
FIG = ROOT / "presentation" / "figures"
QR = FIG / "qr_app.png"  # built by src/build_presentation.py
W, H = 13.333, 7.5
X0, X1 = 0.6, 12.733
FONT = "Arial"
INK, MUTED, RULE, CARD = "222222", "6b6b6b", "d0d0d0", "f3f3f3"
ACCENT = ps.UI_ACCENT.lstrip("#")                   # neutral gray, the dashboard accent
SLATE, SLATE_LIGHT, ON_SLATE = "1f2d3d", "5a6b7d", "c9d3dd"  # Theme B band; white on it has a 14:1 contrast
GREEN = ps.LIST_COLOR["protect_dark"].lstrip("#")
RED = ps.LIST_COLOR["plant_dark"].lstrip("#")
GROUP = "Project Group 2"
NAMES = "Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen"
PARTS = ["The question", "Data and method", "Results", "Demo and advice"]
CANOPY_SRC = "Data: City of Boston Parks and Recreation (2026b); Museum of Science, Boston (2019)."
SAT_SRC = ("Data: Earth Resources Observation and Science Center (2020), read through Microsoft Open Source "
           "et al. (2022).")
LISTS_TITLE = "35 places to protect in the leafy south, 66 to plant by the harbor"
SAT_TITLE = "47 of 66 plant hexagons are still hot from space"
THEMES = {"A": "Theme A: Light, with a slim accent", "B": "Theme B: Bold, with a dark title band"}


# ---------------------------------------------------------------- helpers
def rgb(h: str) -> RGBColor:
    return RGBColor.from_string(h.upper())


def rect(slide, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE, line=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fill)
    if line:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(2)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    return s


def text(slide, x, y, w, h, lines, size=20, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         space=6):
    """lines: strings, or lists of (text, {size, bold, color}) runs."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space)
        for run, fmt in ([(line, {})] if isinstance(line, str) else line):
            r = p.add_run()
            r.text = run
            r.font.name = FONT
            r.font.size = Pt(fmt.get("size", size))
            r.font.bold = fmt.get("bold", bold)
            r.font.color.rgb = rgb(fmt.get("color", color))
    return tb


def picture(slide, path: Path, x, y, w, h):
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    return slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw),
                                    Inches(ph))


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


# ---------------------------------------------------------------- shared slide parts
def content_frame(slide, theme: str, title: str, number: int, source: str = "") -> None:
    """Action title, footer and slide number, in the theme's style."""
    if theme == "A":
        text(slide, X0, 0.35, X1 - X0, 0.95, [title], size=30, bold=True, anchor=MSO_ANCHOR.BOTTOM)
        rect(slide, X0, 1.42, X1 - X0, 0.015, RULE)
        rect(slide, X0, 1.39, 1.1, 0.07, ACCENT)
        rect(slide, X0, 6.98, X1 - X0, 0.01, RULE)
        text(slide, X0, 7.05, 8, 0.3, [f"Protect or Plant  |  {GROUP}"], size=12, color=MUTED)
        text(slide, X1 - 1, 7.05, 1, 0.3, [str(number)], size=12, color=MUTED, align=PP_ALIGN.RIGHT)
    else:
        rect(slide, 0, 0, W, 1.5, SLATE)
        text(slide, X0, 0.2, X1 - X0, 1.1, [title], size=30, bold=True, color="FFFFFF", anchor=MSO_ANCHOR.MIDDLE)
        text(slide, X0, 7.05, 8, 0.3, [f"Protect or Plant  |  {GROUP}"], size=12, color=MUTED)
        rect(slide, X1 - 0.45, 6.98, 0.45, 0.4, SLATE)
        text(slide, X1 - 0.45, 6.98, 0.45, 0.4, [str(number)], size=12, color="FFFFFF", bold=True,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    if source:
        text(slide, X0, 6.62, X1 - X0, 0.3, [source], size=12, color=MUTED)


def title_slide(prs, theme: str) -> None:
    s = blank(prs)
    dark = theme == "B"
    if dark:
        rect(s, 0, 0, W, H, SLATE)
    ink, muted = ("FFFFFF", ON_SLATE) if dark else (INK, MUTED)
    text(s, X0, 1.5, 8.7, 1.0, ["Protect or Plant"], size=54, bold=True, color=ink, anchor=MSO_ANCHOR.BOTTOM)
    text(s, X0, 2.6, 8.7, 0.6, ["A screening tool for Boston's tree canopy and heat"], size=26, color=muted)
    rect(s, X0, 3.45, 1.6, 0.07, "FFFFFF" if dark else ACCENT)
    text(s, X0, 3.8, 8.7, 2.6, [
        [(GROUP, {"bold": True, "size": 24, "color": ink})],
        [(NAMES, {"size": 20, "color": ink})],
        [("ALY6980 Capstone, Fall 2026  |  Sponsor: Prof. Roy Wada", {"size": 20, "color": muted})],
        [("December 2026", {"size": 20, "color": muted})]], space=10)
    if dark:
        rect(s, 9.45, 1.6, 3.2, 3.2, "FFFFFF", shape=MSO_SHAPE.ROUNDED_RECTANGLE).adjustments[0] = 0.06
        picture(s, QR, 9.6, 1.75, 2.9, 2.9)
    else:
        picture(s, QR, 9.45, 1.6, 3.2, 3.2)
    text(s, 9.1, 5.0, 3.9, 0.9, ["Scan for the live dashboard", "protect-or-plant.streamlit.app"], size=16,
         color=muted, align=PP_ALIGN.CENTER, space=2)


def divider(prs, theme: str, part: int = 2) -> None:
    s = blank(prs)
    dark = theme == "B"
    name = PARTS[part - 1]
    blurb = "How we cleaned the data, ranked heat and built two lists"
    if dark:
        rect(s, 0, 0, W, H, SLATE)
        text(s, X0, 0.9, 3.2, 3.6, [str(part)], size=200, bold=True, color=SLATE_LIGHT, anchor=MSO_ANCHOR.MIDDLE)
        x = 3.9
        text(s, x, 1.6, X1 - x, 0.5, [f"PART {part} OF {len(PARTS)}"], size=20, bold=True, color=ON_SLATE)
        text(s, x, 2.15, X1 - x, 1.0, [name], size=48, bold=True, color="FFFFFF")
        text(s, x, 3.2, X1 - x, 0.9, [blurb], size=24, color=ON_SLATE)
    else:
        rect(s, X0, 1.55, 0.07, 2.6, ACCENT)
        text(s, 0.95, 1.55, X1 - 0.95, 0.5, [f"PART {part} OF {len(PARTS)}"], size=20, bold=True, color=MUTED)
        text(s, 0.95, 2.1, X1 - 0.95, 1.0, [name], size=48, bold=True)
        text(s, 0.95, 3.15, X1 - 0.95, 0.9, [blurb], size=24, color=MUTED)
    # Progress tracker: four parts of about 5 minutes. The current one is marked by weight and fill, not color.
    gap = 0.25
    seg = (X1 - X0 - gap * 3) / 4
    for i, label in enumerate(PARTS, start=1):
        x = X0 + (i - 1) * (seg + gap)
        here = i == part
        if dark:
            fill, ink = ("FFFFFF", "FFFFFF") if here else (SLATE_LIGHT, ON_SLATE)
        else:
            fill, ink = (ACCENT, INK) if here else (RULE, MUTED)
        rect(s, x, 5.45, seg, 0.1 if here else 0.05, fill)
        text(s, x, 5.7, seg, 0.9, [[(f"{i}  ", {"bold": True}), (label, {"bold": here})]], size=20, color=ink)
    text(s, X0, 6.75, X1 - X0, 0.4, ["Four parts, about 5 minutes each"], size=14,
         color=ON_SLATE if dark else MUTED)


def chart_slide(prs, theme: str) -> None:
    s = blank(prs)
    content_frame(s, theme, LISTS_TITLE, 12, CANOPY_SRC)
    picture(s, FIG / "slide_lists_map.png", X0, 1.65, 6.6, 4.9)
    x, w = 7.65, X1 - 7.65
    for y, num, color, label in [(1.85, "35 protect", GREEN, "Hyde Park 17, Mattapan 8, West Roxbury 5"),
                                 (4.0, "66 plant", RED, "South Boston 12, Waterfront 12, Charlestown 9, East Boston 8")]:
        if theme == "B":
            rect(s, x, y, w, 1.85, CARD)
            rect(s, x, y, 0.09, 1.85, color)
            text(s, x + 0.35, y + 0.2, w - 0.55, 1.5,
                 [[(num, {"bold": True, "size": 40, "color": color})], [(label, {"size": 20})]], space=4)
        else:
            rect(s, x, y + 0.08, 0.07, 1.6, color)
            text(s, x + 0.3, y, w - 0.3, 1.8,
                 [[(num, {"bold": True, "size": 40, "color": color})], [(label, {"size": 20})]], space=4)


def number_slide(prs, theme: str) -> None:
    s = blank(prs)
    content_frame(s, theme, SAT_TITLE, 13, SAT_SRC)
    cards = [("47", "Tier 1", "Still hot in 2024 and 2025 satellite data"),
             ("16", "Tier 2", "Mixed, or on the shore where the satellite blurs"),
             ("3", "Tier 3", "Not confirmed: three hexagons near downtown, for a field check")]
    gap = 0.4
    cw = (X1 - X0 - 2 * gap) / 3
    for i, (num, tier, label) in enumerate(cards):
        x = X0 + i * (cw + gap)
        y, h = 1.95, 3.45
        if theme == "B":
            rect(s, x, y, cw, h, CARD)
            rect(s, x, y, cw, 0.1, RED)
            numc = SLATE
        else:
            rect(s, x, y, cw, h, "FFFFFF", line=RULE)
            rect(s, x, y, 0.07, h, RED)
            numc = INK
        text(s, x + 0.35, y + 0.3, cw - 0.6, 1.4, [num], size=80, bold=True, color=numc, anchor=MSO_ANCHOR.BOTTOM)
        text(s, x + 0.35, y + 1.8, cw - 0.6, 1.5,
             [[(tier, {"bold": True, "color": RED})], [(label, {})]], size=20, space=4)
    text(s, X0, 5.75, X1 - X0, 0.6, ["Of 111 hexagons hot in 2019, 78 still look hot from space."], size=22,
         color=MUTED)


# ---------------------------------------------------------------- build, render, compose
def build() -> Path:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    for theme in THEMES:
        title_slide(prs, theme)
        divider(prs, theme)
        chart_slide(prs, theme)
        number_slide(prs, theme)
    OUT.mkdir(parents=True, exist_ok=True)
    prs.save(DECK)
    return DECK


def render(width: int = 1600) -> list[Path]:
    """One PNG per slide with Quick Look, which draws only the first slide of a file."""
    n = len(Presentation(DECK).slides)
    SHOTS.mkdir(parents=True, exist_ok=True)
    paths = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for i in range(n):
            prs = Presentation(DECK)
            ids = prs.slides._sldIdLst
            for j, sld in enumerate(list(ids)):
                if j != i:
                    ids.remove(sld)
            theme, k = ("A", i + 1) if i < 4 else ("B", i - 3)
            one = tmp / f"theme_{theme}{k}.pptx"
            prs.save(one)
            subprocess.run(["qlmanage", "-t", "-s", str(width), "-o", str(tmp), str(one)], check=True,
                           capture_output=True, timeout=60)
            png = SHOTS / f"theme_{theme}{k}.png"
            shutil.move(tmp / f"{one.name}.png", png)
            paths.append(png)
    return paths


def compose(paths: list[Path]) -> Path:
    """Landscape pages: an overview of all eight, then each slide type with A and B side by side."""
    font = "/System/Library/Fonts/Supplemental/Arial.ttf"
    bold = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
    f_big, f_mid, f_small = (ImageFont.truetype(bold, 44), ImageFont.truetype(bold, 30),
                             ImageFont.truetype(font, 24))
    shots = {p.stem.split("_")[1]: Image.open(p).convert("RGB") for p in paths}
    kinds = ["Title slide", "Section divider", "Chart slide (lists map)", "Number slide (satellite check)"]
    PW, PH, M = 3300, 2550, 110  # 11 x 8.5 inches at 300 dpi
    pages = []

    def frame(img, w):
        img = img.resize((w, round(w * img.height / img.width)))
        out = Image.new("RGB", (img.width + 4, img.height + 4), "#b0b0b0")
        out.paste(img, (2, 2))
        return out

    # overview: one row per slide type, Theme A left and Theme B right
    pg = Image.new("RGB", (PW, PH), "white")
    d = ImageDraw.Draw(pg)
    d.text((M, M - 40), "Protect or Plant: two theme samples for the final presentation", font=f_big, fill="#222222")
    d.text((M, M + 20), f"{GROUP}. ALY6980 Capstone, Fall 2026. Pick one theme for the final 4-part deck.",
           font=f_small, fill="#6b6b6b")
    tw, label_w, gap = 900, 440, 60
    x_l = (PW - label_w - 2 * (tw + 4) - gap) // 2
    x_a = x_l + label_w
    x_b = x_a + tw + 4 + gap
    top = M + 120
    for c, theme in enumerate("AB"):
        d.text(((x_a, x_b)[c], top), THEMES[theme], font=f_mid, fill="#222222")
    for r, kind in enumerate(kinds):
        y = top + 55 + r * 545
        d.text((x_l, y + 230), kind.replace(" (", "\n("), font=f_small, fill="#6b6b6b", spacing=8)
        for c, theme in enumerate("AB"):
            pg.paste(frame(shots[f"{theme}{r + 1}"], tw), ((x_a, x_b)[c], y))
    pages.append(pg)
    col_w = (PW - 3 * M) // 2
    # one page per slide type
    for r, kind in enumerate(kinds):
        pg = Image.new("RGB", (PW, PH), "white")
        d = ImageDraw.Draw(pg)
        d.text((M, M - 20), kind, font=f_big, fill="#222222")
        for c, theme in enumerate("AB"):
            x = M + c * (col_w + M)
            img = frame(shots[f"{theme}{r + 1}"], col_w)
            y = (PH - img.height) // 2
            d.text((x, y - 60), THEMES[theme], font=f_mid, fill="#222222")
            pg.paste(img, (x, y))
        pages.append(pg)
    pages[0].save(PDF, save_all=True, append_images=pages[1:], resolution=300)
    for i, pg in enumerate(pages):  # smaller copies for the review PDF
        name = "theme_overview" if i == 0 else f"theme_pair_{i}"
        pg.resize((PW // 2, PH // 2)).save(SHOTS / f"{name}.png")
    return PDF


if __name__ == "__main__":
    print("wrote", build().relative_to(ROOT))
    if "--no-render" not in sys.argv:
        shots = render()
        print("rendered", len(shots), "slides to", SHOTS.relative_to(ROOT))
        out = compose(shots)
        print("wrote", out.relative_to(ROOT), f"({out.stat().st_size / 1e6:.1f} MB)")
