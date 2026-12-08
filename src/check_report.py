"""Step 6 report checks: style, references and numbers in report/protect_or_plant_report.tex.

Run after report_tables.py and after any edit to the report text:
    .venv/bin/python -I src/check_report.py

Checks:
1. Dashes: no em dash character and no triple hyphen in the report or its generated tables.
2. Sentences: body and appendix prose (not tables or captions). A sentence fails when it has more than
   14 words without its parenthetical citations, or more than 15 words with them.
3. No bold or italic terms inside body paragraphs.
4. Every figure and table label is referenced in the text, and every reference has a label.
5. Citations and the reference list match both ways.
6. Number scan: every number in the text matches an output value or a listed non-output number.
7. Key claims: each main number in the report is compared with the output field it comes from.

Writes reports/tables/step6_report_checks.json and reports/tables/tab_s6_number_claims.csv.
Exits with status 1 if any check fails.
"""

from __future__ import annotations

import ast
import json
import math
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

TEX_PATH = ROOT / "report" / "protect_or_plant_report.tex"
TAB = ROOT / "reports" / "tables"
PROCESSED = ROOT / "data" / "processed"
YEAR = r"(?:\d{4}[a-z]?|n\.d\.(?:-[a-e])?)"
CIT = r"\([^()]*?" + YEAR + r"\)"

# Numbers in the text that are not project outputs, with the reason they are allowed.
ALLOWED = {
    "project proposal or bibliography (cited facts)": ["10", "90", "46", "909", "920", "150", "70,000", "1.8", "40", "60",
                                             "94", "108", "2.6", "8", "1930", "2070"],
    "years": ["1995", "2005", "2008", "2010", "2012", "2014", "2017", "2019", "2020", "2021", "2022", "2024", "2025", "2026"],
    "structure: sections, steps, version numbers": [str(i) for i in range(1, 13)] + ["3.12", "6.1", "6.2", "6.3",
                                                                                      "6.4", "6.5"],
    "times of day in the heat data (6 am, 3 pm, 7 pm)": ["6", "3", "7"],
}


# ------------------------------------------------------------------ text helpers
def strip_comments(s: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", s)


def prose(tex: str) -> list[str]:
    """Paragraphs of plain prose: no figures, tables, captions, headings or TikZ."""
    s = strip_comments(tex)
    for env in ["figure", "table", "tikzpicture", "longtable"]:
        s = re.sub(r"\\begin\{" + env + r"\}.*?\\end\{" + env + r"\}", "\n\n", s, flags=re.S)
    s = re.sub(r"\\input\{[^}]*\}", "\n\n", s)
    s = re.sub(r"\\(?:numsec|subhead)\{[^}]*\}", "\n\n", s)
    s = re.sub(r"\\url\{[^}]*\}", "URL", s)
    s = re.sub(r"\\ref\{[^}]*\}", "1", s)
    s = s.replace("~", " ").replace("``", '"').replace("''", '"').replace(r"\%", "%").replace(r"\&", "&")
    s = re.sub(r"\$([^$]*)\$", r"\1", s)
    s = re.sub(r"\\begin\{(itemize|enumerate)\}(\[[^\]]*\])?|\\end\{(itemize|enumerate)\}", "\n\n", s)
    s = s.replace(r"\item", "\n\n").replace(r"\newpage", "\n\n")
    s = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", "", s).replace("{", "").replace("}", "")
    return [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", s) if p.strip()]


def words(s: str) -> list[str]:
    return [w for w in s.split() if re.search(r"[A-Za-z0-9]", w)]


def sentences(paras: list[str]) -> list[str]:
    out = []
    for p in paras:
        out += [x.strip() for x in re.split(r'(?<=[.?!])"?\s+(?=["A-Z0-9])', p) if x.strip()]
    return out


def long_sentences(sents: list[str]) -> list[dict]:
    bad = []
    for s in sents:
        n, n_cit = len(words(re.sub(CIT, "", s))), len(words(s))
        if n > 14 or n_cit > 15:
            bad.append({"words": n, "words_with_citations": n_cit, "sentence": s})
    return bad


# ------------------------------------------------------------------ checks 1 to 5
def style_checks(tex: str, gen: dict[str, str]) -> dict:
    res: dict = {}
    res["em_dash_chars"] = tex.count("\u2014") + sum(t.count("\u2014") for t in gen.values())
    res["triple_hyphens"] = len(re.findall(r"---", strip_comments(tex))) + sum(t.count("---") for t in gen.values())

    body_tex = tex.split("BODY START", 1)[1].split("BODY END", 1)[0]
    appx_tex = tex.split(r"\end{apareferences}", 1)[1].split(r"\end{document}")[0]
    body, appx = prose(body_tex), prose(appx_tex)
    res["body_words"] = sum(len(words(p)) for p in body)
    res["body_words_without_citations"] = sum(len(words(re.sub(CIT, "", p))) for p in body)
    exec_tex = body_tex.split(r"\numsec{1. Introduction}")[0]
    res["executive_summary_words"] = sum(len(words(p)) for p in prose(exec_tex))
    res["appendix_prose_words"] = sum(len(words(p)) for p in appx)
    sb, sa = sentences(body), sentences(appx)
    res["sentences"] = len(sb) + len(sa)
    res["mean_words_per_sentence"] = round(sum(len(words(re.sub(CIT, "", s))) for s in sb + sa) / len(sb + sa), 1)
    res["long_sentences"] = long_sentences(sb + sa)

    raw = re.sub(r"\\begin\{(figure|table|tikzpicture)\}.*?\\end\{\1\}", "", body_tex, flags=re.S)
    raw = re.sub(r"\\(?:numsec|subhead)\{[^}]*\}", "", strip_comments(raw))
    res["bold_or_italic_in_body"] = re.findall(r"\\(?:textbf|emph|textit|underline|hl)\{[^}]*\}", raw)
    # The Method section has its own Steps 1 to 6 (its headings). Pipeline step numbers never appear in the body,
    # captions included.
    steps = re.sub(r"\\subhead\{Step \d: [^}]*\}", "", strip_comments(body_tex))
    res["pipeline_step_mentions"] = re.findall(r"\bSteps?[~\s]*\d", steps)

    labels = re.findall(r"\\label\{((?:fig|tab):[^}]*)\}", tex + "".join(gen.values()))
    refs = re.findall(r"\\ref\{([^}]*)\}", tex)
    res["labels"] = len(labels)
    res["unreferenced_labels"] = [x for x in labels if x not in refs]
    res["references_without_label"] = sorted({r for r in refs if r not in labels})
    body_part = tex.split("BODY END")[0]
    res["body_figures"] = len(re.findall(r"\\begin\{figure\}", body_part))
    res["body_tables"] = len(re.findall(r"\\begin\{table\}", body_part))
    res["citations"] = citation_check(tex, gen)
    return res


def citation_check(tex: str, gen: dict[str, str]) -> dict:
    block = tex.split(r"\begin{apareferences}")[1].split(r"\end{apareferences}")[0]
    keys = {}
    for item in [re.sub(r"\s+", " ", i).strip() for i in block.split(r"\item")[1:]]:
        m = re.match(r"(.+?)\. \((" + YEAR + r")\)", item)
        author, year = m.group(1), m.group(2)
        people = re.findall(r"([A-Z][a-zé]+(?:[A-Z][a-zé]+)?), [A-Z]\.", author + ".")  # surnames, McFarland too
        if people and not re.match(r"[A-Z][A-Za-zé' -]+, [A-Z]\.", author + "."):
            people = [author.split(", ")[0]] + people  # a group author listed first
        if people:
            name = people[0] if len(people) == 1 else (
                f"{people[0]} and {people[1]}" if len(people) == 2 else f"{people[0]} et al.")
        else:
            name = author
        keys[(name, year)] = False
    text = re.sub(r"\s+", " ", strip_comments(tex.split(r"\begin{apareferences}")[0] + "".join(gen.values()))
                  .replace("~", " "))
    unknown = []
    for m in re.finditer(r"\(([^()]*?" + YEAR + r")\)", text):
        before = text[max(0, m.start() - 80):m.start()].rstrip()
        for part in [p.strip().replace(r"\&", "&").replace(" & ", " and ") for p in m.group(1).split(";")]:
            mm = re.match(r"(.+),\s*(" + YEAR + r")$", part)
            if mm:
                key = (mm.group(1).strip(), mm.group(2))
            else:
                key = next(((n, y) for (n, y) in keys if y == part and before.endswith(n)), None)
                if key is None:
                    if re.fullmatch(YEAR, part):
                        unknown.append(f"...{before[-40:]} ({part})")
                    continue
            if key in keys:
                keys[key] = True
            else:
                unknown.append(f"{key[0]} ({key[1]})")
    return {"references": len(keys), "references_not_cited": [f"{n} ({y})" for (n, y), c in keys.items() if not c],
            "citations_without_reference": unknown}


# ------------------------------------------------------------------ check 6: number scan
def registry() -> set[str]:
    vals: set[str] = set()

    def add(v) -> None:
        try:
            f = float(str(v).replace(",", "").rstrip("."))
        except ValueError:
            return
        if math.isnan(f):
            return
        for x in (f, abs(f)):
            vals.update({f"{x:.0f}", f"{x:.1f}", f"{x:.2f}", f"{x:.3f}", f"{x:,.0f}", f"{x:,.1f}",
                         str(math.floor(x))})
            if x <= 1.0001:
                vals.update({f"{100 * x:.0f}", f"{100 * x:.1f}", str(math.floor(100 * x))})

    def walk(o) -> None:
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, bool):
            return
        elif isinstance(o, (int, float)):
            add(o)
        elif isinstance(o, str):
            for m in re.findall(r"-?\d[\d,]*\.?\d*", o):
                add(m)

    for name in ["eda_results.json", "step4_results.json", "step6_results.json"]:
        walk(json.loads((TAB / name).read_text(encoding="utf-8")))
    for csv in sorted(TAB.glob("tab_*.csv")):
        if csv.name == "tab_s6_number_claims.csv":
            continue
        walk(pd.read_csv(csv).astype(object).values.tolist())
    for name in ["protect_list.csv", "plant_list.csv"]:
        walk(pd.read_csv(PROCESSED / name).select_dtypes("number").values.tolist())
    walk((ROOT / "reports" / "findings_log.md").read_text(encoding="utf-8"))
    walk(re.findall(r"=\s*(-?\d+\.?\d*)", (ROOT / "src" / "rules.py").read_text(encoding="utf-8")))
    return vals


def number_scan(tex: str) -> dict:
    vals = registry()
    allowed = {v for vs in ALLOWED.values() for v in vs}
    t = tex.split(r"\begin{document}", 1)[1]
    t = t.split(r"\begin{apareferences}")[0] + t.split(r"\end{apareferences}")[1]
    t = strip_comments(t)
    t = re.sub(r"\\begin\{titlepage\}.*?\\end\{titlepage\}", "", t, flags=re.S)
    t = re.sub(r"\\begin\{tikzpicture\}\[[^\]]*\]", "", t)
    t = re.sub(r"\\node\[[^\]]*\]|\\draw\[[^\]]*\][^;]*;", "", t)
    t = re.sub(r"\\(label|ref|input|includegraphics|url)(\[[^\]]*\])?\{[^}]*\}", " ", t)
    t = re.sub(r"\\begin\{(tabularx|longtable)\}\{[^}]*\}(\{[^}]*\})?|\[(leftmargin|width)[^\]]*\]", " ", t)
    t = re.sub(r"[BP]\{\d*\.?\d+in\}", " ", t)  # column widths in table specs
    t = t.replace(r"\%", "%").replace("~", " ").replace("$", "")
    found, unmatched = 0, []
    for m in re.finditer(r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?", t):
        tok = m.group(0).rstrip(",")
        found += 1
        if tok.lstrip("-") in vals or tok.lstrip("-") in allowed:
            continue
        unmatched.append({"number": tok, "context": re.sub(r"\s+", " ", t[max(0, m.start() - 60):m.end() + 40])})
    return {"numbers": found, "unmatched": unmatched, "allowed_non_output_numbers": ALLOWED}


# ------------------------------------------------------------------ check 7: key claims
def claims() -> list[dict]:
    s4 = json.loads((TAB / "step4_results.json").read_text(encoding="utf-8"))
    s6 = json.loads((TAB / "step6_results.json").read_text(encoding="utf-8"))
    eda = json.loads((TAB / "eda_results.json").read_text(encoding="utf-8"))
    prot = pd.read_csv(PROCESSED / "protect_list.csv", dtype={"tier": str}).set_index("hex_id")
    plant = pd.read_csv(PROCESSED / "plant_list.csv").set_index("hex_id")
    scored = pd.read_csv(PROCESSED / "hex_scored.csv", index_col="hex_id", dtype={"tier": str})
    sens = pd.read_csv(TAB / "tab_s4_sensitivity.csv").set_index("scenario")
    moran = pd.read_csv(TAB / "tab_c4_morans_i.csv").set_index("variable")
    c6 = pd.DataFrame(eda["c6"]["table"])
    c6 = c6[(c6["period"] == "2019-2024") & (c6["dead zone (points)"] == 1.0)].iloc[0]
    q = pd.DataFrame(eda["c7"]["quintile_medians"])
    q = q[q["grouping"] == "low income share"].set_index(["variable", "quintile"])["median"]
    prof = s4["profile"]
    sat = s4["satellite"]
    lisa = {(r["measure"].split(" (")[0], r["cluster"].split(" (")[0]): r for r in s6["lisa"]}
    inc = s6["income"]  # the income chart, rebuilt with the final heat rank
    grp = {g["group"]: g for g in inc["groups"]}
    fin = "Final heat rank"
    excl = {k: 0 for k in ["tiny", "harbor_islands", "heat_missing", "airport", "water"]}
    for reasons, n in eda["excluded_by_reason"].items():
        for r in reasons.split(";"):
            excl[r] += n
    pc = plant["satellite_rank"].loc[["AA-10", "Y-9", "Y-10"]]
    border = prot[prot["stability_label"] == "borderline"]
    added = sens.loc["heat index instead of air temperature", "added"].split(", ")
    log = (ROOT / "reports" / "findings_log.md").read_text(encoding="utf-8")
    pages = len(list((ROOT / "app" / "views").glob("*.py")))
    layers = len(ast.literal_eval(re.search(r"^LAYERS = (\[.*\])$", (ROOT / "app" / "dash_common.py")
                                            .read_text(encoding="utf-8"), re.M).group(1)))
    collect = subprocess.run([sys.executable, "-m", "pytest", "tests/test_app.py", "--collect-only", "-q"],
                             cwd=ROOT, capture_output=True, text=True).stdout
    tests = int(re.search(r"(\d+) tests? collected", collect).group(1))
    collect = subprocess.run([sys.executable, "-m", "pytest", "tests/e2e", "--collect-only", "-q"],
                             cwd=ROOT, capture_output=True, text=True).stdout
    browser_tests = int(re.search(r"(\d+) tests? collected", collect).group(1))

    rows = [
        ("Hexagons, all", "682", s4["n_total"], "step4_results.json n_total"),
        ("Hexagons in the analysis", "553", s4["n_analysis"], "step4_results.json n_analysis"),
        ("Hexagons left out", "129", s4["n_total"] - s4["n_analysis"], "n_total minus n_analysis"),
        ("Left out: tiny", "65", excl["tiny"], "eda_results.json excluded_by_reason"),
        ("Left out: Harbor Islands", "51", excl["harbor_islands"], "eda_results.json excluded_by_reason"),
        ("Left out: no heat", "37", excl["heat_missing"], "eda_results.json excluded_by_reason"),
        ("Left out: airport", "34", excl["airport"], "eda_results.json excluded_by_reason"),
        ("Left out: water", "5", excl["water"], "eda_results.json excluded_by_reason"),
        ("Acres per full hexagon", "62", round(2_690_977.6 / 43_560), "findings log F07 (2,690,977.6 sq ft)"),
        ("Findings log rows", "59", len(re.findall(r"^\| F\d+ ", log, flags=re.M)), "reports/findings_log.md"),
        ("Protect list size", "35", s4["sizes"]["protect"], "step4_results.json sizes"),
        ("Protect Tier A", "15", s4["sizes"]["protect_by_tier"]["A"], "step4_results.json sizes"),
        ("Protect Tier B", "20", s4["sizes"]["protect_by_tier"]["B"], "step4_results.json sizes"),
        ("Plant list size", "66", s4["sizes"]["plant"], "step4_results.json sizes"),
        ("Plant Tier 1", "47", s4["sizes"]["plant_by_tier"]["1"], "step4_results.json sizes"),
        ("Plant Tier 2", "16", s4["sizes"]["plant_by_tier"]["2"], "step4_results.json sizes"),
        ("Plant Tier 3", "3", s4["sizes"]["plant_by_tier"]["3"], "step4_results.json sizes"),
        ("Plant hexagons with no residents", "13", s4["sizes"]["plant_no_residents"], "step4_results.json sizes"),
        ("Plant hexagons hot at 3 pm", "50", s4["sizes"]["plant_hot_at_3pm"], "step4_results.json sizes"),
        ("Leafy cutoff (%)", "31.5", round(s4["cutoffs"]["leafy_canopy_2019_pct"], 1), "step4_results.json cutoffs"),
        ("Low canopy cutoff (%)", "13.0", round(s4["cutoffs"]["low_canopy_2024_pct"], 1), "step4_results.json cutoffs"),
        ("Plant still hot", "47", sat["plant_by_status"]["still_hot"], "step4_results.json satellite"),
        ("Plant mixed", "11", sat["plant_by_status"]["mixed"], "step4_results.json satellite"),
        ("Plant unclear at shore", "5", sat["plant_by_status"]["unclear_shoreline"], "step4_results.json satellite"),
        ("Plant not confirmed", "3", sat["plant_by_status"]["not_confirmed"], "step4_results.json satellite"),
        ("Plant still hot in both years", "45", int(plant["still_hot_both_years"].sum()), "plant_list.csv"),
        ("Hexagons hot in 2019", "111", sat["hot_2019"], "step4_results.json satellite"),
        ("Hot in 2019 and still hot", "78", sat["hot_2019_by_status"]["still_hot"], "step4_results.json satellite"),
        ("Hot in 2019, not confirmed", "3", sat["hot_2019_by_status"]["not_confirmed"], "step4_results.json"),
        ("All analysis hexagons still hot", "222", sat["all_analysis"]["still_hot"], "step4_results.json satellite"),
        ("Shoreline label, analysis hexagons", "101", sat["all_analysis"]["unclear_shoreline"], "step4_results.json"),
        ("Heat rank vs satellite rank", "0.71", round(s4["rank_agreement"]["heat_air_a_vs_lst_a_spearman"], 2),
         "step4_results.json rank_agreement"),
        ("Field check satellite rank, low", "0.29", round(pc.min(), 2), "plant_list.csv satellite_rank"),
        ("Field check satellite rank, high", "0.37", round(pc.max(), 2), "plant_list.csv satellite_rank"),
        ("Protect core", "28", s4["stability"]["protect"]["core"], "step4_results.json stability"),
        ("Protect borderline", "7", s4["stability"]["protect"]["borderline"], "step4_results.json stability"),
        ("Plant core", "52", s4["stability"]["plant"]["core"], "step4_results.json stability"),
        ("Plant borderline", "14", s4["stability"]["plant"]["borderline"], "step4_results.json stability"),
        ("Borderline protect cover, low (%)", "32", round(border["canopy_2019_pct"].min()), "protect_list.csv"),
        ("Borderline protect cover, high (%)", "35", round(border["canopy_2019_pct"].max()), "protect_list.csv"),
        ("Borderline protect loss, smallest", "1.1", round(-border["change_2019_2024_pts"].max(), 1),
         "protect_list.csv"),
        ("Borderline protect loss, largest", "1.5", round(-border["change_2019_2024_pts"].min(), 1),
         "protect_list.csv"),
        ("Plant overlap, lowest", "0.75", round(sens[sens.list_changed == "plant"].jaccard.min(), 2),
         "tab_s4_sensitivity.csv"),
        ("Plant overlap, highest", "0.88", round(sens[sens.list_changed == "plant"].jaccard.max(), 2),
         "tab_s4_sensitivity.csv"),
        ("Protect overlap, lowest", "0.54", round(sens[sens.list_changed == "protect"].jaccard.min(), 2),
         "tab_s4_sensitivity.csv"),
        ("Protect overlap, highest", "0.81", round(sens[sens.list_changed == "protect"].jaccard.max(), 2),
         "tab_s4_sensitivity.csv"),
        ("Heat index swap: added", "9", int(sens.loc["heat index instead of air temperature", "n_added"]),
         "tab_s4_sensitivity.csv"),
        ("Heat index swap: dropped", "10", int(sens.loc["heat index instead of air temperature", "n_dropped"]),
         "tab_s4_sensitivity.csv"),
        ("Heat index swap: added in East Boston", "7",
         int((scored.loc[added, "neighborhood"] == "East Boston").sum()), "tab_s4_sensitivity.csv + hex_scored"),
        ("Loss cutoff 1.5: dropped", "16", int(sens.loc["protect loss cutoff -1.5 points", "n_dropped"]),
         "tab_s4_sensitivity.csv"),
        ("Leafy cutoff 75th: dropped", "13", int(sens.loc["protect leafy cutoff 75th percentile", "n_dropped"]),
         "tab_s4_sensitivity.csv"),
        ("Scenarios", "10", len(sens), "tab_s4_sensitivity.csv"),
        ("Plant scenarios", "6", int((sens.list_changed == "plant").sum()), "tab_s4_sensitivity.csv"),
        ("Protect scenarios", "4", int((sens.list_changed == "protect").sum()), "tab_s4_sensitivity.csv"),
        ("Plant in priority zone", "26", prof["Plant list"]["in_priority_zone_n"], "step4_results.json profile"),
        ("Plant in priority zone (%)", "39", round(100 * prof["Plant list"]["in_priority_zone_share"]),
         "step4_results.json profile"),
        ("All hexagons in priority zone (%)", "18",
         round(100 * prof["All analysis hexagons"]["in_priority_zone_share"]), "step4_results.json profile"),
        ("Plant outside the zone", "40", len(s4["plant_outside_zone"]), "step4_results.json plant_outside_zone"),
        ("Protect in priority zone", "0", prof["Protect list"]["in_priority_zone_n"], "step4_results.json profile"),
        ("Plant in heat hours layer (%)", "71", round(100 * prof["Plant list"]["pz_heat_hours_share"]),
         "step4_results.json profile"),
        ("All in heat hours layer (%)", "27", round(100 * prof["All analysis hexagons"]["pz_heat_hours_share"]),
         "step4_results.json profile"),
        ("Plant in focus neighborhoods (%)", "23", round(100 * prof["Plant list"]["focus_share"]),
         "step4_results.json profile"),
        ("All in focus neighborhoods (%)", "35", round(100 * prof["All analysis hexagons"]["focus_share"]),
         "step4_results.json profile"),
        ("Plant median low income share (%)", "17.8", round(100 * prof["Plant list"]["lowinc_median"], 1),
         "step4_results.json profile"),
        ("All median low income share (%)", "21.6", round(100 * prof["All analysis hexagons"]["lowinc_median"], 1),
         "step4_results.json profile"),
        ("Protect residents", "28,004", f"{prof['Protect list']['population']:,.0f}", "step4_results.json profile"),
        ("Plant residents", "61,017", f"{prof['Plant list']['population']:,.0f}", "step4_results.json profile"),
        ("Median canopy, analysis hexagons (%)", "24.7",
         round(prof["All analysis hexagons"]["canopy_2024_median"], 1), "step4_results.json profile"),
        ("Longest reason (words)", "29", s4["reason_words_max"], "step4_results.json reason_words_max"),
        ("Protect: Hyde Park", "17", int((prot.neighborhood == "Hyde Park").sum()), "protect_list.csv"),
        ("Protect: Mattapan", "8", int((prot.neighborhood == "Mattapan").sum()), "protect_list.csv"),
        ("Protect: West Roxbury", "5", int((prot.neighborhood == "West Roxbury").sum()), "protect_list.csv"),
        ("Plant: South Boston", "12", int((plant.neighborhood == "South Boston").sum()), "plant_list.csv"),
        ("Plant: South Boston Waterfront", "12", int((plant.neighborhood == "South Boston Waterfront").sum()),
         "plant_list.csv"),
        ("Plant: Charlestown", "9", int((plant.neighborhood == "Charlestown").sum()), "plant_list.csv"),
        ("Plant: East Boston", "8", int((plant.neighborhood == "East Boston").sum()), "plant_list.csv"),
        ("P-28 cover 2019 (%)", "34", round(prot.loc["P-28", "canopy_2019_pct"]), "protect_list.csv"),
        ("P-28 loss (points)", "3.0", round(-prot.loc["P-28", "change_2019_2024_pts"], 1), "protect_list.csv"),
        ("P-28 loss (acres)", "1.9", round(prot.loc["P-28", "acres_lost"], 1), "protect_list.csv"),
        ("X-13 hotter than (%)", "99", math.floor(100 * plant.loc["X-13", "heat_rank"]), "plant_list.csv"),
        ("X-13 cover 2024 (%)", "2.9", round(plant.loc["X-13", "canopy_2024_pct"], 1), "plant_list.csv"),
        ("Final heat rank Moran's I", "0.917", round(s6["moran"][list(s6["moran"])[0]]["moran_i"], 3),
         "step6_results.json moran"),
        ("Step 3 heat rank Moran's I", "0.869", round(s6["moran"][list(s6["moran"])[1]]["moran_i"], 3),
         "step6_results.json moran"),
        ("Final hot spots", "141", lisa[(fin, "Hot spot")]["hexagons"], "step6_results.json lisa"),
        ("Final hot spots after FDR", "120", lisa[(fin, "Hot spot")]["hexagons_fdr"], "step6_results.json lisa"),
        ("Final cool spots", "166", lisa[(fin, "Cool spot")]["hexagons"], "step6_results.json lisa"),
        ("Final cool spots after FDR", "127", lisa[(fin, "Cool spot")]["hexagons_fdr"], "step6_results.json lisa"),
        ("Hot spots in both versions", "112", s6["hot_spots_both"], "step6_results.json"),
        ("Plant hexagons in final hot spots", "62", s6["plant_in_final_hot_spots"], "step6_results.json"),
        ("Hexagons with residents", "482", eda["c7"]["n_lowinc"], "eda_results.json c7"),
        ("Hexagons with residents, income chart", "482", inc["n_with_residents"], "step6_results.json income"),
        ("Median canopy, group 1 (%)", "34.6", round(q[("canopy_pct_2024", "Q1")], 1), "eda_results.json c7"),
        ("Median canopy, group 5 (%)", "21.2", round(q[("canopy_pct_2024", "Q5")], 1), "eda_results.json c7"),
        ("Median canopy, group 1, income chart (%)", "34.6", round(grp["Q1"]["median canopy 2024 (%)"], 1),
         "step6_results.json income"),
        ("Median canopy, group 5, income chart (%)", "21.2", round(grp["Q5"]["median canopy 2024 (%)"], 1),
         "step6_results.json income"),
        ("Median final heat rank, group 1", "0.24", f'{grp["Q1"]["median final heat rank"]:.2f}',
         "step6_results.json income"),
        ("Median final heat rank, group 5", "0.66", f'{grp["Q5"]["median final heat rank"]:.2f}',
         "step6_results.json income"),
        ("Median final heat rank, all analysis hexagons", "0.50", f'{inc["median_final_heat_rank_all_analysis"]:.2f}',
         "step6_results.json income"),
        ("Final heat rank vs low income share", "0.33", f'{inc["spearman_final_heat_lowinc"]:.2f}',
         "step6_results.json income"),
        ("Plant list heat cutoff", "0.80", f'{inc["plant_heat_cutoff"]:.2f}', "step6_results.json income (rules.py)"),
        ("Hexagons in group 5", "97", grp["Q5"]["hexagons"], "step6_results.json income"),
        ("Group 5 below the plant heat cutoff", "76", grp["Q5"]["below cutoff"], "step6_results.json income"),
        ("Group 5 on the plant list", "12", grp["Q5"]["on plant list"], "step6_results.json income"),
        ("Canopy vs low income share", "-0.24",
         round(eda["c3"]["spearman"]["canopy_pct_2024|svi_lowinc_share"]["rho"], 2), "eda_results.json c3"),
        ("Canopy vs surface temperature", "-0.59", round(eda["c3"]["canopy24_vs_lst"]["rho"], 2),
         "eda_results.json c3"),
        ("Heat index rank vs satellite", "0.59", round(eda["c3"]["heat_rank_vs_lst_rank"]["rho"], 2),
         "eda_results.json c3"),
        ("Air temperature rank vs satellite", "0.71", round(eda["c3"]["air_rank_vs_lst_rank"], 2),
         "eda_results.json c3"),
        ("Lost cover 2019 to 2024 (1 point dead zone)", "87", int(c6["lost"]), "eda_results.json c6"),
        ("Steady 2019 to 2024", "274", int(c6["steady"]), "eda_results.json c6"),
        ("Gained 2019 to 2024", "192", int(c6["gained"]), "eda_results.json c6"),
        ("Canopy change Moran's I", "0.27", round(moran.loc["Canopy change 2019-2024 (points)", "moran_i"], 2),
         "tab_c4_morans_i.csv"),
        ("Dashboard pages", "three", {3: "three", 7: "seven"}.get(pages, str(pages)), "app/views"),
        ("Dashboard map layers", "six", {5: "five", 6: "six"}.get(layers, str(layers)), "app/dash_common.py LAYERS"),
        ("Dashboard app tests", "36", tests, "pytest --collect-only tests/test_app.py"),
        ("Dashboard browser tests", "23", browser_tests, "pytest --collect-only tests/e2e"),
    ]
    out = []
    for claim, report, value, source in rows:
        out.append({"claim": claim, "report": report, "output": str(value), "source": source,
                    "match": str(value) == report})
    return out


def main() -> None:
    tex = TEX_PATH.read_text(encoding="utf-8")
    gen = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "report" / "tables").glob("*.tex")}
    res = style_checks(tex, gen)
    res["number_scan"] = number_scan(tex)
    cl = claims()
    missing = [c["claim"] for c in cl if c["report"].replace("-", "$-") not in tex and c["report"] not in tex]
    pd.DataFrame(cl).to_csv(TAB / "tab_s6_number_claims.csv", index=False)
    res["claims"] = {"checked": len(cl), "mismatches": [c for c in cl if not c["match"]],
                     "report_value_not_found_in_text": missing}
    fails = {
        "dashes": res["em_dash_chars"] + res["triple_hyphens"] > 0,
        "long sentences": bool(res["long_sentences"]),
        "bold or italic in body": bool(res["bold_or_italic_in_body"]),
        "pipeline step numbers in body": bool(res["pipeline_step_mentions"]),
        "labels": bool(res["unreferenced_labels"] or res["references_without_label"]),
        "citations": bool(res["citations"]["references_not_cited"] or res["citations"]["citations_without_reference"]),
        "claims": bool(res["claims"]["mismatches"]),
    }
    res["failed"] = [k for k, v in fails.items() if v]
    (TAB / "step6_report_checks.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("number_scan", "claims")}, indent=1))
    print("number scan:", res["number_scan"]["numbers"], "numbers,", len(res["number_scan"]["unmatched"]), "unmatched")
    for u in res["number_scan"]["unmatched"]:
        print("   ", u)
    print("claims:", len(cl), "checked,", len(res["claims"]["mismatches"]), "mismatches")
    for c in res["claims"]["mismatches"]:
        print("   ", c)
    print("claim values not found in the report text:", missing)
    sys.exit(1 if res["failed"] else 0)


if __name__ == "__main__":
    main()
