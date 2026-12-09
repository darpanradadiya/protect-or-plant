"""Build one review PDF per step from a short Markdown spec. Python only (reportlab), no LaTeX.

Run:  .venv/bin/python -I src/make_pdf_report.py reports/pdf/specs/step5.md

Spec format
-----------
Front matter: the first lines, up to a line that is exactly ---
    title: Step 5 review
    subtitle: One line under the title
    output: reports/pdf/step5_review.pdf

Body: a small Markdown subset
    # Section, ## Subsection, ### Minor heading
    Paragraphs, "- " bullets (indent 2 spaces for a second level), "1. " numbered items
    **bold**, *italic*, `code`, [text](link), Markdown tables (| a | b |), ``` code blocks

Directives, one per line:
    @figure PATH | CAPTION [| width=0.8]      image at about 150 dpi, numbered, with a caption
    @table PATH.csv | TITLE [| rows=15] [| cols=a,b,c] [| decimals=2]
                                              CSV table; rows=N keeps the first N and says how many were cut
    @findings 4  (or 1-4, or 3,4)             rows of reports/findings_log.md for those steps
    @include PATH[#Heading]                   a Markdown file, or one ## or # section of it
    @files REV1 [REV2]                        files added, changed or removed between two git revisions.
                                              REV1 may be EMPTY (the empty tree). Without REV2 the working
                                              tree is used, untracked files included.
    @pagebreak
"""

from __future__ import annotations

import html
import io
import os
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "mpl"))

import matplotlib  # noqa: E402  (only for the bundled DejaVu fonts)
import pandas as pd  # noqa: E402
from PIL import Image as PILImage  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_LEFT  # noqa: E402
from reportlab.lib.pagesizes import letter  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import inch  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (  # noqa: E402
    BaseDocTemplate, Frame, Image, KeepTogether, PageBreak, PageTemplate, Paragraph, Preformatted, Spacer, Table,
    TableStyle,
)

FINDINGS = ROOT / "reports" / "findings_log.md"
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
DPI = 150
MAX_MB = 20
PAGE_W, PAGE_H = letter
MARGIN = 0.75 * inch
TEXT_W = PAGE_W - 2 * MARGIN
INK = colors.HexColor("#222222")
MUTED = colors.HexColor("#6b6b6b")
RULE = colors.HexColor("#bdbdbd")
HEAD_BG = colors.HexColor("#eeeeee")
ACCENT = colors.HexColor("#00734a")


# ---------------------------------------------------------------- fonts and styles
def register_fonts() -> None:
    ttf = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    faces = {"DejaVu": "DejaVuSans.ttf", "DejaVu-Bold": "DejaVuSans-Bold.ttf",
             "DejaVu-Oblique": "DejaVuSans-Oblique.ttf", "DejaVu-BoldOblique": "DejaVuSans-BoldOblique.ttf",
             "DejaVuMono": "DejaVuSansMono.ttf"}
    for name, file in faces.items():
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(ttf / file)))
    pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu-Oblique",
                                  boldItalic="DejaVu-BoldOblique")


def styles() -> dict[str, ParagraphStyle]:
    base = ParagraphStyle("body", fontName="DejaVu", fontSize=9.5, leading=13, textColor=INK, alignment=TA_LEFT,
                          spaceAfter=5)
    return {
        "body": base,
        "title": ParagraphStyle("title", parent=base, fontName="DejaVu-Bold", fontSize=20, leading=25, spaceAfter=6),
        "subtitle": ParagraphStyle("subtitle", parent=base, fontSize=11, leading=15, textColor=MUTED, spaceAfter=3),
        "h1": ParagraphStyle("h1", parent=base, keepWithNext=1, fontName="DejaVu-Bold", fontSize=15, leading=19, spaceBefore=10,
                             spaceAfter=7, textColor=ACCENT),
        "h2": ParagraphStyle("h2", parent=base, keepWithNext=1, fontName="DejaVu-Bold", fontSize=12, leading=16, spaceBefore=8,
                             spaceAfter=4),
        "h3": ParagraphStyle("h3", parent=base, keepWithNext=1, fontName="DejaVu-Bold", fontSize=10, leading=14, spaceBefore=6,
                             spaceAfter=3),
        "bullet": ParagraphStyle("bullet", parent=base, leftIndent=14, bulletIndent=4, spaceAfter=2.5),
        "bullet2": ParagraphStyle("bullet2", parent=base, leftIndent=28, bulletIndent=18, spaceAfter=2),
        "caption": ParagraphStyle("caption", parent=base, fontName="DejaVu-Oblique", fontSize=8.5, leading=11.5,
                                  textColor=MUTED, spaceBefore=3, spaceAfter=12),
        "note": ParagraphStyle("note", parent=base, fontName="DejaVu-Oblique", fontSize=8, leading=10.5,
                               textColor=MUTED, spaceBefore=2, spaceAfter=10),
        "cell": ParagraphStyle("cell", parent=base, fontSize=7.6, leading=9.6, spaceAfter=0),
        "cellhead": ParagraphStyle("cellhead", parent=base, fontName="DejaVu-Bold", fontSize=7.6, leading=9.6,
                                   spaceAfter=0),
        "code": ParagraphStyle("code", parent=base, fontName="DejaVuMono", fontSize=7.8, leading=10,
                               backColor=colors.HexColor("#f6f6f6"), borderPadding=4, spaceAfter=8),
    }


# ---------------------------------------------------------------- inline markup
def inline(text: str) -> str:
    """Markdown inline subset to reportlab paragraph markup."""
    codes: list[str] = []

    def keep(m: re.Match) -> str:
        codes.append(html.escape(m.group(1), quote=False))
        return f"\x00{len(codes) - 1}\x00"

    t = re.sub(r"`([^`]+)`", keep, text)
    t = html.escape(t, quote=False)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    t = re.sub(r"\x00(\d+)\x00", lambda m: f'<font name="DejaVuMono" size="8">{codes[int(m.group(1))]}</font>', t)
    return t


# ---------------------------------------------------------------- building blocks

def renamed_since(paths: list[str]) -> dict[str, str]:
    """Paths the repo now ignores, mapped to the name git sees them renamed to.

    A file that was later kept under a new tracked name shows under that name.
    """
    def run(*a: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)

    ignored = run("check-ignore", "--no-index", *paths).stdout.split() if paths else []
    out = {}
    for f in ignored:
        last = run("log", "-1", "--format=%H", "--", f).stdout.strip()
        if not last:
            continue
        base = last if run("cat-file", "-e", f"{last}:{f}").returncode == 0 else f"{last}^"
        for ln in run("diff", "--cached", "-M", "--name-status", "--diff-filter=R", base).stdout.splitlines():
            parts = ln.split("\t")
            if len(parts) == 3 and parts[1] == f:
                out[f] = parts[2]
    return out

class Builder:
    def __init__(self, spec: Path):
        register_fonts()
        self.S = styles()
        self.spec = spec
        self.meta: dict[str, str] = {}
        self.story: list = []
        self.n_fig = 0
        self.n_tab = 0
        self.warnings: list[str] = []

    # tables ----------------------------------------------------------
    def table(self, rows: list[list[str]], widths: list[float] | None = None, header: bool = True) -> Table:
        n_cols = max(len(r) for r in rows)
        rows = [r + [""] * (n_cols - len(r)) for r in rows]
        if widths is None:
            widths = self.auto_widths(rows, header)
        cells = []
        for i, r in enumerate(rows):
            st = self.S["cellhead"] if (header and i == 0) else self.S["cell"]
            cells.append([Paragraph(str(v), st) for v in r])
        t = Table(cells, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
        style = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.25, RULE),
                 ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                 ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
        if header:
            style += [("BACKGROUND", (0, 0), (-1, 0), HEAD_BG), ("LINEBELOW", (0, 0), (-1, 0), 0.6, MUTED)]
        t.setStyle(TableStyle(style))
        return t

    def auto_widths(self, rows: list[list[str]], header: bool) -> list[float]:
        """Column widths: never break a word if it can be helped, then share the rest by text length."""
        n_cols = len(rows[0])
        pad = 7.0
        natural, minword = [0.0] * n_cols, [0.0] * n_cols
        def width(text: str, font: str) -> float:
            """Width of an inline-formatted cell; code spans are measured in the mono font at its own size."""
            total = 0.0
            for code, plain in re.findall(r'<font name="DejaVuMono" size="8">(.*?)</font>|([^<]+|<[^>]+>)', text):
                if code:
                    total += pdfmetrics.stringWidth(html.unescape(code), "DejaVuMono", 8)
                elif not plain.startswith("<"):
                    total += pdfmetrics.stringWidth(html.unescape(plain), font, 7.6)
            return total

        for i, r in enumerate(rows):
            font = "DejaVu-Bold" if (header and i == 0) else "DejaVu"
            for c in range(n_cols):
                cell = str(r[c])
                natural[c] = max(natural[c], min(width(cell, font) + pad, 3.4 * inch))
                for word in re.split(r"\s+(?![^<]*>)", cell) or [""]:
                    minword[c] = max(minword[c], width(word, font) + pad)
        natural = [max(n, m) for n, m in zip(natural, minword)]
        if sum(natural) <= TEXT_W:
            return natural
        spare = TEXT_W - sum(minword)
        if spare <= 0:
            return [TEXT_W * m / sum(minword) for m in minword]
        grow = [n - m for n, m in zip(natural, minword)]
        return [m + spare * g / sum(grow) for m, g in zip(minword, grow)]

    def markdown_table(self, lines: list[str]) -> None:
        rows = []
        for ln in lines:
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                continue
            rows.append([inline(c) for c in cells])
        if rows:
            self.story += [self.table(rows), Spacer(1, 8)]

    def csv_table(self, args: list[str]) -> None:
        path = ROOT / args[0]
        title = args[1] if len(args) > 1 else path.stem
        opts = dict(a.split("=", 1) for a in args[2:] if "=" in a)
        df = pd.read_csv(path)
        if "cols" in opts:
            df = df[[c.strip() for c in opts["cols"].split(",")]]
        n = len(df)
        keep = int(opts["rows"]) if "rows" in opts else n
        dec = int(opts.get("decimals", 2))
        shown = df.head(keep)

        def fmt(v) -> str:
            if pd.isna(v):
                return ""
            if isinstance(v, bool):
                return "yes" if v else "no"
            if isinstance(v, int) or (isinstance(v, float) and float(v).is_integer() and abs(v) >= 1000):
                return f"{int(v):,d}"
            if isinstance(v, float):
                return f"{v:,.{dec}f}"
            return inline(str(v))

        rows = [[inline(str(c)) for c in shown.columns]] + [[fmt(v) for v in r] for r in shown.itertuples(index=False)]
        self.n_tab += 1
        self.story.append(Paragraph(f"<b>Table {self.n_tab}.</b> {inline(title)}", self.S["h3"]))
        self.story.append(self.table(rows))
        note = f"Source: {args[0]}."
        if keep < n:
            note += f" Showing the first {keep} of {n} rows; {n - keep} rows cut. The full table is in the CSV."
        self.story.append(Paragraph(inline(note), self.S["note"]))

    # figures ---------------------------------------------------------
    def figure(self, args: list[str]) -> None:
        path = ROOT / args[0]
        caption = args[1] if len(args) > 1 else ""
        opts = dict(a.split("=", 1) for a in args[2:] if "=" in a)
        if not path.exists():
            self.warnings.append(f"missing figure {args[0]}")
            self.story.append(Paragraph(inline(f"Missing figure: `{args[0]}`"), self.S["note"]))
            return
        im = PILImage.open(path)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = PILImage.new("RGB", im.size, "white")
            bg.paste(im, mask=im.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        w_px, h_px = im.size
        aspect = h_px / w_px
        max_w = TEXT_W * float(opts.get("width", 1.0))
        max_h = float(opts.get("max_height", 6.9)) * inch
        w = max_w
        h = w * aspect
        if h > max_h:
            h = max_h
            w = h / aspect
        target = int(round(w / 72 * DPI))
        if w_px > target:
            im = im.resize((target, max(1, int(round(target * aspect)))), PILImage.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=True)
        if buf.tell() > 700_000:  # screenshots and photos: JPEG is much smaller
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=88, optimize=True)
        buf.seek(0)
        self.n_fig += 1
        img = Image(buf, width=w, height=h)
        img.hAlign = "LEFT"
        cap = Paragraph(f"<b>Figure {self.n_fig}.</b> {inline(caption)} "
                        f'<font color="#8a8a8a">({html.escape(path.name)})</font>', self.S["caption"])
        self.story.append(KeepTogether([img, cap]))

    # findings --------------------------------------------------------
    def findings(self, arg: str) -> None:
        steps: set[int] = set()
        for part in arg.split(","):
            part = part.strip()
            if "-" in part:
                a, b = part.split("-")
                steps |= set(range(int(a), int(b) + 1))
            elif part:
                steps.add(int(part))
        rows = [["ID", "Step", "What", "Evidence", "How handled"]]
        for ln in FINDINGS.read_text(encoding="utf-8").splitlines():
            if not re.match(r"\|\s*F\d+\s*\|", ln):
                continue
            cells = [c.strip() for c in ln.strip().strip("|").split(" | ")]
            if len(cells) >= 5 and cells[1].isdigit() and int(cells[1]) in steps:
                rows.append([inline(c) for c in cells[:5]])
        if len(rows) == 1:
            self.story.append(Paragraph("No findings log rows for this step.", self.S["body"]))
            return
        rest = TEXT_W - 0.42 * inch - 0.36 * inch
        widths = [0.42 * inch, 0.36 * inch, rest * 0.28, rest * 0.38, rest * 0.34]
        self.story += [self.table(rows, widths), Paragraph(
            inline(f"{len(rows) - 1} row{'' if len(rows) == 2 else 's'} from `reports/findings_log.md`."), self.S["note"])]

    # include ---------------------------------------------------------
    def include(self, arg: str) -> None:
        path_s, _, heading = arg.partition("#")
        text = (ROOT / path_s.strip()).read_text(encoding="utf-8")
        if heading:
            lines = text.splitlines()
            start = next(i for i, ln in enumerate(lines) if re.match(r"#+\s+" + re.escape(heading.strip()) + r"\s*$", ln))
            level = len(lines[start]) - len(lines[start].lstrip("#"))
            end = next((j for j in range(start + 1, len(lines))
                        if re.match(r"#{1,%d}\s" % level, lines[j])), len(lines))
            text = "\n".join(lines[start + 1:end])
        # shift included headings down so they sit under the current section
        shifted = []
        for ln in text.splitlines():
            m = re.match(r"(#+)\s+(.*)", ln)
            shifted.append(("#" * min(len(m.group(1)) + 1, 3) + " " + m.group(2)) if m else ln)
        self.body(shifted)

    # files -----------------------------------------------------------
    def files(self, args: list[str]) -> None:
        rev1 = EMPTY_TREE if args[0] == "EMPTY" else args[0]
        cmd = ["git", "-C", str(ROOT), "diff", "--name-status", rev1] + ([args[1]] if len(args) > 1 else [])
        out = subprocess.run(cmd, capture_output=True, text=True)
        if out.returncode != 0:
            self.warnings.append(f"git failed: {out.stderr.strip()}")
            self.story.append(Paragraph(inline(f"Could not list files (`{' '.join(cmd[3:])}` failed)."),
                                        self.S["note"]))
            return
        status = {"A": "added", "M": "changed", "D": "removed"}
        items = []
        for ln in out.stdout.splitlines():
            parts = ln.split("\t")
            code = parts[0][0]
            items.append((status.get(code, "renamed" if code == "R" else code), parts[-1]))
        if len(args) == 1:
            untracked = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--others", "--exclude-standard"],
                                       capture_output=True, text=True).stdout.splitlines()
            items += [("added", f) for f in untracked]
        out_pdf = self.meta.get("output", "")
        new_name = renamed_since([f for _, f in items])
        items = sorted({(s, new_name.get(f, f)) for s, f in items if f != out_pdf}, key=lambda x: x[1])
        if not items:
            self.story.append(Paragraph("No files changed.", self.S["body"]))
            return
        rows = [["Status", "File"]] + [[s, inline(f"`{f}`")] for s, f in items]
        self.story += [self.table(rows, [0.8 * inch, TEXT_W - 0.8 * inch]),
                       Paragraph(f"{len(items)} files.", self.S["note"])]

    # body ------------------------------------------------------------
    def body(self, lines: list[str]) -> None:
        para: list[str] = []
        i = 0

        def flush() -> None:
            if para:
                self.story.append(Paragraph(inline(" ".join(para)), self.S["body"]))
                para.clear()

        while i < len(lines):
            ln = lines[i].rstrip()
            s = ln.strip()
            if not s:
                flush()
            elif s.startswith("```"):
                flush()
                block = []
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    block.append(lines[i])
                    i += 1
                self.story.append(Preformatted("\n".join(block), self.S["code"]))
            elif s.startswith("@"):
                flush()
                name, _, rest = s[1:].partition(" ")
                args = [a.strip() for a in rest.split("|")] if rest else []
                if name == "figure":
                    self.figure(args)
                elif name == "table":
                    self.csv_table(args)
                elif name == "findings":
                    self.findings(rest)
                elif name == "include":
                    self.include(rest)
                elif name == "files":
                    self.files(rest.split())
                elif name == "pagebreak":
                    self.story.append(PageBreak())
                else:
                    raise ValueError(f"unknown directive @{name}")
            elif s.startswith("|"):
                flush()
                block = []
                while i < len(lines) and lines[i].strip().startswith("|"):
                    block.append(lines[i])
                    i += 1
                self.markdown_table(block)
                continue
            elif m := re.match(r"(#{1,3})\s+(.*)", s):
                flush()
                level = len(m.group(1))
                self.story.append(Paragraph(inline(m.group(2)), self.S[f"h{level}"]))
            elif m := re.match(r"(\s*)[-*]\s+(.*)", ln):
                flush()
                st = self.S["bullet2"] if len(m.group(1)) >= 2 else self.S["bullet"]
                self.story.append(Paragraph(inline(m.group(2)), st, bulletText="•"))
            elif m := re.match(r"(\s*)(\d+)\.\s+(.*)", ln):
                flush()
                st = self.S["bullet2"] if len(m.group(1)) >= 2 else self.S["bullet"]
                self.story.append(Paragraph(inline(m.group(3)), st, bulletText=f"{m.group(2)}."))
            else:
                para.append(s)
            i += 1
        flush()

    # document --------------------------------------------------------
    def build(self) -> Path:
        text = self.spec.read_text(encoding="utf-8").splitlines()
        if "---" in [t.strip() for t in text]:
            cut = [t.strip() for t in text].index("---")
            for ln in text[:cut]:
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    self.meta[k.strip()] = v.strip()
            text = text[cut + 1:]
        out = ROOT / self.meta.get("output", f"reports/pdf/{self.spec.stem}_review.pdf")
        title = self.meta.get("title", self.spec.stem)
        self.story += [Paragraph(inline(title), self.S["title"])]
        if self.meta.get("subtitle"):
            self.story.append(Paragraph(inline(self.meta["subtitle"]), self.S["subtitle"]))
        self.story.append(Paragraph(f"Built {date.today().isoformat()} by src/make_pdf_report.py from "
                                    f"{html.escape(str(self.spec.relative_to(ROOT)))}.", self.S["subtitle"]))
        self.story.append(Spacer(1, 10))
        self.body(text)

        out.parent.mkdir(parents=True, exist_ok=True)
        doc = OutlineDoc(str(out), pagesize=letter, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN,
                         bottomMargin=MARGIN, title=title, author="Protect or Plant capstone")
        frame = Frame(MARGIN, MARGIN, TEXT_W, PAGE_H - 2 * MARGIN, id="main")

        def decorate(canv, d) -> None:
            canv.saveState()
            canv.setFont("DejaVu", 7.5)
            canv.setFillColor(MUTED)
            canv.drawString(MARGIN, PAGE_H - 0.5 * inch, title)
            canv.drawRightString(PAGE_W - MARGIN, 0.5 * inch, f"Page {d.page}")
            canv.restoreState()

        doc.addPageTemplates([PageTemplate(id="page", frames=[frame], onPage=decorate)])
        doc.build(self.story)
        size_mb = out.stat().st_size / 1e6
        if size_mb > MAX_MB:
            raise RuntimeError(f"{out.name} is {size_mb:.1f} MB, above the {MAX_MB} MB limit")
        print(f"Wrote {out.relative_to(ROOT)} ({size_mb:.1f} MB, {doc.page} pages, {self.n_fig} figures, "
              f"{self.n_tab} CSV tables)")
        for w in self.warnings:
            print(f"WARNING: {w}")
        return out


class OutlineDoc(BaseDocTemplate):
    """Adds PDF bookmarks for level 1 and 2 headings."""

    _has_top = False

    def afterFlowable(self, flowable) -> None:
        if isinstance(flowable, Paragraph) and flowable.style.name in ("h1", "h2"):
            text = re.sub(r"<[^>]+>", "", flowable.getPlainText())
            key = f"h{id(flowable)}"
            level = 0 if (flowable.style.name == "h1" or not self._has_top) else 1
            self._has_top = True
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=level, closed=True)


def main(argv: list[str]) -> None:
    if len(argv) != 1:
        raise SystemExit("usage: make_pdf_report.py reports/pdf/specs/<name>.md")
    spec = Path(argv[0])
    if not spec.is_absolute():
        spec = ROOT / spec
    Builder(spec).build()


if __name__ == "__main__":
    main(sys.argv[1:])
