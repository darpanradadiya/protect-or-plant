"""Build the map label font for the plain (offline) map: app/static/glyphs/0-255.pbf.

Run:  .venv/bin/python -I src/build_glyphs.py

Why: the map prints tier labels (1, 2, 3, A, B) on the hexagons. MapLibre, which draws Plotly's maps, needs its
label font as "glyph" files, and Plotly's plain map style fetches them from the internet. With no internet the
labels vanish. So the app serves its own glyph file, and the plain style points there.

Plotly only asks for a few font names, and falls back to "Open Sans Regular", so the file carries that name. The
style puts the name in the URL query string, so the file path has no spaces (Streamlit Cloud gives 404 for them).
The shapes come from DejaVu Sans, a free font that ships with matplotlib, since Open Sans is not on this machine. Only printable ASCII (codes 32 to 126) is drawn: the labels need digits and capital letters.

Format: a protocol buffer of signed distance field bitmaps, the same layout MapLibre's font server uses:
24 px glyphs, a 3 px buffer, a radius of 8 px and an edge cutoff of 0.25.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "app" / "static" / "glyphs" / "0-255.pbf"
SIZE, BUFFER, RADIUS, CUTOFF, SCALE = 24, 3, 8, 0.25, 8  # SCALE: draw 8x larger, then sample, for smooth edges


def font_path() -> Path:
    import matplotlib
    return Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf"


# ---------------------------------------------------------------- protocol buffer writer (only what we need)
def varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def field(num: int, value, kind: str) -> bytes:
    if kind == "uint":
        return varint(num << 3) + varint(value)
    if kind == "sint":  # zigzag
        return varint(num << 3) + varint((value << 1) ^ (value >> 31))
    data = value.encode() if isinstance(value, str) else value
    return varint(num << 3 | 2) + varint(len(data)) + data


# ---------------------------------------------------------------- glyphs
def glyph(code: int, big: ImageFont.FreeTypeFont, small: ImageFont.FreeTypeFont) -> bytes:
    ch = chr(code)
    advance = round(small.getlength(ch))
    x0, y0, x1, y1 = small.getbbox(ch, anchor="ls")  # relative to the baseline: y0 < 0 above it
    w, h = max(0, x1 - x0), max(0, y1 - y0)
    msg = field(1, code, "uint")
    if w and h:
        bw, bh = w + 2 * BUFFER, h + 2 * BUFFER
        img = Image.new("L", (bw * SCALE, bh * SCALE), 0)
        ImageDraw.Draw(img).text(((BUFFER - x0) * SCALE, (BUFFER - y0) * SCALE), ch, font=big, fill=255, anchor="ls")
        ink = np.asarray(img) > 127
        # signed distance in large pixels: positive outside the shape, negative inside
        dist = distance_transform_edt(~ink) - distance_transform_edt(ink)
        centers = (np.arange(bh) * SCALE + SCALE // 2)[:, None], (np.arange(bw) * SCALE + SCALE // 2)[None, :]
        d = dist[centers] / SCALE
        sdf = np.clip(np.round(255 - 255 * (d / RADIUS + CUTOFF)), 0, 255).astype(np.uint8)
        msg += field(2, sdf.tobytes(), "bytes")
    # top: MapLibre measures it from 24 px above the baseline, less a small built-in offset
    msg += field(3, w, "uint") + field(4, h, "uint") + field(5, int(x0), "sint")
    msg += field(6, int(-y0) - 26, "sint") + field(7, advance, "uint")
    return msg


def build() -> Path:
    path = font_path()
    big, small = ImageFont.truetype(str(path), SIZE * SCALE), ImageFont.truetype(str(path), SIZE)
    stack = field(1, "Open Sans Regular", "str") + field(2, "0-255", "str")
    for code in range(32, 127):
        stack += field(3, glyph(code, big, small), "bytes")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(field(1, stack, "bytes"))
    return OUT


if __name__ == "__main__":
    out = build()
    print(f"{out.relative_to(ROOT)}: {out.stat().st_size / 1024:.1f} KB, 95 glyphs from {font_path().name}")
    sys.exit(0)
