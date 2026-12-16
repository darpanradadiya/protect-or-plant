# Naming guide

The dashboard speaks plain words, set in one file: app/labels.py.
This guide lists the old names and the new ones.
The report and the slides can reuse the new names.
The report may keep its own terms (hexagon, tier), but it should say the plain name once.

## Old name, new name and meaning

| Old name | New name | What it means |
|---|---|---|
| Hexagon | Area | One of 682 equal six-sided map areas. A full area is about 62 acres, roughly 47 football fields. Areas at the shore or the city edge are cut smaller. |
| Hexagon ID (X-13) | Area ID, in small text after the neighborhood | The map ID. The neighborhood name always comes first. |
| Analysis set, screened hexagons | Checked areas ("553 of 682 areas checked") | Areas with enough land and a street heat reading. Every comparison is with these 553 areas. |
| Excluded | Left out | One of the 129 areas with too little land, mostly water, Logan Airport, the Harbor Islands or no street heat reading. |
| Plant list | Plant trees here (short: Plant trees) | Hot areas with few trees. |
| Protect list | Save trees here (short: Save trees) | Leafy areas that recently lost trees. |
| Plant Tier 1 (Plant 1) | Plant trees: top priority | Hot in July 2019, and still hot in satellite images from 2024 and 2025. |
| Plant Tier 2 (Plant 2) | Plant trees: likely | Hot in July 2019, but the satellite reading is mixed or blurred by nearby water. |
| Plant Tier 3 (Plant 3) | Plant trees: check on site | Hot in July 2019, but the satellite does not agree. |
| Protect Tier A (Protect A) | Save trees: top priority | Lost trees twice, from 2014 to 2019 and again from 2019 to 2024. |
| Protect Tier B (Protect B) | Save trees: watch | Lost trees recently, from 2019 to 2024. |
| Tiers (filter) | Priority groups (the map key) | The five names above. Click one to show only that group. |
| Tier inside a list | Top priority, Likely, Check on site, Watch | The same groups, shortened inside a list that is already named. |
| Explore | Map | The main page: the map, the key and the two lists. |
| Rules lab | What if? | Move a rule and see which areas would join or leave. The main lists never change. |
| About | How it works | What an area is, the data, the two rules, the satellite check, the limits and a glossary. |
| Lists (map layer) | Color the map by: Recommendations | The two lists and their five priority groups. The default. |
| Tree cover | Tree cover today (2024) | The share of the ground under tree leaves in 2024. |
| Tree cover change | Trees gained or lost (2019 to 2024) | The change in tree cover from 2019 to 2024, in points. |
| Heat | Street heat (July 2019) | Air temperature measured on the street by volunteers in July 2019. |
| Satellite heat | Ground heat from satellite (2024 and 2025) | How hot roofs, roads and ground looked from space in the summers of 2024 and 2025. |
| Low income | Residents with low income | The share of people with low household income. Context only. |
| Heat index | Feels-like temperature | Air temperature with humidity added. A test only. The main lists use air temperature. |
| Heat rank, percentile | "Hotter than 9 in 10 Boston areas", "hotter than 80 out of 100 Boston areas" | How an area compares with the checked areas. |
| Canopy percentile cutoff | "The barest 20% of areas", "the leafiest 33% of areas" | The share of checked areas with the fewest or the most trees. |
| Percentage points | Points, with an example | A change of 1 point is 1% of the ground. From 30% to 28% tree cover is a loss of 2 points. |
| Priority zone outline | Show the city's tree priority zones | Outlines the places the Urban Forest Plan puts first for trees. For comparison only. |
| Equity lens | Sort by share of residents with low income | Puts lower income areas first. It never changes who is on a list. |
| Street map (switch) | Background map: Streets or Plain | Streets uses a free online map. Plain needs no internet. |
| Reset | Clear filters | Back to all of Boston, both lists and every group. |
| CSV | Download this list (opens in Excel) | Saves the rows shown as a CSV file with every detail. |
| Selected hexagon | Area details | The full reason, what to do next and key facts for one area. |
| Hexagon (picker) | Find an area | Pick an area by neighborhood and ID. |
| Reason | Why | Full plain sentences, for example "This area was hotter than 9 in 10 Boston areas in July 2019." |
| still_hot | Still hot | The satellite agrees the area is hot. |
| mixed | Mixed | The satellite reading is in the middle. |
| unclear_shoreline | Blurred by water | Nearby water cools the satellite reading, so it is unclear. |
| not_confirmed | Not hot from space | The satellite does not show the area as hot. |
| Field check | Visit suggested | The street and the satellite disagree. Someone should check on site. |
| Stability, core, borderline | How steady: "Stays on the list in 5 of 6 tests with other rules" | How often an area stays listed when one rule changes a little. |
| Same as official | Overlap with the main list | How many areas the What if? list and the main list share. 100% means they are the same. |
| Official lists, official cutoffs | Main lists, main rules | The lists and rules the tool uses. |
| Reset to the official cutoffs | Back to the main rules | Puts every What if? slider back. |
| Joins, leaves | Would join the list, Would leave the list | Areas that a changed rule adds or removes. |
| Screening note | "This tool shows where to look first. It is not a final decision." | The footer line on every page. |
| How to use | Start here | A three-step guide. It opens on the first visit and from the Start here button. |
| Map legend | Map key | The accessible name of the legend beside the map. |

## Where we changed the suggested names, and why

| Suggested | Used | Why |
|---|---|---|
| "Each is about 62 acres" | "Each full area is about 62 acres." Then: "Areas at the shore or the city edge are cut smaller." | Edge areas are clipped, some to under an acre. Saying every area is 62 acres would be wrong for them. |
| Priority names in list rows | Short names in the list tabs: Top priority, Likely, Check on site, Watch | The tab already says Plant trees or Save trees. Repeating it made rows long enough to cut off. The map, key and details keep the full names. |
| (no name given) Heat index | Feels-like temperature | Weather apps use "feels like". "Heat index" reads as a technical term. |
| (no name given) Legend title | Priority groups | Short, and it says what the five names are. |
| (no name given) Comparison group | "Boston areas" means the 553 checked areas | Keeps sentences short. The glossary row "Checked areas" says so. |
| (no name given) Footer | "This tool shows where to look first. It is not a final decision. Check each place on site before planting." | The old footer said "screening", which is on the jargon list. |
| (no name given) Field check flag | Visit suggested | Says what to do, not what the team called it. |
| (no name given) Satellite result | Still hot, Mixed, Blurred by water, Not hot from space | Plain versions of the four satellite check labels. |
| (no name given) What if? sliders | Questions: "How hot counts as hot?", "How few trees counts as few?", "How leafy counts as leafy?", "How much loss counts?" | Each slider asks the question it answers. A live sentence below gives the answer. |
| (no name given) Download file names | plant_trees_list.csv, save_trees_list.csv | Match the list names. |
