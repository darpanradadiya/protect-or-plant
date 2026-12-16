"""Reading level and jargon counts of the text a visitor sees on screen (Step 16).

Reads the page text that tests/e2e/screen_audit.py saved for the old app (before) and the new app (after),
and scores both the same way, so the two can be compared fairly.

Method, the same for both:
- Each page's text is the main area's innerText, once per tab. Lines that repeat across tabs count once per page.
- "All text" is every unique line. "Prose" is the lines with 6 or more words (sentences, not button names).
- Grade is the Flesch-Kincaid grade from src/readability.py.
- Jargon counts use the same term list as tests/test_labels.py, matched as whole words, case ignored.
  The new glossary is the one place allowed to use the old words, so its lines are counted apart.
- The old reasons (the reason column of data/processed/hex_scored.csv, one sentence each, shown in the old lists)
  are scored too. tests/test_labels.py scores the new reasons.

Usage: python -m src.screen_text_stats
Writes reports/tables/step16_screen_text_stats.json.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

from src.readability import stats

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
OUT = TABLES / "step16_screen_text_stats.json"

JARGON = ["hexagon", "tier", "percentile", "rank", "Protect A", "Protect B", "Plant 1", "Plant 2", "Plant 3",
          "analysis set", "screened", "official", "lens", "LISA", "Moran"]
PATTERN = re.compile(r"\b(" + "|".join(re.escape(j) + ("s?" if " " not in j else "") for j in JARGON) + r")\b",
                     re.IGNORECASE)


def unique_lines(parts: list[str]) -> list[str]:
    seen, out = set(), []
    for part in parts:
        for line in part.splitlines():
            line = line.strip()
            if line and line not in seen:
                seen.add(line)
                out.append(line)
    return out


def term_counts(lines: list[str]) -> dict:
    counts = {j: 0 for j in JARGON}
    for line in lines:
        for m in PATTERN.finditer(line):
            hit = m.group(1).lower()
            for j in JARGON:
                if hit.rstrip("s") == j.lower() or hit == j.lower():
                    counts[j] += 1
                    break
    return counts


def score(pages: dict, glossary_start: str | None = None) -> dict:
    out, all_lines, glossary = {}, [], []
    for name, parts in pages.items():
        lines = unique_lines(parts)
        if glossary_start and glossary_start in lines:
            # the glossary table sits at the end of the last How it works tab
            i = lines.index(glossary_start)
            glossary += lines[i:]
            lines = lines[:i]
        prose = [x for x in lines if len(x.split()) >= 6]
        out[name] = {"all": stats("\n".join(lines)), "prose": stats("\n".join(prose)), "lines": len(lines)}
        all_lines += lines
    prose = [x for x in all_lines if len(x.split()) >= 6]
    out["all_pages"] = {"all": stats("\n".join(all_lines)), "prose": stats("\n".join(prose)),
                        "lines": len(all_lines)}
    out["jargon"] = term_counts(all_lines)
    out["jargon_total"] = sum(out["jargon"].values())
    if glossary_start:
        out["glossary_lines"] = len(glossary)
        out["jargon_in_glossary"] = sum(term_counts(glossary).values())
    return out


def main() -> dict:
    sys.path.insert(0, str(ROOT / "app"))
    import labels as L  # the glossary's heading row

    before = json.loads((TABLES / "step16_before_text.json").read_text(encoding="utf-8"))
    after = json.loads((TABLES / "step16_after_text.json").read_text(encoding="utf-8"))
    scored = pd.read_csv(ROOT / "data" / "processed" / "hex_scored.csv")
    old_reasons = scored.loc[scored["list"].fillna("") != "", "reason"].dropna()
    res = {"method": __doc__.split("Usage:")[0].strip(),
           "old_reasons": {**stats("\n".join(old_reasons)), "n": int(len(old_reasons)),
                           "mean_words": round(float(old_reasons.str.split().str.len().mean()), 1)},
           "before": score(before),
           "after": score(after, glossary_start="\t".join(L.GLOSSARY_COLS))}  # the glossary's heading row
    OUT.write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    r = main()
    for k in ("before", "after"):
        a = r[k]["all_pages"]
        print(k, "grade all", a["all"]["grade"], "prose", a["prose"]["grade"], "lines", a["lines"],
              "jargon", r[k]["jargon_total"])
    print("old reasons grade", r["old_reasons"]["grade"])
