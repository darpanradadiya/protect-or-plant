"""Step 6 report tables: LaTeX tables for the final report, built straight from the project outputs.

The report text never retypes a list value. Each table below is written from the processed list files or
the Step 4 tables, so the numbers in the PDF always match the outputs.

Run after build_lists.py:  .venv/bin/python -I src/report_tables.py

Writes report/tables/*.tex:
- top10_protect.tex, top10_plant.tex   first ten hexagons of each list (body tables)
- sensitivity.tex                      one rule changed at a time (body table)
- validation.tex                       who the lists reach, priority zone comparison (body table)
- appendix_protect.tex                 full protect list (longtable)
- appendix_plant.tex                   full plant list (longtable)
- appendix_findings.tex                condensed findings log (longtable)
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

from src.common import PROCESSED  # noqa: E402

OUT = ROOT / "report" / "tables"
TAB = ROOT / "reports" / "tables"
SAT = {"still_hot": "Still hot", "mixed": "Mixed", "unclear_shoreline": "Unclear (shore)",
       "not_confirmed": "Not confirmed"}


def esc(text) -> str:
    """Escape LaTeX special characters in plain text."""
    s = str(text)
    for a, b in [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"),
                 ("_", r"\_"), ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\^{}")]:
        s = s.replace(a, b)
    return s


def code(text: str) -> str:
    """Plain text with `code` spans set in typewriter type that may break after underscores."""
    parts = re.split(r"`([^`]*)`", text)
    out = []
    for k, p in enumerate(parts):
        if k % 2:
            out.append(r"\texttt{" + esc(p).replace(r"\_", r"\_\allowbreak{}") + "}")
        else:
            out.append(esc(p))
    return re.sub(r'"([^"]*)"', r"``\1''", "".join(out))


def stability(r) -> str:
    return f"{r['stability_label']}, {int(r['scenarios_kept'])} of {int(r['n_scenarios'])}"


def residents(r) -> str:
    return f"{r['population']:,.0f}" if r["has_residents"] else "0"


def pts(x: float) -> str:
    """A canopy change in points, two decimals, so -0.98 never reads as -1.0. No "-0.00"."""
    out = f"{x:.2f}"
    return "0.00" if out == "-0.00" else out


def tabularx(spec: str, header: list[str], rows: list[list[str]], size: str = r"\small") -> str:
    lines = [size, r"\begin{tabularx}{\textwidth}{" + spec + "}", r"\toprule", " & ".join(header) + r" \\",
             r"\midrule"]
    lines += [" & ".join(row) + r" \\" for row in rows]
    lines += [r"\bottomrule", r"\end{tabularx}"]
    return "\n".join(lines) + "\n"


def longtable(spec: str, header: list[str], rows: list[list[str]], caption: str, label: str,
              size: str = r"\small") -> str:
    head = " & ".join(header) + r" \\"
    n = len(header)
    lines = [r"{" + size, r"\setlength{\LTcapwidth}{\textwidth}", r"\setlength{\tabcolsep}{4pt}",
             r"\begin{longtable}{" + spec + "}",
             r"\caption{" + caption + r"}\label{" + label + r"}\\", r"\toprule", head, r"\midrule",
             r"\endfirsthead", r"\multicolumn{" + str(n) + r"}{l}{\textit{(continued)}}\\", r"\toprule", head,
             r"\midrule", r"\endhead", r"\bottomrule", r"\endlastfoot"]
    lines += [" & ".join(row) + r" \\" for row in rows]
    lines += [r"\end{longtable}", r"}"]
    return "\n".join(lines) + "\n"


def protect_rows(p: pd.DataFrame, full: bool) -> list[list[str]]:
    rows = []
    for _, r in p.iterrows():
        row = [r["hex_id"], esc(r["neighborhood"]), r["tier"], f"{r['canopy_2019_pct']:.1f}",
               pts(r["change_2019_2024_pts"])]
        if full:
            row.append(pts(r["change_2014_2019_pts"]))
        row.append(f"{r['acres_lost']:.1f}")
        if full:
            row.append(SAT[r["satellite_status"]])
        row.append(stability(r))
        rows.append(row)
    return rows


def plant_rows(p: pd.DataFrame, full: bool) -> list[list[str]]:
    rows = []
    for _, r in p.iterrows():
        row = [r["hex_id"], esc(r["neighborhood"]), str(r["tier"]), str(math.floor(100 * r["heat_rank"])),
               f"{r['canopy_2024_pct']:.1f}", SAT[r["satellite_status"]], residents(r)]
        if full:
            row.append("Yes" if r["field_check"] else "")
        row.append(stability(r))
        rows.append(row)
    return rows


def sentences(text: str, min_words: int = 8) -> str:
    """First sentence of a findings log cell, plus the next ones until it has at least min_words words."""
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z`(])", text.strip())
    out = []
    for s in parts:
        out.append(s)
        if len(" ".join(out).split()) >= min_words:
            break
    return " ".join(out)


def findings_rows() -> list[list[str]]:
    rows = []
    for line in (ROOT / "reports" / "findings_log.md").read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\| F\d+ ", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        fid, step, what, _evidence, handled = cells[:5]
        rows.append([fid, step, code(sentences(what)), code(sentences(handled))])
    return rows


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    protect = pd.read_csv(PROCESSED / "protect_list.csv", dtype={"tier": str}).sort_values("order")
    plant = pd.read_csv(PROCESSED / "plant_list.csv").sort_values("order")

    # Body tables: the first ten hexagons of each list.
    (OUT / "top10_protect.tex").write_text(tabularx(
        "B{0.62in}LP{0.35in}P{0.75in}P{0.95in}P{0.55in}P{0.95in}",
        ["Hexagon", "Neighborhood", "Tier", "Canopy 2019 (\\%)", "Change 2019 to 2024 (points)", "Acres lost",
         "Stability"], protect_rows(protect.head(10), full=False)), encoding="utf-8")
    (OUT / "top10_plant.tex").write_text(tabularx(
        "B{0.62in}LP{0.35in}P{0.6in}P{0.7in}P{0.75in}P{0.65in}P{0.95in}",
        ["Hexagon", "Neighborhood", "Tier", "Hotter than (\\%)", "Canopy 2024 (\\%)", "Satellite", "Residents",
         "Stability"], plant_rows(plant.head(10), full=False)), encoding="utf-8")

    # Body table: the sensitivity test.
    sens = pd.read_csv(TAB / "tab_s4_sensitivity.csv")
    sens = sens.sort_values("list_changed", kind="stable")  # plant rows together, then protect rows
    srows = [[esc(r["scenario"][0].upper() + r["scenario"][1:]), r["list_changed"].capitalize(),
              f"{r['baseline_size']} to {r['scenario_size']}", f"{r['jaccard']:.2f}", str(r["n_added"]),
              str(r["n_dropped"])] for _, r in sens.iterrows()]
    (OUT / "sensitivity.tex").write_text(tabularx(
        "B{2.6in}P{0.6in}P{0.75in}P{0.65in}P{0.6in}L",
        ["Scenario (one change)", "List", "Hexagons", "Overlap", "Added", "Dropped"], srows), encoding="utf-8")

    # Body table: who the lists reach.
    val = pd.read_csv(TAB / "tab_s4_validation.csv")
    vrows = [[esc(r["measure"]), esc(r["All analysis hexagons"]), esc(r["Protect list"]), esc(r["Plant list"])]
             for _, r in val.iterrows()]
    (OUT / "validation.tex").write_text(tabularx(
        "B{2.9in}LLL", ["Measure", "All analysis hexagons", "Protect list", "Plant list"], vrows), encoding="utf-8")

    # Appendices.
    (OUT / "appendix_protect.tex").write_text(longtable(
        "B{0.6in}P{1.0in}P{0.3in}P{0.55in}P{0.62in}P{0.62in}P{0.45in}P{0.78in}P{0.8in}",
        ["Hexagon", "Neighborhood", "Tier", "Canopy 2019 (\\%)", "Change 2019 to 2024", "Change 2014 to 2019",
         "Acres lost", "Satellite", "Stability"], protect_rows(protect, full=True),
        f"Full protect list, in list order ({len(protect)} hexagons). Changes are in percentage points of land.",
        "tab:appendix_protect"), encoding="utf-8")
    (OUT / "appendix_plant.tex").write_text(longtable(
        "B{0.6in}P{1.2in}P{0.3in}P{0.5in}P{0.55in}P{0.78in}P{0.62in}P{0.42in}P{0.8in}",
        ["Hexagon", "Neighborhood", "Tier", "Hotter than (\\%)", "Canopy 2024 (\\%)", "Satellite", "Residents",
         "Field check", "Stability"], plant_rows(plant, full=True),
        f"Full plant list, in list order ({len(plant)} hexagons). Residents are estimates spread by "
        "residential land.", "tab:appendix_plant"), encoding="utf-8")
    frows = findings_rows()
    (OUT / "appendix_findings.tex").write_text(longtable(
        "B{0.4in}P{0.35in}P{3.1in}L".replace("L", r">{\raggedright\arraybackslash}p{2.6in}"),
        ["ID", "Step", "What we found", "How we handled it"], frows,
        f"Condensed findings log ({len(frows)} rows). The full log, with its evidence, is in the project "
        "repository.", "tab:appendix_findings", size=r"\footnotesize"), encoding="utf-8")
    print(f"protect {len(protect)}, plant {len(plant)}, findings {len(frows)}, written to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
