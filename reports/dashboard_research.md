# Dashboard redesign: research notes (Step 8)

Written before any code change, on 2026-12-08. The goal is a simple dashboard that a first-time user understands. The data, rules and lists do not change. Only the app changes.

## 1. Audit of the current app

I ran the current app locally and opened every page at 1280x720 and 1920x1080 with Playwright. Screenshots are in `reports/figures/step8_before/`. The measurements are in `reports/tables/step8_audit_before.json`.

### Every page scrolls

Page height divided by window height. Anything above 1.0 means the page scrolls.

| Page | 1280x720 | 1920x1080 | Has a map | Widgets |
|---|---|---|---|---|
| Overview | 2.65 | 1.57 | yes | 0 |
| Map explorer | 1.80 | 1.20 | yes | 6 |
| Protect list | 2.82 | 1.86 | yes | 6 |
| Plant list | 2.99 | 1.97 | yes | 10 |
| Rules lab | 1.90 | 1.22 | yes | 12 |
| Hexagon lookup | 2.92 | 1.62 | yes | 2 |
| About the data | 4.05 | 2.30 | no | 0 |

### What each page shows

- **Overview:** a title, a question, 5 numbers, three "story" cards and a map of both lists. The map starts below the fold at 1280x720. One card still uses the older heat index rank, not the final rank the lists use.
- **Map explorer:** one map with six layers, a neighborhood filter, a priority zone toggle and 4 numbers below the map.
- **Protect list and Plant list:** a long rule paragraph, their own filters, a tall table, two expanders and then the same lists map again.
- **Rules lab:** sliders on the left and a change map on the right. The added and dropped lists sit in expanders below the fold.
- **Hexagon lookup:** a hexagon picker, a status box, check boxes, two tabs of values and the lists map again.
- **About the data:** sources, the rules in plain words, data issues and licenses, all on one long page.

### What repeats

- The same lists map appears on 5 of 7 pages, each with its own size and legend.
- The screening note appears twice on every page: once in the sidebar and once at the bottom.
- The rules are explained in full on the Plant list, Protect list, About and Rules lab pages.
- Each page has its own filters with different names: "Tier", "Neighborhoods", "Satellite check", "Stability". Filters reset when you change pages.

### What confuses a first-time user

- Nothing at the top says what to do first. The sidebar lists 7 pages of equal weight.
- The lists and the map sit on different scrolls. A user must scroll down to see where a listed place is.
- The Plotly legends are small and sit under the map. The color bars use short labels such as "Hotter than % of hexagons".
- To learn about one hexagon, the user must leave the list and open another page.

## 2. Dashboard design principles

- **One screen.** Few defines a dashboard as the key information for a goal, "consolidated and arranged on a single screen" so it can be read at a glance (Few, 2004). NN/g also calls a dashboard one page for monitoring, not deep exploration (Laubheimer, 2017). Microsoft's Power BI guidance says to avoid scroll bars and to put top-level information at the top left. Tableau's guidance says to use 2 or 3 views at most.
- **The 5-second test.** Show the screen for about 5 seconds, then ask what it is for. It checks first impressions, not usability. It works best on a single-purpose screen, so I will apply it to the landing view only (Kuric, 2023).
- **Visual hierarchy.** Guide the eye with size, contrast and grouping. Use at most three type sizes, and make only a couple of elements large (Gordon, 2021).
- **Progressive disclosure.** Show core options first and keep advanced ones one clear step away. More than two levels confuses people (Nielsen, 2006). Here the core is the map and the lists. The details are the Selected hexagon tab, the How to use dialog and the About page.
- **Consistent filters and plain labels.** Use concrete words people already use, with no internal codes, and explain unavoidable terms in place, for example with a tooltip. General filters go first (Moran, 2018). Keep colors and sort order the same everywhere.

## 3. Comparable public tools

- **Tree Equity Score (American Forests).** The landing page leads with one action: find your score. It explains the 0 to 100 scale in one line. Its starter guide uses numbered steps: search, click an area, then use the Layers, Filters (with Reset) and Reports panels. Lesson: one clear first action, a short numbered guide and a single filter panel with Reset.
- **NYC Heat Vulnerability Index (NYC Environment and Health Data Portal).** The first thing on screen is a plain search box for a neighborhood. Each input sits next to a benchmark, such as the citywide median. It warns that a low score does not mean no risk, and it links to the method and a CSV. Lesson: compare each value with a benchmark, state the limits once, and offer the data.
- **Boston Heat Resilience Solutions page and Canopy Change Assessment page (City of Boston).** Each heat layer gets one plain sentence. The canopy page leads with headline numbers and a short glossary. Lesson: headline numbers first, and one sentence per layer. The heat map explorer they link to uses the separate Heat Resilience Solutions model, so it is a design comparison only, never a data source here.
- Limits: the Tree Equity Score map, the Boston Heat Map Explorer and the NYC map are JavaScript-only. My research tools could not render them, so I describe only their landing pages and guides.

## 4. Accessibility (WCAG 2.1 AA basics)

- **Contrast (1.4.3):** text needs 4.5:1, or 3:1 for large text.
- **Non-text contrast (1.4.11):** controls, chart parts and focus rings need 3:1. A graphic is exempt when text labels or a table carry the same information.
- **Use of color (1.4.1):** color is never the only cue. Tiers also get text labels in the legend, the tables, the hover text and the hexagon card.
- **Keyboard (2.1.1):** every feature must work from the keyboard. Map clicks need a keyboard route, so the Selected hexagon tab also has a hexagon picker.
- **Focus visible (2.4.7):** never remove the focus outline without a replacement.
- **Resize text (1.4.4) and reflow (1.4.10):** text must work at 200 percent, and content must work at 320 CSS px wide. Maps and data tables are exempt, but the controls around them must still reflow.
- **Projector:** the base text size scales with the window. It never drops below 14 px.
- **Automated check:** axe-core rules, including color-contrast, label, button-name and scrollable-region-focusable. The last rule matters for the fixed-height panels.

## 5. Streamlit how-to for the installed version (1.68.0)

I checked each feature against the docs and the installed package's function signatures. No upgrade is needed.

| Need | Streamlit 1.68 feature |
|---|---|
| Top navigation, no sidebar | `st.navigation(pages, position="top")` |
| Panels that scroll inside | `st.container(height=...)`, or `height="stretch"` inside a parent with a set height. The parent height comes from CSS that uses window units, so it scales with the window. |
| Map that fills its box | `st.plotly_chart(height="stretch")`. Plotly's `map.fitbounds` turned out not to work with choropleth traces (see Section 7), so a small script fits the map to Boston. |
| Keep zoom when filters change | Plotly `uirevision` stays the same between reruns, and every hexagon is always drawn. |
| Partial reruns | `st.fragment` |
| Help | `st.dialog` (one dialog per run) |
| Toggles | `st.segmented_control` and `st.pills` |
| Open a tab from code | `st.tabs(..., key=..., on_change="rerun")`, then set `st.session_state[key]` |
| Click a map hexagon | `st.plotly_chart(on_select=callback, selection_mode="points")` |
| Click a list row | `st.dataframe(on_select=callback, selection_mode="single-row")` |
| Filters that survive page changes | `persist_state="session"` on each filter widget (needs a key) |
| Accessible chart name | `st.plotly_chart(alt=...)` |

One caution from the docs: a chart with `height="stretch"` inside a fixed-height container can shrink to zero. So the map box gets its height from CSS, and the map is the only stretch element in it.

## 6. Problems, design rules and the new structure

### Problems found

1. Every page scrolls, by 1.2 to 4 screens.
2. The same map is repeated on 5 pages, and the screening note is repeated on every page.
3. Filters are scattered, named differently on each page, and reset on a page change.
4. Nothing says what to do first. Seven pages of equal weight.
5. Lists, map and hexagon details sit on different pages or scrolls.
6. Legends are small and partly color only.

### Design rules I will follow

1. **One screen per page.** No page scroll from 1280x720 to 2560x1440. Long content scrolls inside its own panel.
2. **Scale with the window.** Heights use window units, the base font scales with the window, and the map fills its box.
3. **Say what it is and what to do** in one or two lines at the top. A "How to use" button opens a 3-step guide.
4. **One map, one filter bar, one place for each thing.** The screening note appears once, in the footer. The rules in plain words and the data dates appear once, on the About page.
5. **Plain labels with units, and a tooltip on every control.**
6. **Legends in HTML next to the map**, in plain words, with text labels for every tier.
7. **Calm colors.** Neutral gray UI accent. The only strong colors are the list colors from `src/plot_style.py`.
8. **Filters persist** across tabs and pages, with one Reset button.
9. **Same data, same rules, same reasons.** The app calls `build_lists` and reads cutoffs from `src/rules.py`.
10. **Below 1024 px wide**, the layout stacks and scrolls, and a note says so.

### New page structure

Three pages in the top navigation: **Explore**, **Rules lab** and **About**.

What merges:
- Overview, Map explorer, Plant list, Protect list and Hexagon lookup become **Explore**.
- Each hexagon's card moves into the Selected hexagon tab.

What goes:
- The three story cards. They are report findings, and one used the older heat rank.
- The tree cover change layer. Your layer list has five layers.
- The repeated rule paragraphs.

The priority zone outline stays as one small switch on the map. It supports the advice to read the plant list next to the zones.

#### Explore (the main screen)

```
+--------------------------------------------------------------------------------------+
| [Explore] [Rules lab] [About]                                          (top nav)     |
| Protect or Plant: which Boston places to check first for trees.  [How to use] [Code] |
| Pick a layer or filter, then click a hexagon or a list row to see why it is flagged. |
+--------------------------------------------------------------------------------------+
| Neighborhood [All v]  Lists [Both|Plant|Protect]  Tiers (Plant 1)(Plant 2)..  [Reset] |
| 553 hexagons screened | 35 protect hexagons | 66 plant hexagons | 89,021 residents    |
+----------------------------------------------------+---------------------------------+
| Layer [Lists|Tree cover|Heat|Satellite heat|Low inc]| [Plant list][Protect list][Sel.]|
|  [ ] Priority zone outline                          |  One line: what this list is    |
|  Legend: swatch + plain words for every color       |  [Equity lens]  [Download CSV]  |
|                                                     | +-----------------------------+ |
|                 MAP (fills the box)                 | | table (scrolls inside)      | |
|                                                     | | click a row = highlight     | |
|                                                     | +-----------------------------+ |
+----------------------------------------------------+---------------------------------+
| Screening tool, not a final decision. Data dates and sources: About page.            |
+--------------------------------------------------------------------------------------+
```

#### Rules lab

```
+--------------------------------------------------------------------------------------+
| top nav and the one-line header: "Move a cutoff to see how the lists would change."  |
+-------------------------+-----------------------------------+------------------------+
| Plant list cutoffs      | Show changes for [Plant|Protect]  | 66 now (baseline 66)   |
|  Hot: hotter than [80]  | Legend: kept / added / dropped    | overlap 1.00           |
|  Few trees: barest [20] |                                   | Added (n)  scroll      |
|  Heat measure [Air|HI]  |        CHANGE MAP                 | Dropped (n) scroll     |
| Protect list cutoffs    |                                   |                        |
|  Leafy [67]  Loss [1.0] |                                   |                        |
| [Reset to baseline]     |                                   |                        |
+-------------------------+-----------------------------------+------------------------+
| footer                                                                               |
+--------------------------------------------------------------------------------------+
```

#### About

```
+--------------------------------------------------------------------------------------+
| top nav and the one-line header: "How the lists are made, where the data comes from" |
+--------------------------------------------------------------------------------------+
| [How it works] [Rules] [Sources and dates] [Data issues] [Limits]                    |
| +----------------------------------------------------------------------------------+ |
| | one panel at a time, fixed height, scrolls inside                                | |
| +----------------------------------------------------------------------------------+ |
+--------------------------------------------------------------------------------------+
| footer                                                                               |
+--------------------------------------------------------------------------------------+
```

## 7. What changed while building

Three things did not work as planned. Each fix keeps the design rules above.

1. **Map fit.** The plotly.js build inside Streamlit 1.68 skips the auto-fit when a map holds a choropleth trace (its `getMapFitBounds` returns nothing for `choroplethmap`). The map opened on a world view. Fix: the figure starts on Boston at a zoom that fits a laptop map box, and a short script in `app/dash_common.py` calls MapLibre's own `fitBounds` once the map has its real size. It runs again when the window resizes, until the user moves the map. A double-click goes back to the fitted view.
2. **List text.** Streamlit tables do not wrap long text, so the plain reasons were cut off. Fix: clicking a row shows the hexagon's full reason in one line under the table, with a Full card button. The Selected hexagon tab also shows it.
3. **Header space.** At 1280 px wide the four key numbers, the title and two buttons did not fit in one row. Fix: the key numbers sit in the header row, and the Source code link moved to the footer, next to the screening note. On the Rules lab the header holds the list counts and the overlap with the official lists.

Streamlit also draws a second copy of any button that has a tooltip, for phone screens. It is hidden (display none) on wider screens, so the keyboard never lands on it. The browser tests use the visible button.

## Sources

1. Few, S. (2004). *Dashboard confusion*. Perceptual Edge. https://www.perceptualedge.com/articles/ie/dashboard_confusion.pdf
2. Laubheimer, P. (2017). *Dashboards: Making charts and graphs easier to understand*. Nielsen Norman Group. https://www.nngroup.com/articles/dashboards-preattentive/
3. Kuric, E. (2023). *Five-second testing: Taking a closer look at first impressions*. Smashing Magazine. https://www.smashingmagazine.com/2023/12/five-second-testing-case-study/
4. Gordon, K. (2021). *Visual hierarchy in UX: Definition*. Nielsen Norman Group. https://www.nngroup.com/articles/visual-hierarchy-ux-definition/
5. Nielsen, J. (2006). *Progressive disclosure*. Nielsen Norman Group. https://www.nngroup.com/articles/progressive-disclosure/
6. Moran, K. (2018). *Defining helpful filter categories and values*. Nielsen Norman Group. https://www.nngroup.com/articles/filter-categories-values/
7. Microsoft. (2026). *Tips for designing a great Power BI dashboard*. Microsoft Learn. https://learn.microsoft.com/en-us/power-bi/create-reports/service-dashboards-design-tips
8. Tableau. (n.d.). *Best practices for effective dashboards*. https://help.tableau.com/current/pro/desktop/en-us/dashboards_best_practices.htm
9. American Forests. (2026). *Tree Equity Score* and its resources page. https://www.treeequityscore.org/ and https://www.treeequityscore.org/resources
10. NYC Department of Health and Mental Hygiene. (2022). *Interactive heat vulnerability index*. https://a816-dohbesp.nyc.gov/IndicatorPublic/data-features/hvi/
11. City of Boston. (2025). *Heat resilience solutions for Boston*, and (2026) *Canopy change assessment*. https://www.boston.gov/departments/climate-resilience/heat-resilience-solutions-boston and https://www.boston.gov/departments/parks-and-recreation/canopy-change-assessment
12. W3C WAI. (2026). *Understanding WCAG 2.1*: 1.4.3, 1.4.11, 1.4.1, 2.1.1, 2.4.7, 1.4.4, 1.4.10. https://www.w3.org/WAI/WCAG21/Understanding/
13. Deque. (n.d.). *Axe rules 4.14*. https://dequeuniversity.com/rules/axe/latest
14. Streamlit. (2026). *API reference, version 1.68.0*: st.navigation, st.container, st.fragment, st.dialog, st.segmented_control, st.pills, st.plotly_chart, st.dataframe, st.tabs and widget behavior. https://docs.streamlit.io/develop/api-reference

Links that failed: the Climate Ready Boston Map Explorer page on Analyze Boston (HTTP 403). The three map apps above did not render for my tools.
