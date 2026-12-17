"""Render every slide of the presenter deck to a PNG with macOS Quick Look, to check the layout by eye.
The presenter deck holds the 24 main slides and the reference slides. The full deck with backup slides is not rendered.

Run:  .venv/bin/python -I src/render_slides.py   (macOS only; qlmanage needs normal user permissions)
      Add --no-render to rebuild only the thumbnails and the PDF from the renders already on disk.

Quick Look draws only the first slide of a file, so each slide is saved to its own temporary .pptx first,
without its speaker notes (Quick Look hangs on notes written by python-pptx).
Quick Look uses Apple's own Office renderer, not PowerPoint, so small differences are possible.
Writes presentation/renders/slide_NN.png (not tracked; rebuild any time) and a contact sheet, contact.png.
Slide thumbnails for the review PDF go to reports/figures/step11/slides_NN_MM.png, six slides to a sheet.
It also writes presentation/protect_or_plant_presentation.pdf, one slide per page at 150 dpi, for anyone who
cannot open the .pptx. The PDF has no speaker notes: those are in presentation/speaker_script.md.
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

from PIL import Image  # noqa: E402
from pptx import Presentation  # noqa: E402

DECK = ROOT / "presentation" / "protect_or_plant_presentation.pptx"
OUT = ROOT / "presentation" / "renders"
PDF = ROOT / "presentation" / "protect_or_plant_presentation.pdf"
THUMBS = ROOT / "reports" / "figures" / "step11"
WIDTH = 2000  # pixels; 150 dpi on a 13.33 inch slide


def render() -> list[Path]:
    n = len(Presentation(DECK).slides)
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    paths = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for i in range(n):
            prs = Presentation(DECK)
            ids = prs.slides._sldIdLst
            for j, sld in enumerate(list(ids)):
                if j != i:
                    ids.remove(sld)
            # Quick Look hangs on any notes slide that python-pptx writes (PowerPoint reads them fine), so the
            # throwaway copy drops the notes. The real deck keeps them.
            kept = prs.slides[0]
            for rel in list(kept.part.rels.values()):
                if rel.reltype.endswith("/notesSlide"):
                    kept.part.drop_rel(rel.rId)
            one = tmp / f"slide_{i + 1:02d}.pptx"
            prs.save(one)
            subprocess.run(["qlmanage", "-t", "-s", str(WIDTH), "-o", str(tmp), str(one)], check=True,
                           capture_output=True, timeout=60)
            png = tmp / f"{one.name}.png"
            if not png.exists():
                raise RuntimeError(f"Quick Look made no image for slide {i + 1}")
            dest = OUT / f"slide_{i + 1:02d}.png"
            shutil.move(png, dest)
            paths.append(dest)
    return paths


def contact(paths: list[Path], cols: int = 5, w: int = 480) -> Path:
    ims = [Image.open(p).convert("RGB") for p in paths]
    h = int(w * ims[0].size[1] / ims[0].size[0])
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (w + 10) + 10, rows * (h + 10) + 10), "#bbbbbb")
    for k, im in enumerate(ims):
        sheet.paste(im.resize((w, h)), (10 + (k % cols) * (w + 10), 10 + (k // cols) * (h + 10)))
    path = OUT / "contact.png"
    sheet.save(path)
    return path


def grid(ims: list[Image.Image], path: Path, cols: int = 2, w: int = 900, gap: int = 12) -> Path:
    """A sheet of images with a thin gray frame, for the review PDF."""
    h = int(w * ims[0].size[1] / ims[0].size[0])
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (w + gap) + gap, rows * (h + gap) + gap), "#9a9a9a")
    for k, im in enumerate(ims):
        sheet.paste(im.convert("RGB").resize((w, h), Image.LANCZOS), (gap + (k % cols) * (w + gap),
                                                                     gap + (k // cols) * (h + gap)))
    sheet.save(path, optimize=True)
    return path


def thumbs(paths: list[Path], per: int = 6) -> list[Path]:
    THUMBS.mkdir(parents=True, exist_ok=True)  # older sheets stay: earlier review specs use them (Step 18)
    out = []
    for i in range(0, len(paths), per):
        part = paths[i:i + per]
        out.append(grid([Image.open(p) for p in part], THUMBS / f"slides_{i + 1:02d}_{i + len(part):02d}.png"))
    demo = sorted((ROOT / "presentation" / "figures").glob("demo_*.png"))
    if demo:
        out.append(grid([Image.open(p) for p in demo], THUMBS / "demo_steps.png"))
    return out


def pdf(paths: list[Path]) -> Path:
    ims = [Image.open(p).convert("RGB") for p in paths]
    dpi = ims[0].size[0] / 13.333
    ims[0].save(PDF, "PDF", resolution=dpi, save_all=True, append_images=ims[1:], quality=90,
                title="Protect or Plant presentation", author="Project Group 2")
    return PDF


def main() -> None:
    if "--no-render" in sys.argv:  # reuse the renders already on disk
        paths = sorted(OUT.glob("slide_*.png"))
    else:
        paths = render()
    sizes = {Image.open(p).size for p in paths}
    print(f"{len(paths)} slide renders in {OUT.relative_to(ROOT)}, sizes {sizes}")
    print(contact(paths).relative_to(ROOT))
    print(len(thumbs(paths)), "thumbnail sheets in", THUMBS.relative_to(ROOT))
    out = pdf(paths)
    print(f"{out.relative_to(ROOT)}: {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
