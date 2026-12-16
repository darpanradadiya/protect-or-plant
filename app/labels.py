"""Every word the dashboard shows: names, help text, legends, tooltips, reasons and the glossary.

The pages and dash_common take their words from here, so one file sets the app's language.
tests/test_labels.py checks it: no internal codes outside the glossary, and a Flesch-Kincaid grade of 8 or
below. Cutoffs come from src/rules.py and the data at run time. Nothing here copies a number from the rules.
docs/naming_guide.md lists the old and new names.

Writing rules: plain words, short sentences (under 15 words where possible), no dashes as punctuation.
Area IDs such as X-13 appear only as small secondary text. Neighborhood names lead.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

LOADED_MTIME = Path(__file__).stat().st_mtime  # app.py reloads this module when the file is newer

# ---------------------------------------------------------------- app and pages
APP_NAME = "Protect or Plant"
APP_TAGLINE = "Boston trees and heat"
PAGE_MAP, PAGE_WHATIF, PAGE_HOW = "Map", "What if?", "How it works"

HEADER = {
    PAGE_MAP: ("Where should Boston plant new trees, and where should it save the trees it has?",
               "Each colored area is a place to look first. Click one to see why it was picked."),
    PAGE_WHATIF: ("What if the rules were different?",
                  "The main lists use four simple rules. Move a slider to see which areas would join or leave. "
                  "The main lists do not change."),
    PAGE_HOW: ("How it works",
               "How the two lists are made, where the data comes from, and what the tool cannot tell you."),
}
NARROW_NOTE = "Narrow window: the page stacks, so scroll down to see everything."
FOOTER = "This tool shows where to look first. It is not a final decision. Check each place on site before planting."
SOURCE_CODE = "Source code"
SOURCE_CODE_HELP = "The code, the data and the full report on GitHub."
CREDITS = ("Built by Project Group 2 for the ALY6980 Capstone, Fall 2026. The team: Darpan Radadiya, Hyun Jin Kim, "
           "Jierong Zhang and Kuan-Yu Chen. Sponsor: Prof. Roy Wada.")

# ---------------------------------------------------------------- areas
AREA = "area"
AREA_WORDS = ("Boston is split into 682 equal six-sided areas. Each full area is about 62 acres, roughly 47 "
              "football fields. Areas at the shore or the city edge are cut smaller.")
POINTS_WORDS = ("Tree cover is the share of the ground under trees. A change of 1 point is 1% of the ground. Going "
                "from 30% to 28% tree cover is a loss of 2 points.")
LEFT_OUT = {"tiny": "it has too little land", "water": "it is mostly water", "airport": "it is mostly Logan Airport",
            "harbor_islands": "it is on the Harbor Islands", "heat_missing": "it has no street heat reading"}
LEFT_OUT_SHORT = {"tiny": "too little land", "water": "mostly water", "airport": "Logan Airport",
                  "harbor_islands": "Harbor Islands", "heat_missing": "no street heat reading"}

# ---------------------------------------------------------------- the two lists and five priority groups
LIST_NAME = {"plant": "Plant trees here", "protect": "Save trees here"}
LIST_SHORT = {"plant": "Plant trees", "protect": "Save trees"}
SHOW_LABEL = "Show"
SHOW_BOTH = "Both"
SHOW_OPTIONS = [SHOW_BOTH, LIST_SHORT["plant"], LIST_SHORT["protect"]]
SHOW_HELP = "Show places to plant new trees, places to save the trees they have, or both."


@dataclass(frozen=True)
class Priority:
    name: str       # full name, used on the map, in the legend and in the details
    short: str      # inside a list tab, where the list is already named
    meaning: str    # one line: what puts an area in this group
    next_step: str  # what to do next


# Keys are internal (list, group) codes from the scoring. They are never shown.
PRIORITY = {
    ("plant", "1"): Priority("Plant trees: top priority", "Top priority",
                             "Hot in July 2019, and still hot in satellite images from 2024 and 2025.",
                             "Walk the area to find spots for new trees, such as streets, school yards and "
                             "parking lots."),
    ("plant", "2"): Priority("Plant trees: likely", "Likely",
                             "Hot in July 2019, but the satellite reading is mixed or blurred by nearby water.",
                             "Check how hot it feels on site, then look for spots for new trees."),
    ("plant", "3"): Priority("Plant trees: check on site", "Check on site",
                             "Hot in July 2019, but the satellite does not agree.",
                             "Visit on a hot afternoon to check the heat before planning new trees."),
    ("protect", "A"): Priority("Save trees: top priority", "Top priority",
                               "Lost trees twice, from 2014 to 2019 and again from 2019 to 2024.",
                               "Find out why trees keep being lost here, and protect the trees that are left."),
    ("protect", "B"): Priority("Save trees: watch", "Watch",
                               "Lost trees recently, from 2019 to 2024.",
                               "Find out why trees were lost, and watch for more loss."),
}
NOT_LISTED = "Not on either list"
LEFT_OUT_NAME = "Left out"
NOT_LISTED_NEXT = "This tool suggests no action here. Local knowledge still matters."

# ---------------------------------------------------------------- Map page controls
NB_LABEL = "Choose a neighborhood"
NB_ALL = "All of Boston"
NB_HELP = "Show one neighborhood. The map fades the rest, and the numbers and lists count only this neighborhood."
CLEAR = "Clear filters"
CLEAR_HELP = "Back to all of Boston, both lists, every group and the Recommendations map."
START = "Start here"
START_HELP = "A short guide in three steps."
LEGEND_LABEL = "Priority groups"
LEGEND_HELP = "Click a name to show only that group. Click it again to show every group."
LEGEND_HINT = "Click a name to show only that group."
LEGEND_ON = "Showing only this group. Click it again to show all."
LAYER_LABEL = "Color the map by"
LAYER_HELP = ("Recommendations shows the two lists. The other choices color every area by one measure, such as "
              "tree cover or heat.")
LAYER_REC = "Recommendations"
LAYERS = [LAYER_REC, "Tree cover today (2024)", "Trees gained or lost (2019 to 2024)", "Street heat (July 2019)",
          "Ground heat from satellite (2024 and 2025)", "Residents with low income"]
BASEMAP_LABEL = "Background map"
BASEMAP_STREETS, BASEMAP_PLAIN = "Streets", "Plain"
BASEMAP_HELP = ("Streets shows roads and place names from a free online map. Plain needs no internet and shows "
                "neighborhood names.")
BASEMAP_OFFLINE = " No internet right now, so the map is plain."
ZONE_LABEL = "Show the city's tree priority zones"
ZONE_HELP = ("Outlines the places the city's Urban Forest Plan puts first for trees. It is shown for comparison. "
             "It does not change the lists.")
MAP_ALT = "Map of Boston areas. The list tabs give the same information as tables."
MAP_HINT = "Scroll to zoom. Drag to move. Double-click to reset."
MAP_SELECTED = "Black edge: the area you picked"
MAP_PLAIN = "Plain map: no streets"
MAP_FADED = "Faded: outside {nb}"
MAP_ZONE = "Black line: city tree priority zone"
MAP_LISTED_OUTLINE = "Dark edge: areas in the groups you chose"
LEGEND_OTHER = "White: checked, not on a list"
LEGEND_LEFT_OUT = "Gray: left out"
LEGEND_NO_VALUE = "No reading"
LEGEND_ARIA = "Map key"

# Numeric layers: (title, low end, high end). The data columns live in dash_common.
LAYER_LEGEND = {
    "Tree cover today (2024)": ("Share of the ground under trees in 2024", "0%", "70% or more"),
    "Trees gained or lost (2019 to 2024)": ("Change in tree cover from 2019 to 2024. Brown lost trees, green "
                                            "gained trees", "Lost 4 points or more", "Gained 4 points or more"),
    "Street heat (July 2019)": ("Air heat measured on the street in July 2019, compared with other areas",
                                "Coolest", "Hottest"),
    "Ground heat from satellite (2024 and 2025)": ("Ground heat from space in summer 2024 and 2025, compared with "
                                                   "other areas", "Coolest", "Hottest"),
    "Residents with low income": ("Share of residents with low income, for context only", "0%", "60% or more"),
}

# One hover line per numeric layer. {v} is the value, {words} the "hotter than 9 in 10" phrase.
LAYER_VALUE = {
    "Tree cover today (2024)": "Tree cover in 2024: {v:.0f}%",
    "Trees gained or lost (2019 to 2024)": "Tree cover change since 2019: {v:+.1f} points",
    "Street heat (July 2019)": "Street heat: {words}",
    "Ground heat from satellite (2024 and 2025)": "Ground heat from space: {words}",
    "Residents with low income": "Residents with low income: {v:.0f}%",
}
NO_READING_LINE = "No reading here"

# ---------------------------------------------------------------- key numbers
M_PLANT = "Areas to plant trees"
M_PROTECT = "Areas to save trees"
M_PEOPLE = "People living in these areas"
M_PLANT_HELP = "Hot areas with few trees, for the groups and neighborhood you chose."
M_PROTECT_HELP = "Leafy areas that recently lost trees, for the groups and neighborhood you chose."
M_PEOPLE_HELP = ("About how many people live in the areas shown. From census estimates for 2008 to 2012, spread "
                 "over homes.")


def checked_caption(n_checked: int, n_all: int, where: str) -> str:
    return f"{n_checked:,} of {n_all:,} areas checked" + ("" if where == NB_ALL else f" in {where}")


def checked_help(n_left_out: int, counts: dict) -> str:
    parts = [f"{LEFT_OUT_SHORT.get(k, k)} ({v})" for k, v in counts.items()]
    return (f"We left out {n_left_out} areas because there was not enough to go on. Reasons: "
            + ", ".join(parts) + ". Some areas have more than one reason.")


# ---------------------------------------------------------------- side panel
TAB_PLANT = "Plant trees ({n})"
TAB_PROTECT = "Save trees ({n})"
TAB_DETAILS = "Area details"
LIST_RULE = {
    "plant": "Hot in July 2019: hotter than {heat} out of 100 Boston areas. Few trees: the barest {bare}% of "
             "areas, with {cut:.1f}% tree cover or less. Most urgent first.",
    "protect": "Leafy in 2019: the leafiest {leafy}% of areas, with {cut:.1f}% tree cover or more. Lost at least "
               "{loss:g} point of tree cover by 2024. Most urgent first.",
}
LENS_LABEL = "Sort by share of residents with low income"
LENS_HELP = "Puts areas where more residents have low income at the top. It never changes who is on the list."
LENS_ON = "Sorted by share of residents with low income, highest first. Income never decides who is on the list."
SHOWN = "{n} of {total} shown"
DOWNLOAD = "Download this list (opens in Excel)"
DOWNLOAD_HELP = "Saves the rows shown here as a CSV file, with every detail. It opens in Excel or Google Sheets."
ROW_HINT = "Click a row to see why it was picked."
EMPTY_LIST = "No areas match these filters."
COL_NB, COL_AREA, COL_PRIORITY, COL_LOWINC = "Neighborhood", "Area", "Priority", "Low income"
COL_HELP = {COL_NB: "The Boston neighborhood the area is in.",
            COL_AREA: "The area's map ID, such as X-13.",
            COL_PRIORITY: "How urgent the area is within this list.",
            COL_LOWINC: "Share of residents with low income."}
TABLE_ALT = "{name} list. Click a row to open its details."

# CSV columns (the file a planner opens in Excel)
CSV = {"area": "Area ID", "nb": "Neighborhood", "priority": "Priority", "why": "Why it was picked",
       "order": "Order on the list", "people": "People living here (about)",
       "lowinc": "Residents with low income (%)", "cover24": "Tree cover 2024 (%)", "cover19": "Tree cover 2019 (%)",
       "change": "Change 2019 to 2024 (points)", "acres": "Acres of trees lost", "sat": "Satellite check",
       "field": "Visit suggested", "zone": "In a city tree priority zone", "steady": "Steady across rule tests",
       "city": "City-owned land (%)"}
SAT_RESULT = {"still_hot": "Still hot", "mixed": "Mixed", "unclear_shoreline": "Blurred by water",
              "not_confirmed": "Not hot from space", "": ""}

# Area details
FIND_LABEL = "Find an area"
FIND_HELP = "Pick an area by its neighborhood and ID. Or click one on the map or in a list."
FIND_PLACEHOLDER = "Click the map or a list, or pick an area here"
NO_AREA = "No area picked yet. Click a colored area on the map, or a row in a list."
WHY = "Why"
NEXT = "What to do next"
FACTS = "Key facts"
FIELD_CHECK_LINE = "Visit suggested: "
CONTEXT_NOTE = "Income and priority zones are shown for context. They never decide who is on a list."
CARD_REGION = "Area details"
FACT = {"cover": "Tree cover, 2019 and 2024", "change": "Change, 2019 to 2024", "street": "Street heat, July 2019",
        "temps": "Air temperature at 6 am, 3 pm and 7 pm", "sat": "Ground heat from satellite, 2024 and 2025",
        "people": "People living here", "lowinc": "Residents with low income", "zone": "In a city tree priority zone",
        "steady": "How steady", "size": "Land in this area", "paved": "Paved or built ground, 2024"}
FACT_COLS = ("Fact", "Value")
YES, NO = "Yes", "No"
NO_READING = "No reading"
# Number formats with words in them (slider labels, facts and the CSV), kept here with the other words.
FMT = {"heat_slider": "%d out of 100", "pct_slider": "%d%%", "loss_slider": "%.2f points", "pct": "{:.1f}%",
       "pct0": "{:.0f}%", "change": "{:+.1f} points", "lost": " ({acres} of trees lost)",
       "cover": "{a} in 2019, {b} in 2024", "temp": "{:.0f}°F", "acres": "{:.0f} acres"}


# ---------------------------------------------------------------- number words
def k_in_10(share: float) -> int:
    return min(int(math.floor(share * 10 + 1e-9)), 9)


def heat_words(rank: float) -> str:
    """'hotter than 9 in 10 Boston areas'. rank is the share of checked areas this one is hotter than."""
    if rank >= 0.5:
        return f"hotter than {k_in_10(rank)} in 10 Boston areas"
    return f"cooler than {k_in_10(1 - rank)} in 10 Boston areas"


def areas(n: int) -> str:
    return f"{n} area" if n == 1 else f"{n} areas"


def cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def people_words(n: float, has_residents: bool) -> str:
    if not has_residents or not n or n != n:
        return "No one lives here."
    if n < 10:
        return "Fewer than 10 people live here."
    return f"About {n:,.0f} people live here."


def points(x: float) -> str:
    x = abs(x)
    return f"{x:.1f} point" + ("" if round(x, 1) == 1 else "s")


def acres_words(x: float) -> str:
    return "less than a tenth of an acre" if x < 0.05 else f"about {x:.1f} acres"


# ---------------------------------------------------------------- reasons (full sentences)
SAT_SENTENCE = {
    "still_hot": "Satellite images from 2024 and 2025 show it is still hot.",
    "mixed": "Satellite images from 2024 and 2025 give a mixed reading.",
    "unclear_shoreline": "In satellite images, nearby water blurs the reading.",
    "not_confirmed": "Satellite images from 2024 and 2025 do not show it as hot.",
}
HOT_3PM = "It is also one of the hottest areas at 3 pm."
NO_RESIDENTS_ORDER = "Places where people live come first, so it sits lower on the list."


def plant_reason(heat_rank: float, cover_2024: float, sat: str, people: float, has_residents: bool,
                 hot_3pm: bool = False, visit_note: str = "") -> str:
    """Why an area is on the plant list, in full sentences."""
    cover = ("Less than 1% of its ground is covered by trees." if cover_2024 < 1
             else f"Only {cover_2024:.0f}% of its ground is covered by trees.")
    s = [f"This area was {heat_words(heat_rank)} in July 2019.", cover, SAT_SENTENCE.get(sat, "")]
    if hot_3pm:
        s.append(HOT_3PM)
    s.append(people_words(people, has_residents))
    if not has_residents:
        s.append(NO_RESIDENTS_ORDER)
    if visit_note:
        s.append("Someone should visit to check the heat on the street.")
    return " ".join(x for x in s if x)


def protect_reason(cover_2019: float, change: float, acres_lost: float, group: str, people: float,
                   has_residents: bool, hot_3pm: bool = False) -> str:
    """Why an area is on the save list, in full sentences."""
    s = [f"This area was leafy in 2019: {cover_2019:.0f}% of its ground was covered by trees.",
         f"By 2024 its tree cover fell from {cover_2019:.1f}% to {cover_2019 + change:.1f}%, a loss of "
         f"{points(change)}.",
         f"That is {acres_words(acres_lost)} of trees."]
    s.append("It also lost trees from 2014 to 2019, so the loss keeps going." if group == "A"
             else "The loss is recent. It did not lose a full point from 2014 to 2019.")
    if hot_3pm:
        s.append(HOT_3PM)
    s.append(people_words(people, has_residents))
    return " ".join(s)


def short_reason(lst: str, heat_rank: float, cover_2024: float, cover_2019: float, change: float) -> str:
    """One line for the map hover."""
    if lst == "plant":
        return f"{cap(heat_words(heat_rank))}, with {cover_2024:.0f}% tree cover."
    if lst == "protect":
        return f"Tree cover fell from {cover_2019:.1f}% to {cover_2019 + change:.1f}% since 2019."
    return ""


def left_out_sentence(reasons: list[str]) -> str:
    return "This area was left out, because " + " and ".join(LEFT_OUT.get(r, r) for r in reasons) + "."


def left_out_short(reasons: list[str]) -> str:
    return "Left out: " + ", ".join(LEFT_OUT_SHORT.get(r, r) for r in reasons) + "."


def yes_no(ok: bool) -> str:
    return "Yes." if ok else "No."


def not_listed_checks(heat_rank: float, heat_min: float, cover_2024: float, bare: int, bare_cut: float,
                      cover_2019: float, leafy: int, leafy_cut: float, change: float, loss: float,
                      ok: tuple[bool, bool, bool, bool]) -> dict:
    """Plain checks for an area on neither list: {"plant": [lines], "protect": [lines]}.
    ok = (hot enough, few enough trees, leafy enough, lost enough), as the scoring decided them."""
    return {
        "plant": [f"Hot enough? It was {heat_words(heat_rank)}. The rule needs hotter than "
                  f"{round(100 * heat_min)} out of 100. {yes_no(ok[0])}",
                  f"Few enough trees? It had {cover_2024:.1f}% tree cover in 2024. The rule needs the barest "
                  f"{bare}% of areas, {bare_cut:.1f}% or less. {yes_no(ok[1])}"],
        "protect": [f"Leafy enough? It had {cover_2019:.1f}% tree cover in 2019. The rule needs the leafiest "
                    f"{leafy}% of areas, {leafy_cut:.1f}% or more. {yes_no(ok[2])}",
                    f"Lost enough trees? Tree cover changed by {change:+.1f} points from 2019 to 2024. The rule "
                    f"needs a loss of {loss:g} point or more. {yes_no(ok[3])}"],
    }


CHECKS_TITLE = {"plant": "Plant trees here?", "protect": "Save trees here?"}


def steady_words(kept, n) -> str:
    if kept != kept or not n:
        return ""
    return f"Stays on the list in {int(kept)} of {int(n)} tests with other rules"


# ---------------------------------------------------------------- Start here guide
INTRO_TITLE = "Start here"
INTRO_STEPS = [
    ("What the colors mean", "Red and orange areas are places to plant new trees. Green areas with a dark edge "
     "are places to save the trees they have. Darker means more urgent."),
    ("Click an area to see why", "Click any colored area on the map, or a row in a list. Area details explains "
     "why it was picked and what to do next."),
    ("Try What if?", "Open What if? at the top. Change a rule and see which areas would join or leave. The main "
     "lists stay the same."),
]
INTRO_ONCE = "This guide opens on your first visit. Open it again with the Start here button."
INTRO_GO = "Start exploring"

# ---------------------------------------------------------------- What if? page
W_PLANT_HEAD = "Plant trees here: hot and few trees"
W_PROTECT_HEAD = "Save trees here: leafy and losing trees"
W_HEAT = "How hot counts as hot?"
W_HEAT_HELP = "Out of 100 Boston areas. The main rule is {main}. Higher means fewer, hotter places."
W_HEAT_LIVE = "Hot means hotter than {v} out of 100 Boston areas."
W_BARE = "How few trees counts as few?"
W_BARE_HELP = "The barest share of areas. The main rule is {main}%. Higher lets in leafier places."
W_BARE_LIVE = "Few trees means the barest {v}% of areas: {cut:.1f}% tree cover or less in 2024."
W_MEASURE = "How to measure heat"
W_MEASURES = ["Air temperature", "Feels-like temperature"]
W_MEASURE_HELP = "Feels-like temperature adds humidity to the air temperature. The main lists use air temperature."
W_LEAFY = "How leafy counts as leafy?"
W_LEAFY_HELP = "The leafiest share of areas in 2019. The main rule is {main}%. Higher lets in less leafy places."
W_LEAFY_LIVE = "Leafy means the leafiest {v}% of areas: {cut:.1f}% tree cover or more in 2019."
W_LOSS = "How much loss counts?"
W_LOSS_HELP = "Points of tree cover lost from 2019 to 2024. The main rule is {main:g} point."
W_LOSS_LIVE = "Losing trees means a loss of {pts} or more. For example, from 30% to {to:g}% tree cover."
W_RESET = "Back to the main rules"
W_RESET_HELP = "Put every slider back to the rules behind the main lists."
W_NOTE = ("Save trees: top priority also needs a loss of {prior:g} point from 2014 to 2019. That part does not "
          "change here.")
W_WHICH = "Show changes for"
W_WHICH_HELP = "Pick which list the map and the two lists compare with the main list."
W_M_PLANT = "Areas to plant trees"
W_M_PROTECT = "Areas to save trees"
W_M_OVERLAP = "Overlap with the main list"
W_M_COUNT_HELP = "With these rules. The main list has {was}."
W_M_OVERLAP_HELP = "How many areas the two {name} lists share. 100% means this list and the main list are the same."
W_STAY = "Stays on the list ({n})"
W_JOIN = "Would join ({n})"
W_LEAVE = "Would leave ({n})"
W_JOIN_HEAD = "Would join the list: {n}"
W_LEAVE_HEAD = "Would leave the list: {n}"
W_NONE = "None. Move a slider to see changes."
W_BOTH = "With these rules it meets both lists, so it is shown on neither."
W_MAP_ALT = "Map of areas that stay, join or leave with these rules. The lists on the right name them."
W_JOIN_REGION = "Areas that would join the list"
W_LEAVE_REGION = "Areas that would leave the list"


def join_reason(lst: str, f: dict) -> str:
    """Why an area would join a list with the new rules. f holds the area's numbers and both sets of cutoffs."""
    if lst == "plant":
        s = []
        if not f["was_hot"]:
            s.append(f"It now counts as hot: {heat_words(f['heat_new'])}.")
        if not f["was_bare"]:
            s.append(f"It now counts as having few trees: {f['cover24']:.1f}% tree cover.")
        if not s:
            s.append(f"It meets both rules: {heat_words(f['heat_new'])}, with {f['cover24']:.1f}% tree cover.")
        return " ".join(s)
    s = []
    if not f["was_leafy"]:
        s.append(f"It now counts as leafy: {f['cover19']:.1f}% tree cover in 2019.")
    if not f["was_losing"]:
        s.append(f"Its loss of {points(f['change'])} now counts.")
    if not s:
        s.append(f"It meets both rules: {f['cover19']:.1f}% tree cover in 2019 and a loss of {points(f['change'])}.")
    return " ".join(s)


def leave_reason(lst: str, f: dict) -> str:
    """Why an area would leave a list with the new rules."""
    if lst == "plant":
        s = []
        if not f["now_hot"]:
            s.append(f"It no longer counts as hot. It was {heat_words(f['heat_new'])}, but the rule now needs "
                     f"hotter than {f['heat_min']} out of 100.")
        if not f["now_bare"]:
            s.append(f"It no longer counts as having few trees. It has {f['cover24']:.1f}% tree cover, but the rule "
                     f"now needs {f['bare_cut']:.1f}% or less.")
        return " ".join(s)
    s = []
    if not f["now_leafy"]:
        s.append(f"It no longer counts as leafy. It had {f['cover19']:.1f}% tree cover in 2019, but the rule now "
                 f"needs {f['leafy_cut']:.1f}% or more.")
    if not f["now_losing"]:
        s.append(f"Its loss of {points(f['change'])} is now too small. The rule needs {f['loss']:g} points or more.")
    return " ".join(s)


# ---------------------------------------------------------------- How it works page
HOW_TABS = ["1. What an area is", "2. The data", "3. The two rules", "4. The satellite check", "5. Limits",
            "Glossary"]
HOW_AREA = [
    AREA_WORDS,
    "We use areas because street heat and tree cover were measured on this same grid. It lets us compare places "
    "fairly.",
    "We checked {n_in} of the 682 areas. We left out {n_out}: {reasons}. Some have more than one reason.",
    "Each area is named by its neighborhood. Its map ID, such as X-13, sits beside the name in small text.",
]
HOW_AREA_PICTURE = "One area is about 62 acres, roughly 47 football fields."
HOW_DATA_INTRO = "All data is public. Each source shows what we use it for and when the data is from."
HOW_TIMELINE_ALT = ("Timeline of the data. Tree cover: 2014, 2019 and 2024. Street heat: July 2019. Satellite "
                    "heat: summers of 2024 and 2025.")
HOW_TIMELINE = [("2014", "Tree cover"), ("2019", "Tree cover and street heat (July)"), ("2024", "Tree cover"),
                ("2024 and 2025", "Satellite ground heat (summers)")]
HOW_CENSUS = "People and income come from census estimates for 2008 to 2012. They are context only."
HOW_SOURCES_COLS = ("Source", "What we use it for", "Data from", "Downloaded")
HOW_SOURCES = [
    ("Street heat campaign (City of Boston)", "Air temperature and feels-like temperature at 6 am, 3 pm and 7 pm. "
     "Volunteers drove sensors through the city.", "July 2019",
     "HEX Mean Heat Index July 2019 (Heat Watch)"),
    ("Tree cover study, 2014 to 2019 (City of Boston and University of Vermont)",
     "Tree cover in 2014 and 2019 and the change between them", "2014 and 2019",
     "HEX Tree Canopy Change Metrics 2014-2019 (with land cover)"),
    ("Tree cover study, 2019 to 2024 (City of Boston and University of Vermont)",
     "Tree cover in 2019 and 2024, the change, and land use", "2019 and 2024",
     "HEX Tree Canopy Change Metrics 2019-2024 (with land cover)"),
    ("Landsat 8 and 9 surface temperature (USGS)", "Ground heat from six clear summer satellite images",
     "June to August, 2024 and 2025", "Landsat C2 L2"),
    ("Climate Ready Boston social data", "People, income and other context", "Census survey, 2008 to 2012",
     "Climate Ready Boston Social Vulnerability"),
    ("Urban Forest Plan priority zones", "Comparison only. Never used to pick areas", "Urban Forest Plan maps",
     "Urban Forest Plan"),
    ("City Land Audit", "Land the city owns. Context only", "Current file", "City Land Audit"),
    ("Neighborhood boundaries", "Neighborhood names and outlines", "Current file", "Boston Neighborhood Boundaries"),
    ("Parcels 2025 and Property Assessment 2026", "Only to find the Logan Airport land", "2025 and 2026",
     "Parcels (2025)|Property Assessment FY2026"),
]
HOW_LICENSES_HEAD = "Licenses"
HOW_LICENSES = [
    "City of Boston open data: free to use, under the Open Data Commons public domain license.",
    "Tree cover and street heat files: no limits on use and no warranty, says their data guide.",
    "Landsat: public domain (USGS). We read it through Microsoft Planetary Computer.",
    "Background map: CARTO map tiles, with OpenStreetMap data.",
]
HOW_CREDITS_DATA = ("Two different heat studies exist for July 2019. We use only the street heat campaign. The "
                    "map tiles come from CARTO, with OpenStreetMap data.")
HOW_RULES_INTRO = "Each list uses two simple rules. An area must pass both rules to join that list."
HOW_RULE_CARDS = {
    "plant": ("Plant trees here", "Hot", "hotter than {heat} out of 100 Boston areas in July 2019",
              "Few trees", "the barest {bare}% of areas: {cut:.1f}% tree cover or less in 2024"),
    "protect": ("Save trees here", "Leafy", "the leafiest {leafy}% of areas in 2019: {cut:.1f}% tree cover or more",
                "Losing trees", "a loss of {loss:g} point or more from 2019 to 2024"),
}
HOW_RULES_MORE = [
    "Street heat combines three times of day: 6 am, 3 pm and 7 pm. We compare each area with the others at each "
    "time, then combine the three.",
    "Small changes in tree cover may be mapping noise. So a loss must be at least {loss:g} point to count.",
    "Income, age, race and the city's priority zones never decide who is on a list. They are shown for context.",
    "We tested each rule by changing it a little. Most areas stayed on their list. You can try this on the What "
    "if? page.",
]
HOW_SAT_INTRO = ("Street heat comes from one summer day in 2019. Are those places still hot? We checked satellite "
                 "images of ground heat from the summers of 2024 and 2025.")
HOW_SAT_ROWS = [
    ("plant", "1", "Still hot from space", "Hotter than {hot} in 10 areas in the satellite images."),
    ("plant", "2", "Mixed, or blurred by water", "Hotter than {mixed} to {hot} in 10 areas. Or close to water, "
                                                 "which cools the reading."),
    ("plant", "3", "Not hot from space", "Cooler than that, and not near water. Check on site."),
]
HOW_SAT_NOTE = ("A satellite sees the heat of roofs and pavement, not the air people breathe. So it is a second "
                "check, not the main rule.")
HOW_LIMITS = [
    ("One summer day of street heat", "The street heat comes from one volunteer campaign in July 2019. Other days "
                                      "may look different."),
    ("Satellite heat is ground heat", "It measures roofs and pavement, not the air. It is blurry near water."),
    ("Old census data", "People and income come from estimates for 2008 to 2012."),
    ("Big areas", "Each area is about 62 acres. One hot block or one lost grove can be averaged away."),
    ("Rules are choices", "Cutoffs such as {heat} out of 100 and {loss:g} point are judgment calls. The What if? "
                          "page shows how the lists move."),
    ("Income is not part of the rules", "Lower income places run a little hotter. Sort by income to see them "
                                        "first."),
]
HOW_ISSUES_HEAD = "Known data issues"
HOW_ISSUES = [
    "Area sizes in the source files are in square feet, though the data guide says acres. We convert them.",
    "The two tree cover studies measured 2019 a little differently. So we never compare across them.",
    "A street heat reading of 0 means no reading. The Harbor Islands had none, so we left them out.",
    "About 2,000 people live where the map shows no homes, so we could not place them.",
    "Three plant areas near downtown are hot on the street but not from space. Each needs a visit.",
]
HOW_ISSUES_LINK = "Read the full data issues log on GitHub"
HOW_REPORT_LINK = "Read the code and the full report on GitHub"

# Glossary. This is the one place that may use the report's terms (hexagon, tier), to link the two.
GLOSSARY_COLS = ("Word", "What it means")
GLOSSARY = [
    ("Area", "One of 682 six-sided map areas, each about 62 acres. Our report calls them hexagons."),
    ("Tree cover", "The share of the ground under tree leaves, seen from above."),
    ("Percentage point", POINTS_WORDS),
    ("Trees gained or lost", "The change in tree cover between two years, in points."),
    ("Street heat", "Air temperature measured on the street by volunteers in July 2019, at 6 am, 3 pm and 7 pm."),
    ("Ground heat from satellite", "How hot roofs, roads and ground looked from space in the summers of 2024 and "
                                   "2025."),
    ("Feels-like temperature", "Air temperature with humidity added. Also called the heat index."),
    ("Residents with low income", "The share of people in an area with low household income, from census "
                                  "estimates."),
    ("City tree priority zones", "Places the city's Urban Forest Plan puts first for trees."),
    ("Checked areas", "The 553 areas with enough land and a street heat reading. We compare each area with "
                      "these."),
    *[(p.name, p.meaning + (" Our report calls this Tier " + key[1] + " of the "
                            + ("plant" if key[0] == "plant" else "protect") + " list."))
      for key, p in PRIORITY.items()],
    ("Visit suggested", "The street and the satellite disagree here. Someone should check on site."),
]


# ---------------------------------------------------------------- every visible word, for the tests
def visible_text(include_glossary: bool = False) -> list[str]:
    """All fixed strings above that reach the screen. Templates are filled with sample numbers."""
    out = [APP_NAME, APP_TAGLINE, PAGE_MAP, PAGE_WHATIF, PAGE_HOW, NARROW_NOTE, FOOTER, SOURCE_CODE,
           SOURCE_CODE_HELP, CREDITS, AREA_WORDS, POINTS_WORDS, *LEFT_OUT.values(), *LEFT_OUT_SHORT.values(),
           *LIST_NAME.values(), *LIST_SHORT.values(), SHOW_LABEL, *SHOW_OPTIONS, SHOW_HELP, NOT_LISTED,
           LEFT_OUT_NAME, NOT_LISTED_NEXT, NB_LABEL, NB_ALL, NB_HELP, CLEAR, CLEAR_HELP, START, START_HELP, LEGEND_LABEL,
           LEGEND_HELP, LEGEND_HINT, LEGEND_ON, LAYER_LABEL, LAYER_HELP, *LAYERS, BASEMAP_LABEL, BASEMAP_STREETS,
           BASEMAP_PLAIN, BASEMAP_HELP, BASEMAP_OFFLINE, ZONE_LABEL, ZONE_HELP, MAP_ALT, MAP_HINT, MAP_SELECTED,
           MAP_PLAIN, MAP_FADED.format(nb="Dorchester"), MAP_ZONE, MAP_LISTED_OUTLINE, LEGEND_OTHER,
           LEGEND_LEFT_OUT, LEGEND_NO_VALUE, LEGEND_ARIA, M_PLANT, M_PROTECT, M_PEOPLE, M_PLANT_HELP, M_PROTECT_HELP,
           M_PEOPLE_HELP, checked_caption(553, 682, NB_ALL), checked_help(129, {"tiny": 65, "water": 5}),
           TAB_PLANT.format(n=66), TAB_PROTECT.format(n=35), TAB_DETAILS,
           LIST_RULE["plant"].format(heat=80, bare=20, cut=13.0),
           LIST_RULE["protect"].format(leafy=33, cut=31.5, loss=1), LENS_LABEL, LENS_HELP, LENS_ON,
           SHOWN.format(n=12, total=66), DOWNLOAD, DOWNLOAD_HELP, ROW_HINT, EMPTY_LIST, COL_NB, COL_AREA, COL_PRIORITY,
           COL_LOWINC, *COL_HELP.values(), TABLE_ALT.format(name="Plant trees"), *SAT_RESULT.values(),
           FIND_LABEL, FIND_HELP, FIND_PLACEHOLDER, NO_AREA, WHY, NEXT, FACTS, FIELD_CHECK_LINE, CONTEXT_NOTE,
           CARD_REGION, *FACT.values(), *FACT_COLS, YES, NO, NO_READING,
           FMT["cover"].format(a="30.1%", b="28.0%"), FMT["lost"].format(acres="about 1.2 acres"),
           FMT["change"].format(-2.1), FMT["acres"].format(61.8), FMT["heat_slider"].replace("%d", "80"),
           FMT["loss_slider"].replace("%.2f", "1.00"), *SAT_SENTENCE.values(), HOT_3PM, NO_RESIDENTS_ORDER,
           *CHECKS_TITLE.values(), *[t for v in not_listed_checks(0.62, 0.8, 18.0, 20, 13.0, 25.0, 33, 31.5, -0.4,
                                                                   1.0, (False, False, False, False)).values()
                                     for t in v], INTRO_TITLE, *[t for s in INTRO_STEPS for t in s], INTRO_ONCE, INTRO_GO,
           W_PLANT_HEAD, W_PROTECT_HEAD, W_HEAT, W_HEAT_HELP.format(main=80), W_HEAT_LIVE.format(v=80), W_BARE,
           W_BARE_HELP.format(main=20), W_BARE_LIVE.format(v=20, cut=13.0), W_MEASURE, *W_MEASURES,
           W_MEASURE_HELP, W_LEAFY, W_LEAFY_HELP.format(main=33), W_LEAFY_LIVE.format(v=33, cut=31.5), W_LOSS,
           W_LOSS_HELP.format(main=1.0), W_LOSS_LIVE.format(pts=points(1.5), to=28.5), W_RESET, W_RESET_HELP, W_NOTE.format(prior=1.0),
           W_WHICH, W_WHICH_HELP, W_M_PLANT, W_M_PROTECT, W_M_OVERLAP, W_M_COUNT_HELP.format(was=66),
           W_M_OVERLAP_HELP.format(name="plant trees"), W_STAY.format(n=60), W_JOIN.format(n=3),
           W_LEAVE.format(n=6), W_JOIN_HEAD.format(n=areas(3)), W_LEAVE_HEAD.format(n=areas(1)), W_NONE, W_BOTH, W_MAP_ALT,
           W_JOIN_REGION, W_LEAVE_REGION, *HOW_TABS,
           HOW_AREA[0], HOW_AREA[1], HOW_AREA[2].format(n_in=553, n_out=129, reasons="too little land (65), mostly water (5)"),
           HOW_AREA[3], HOW_AREA_PICTURE, HOW_DATA_INTRO, HOW_TIMELINE_ALT, *[t for s in HOW_TIMELINE for t in s],
           HOW_CENSUS, *HOW_SOURCES_COLS, *[t for s in HOW_SOURCES for t in s[:3]], HOW_CREDITS_DATA,
           HOW_RULES_INTRO, *[t.format(loss=1.0) for t in HOW_RULES_MORE], HOW_SAT_INTRO,
           *[t.format(hot=6, mixed=4) for s in HOW_SAT_ROWS for t in s[2:]], HOW_SAT_NOTE,
           *[t.format(heat=80, loss=1.0) for s in HOW_LIMITS for t in s], HOW_ISSUES_HEAD, *HOW_ISSUES, HOW_ISSUES_LINK,
           HOW_REPORT_LINK, HOW_LICENSES_HEAD, *HOW_LICENSES]
    for p in PRIORITY.values():
        out += [p.name, p.short, p.meaning, p.next_step]
    for lst, (head, r1, d1, r2, d2) in HOW_RULE_CARDS.items():
        out += [head, r1, r2, d1.format(heat=80, bare=20, cut=13.0, leafy=33, loss=1),
                d2.format(heat=80, bare=20, cut=13.0, leafy=33, loss=1)]
    for title, low, high in LAYER_LEGEND.values():
        out += [title, low, high]
    out += [t.format(v=12.0, words="hotter than 9 in 10 Boston areas") for t in LAYER_VALUE.values()]
    out.append(NO_READING_LINE)
    if include_glossary:
        out += [*GLOSSARY_COLS, *[t for row in GLOSSARY for t in row]]
    return [t for t in out if t]
