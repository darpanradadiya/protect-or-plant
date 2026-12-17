"""Turn the presentation's markdown files into Word and PDF handouts, and fill the course submission folders.

Run:
    .venv/bin/python -I src/build_handouts.py 14.2   # final presentation folder (deck, script, Q&A, README)
    .venv/bin/python -I src/build_handouts.py 15.2   # the reflection (Word and PDF) from markdown
    .venv/bin/python -I src/build_handouts.py upload # fill each folder's UPLOAD subfolder, write the checklist

The converter reads a small markdown subset: # headings, paragraphs, | tables |, - bullets, **bold** and `code`.
A line in [square brackets] is a stage direction: it prints in gray italics. "Target time:" lines print small.
Word files use python-docx and PDF files use reportlab, both in Arial. submissions/ is gitignored.

The checklist marks each upload file as changed or unchanged since the last upload. The first run saves what the
UPLOAD folders held then in submissions/UPLOADED_BEFORE.json. Delete that file after uploading the new files, so
the next run compares with them.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Inches
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

ROOT = Path(__file__).resolve().parents[1]
PRES = ROOT / "presentation"
SUB = ROOT / "submissions"
DIR_142 = SUB / "14.2_Final_Presentation_to_Sponsor"
DIR_152 = SUB / "15.2_Reflection_and_Peer_Evaluations"
WORKING = SUB / "_working"
FONT = "Arial"
FONT_DIR = Path("/System/Library/Fonts/Supplemental")
INK, MUTED = "222222", "666666"
FOOTER = "Protect or Plant | Project Group 2"
GROUP = "Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen"

# Lines and sentences for the team's own build, left out of the handouts.
DEV_DROP = [r"^Built from the slide notes by .*$", r"\s*`src/check_presentation\.py` checks this file too\."]


# ---------------------------------------------------------------- markdown subset
def parse(md: str, drop: list[str] | None = None) -> list[tuple]:
    """Blocks: (h1|h2|h3, text), (p, text), (action, text), (meta, text), (table, rows), (bullets, items)."""
    for pat in drop or []:
        md = re.sub(pat, "", md, flags=re.M)
    blocks, para, lines = [], [], md.splitlines()

    def flush():
        if para:
            blocks.append(("p", " ".join(para)))
            para.clear()

    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        s = line.strip()
        if not s:
            flush()
        elif s.startswith("#"):
            flush()
            level = len(s) - len(s.lstrip("#"))
            blocks.append((f"h{min(level, 3)}", s[level:].strip()))
        elif s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            blocks.append(("table", rows))
            continue
        elif s.startswith("- "):
            flush()
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(lines[i].strip()[2:])
                i += 1
            blocks.append(("bullets", items))
            continue
        elif s.startswith("[") and s.endswith("]"):
            flush()
            blocks.append(("action", s))
        elif s.startswith("Target time:"):
            flush()
            blocks.append(("meta", s))
        else:
            para.append(s)
        i += 1
    flush()
    return blocks


def runs(text: str) -> list[tuple[str, bool]]:
    """Split **bold** spans; `code` keeps its text without the marks."""
    text = re.sub(r"`([^`]+)`", r"\1", text)
    out = []
    for part in re.split(r"(\*\*[^*]+\*\*)", text):
        if part:
            out.append((part[2:-2], True) if part.startswith("**") else (part, False))
    return out


# ---------------------------------------------------------------- Word
def _font(run, size, bold=False, italic=False, color=INK):
    run.font.name = FONT
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
    run.font.size = Pt(size)
    run.font.bold, run.font.italic = bold, italic
    run.font.color.rgb = RGBColor.from_string(color)


def _page_field(par):
    """A PAGE field, so Word numbers the pages."""
    run = par.add_run()
    for kind, txt in [("begin", None), (None, "PAGE"), ("end", None)]:
        if kind:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = txt
        run._r.append(el)
    _font(run, 9, color=MUTED)


def _shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def _borders(tbl, color="BBBBBB"):
    tblPr = tbl._tbl.tblPr
    el = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{side}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:space"), "0")
        b.set(qn("w:color"), color)
        el.append(b)
    tblPr.append(el)


def to_docx(blocks, path: Path, footer: str = FOOTER, body: float = 11, break_before=None, line=1.15,
            title: str = "", author: str = GROUP):
    doc = Document()
    cp = doc.core_properties
    cp.title, cp.author, cp.last_modified_by, cp.comments, cp.keywords = title, author, author, "", ""
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.left_margin = sec.right_margin = Inches(1)
    sec.top_margin = sec.bottom_margin = Inches(0.9)
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = FONT, Pt(body)
    normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
    fp = sec.footer.paragraphs[0]
    _font(fp.add_run(footer + "   |   Page "), 9, color=MUTED)
    _page_field(fp)
    sizes = {"h1": 18, "h2": 14.5, "h3": 12}
    first = True
    for kind, val in blocks:
        if kind in sizes:
            if break_before and kind == "h2" and break_before(val) and not first:
                doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
            par = doc.add_paragraph()
            par.paragraph_format.space_before = Pt(0 if first else (14 if kind != "h3" else 10))
            par.paragraph_format.space_after = Pt(6 if kind == "h1" else 4)
            par.paragraph_format.keep_with_next = True
            for t, b in runs(val):
                _font(par.add_run(t), sizes[kind], bold=True)
        elif kind in ("p", "action", "meta"):
            par = doc.add_paragraph()
            pf = par.paragraph_format
            pf.space_after = Pt(6)
            pf.line_spacing = line
            if kind == "action":
                pf.left_indent = Inches(0.3)
                _font(par.add_run(val), body - 0.5, italic=True, color=MUTED)
            elif kind == "meta":
                pf.keep_with_next = True
                _font(par.add_run(val), body - 1.5, bold=True, color=MUTED)
            else:
                for t, b in runs(val):
                    _font(par.add_run(t), body, bold=b)
        elif kind == "bullets":
            for item in val:
                par = doc.add_paragraph(style="List Bullet")
                par.paragraph_format.space_after = Pt(3)
                for t, b in runs(item):
                    _font(par.add_run(t), body, bold=b)
        elif kind == "table":
            n_c = len(val[0])
            _register()
            widths = _col_widths(val, 6.5 * 72, body - 1.5)  # points, measured like the PDF
            tbl = doc.add_table(rows=len(val), cols=n_c)
            tbl.alignment = WD_TABLE_ALIGNMENT.LEFT
            tbl.autofit = False
            _borders(tbl)
            for c in range(n_c):
                tbl.columns[c].width = Pt(widths[c])
            for r, row in enumerate(val):
                for c in range(n_c):
                    cell = tbl.cell(r, c)
                    cell.width = Pt(widths[c])
                    cell.text = ""
                    par = cell.paragraphs[0]
                    par.paragraph_format.space_before = Pt(2)
                    par.paragraph_format.space_after = Pt(2)
                    par.paragraph_format.line_spacing = 1.0
                    for t, b in runs(row[c] if c < len(row) else ""):
                        _font(par.add_run(t), body - 1.5, bold=(r == 0) or b)
                    if r == 0:
                        _shade(cell, "E8E8E8")
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
        first = False
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)


# ---------------------------------------------------------------- PDF
def _register():
    names = {"": "Arial.ttf", "-Bold": "Arial Bold.ttf", "-Italic": "Arial Italic.ttf",
             "-BoldItalic": "Arial Bold Italic.ttf"}
    if "Arial" not in pdfmetrics.getRegisteredFontNames():
        for suffix, f in names.items():
            pdfmetrics.registerFont(TTFont(FONT + suffix, str(FONT_DIR / f)))
        pdfmetrics.registerFontFamily(FONT, normal=FONT, bold=FONT + "-Bold", italic=FONT + "-Italic",
                                      boldItalic=FONT + "-BoldItalic")


def _xml(text: str) -> str:
    out = []
    for t, b in runs(text):
        t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        out.append(f"<b>{t}</b>" if b else t)
    return "".join(out).replace("&lt;br/&gt;", "<br/>")  # a table cell may hold line breaks


def _col_widths(rows, width: float, size: float) -> list[float]:
    """Measured widths; the widest columns give way first when the table is too wide, and take any spare room."""
    pad = 14

    def w(t, bold):
        t = re.sub(r"`([^`]+)`", r"\1", t).replace("**", "")
        return pdfmetrics.stringWidth(t, FONT + ("-Bold" if bold else ""), size) + pad

    n_c = len(rows[0])
    nat = [max(w(r[c], i == 0) if c < len(r) else pad for i, r in enumerate(rows)) for c in range(n_c)]
    floor = [max(w(rows[0][c], True), min(nat[c], 0.12 * width)) for c in range(n_c)]
    over = sum(nat) - width
    while over > 0.5:
        j = max(range(n_c), key=lambda k: nat[k] - floor[k])
        cut = min(over, nat[j] - floor[j])
        if cut <= 0:
            break
        nat[j] -= cut
        over -= cut
    if over < 0:
        nat[max(range(n_c), key=lambda k: nat[k])] -= over
    return nat


def to_pdf(blocks, path: Path, footer: str = FOOTER, body: float = 11, break_before=None, title="", author="",
           line=1.3, pagesize=letter, col_widths=None):
    """col_widths: optional table column widths in inches (otherwise measured)."""
    _register()
    ink, muted = colors.HexColor("#" + INK), colors.HexColor("#" + MUTED)
    st = {
        "h1": ParagraphStyle("h1", fontName=FONT + "-Bold", fontSize=18, leading=22, spaceAfter=8, textColor=ink),
        "h2": ParagraphStyle("h2", fontName=FONT + "-Bold", fontSize=14.5, leading=18, spaceBefore=12, spaceAfter=5,
                             textColor=ink),
        "h3": ParagraphStyle("h3", fontName=FONT + "-Bold", fontSize=12, leading=15, spaceBefore=9, spaceAfter=3,
                             textColor=ink),
        "p": ParagraphStyle("p", fontName=FONT, fontSize=body, leading=body * line, spaceAfter=6, textColor=ink,
                            alignment=TA_LEFT),
        "action": ParagraphStyle("a", fontName=FONT + "-Italic", fontSize=body - 0.5, leading=(body - 0.5) * line,
                                 spaceAfter=6, leftIndent=0.3 * inch, textColor=muted),
        "meta": ParagraphStyle("m", fontName=FONT + "-Bold", fontSize=body - 1.5, leading=(body - 1.5) * 1.3,
                               spaceAfter=4, textColor=muted),
        "cell": ParagraphStyle("c", fontName=FONT, fontSize=body - 1.5, leading=(body - 1.5) * 1.25, textColor=ink),
        "bullet": ParagraphStyle("b", fontName=FONT, fontSize=body, leading=body * line, spaceAfter=3,
                                 leftIndent=0.25 * inch, bulletIndent=0.08 * inch, textColor=ink),
    }
    story, first, pending = [], True, []
    width = pagesize[0] - 2 * inch
    for kind, val in blocks:
        if kind in ("h1", "h2", "h3"):
            if break_before and kind == "h2" and break_before(val) and not first:
                story.append(PageBreak())
            pending.append(Paragraph(_xml(val), st[kind]))  # keep a heading with what follows
        elif kind == "meta":
            pending.append(Paragraph(_xml(val), st[kind]))
        else:
            if kind in ("p", "action"):
                flow = [Paragraph(_xml(val), st[kind])]
            elif kind == "bullets":
                flow = [Paragraph(_xml(x), st["bullet"], bulletText="•") for x in val]
            else:  # table
                n_c = len(val[0])
                data = [[Paragraph(("<b>%s</b>" if r == 0 else "%s") % _xml(c), st["cell"]) for c in row]
                        + [""] * (n_c - len(row)) for r, row in enumerate(val)]
                cw = [c * inch for c in col_widths] if col_widths else _col_widths(val, width, body - 1.5)
                t = Table(data, colWidths=cw, repeatRows=1, hAlign="LEFT")
                t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BBBBBB")),
                                       ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8E8E8")),
                                       ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                       ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
                flow = [t, Spacer(1, 8)]
            if pending and kind == "table":  # a table may split: keep only some room for its first rows
                story.append(CondPageBreak(1.6 * inch))
                story.extend(pending + flow)
                pending = []
            elif pending:
                story.append(KeepTogether(pending + flow[:1]))
                story.extend(flow[1:])
                pending = []
            else:
                story.extend(flow)
        first = False
    story.extend(pending)

    def foot(canvas, doc):
        canvas.saveState()
        canvas.setFont(FONT, 9)
        canvas.setFillColor(muted)
        canvas.drawString(inch, 0.55 * inch, footer)
        canvas.drawRightString(pagesize[0] - inch, 0.55 * inch, f"Page {doc.page}")
        canvas.restoreState()

    path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(path), pagesize=pagesize, leftMargin=inch, rightMargin=inch, topMargin=0.9 * inch,
                            bottomMargin=0.9 * inch, title=title, author=author)
    doc.build(story, onFirstPage=foot, onLaterPages=foot)


# ---------------------------------------------------------------- course folders
def is_part(h: str) -> bool:
    return h.startswith("Part ")


README_142 = """# 14.2 Final Presentation to Sponsor: Project Group 2

Protect or Plant. ALY6980 Capstone, Fall 2026. Sponsor: Prof. Roy Wada.
Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen.

| File | What it is |
|---|---|
| ProjectGroup2_Protect_or_Plant_Presentation.pptx | The presenter deck, with speaker notes: {n_main} main slides, then {n_ref} reference slides. Present from this file, so the notes show in presenter view. |
| ProjectGroup2_Protect_or_Plant_Presentation.pdf | The same deck as a PDF, a backup if PowerPoint fails. It has no notes. |
| ProjectGroup2_Protect_or_Plant_Presentation_WithBackup.pptx | The full deck, with notes: the same {n_main} main slides, a Backup divider and {n_backup} backup slides. Open it only to answer a question. It is not uploaded. |
| ProjectGroup2_Speaker_Script.docx | The full script in four parts of about 5 minutes, with a start time for every slide. |
| ProjectGroup2_Speaker_Script.pdf | The same script as a PDF. |
| ProjectGroup2_QA_Prep.pdf | Twelve likely questions with short answers. |

The talk runs 20 minutes in four parts: The question, Data and method, Results, and Demo and advice.
The live demo takes 3 minutes on slide 21. If the app is slow, talk through the screenshot on the demo slide.
Any group member can present any part. The script follows the presenter deck's slide numbers.

The UPLOAD subfolder holds exactly what gets uploaded: the presenter deck and its PDF. The full deck, the script
and the Q&A stay here.

The recording (MP4) comes later. It will be added to this folder after we record the talk.

Built on {today} from the current project files.
"""


def build_142() -> None:
    from pptx import Presentation

    DIR_142.mkdir(parents=True, exist_ok=True)
    WORKING.mkdir(parents=True, exist_ok=True)
    for f in DIR_142.glob("theme_samples.*"):  # Theme A was picked on 2026-12-08: keep the samples out of the way
        shutil.move(str(f), WORKING / f.name)
    keep = {"ProjectGroup2_Protect_or_Plant_Presentation.pptx", "ProjectGroup2_Protect_or_Plant_Presentation.pdf",
            "ProjectGroup2_Protect_or_Plant_Presentation_WithBackup.pptx", "ProjectGroup2_Speaker_Script.docx",
            "ProjectGroup2_Speaker_Script.pdf", "ProjectGroup2_QA_Prep.pdf", "README.md"}
    for f in DIR_142.iterdir():
        if f.name not in keep and f.name not in (".DS_Store", "UPLOAD"):  # build_upload owns UPLOAD
            shutil.move(str(f), WORKING / f.name)
    # Step 18: the presenter deck (main and reference slides) is the one to upload and present from.
    # The full deck with every backup slide stays beside it for questions.
    shutil.copy2(PRES / "protect_or_plant_presentation.pptx", DIR_142 / "ProjectGroup2_Protect_or_Plant_Presentation.pptx")
    shutil.copy2(PRES / "protect_or_plant_presentation.pdf", DIR_142 / "ProjectGroup2_Protect_or_Plant_Presentation.pdf")
    shutil.copy2(PRES / "protect_or_plant_presentation_with_backup.pptx",
                 DIR_142 / "ProjectGroup2_Protect_or_Plant_Presentation_WithBackup.pptx")
    script = parse((PRES / "speaker_script.md").read_text(), drop=DEV_DROP)
    to_docx(script, DIR_142 / "ProjectGroup2_Speaker_Script.docx", break_before=is_part,
            title="Protect or Plant: speaker script")
    to_pdf(script, DIR_142 / "ProjectGroup2_Speaker_Script.pdf", break_before=is_part,
           title="Protect or Plant: speaker script", author="Project Group 2")
    qa = parse((PRES / "qa_prep.md").read_text(), drop=DEV_DROP)
    to_pdf(qa, DIR_142 / "ProjectGroup2_QA_Prep.pdf", title="Protect or Plant: Q&A prep", author="Project Group 2")
    def titles(name: str) -> list[str]:
        return [next((sh.text_frame.text for sh in s.shapes if sh.name == "Title" and sh.has_text_frame), "")
                for s in Presentation(str(PRES / name)).slides]

    short, full = titles("protect_or_plant_presentation.pptx"), titles("protect_or_plant_presentation_with_backup.pptx")
    n_main = next(i for i, t in enumerate(short) if t.startswith("References"))
    (DIR_142 / "README.md").write_text(README_142.format(n_main=n_main, n_ref=len(short) - n_main,
                                                         n_backup=len(full) - full.index("Backup") - 1,
                                                         today=date.today().isoformat()))
    for f in sorted(DIR_142.iterdir()):
        if f.name != ".DS_Store":
            print(f"{f.relative_to(ROOT)}: {f.stat().st_size / 1e6:.2f} MB")


def build_152() -> None:
    src = DIR_152 / "Darpan_Radadiya_Individual_Reflection.md"
    blocks = parse(src.read_text())
    to_docx(blocks, DIR_152 / "Darpan_Radadiya_Individual_Reflection.docx", footer="Darpan Radadiya | ALY6980",
            body=11.5, title="Individual Reflection", author="Darpan Radadiya")
    to_pdf(blocks, DIR_152 / "Darpan_Radadiya_Individual_Reflection.pdf", footer="Darpan Radadiya | ALY6980",
           body=11.5, title="Individual Reflection", author="Darpan Radadiya")
    # The peer evaluations fill the course's own template (template/ in the 15.2 folder) with
    # working/fill_peer_template.py, so this script no longer builds them.
    for f in sorted(DIR_152.iterdir()):
        if f.is_file() and f.name != ".DS_Store":
            print(f"{f.relative_to(ROOT)}: {f.stat().st_size / 1e3:.0f} KB")


# ---------------------------------------------------------------- upload folders and checklist
UPLOADS = {  # assignment: (folder, title, group or individual, [(source in folder, name in UPLOAD or None)])
    "14.2": ("14.2_Final_Presentation_to_Sponsor", "Final Presentation to Sponsor", "Group", [
        ("ProjectGroup2_Protect_or_Plant_Presentation.pptx", None),
        ("ProjectGroup2_Protect_or_Plant_Presentation.pdf", None)]),
    "14.3": ("14.3_Final_Sponsor_Deliverable", "Final Sponsor Deliverable", "Group", [
        ("ProjectGroup2_Protect_or_Plant_Final_Deliverable.zip", None),
        ("ProjectGroup2_Protect_or_Plant_Final_Deliverable/Protect_or_Plant_Final_Report.pdf",
         "ProjectGroup2_Protect_or_Plant_Final_Report.pdf")]),
    "15.1": ("15.1_Individual_Project_Proposal", "Individual Project Proposal", "Individual", [
        ("Darpan_Radadiya_Individual_Project_Proposal.pdf", None)]),
    "15.2": ("15.2_Reflection_and_Peer_Evaluations", "Reflection and Peer Evaluations", "Individual", [
        ("Darpan_Radadiya_Individual_Reflection.pdf", None), ("Darpan_Radadiya_Peer_Evaluations.pdf", None)]),
}
TODO = {
    "14.2": "Record the 20-minute talk and add the recording as the course asks. Page through the deck once in "
            "PowerPoint first.",
    "14.3": "Agree who uploads. If Canvas rejects the full zip for size, upload the NoRawData zip instead. It sits "
            "one folder above UPLOAD.",
    "15.1": "Upload the PDF.",
    "15.2": "Upload both PDFs together. The evaluations template asks to go with the reflection.",
}


def _size(n: int) -> str:
    return f"{n / 1e6:.1f} MB" if n >= 1e6 else f"{n / 1e3:.0f} KB"


BASELINE = SUB / "UPLOADED_BEFORE.json"
REPLACES = {  # an upload file renamed since the last upload: compare it with the file it replaces (Step 18)
    "ProjectGroup2_Protect_or_Plant_Presentation.pptx": "ProjectGroup2_Protect_or_Plant_Final_Presentation.pptx",
    "ProjectGroup2_Protect_or_Plant_Presentation.pdf": "ProjectGroup2_Protect_or_Plant_Final_Presentation.pdf",
}


def _fingerprint(path: Path) -> str:
    """A hash of the file's content. A PDF's build date and file ID are left out, so a rebuilt PDF with the
    same content counts as unchanged."""
    data = path.read_bytes()
    if path.suffix.lower() == ".pdf":
        data = re.sub(rb"/(CreationDate|ModDate) \(D:[^)]*\)|/ID\s*\[[^\]]*\]", b"", data)
    return hashlib.sha256(data).hexdigest()


def _baseline() -> dict:
    """What the UPLOAD folders held at the last upload: saved on the first run, then kept."""
    if BASELINE.exists():
        return json.loads(BASELINE.read_text(encoding="utf-8"))
    base = {"saved": date.today().isoformat(), "files": {}}
    for folder, _, _, _ in UPLOADS.values():
        for f in sorted((SUB / folder / "UPLOAD").glob("*")):
            if f.is_file() and f.name != ".DS_Store":
                base["files"][f"{folder}/{f.name}"] = {"sha256": _fingerprint(f), "date": date.fromtimestamp(
                    f.stat().st_mtime).isoformat()}
    BASELINE.write_text(json.dumps(base, indent=1), encoding="utf-8")
    return base


def build_upload() -> None:
    base = _baseline()
    rows = [["Assignment", "Upload these files", "Who uploads", "Still to do"]]
    changed = 0
    for key, (folder, title, kind, files) in UPLOADS.items():
        up = SUB / folder / "UPLOAD"
        if up.exists():
            shutil.rmtree(up)
        up.mkdir(parents=True)
        listed = []
        for src, name in files:
            dst = up / (name or Path(src).name)
            shutil.copy2(SUB / folder / src, dst)
            old = base["files"].get(f"{folder}/{dst.name}")
            was = REPLACES.get(dst.name) if old is None else None
            if was:
                old = base["files"].get(f"{folder}/{was}")
            if old is None:
                state = "new: upload it"
            elif old["sha256"] == _fingerprint(dst):
                state = f"unchanged since {old['date']}"
            else:
                state = f"CHANGED since {old['date']}: upload again"
            if was and old is not None:
                state += f", in place of {was}"
            changed += not state.startswith("unchanged")
            listed.append(f"{dst.name} ({_size(dst.stat().st_size)}, {state})")
            print(f"{dst.relative_to(ROOT)}: {_size(dst.stat().st_size)}, {state}")
        who = "One group member (group work)" if kind == "Group" else "Darpan Radadiya (individual work)"
        rows.append([f"{key} {title}", "<br/>".join(listed), who, TODO[key]])
    table = "\n".join("| " + " | ".join(r) + " |" for r in [rows[0], ["---"] * 4] + rows[1:])
    md = f"""# Submission checklist: Protect or Plant

ALY6980 Capstone, Fall 2026. Project Group 2: Darpan Radadiya, Hyun Jin Kim, Jierong Zhang, Kuan-Yu Chen. Built on {date.today().isoformat()}.

Each assignment folder has an UPLOAD subfolder. It holds exactly the files to upload, nothing else.

Each file says whether it changed since the last upload. Files to upload again: {changed}.

{table}

## Not for upload

- 14.2: the full deck with backup slides, the speaker script and the Q&A prep. They help the presenters.
- 14.3: the NoRawData zip (a backup) and the two unzipped folders (for checking).
- 15.1: the LaTeX working folder and the Word copy.
- 15.2: the reflection markdown, the Word copies, the blank template and the old standard evaluations.

Refresh after any rebuild: `.venv/bin/python -I src/build_handouts.py upload`. After uploading, delete `submissions/UPLOADED_BEFORE.json`.
"""
    (SUB / "SUBMISSION_CHECKLIST.md").write_text(md, encoding="utf-8")
    to_pdf(parse(md), SUB / "SUBMISSION_CHECKLIST.pdf", footer="Protect or Plant | Submission checklist",
           title="Submission checklist", author="Darpan Radadiya", pagesize=landscape(letter),
           col_widths=[1.3, 4.3, 1.3, 2.1])
    print(f"{(SUB / 'SUBMISSION_CHECKLIST.pdf').relative_to(ROOT)}: {_size((SUB / 'SUBMISSION_CHECKLIST.pdf').stat().st_size)}")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "14.2"
    {"14.2": build_142, "15.2": build_152, "upload": build_upload}[which]()
