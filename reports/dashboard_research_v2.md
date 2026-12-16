# Dashboard rebuild for first-time visitors: research notes (Step 16)

Written on 2026-12-16, before and during the Step 16 rebuild.
The goal: a first-time visitor with no background in trees, heat or data understands the dashboard within seconds.
The data, the rules and the lists do not change. build_lists and src/rules.py stay exactly as they are.
Only the app's words, layout and interaction change.

Main user: a Boston resident or city staff member who sees the tool for the first time.
Second user: a city planner who wants the lists fast.
We tested every choice against the first user.

The Step 8 notes (reports/dashboard_research.md) fixed the layout: one screen, no page scroll.
These notes fix the words, the story and the first visit.

## 1. Plain language

Sources 1 to 4.

- Know the reader first. Use the words they already know. Plain language is not talking down (Digital.gov).
- Replace jargon with everyday words. Define a needed term where it first appears, not in a block at the start (Digital.gov).
- Never give a common word a private meaning (Digital.gov). Our old app did this: "tier", "rank", "official", "lens", "Protect A".
- GOV.UK makes plain English mandatory, for specialists too. Experts also prefer it. Split any sentence over 25 words. Use the words people search for.
- The Home Office design manual sets a maximum reading age of 9 for every audience. That is about US grade 4.
- Microsoft's readability help gives the Flesch-Kincaid formula and suggests grade 7 to 8 for most documents.

Readability target we chose: Flesch-Kincaid grade 8 or below everywhere (the brief's target), and lower on the first screen and the Start here guide.
Sentences under 15 words where possible, none over 22.
tests/test_labels.py enforces both. src/readability.py computes the grade (the formula in source 4).

## 2. Civic map tools for non-experts

Sources 5 to 7. The Climate Ready Boston Map Explorer could not be read (its pages returned 403 and 404).
The city's Climate Resilience page now links the Boston Heat Map Explorer instead, so we read that.

| Tool | What one map area is called | Levels and their words | Layer and legend names | First-visit help |
|---|---|---|---|---|
| Tree Equity Score (American Forests) | Block group, explained as a small Census area sometimes called a neighborhood | Score 0 to 100. Priority: Highest, High, Moderate, Low, None | Tree canopy cover; Tree canopy gap; Heat disparity; Afternoon air temperature; People in poverty; Children and seniors | Get started prompt; three-part "Find your score" panel; Quick start guide on demand |
| NYC Heat Vulnerability Index (NYC Health) | Neighborhood (a code appears only in the tooltip) | 1 (lowest risk) to 5 (highest risk), read as "N out of 5". Factors: "Higher than most NYC neighborhoods", "In the middle", "Lower than most" | Temperature; Air conditioning; Green space; Median income | Three short paragraphs, then "Enter a neighborhood to get data" |
| Boston Heat Map Explorer (City of Boston) | No named unit (a smooth image map) | A smooth color ramp with only the ends labeled, as raw values (UHII: 13.6546 and 0) | Daytime Air Temperature 2024; UHII 2024 | A welcome panel with three tips, closed by an unlabeled X |

What we took from them:

- Name the map unit in plain words and explain it once (Tree Equity). We say "area" and explain it with acres and football fields.
- Ordered priority words beat codes (Tree Equity, NYC). We use five names: top priority, likely, check on site, top priority, watch.
- Compare with other places in everyday words (NYC). We say "hotter than 9 in 10 Boston areas", never a rank.
- Lead with a task: search or pick a neighborhood (NYC, Tree Equity). Our first controls are Show and Choose a neighborhood.
- What to avoid (Boston Heat Map Explorer): bare acronyms such as UHII, raw legend numbers with no unit, and a close button with no text.
- Caution: the Boston Heat Map Explorer uses the Heat Resilience Solutions model. Our app uses the Heat Watch street campaign. We cite that tool for design only and never mix the two products.

## 3. Dashboard usability

Sources 8 to 11.

- Nielsen heuristic 2: speak the users' language. Terms that seem clear to the team can confuse users.
- Nielsen heuristic 6: recognition rather than recall. Our old map printed 1, 2, 3, A and B, so people had to remember the legend.
- Few (2006): a dashboard fits one screen and reads at a glance. His pitfalls include too little context for a number, too much precision and overused color.
- Onboarding (Laubheimer 2023, Kendrick 2020, Harley 2014): up-front tutorials are often skipped and quickly forgotten. Keep any guide brief, optional and easy to reopen. Rely on help at the moment of need.
- Priority levels (IBM Carbon): never show status by color alone. Pair color with shape and a text label. Group levels into high, medium and low attention.

## 4. Map legends and color

Sources 12 and 13.

- ColorBrewer: sequential schemes for ordered data, light for low and dark for high. Five to seven classes at most. Red-green color blindness affects about 8 percent of men.
- Datawrapper: keep the strongest colors for the extremes. Separate steps read better than a smooth ramp when people must name a group. Always explain what the colors mean. Tooltips give the place name and value.
- We kept the report's colorblind-safe colors (src/plot_style.py). Darker means more urgent within each list.
  Plant trees: check on site is a white fill with an orange edge, so fill, shade and outline tell all five groups apart.

## 5. Accessibility and projectors

Sources 14 and 15.

- WCAG 2.2 AA: targets at least 24 by 24 CSS pixels (2.5.8), focus never hidden (2.4.11), help in the same place on every page (3.2.6), color never the only cue (1.4.1), everything works from the keyboard (2.1.1), text contrast 4.5:1.
- Accessible names say what a control does in 1 to 3 words, with the most telling word first.
- Projected text needs about 20 pt or more. Sans-serif fonts read better. Reds and dark greens are hard to tell apart when projected. A live demo should zoom the browser, which WCAG 1.4.4 already requires the layout to survive.

## 6. Design rules we followed

1. Name things by what they mean to a resident: area, priority, Plant trees here, Save trees here, What if?.
2. Keep every screen at grade 8 or below. Aim lower on the first screen and in the guide.
3. Explain a needed term in one plain line where it first appears, as a tooltip or caption.
4. Replace percentiles and ranks with comparisons people can picture.
5. Show priority levels as ordered words first and color second. The same words on the map, key, list, details and CSV.
6. One hue family per list, darker for more urgent. Colorblind safe.
7. Put the key right beside the map. Each row has a swatch, a name and a count. Clicking a row filters to it, from the keyboard too.
8. Open each page with its question or task and one line on what to do.
9. A three-step first-visit guide with one idea per step, a visible close button and a Start here button to reopen it.
10. Give every listed area a full-sentence reason in everyday words.
11. Say plainly what the tool is not: a first look, not a final decision.
12. One screen per page. Gray for anything that is not data. Strong color only for the two lists.
13. Every control has a short visible label that is also its accessible name.
14. Meet WCAG 2.2 AA, with axe-core finding 0 serious or critical issues.
15. Plan for a projector: sans-serif text, no red next to dark green, survives zoom.

## 7. Audit of the old app (commit a7da73b)

We opened every page at 1280x720 and 1920x1080 with Playwright (tests/e2e/screen_audit.py).
Screenshots: reports/figures/step16/before_*.png. Text: reports/tables/step16_before_text.json.

### Jargon on screen

Counts of unique screen lines on the three old pages, with all tabs open and one hexagon selected (src/screen_text_stats.py).
The terms are the brief's jargon list, which tests/test_labels.py now checks.

| Term | Old app | New app (outside the glossary) |
|---|---|---|
| hexagon | 50 | 0 |
| tier | 14 | 0 |
| screened | 10 | 0 |
| official | 6 | 0 |
| rank | 1 | 0 |
| Plant 1 | 2 | 0 |
| lens | 2 | 0 |
| percentile | 1 | 0 |
| Protect A, Protect B, Plant 2, Plant 3 | 1 each | 0 |
| analysis set, LISA, Moran | 0 | 0 |

Other technical words on the old screens, not on the test list: cutoff (11), tile (9), points with no example (9), priority zone (7), heat index (5), Landsat (4), canopy (4), scene (3), clipped (3), core and borderline (3), field check (2), not confirmed (2), CSV (1).

The full before and after counts are in reports/tables/step16_screen_text_stats.json.

### What confused a first-time visitor

- Internal codes everywhere: Plant 1, Protect A, Tiers, Selected hexagon, Rules lab, Equity lens.
- Letter and number codes printed on the map, explained only in the legend.
- Reasons cut off in the list table. The full sentence appeared only after a click.
- No story: the page opened with filters and numbers, not with the question the tool answers.
- Numbers with no comparison: "Hotter than 80% of screened hexagons".
- Two names for the same thing: a "Lists" filter and a "Lists" map layer.

### Nielsen's 10 heuristics: old and new scores

Scored 1 (poor) to 5 (strong) by walking each page as a first-time visitor.
The new scores come from the rebuilt app, checked with the five first-visit tasks.

| Heuristic | Old | New | What changed |
|---|---|---|---|
| 1 Visibility of system status | 3 | 4 | The key says when one group is shown. Counts follow every filter. What if? gives a live sentence for each slider. |
| 2 Match with the real world | 1 | 4 | No codes on screen. Five plain priority names. "Hotter than 9 in 10 Boston areas." Area IDs and "points" still need a line of help. |
| 3 User control and freedom | 3 | 4 | Clear filters. Clicking a key name again undoes it. Back to the main rules. The guide can be closed and reopened. |
| 4 Consistency and standards | 2 | 4 | One word file. The same five names on the map, key, lists, details and CSV. |
| 5 Error prevention | 3 | 4 | What if? says up front that the main lists do not change. Streets is turned off when there is no internet. |
| 6 Recognition rather than recall | 2 | 4 | Names and counts in the key. Hover shows the priority name and a one-line reason. |
| 7 Flexibility and efficiency | 3 | 4 | One click on the key filters the map and lists. A row click opens details. CSV with plain headers for planners. |
| 8 Aesthetic and minimalist design | 3 | 4 | Three numbers, not four. Two main controls up front. The tier filter merged into the key. |
| 9 Recognize, diagnose, recover from errors | 3 | 4 | Empty lists say so. An area on neither list shows each rule check with a plain yes or no. |
| 10 Help and documentation | 3 | 4 | A three-step guide on the first visit. A tooltip on every control. How it works in five plain steps and a glossary. |
| Total (out of 50) | 26 | 40 | |

No heuristic scores 5. The tool still asks visitors to learn one new idea, the six-sided area, and two rules.

## 8. How the research shaped the build

| Research point | What we built |
|---|---|
| Speak the users' language (sources 1, 2, 8) | app/labels.py holds every visible word. A test fails on any internal code outside the glossary. |
| Compare in everyday words (source 7) | "Hotter than 9 in 10 Boston areas", "the barest 20% of areas", "the leafiest 33% of areas". |
| Ordered priority words, never color alone (sources 5, 11, 14) | Five names in the key with counts. Fill, shade and outline tell them apart. No letters on the map. |
| Legend beside the map, clickable (sources 7, 13) | The key sits left of the map. Each name is a keyboard-reachable button that filters to its group. |
| Lead with the question (sources 5, 7) | The Map page title is the question: where to plant, and where to save. |
| Brief, optional onboarding (source 10) | Start here: three steps, opens once (a browser cookie remembers it), a Start here button reopens it. |
| Help at the moment of need (sources 8, 10) | A tooltip on every control and number. Area details explains each pick in full sentences. |
| One screen, little decoration (source 9) | No page scroll from 1280x720 to 2560x1440. Gray for everything except the lists. |
| WCAG 2.2 AA (source 14) | axe-core with the wcag22aa tag: 0 serious or critical issues on 8 page states. Targets at least 24 px. |
| Projector (source 15) | Sans-serif text, rem sizes that survive zoom, no red text on green. |

## Sources

All accessed on 2026-12-16.

1. U.S. General Services Administration, Digital.gov (n.d.). Plain language guide series: Principles of plain language, and Avoid jargon. https://digital.gov/guides/plain-language and https://digital.gov/guides/plain-language/principles/avoid-jargon. (The old plainlanguage.gov guidelines address redirects here.)
2. Government Digital Service (n.d.). Writing to GOV.UK standards: Use clear language, and the A to Z style guide. https://guidance.publishing.service.gov.uk/writing-to-gov-uk-standards/writing-guidelines/clear-language/ and https://guidance.publishing.service.gov.uk/writing-to-gov-uk-standards/style-guides/a-to-z-style-guide/.
3. Home Office (n.d.). Readability. Home Office User-Centred Design Manual. https://design.homeoffice.gov.uk/accessibility/written-content/readability.
4. Microsoft (n.d.). Get your document's readability and level statistics. Microsoft Support. https://support.microsoft.com/en-us/office/get-your-document-s-readability-and-level-statistics-85b4969e-e80a-4777-8dd3-f7fc3c8b3fd2.
5. American Forests (n.d.). Tree Equity Score: National Explorer map and Boston analyzer. https://www.treeequityscore.org/map and https://www.treeequityscore.org/analyzer/boston.
6. City of Boston (2024). Boston Heat Map Explorer (Updated 2024). https://experience.arcgis.com/template/560fbae641da4324b6e555f1a49ecf52, linked from https://www.boston.gov/departments/climate-resilience.
7. NYC Department of Health and Mental Hygiene (n.d.). Interactive Heat Vulnerability Index. https://a816-dohbesp.nyc.gov/IndicatorPublic/data-features/hvi/.
8. Nielsen, J. (1994, last reviewed 2024). 10 Usability Heuristics for User Interface Design. Nielsen Norman Group. https://www.nngroup.com/articles/ten-usability-heuristics/.
9. Few, S. (2006). Common Pitfalls in Dashboard Design. Perceptual Edge. https://www.perceptualedge.com/articles/Whitepapers/Common_Pitfalls.pdf.
10. Laubheimer, P. (2023). Onboarding Tutorials vs. Contextual Help. Nielsen Norman Group. https://www.nngroup.com/articles/onboarding-tutorials/. Also Kendrick, A. (2020), https://www.nngroup.com/articles/mobile-app-onboarding/, and Harley, A. (2014), https://www.nngroup.com/articles/mobile-instructional-overlay/.
11. IBM (n.d.). Status indicators. Carbon Design System. https://carbondesignsystem.com/patterns/status-indicator-pattern/.
12. Brewer, C., Harrower, M., and The Pennsylvania State University (n.d.). ColorBrewer 2.0. https://colorbrewer2.org/. Background: Harrower, M., and Brewer, C. A. (2003). The Cartographic Journal, 40(1), 27 to 37.
13. Muth, L. C. (2018). What to consider when creating choropleth maps. Datawrapper Blog. https://www.datawrapper.de/blog/choroplethmaps. Also What to consider when choosing colors for data visualization, https://www.datawrapper.de/blog/colors/.
14. World Wide Web Consortium (2023). Web Content Accessibility Guidelines (WCAG) 2.2, the Understanding pages and the ARIA Authoring Practices Guide. https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/ and https://www.w3.org/WAI/ARIA/apg/practices/names-and-descriptions/.
15. Telg, R. (n.d.). Projected Materials (WC104). UF/IFAS Extension. https://edis.ifas.ufl.edu/publication/WC104. Also W3C WAI (2022). Making Events Accessible: Checklist. https://www.w3.org/WAI/teach-advocate/accessible-presentations/.
