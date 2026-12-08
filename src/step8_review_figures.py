"""Before and after images and summary tables for the Step 8 review PDF.

Run after the browser tests:  .venv/bin/python -I src/step8_review_figures.py
Reads reports/figures/step8_before (old app), reports/figures/step8_after (new app)
and the test results in reports/tables/step8_*.json.
Writes reports/figures/step8_compare/*.png and reports/tables/step8_*.csv.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BEFORE = ROOT / "reports" / "figures" / "step8_before"
AFTER = ROOT / "reports" / "figures" / "step8_after"
OUT = ROOT / "reports" / "figures" / "step8_compare"
TABLES = ROOT / "reports" / "tables"
SIZES = ["1280x720", "1366x768", "1440x900", "1920x1080", "2560x1440"]
OLD_PAGES = ["overview", "map_explorer", "plant_list", "protect_list", "hexagon_lookup", "rules_lab", "about"]
OLD_NAMES = {"overview": "Overview", "map_explorer": "Map explorer", "plant_list": "Plant list",
             "protect_list": "Protect list", "hexagon_lookup": "Hexagon lookup", "rules_lab": "Rules lab",
             "about": "About the data"}


def font(size: int) -> ImageFont.FreeTypeFont:
    import matplotlib

    path = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf"
    return ImageFont.truetype(str(path), size)


def labeled(img: Image.Image, text: str, width: int) -> Image.Image:
    """Scale to width and put a label bar on top."""
    img = img.convert("RGB")
    h = round(img.height * width / img.width)
    img = img.resize((width, h), Image.LANCZOS)
    bar = 34
    out = Image.new("RGB", (width, h + bar), "white")
    out.paste(img, (0, bar))
    d = ImageDraw.Draw(out)
    d.text((4, 6), text, fill="#222222", font=font(20))
    d.rectangle([0, bar, width - 1, bar + h - 1], outline="#9a9a9a")
    return out


def grid(tiles: list[Image.Image], cols: int, gap: int = 16) -> Image.Image:
    rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
    w = max(sum(t.width for t in r) + gap * (len(r) - 1) for r in rows)
    h = sum(max(t.height for t in r) for r in rows) + gap * (len(rows) - 1)
    out = Image.new("RGB", (w, h), "white")
    y = 0
    for r in rows:
        x = 0
        for t in r:
            out.paste(t, (x, y))
            x += t.width + gap
        y += max(t.height for t in r) + gap
    return out


def write_csv(name: str, header: list[str], rows: list[list]) -> None:
    with open(TABLES / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def tables() -> None:
    """Small CSV tables from the test results, for @table in the review spec."""
    load = lambda n: json.loads((TABLES / f"step8_{n}.json").read_text(encoding="utf-8"))
    audit = load("audit_before")
    write_csv("step8_before_heights.csv", ["Old page", "Screens tall at 1280x720", "Screens tall at 1920x1080"],
              [[OLD_NAMES[p], audit[f"{p}@1280x720"]["screens_tall"], audit[f"{p}@1920x1080"]["screens_tall"]]
               for p in OLD_PAGES])
    speed = load("speed")
    words = {"first_load_cold_s": "First load, new server (cold)", "first_load_warm_s": "First load, warm",
             "filter_change_s": "Change the list filter", "layer_change_s": "Change the map layer",
             "page_switch_s": "Switch page (Explore to Rules lab)", "rules_lab_slider_s": "Move a Rules lab slider"}
    write_csv("step8_speed.csv", ["Action", "Seconds"], [[words[k], v] for k, v in speed.items()])
    tour = load("tour")
    def larger(size: str, t: dict) -> int:
        """States whose document was larger than the window (the tour fails on any)."""
        w, h = map(int, size.split("x"))
        return sum(st["doc"][0] > w + 1 or st["doc"][1] > h + 1 for st in t["states"].values())

    write_csv("step8_tour.csv", ["Screen", "States checked", "States larger than the window", "Action groups",
                                 "Console errors"],
              [[size, t["states_checked"], larger(size, t), len(t["actions"]), len(t["console_errors"])]
               for size, t in ((s, tour[s]) for s in SIZES)])
    axe = load("axe")
    rows = []
    for key, v in axe.items():
        state, size = key.rsplit("_", 1)
        rows.append([state.replace("_", " "), size, len(v["violations"]),
                     sum(x["impact"] in ("serious", "critical") for x in v["violations"])])
    write_csv("step8_axe.csv", ["Page or state", "Screen", "Violations", "Serious or critical"], rows)
    print("wrote 4 tables to reports/tables")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for size in ("1280x720", "1920x1080"):
        old = [labeled(Image.open(BEFORE / f"{p}_{size}.png"), f"Before: {OLD_NAMES[p]}", 900) for p in OLD_PAGES]
        grid(old, 2).save(OUT / f"before_all_pages_{size}.png", optimize=True)
        new = [labeled(Image.open(AFTER / f"{p}_{size}.png"), f"After: {name}", 900)
               for p, name in [("explore", "Explore"), ("rules", "Rules lab"), ("about", "About")]]
        grid(new, 2).save(OUT / f"after_all_pages_{size}.png", optimize=True)
        pair = [labeled(Image.open(BEFORE / f"overview_{size}.png"), "Before: Overview (first screen)", 1000),
                labeled(Image.open(AFTER / f"explore_{size}.png"), "After: Explore (whole page)", 1000)]
        grid(pair, 2).save(OUT / f"before_after_main_{size}.png", optimize=True)
    print(f"wrote {len(list(OUT.glob('*.png')))} images to {OUT.relative_to(ROOT)}")
    tables()


if __name__ == "__main__":
    main()
