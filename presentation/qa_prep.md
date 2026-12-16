# Protect or Plant: Q&A prep

Twelve likely questions, with short answers in the group's words. Each answer gives the finding, what it means and why it matters. Any of us can answer any question. Every number matches the report and the project outputs. `src/check_presentation.py` checks this file too.

## 1. Why hexagons, and not neighborhoods or census tracts?

The city's canopy package already comes in hexagons, so every value lines up. Full hexagons are about 62 acres each, so they are easy to compare. Clipped edge pieces carry a flag. Neighborhoods are too big and differ a lot in size. The cost is that a hexagon is larger than a block. So the tool flags areas, and a site visit picks the blocks. On screen, the app calls each hexagon an area, a plain word for newcomers.

## 2. Why air temperature and not the heat index?

Both come from the same July 2019 campaign. Air temperature agreed better with the recent satellite data. Its rank correlation was 0.71, against 0.59 for the heat index. So air temperature is the main measure. We kept the heat index as a sensitivity test. Swapping it in adds 9 plant hexagons and drops 10. So the main list rests on the measure that recent data supports best.

## 3. Why rules and not a predictive model?

The heat values already come from a model built on land cover. Predicting them again from land cover would mostly copy that model. Planners also need reasons they can read and defend. A rule like "hot, with few trees" fits in one sentence. Each listed hexagon has a reason of at most 29 words. And the What if? page shows what happens if a cutoff moves.

## 4. Why is equity not part of the rule?

We wanted the lists to show one thing clearly: canopy and heat. The income data is also old, from 2008 to 2012. If income entered the score, the reason for a flag would blur. So equity stays as context. The app can re-sort the plant list by low income share. We also recommend reading the plant list next to the priority zones. Those zones already weigh equity. That way the city sees both heat and need, each on its own terms.

## 5. How old is the data?

Tree cover runs from 2014 to 2024. The heat data is one campaign from July 2019. The satellite check uses six summer scenes from 2024 and 2025. The social data is the oldest, from the 2008 to 2012 survey. That is why it is context only. The tool can rerun when new canopy, heat or census data arrives.

## 6. Why is the protect list less stable?

Many leafy hexagons lost just over 1 point of cover. So a small change in a cutoff moves several of them. A stricter loss cutoff of 1.5 points drops 16 of the 35. Still, 28 of 35 protect hexagons are core. The 15 Tier A hexagons lost at least 1 point in both periods. A one-time measurement error is less likely for them. So the city should start protect visits with Tier A and the core.

## 7. What does Moran's I mean, in one sentence?

It measures how alike neighboring hexagons are, where 1 means very alike. Near 0 means no pattern. Our heat rank scores 0.917, so heat forms large clusters. For the city, site visits can be grouped by area.

## 8. How would a planner use this tomorrow?

Open the Map page and pick a neighborhood. Read the plant and protect lists there, with a reason for each hexagon. Download the list as a CSV file. Then plan site visits, starting with Plant Tier 1 and Protect Tier A. The app calls them Plant trees: top priority and Save trees: top priority. On site, look for room to plant and for trees at risk. The tool says where to look, not where to plant.

## 9. What would the city need to adopt it?

Three things. First, a home for the code, on a city server or the city's GitHub. Second, a person to rerun the scripts after each new canopy or heat data. The README lists every step in order. Third, a plantable space layer, so the plant list shows where trees can fit. The sponsor package already runs the dashboard offline after one install. A handoff test by someone outside the project should come first.

## 10. Why a heat cutoff of 0.80 and the 20th percentile for cover?

They mark the hottest fifth and the barest fifth of the screened hexagons. That keeps the plant list short, at 66 hexagons. We tested other cutoffs in the sensitivity test. With a heat cutoff of 0.75, the list grows to 75. With 0.85, it shrinks to 53. The overlap with the official list stays at 0.80 or more. So the list does not hinge on one exact cutoff. A planner can try others on the What if? page.

## 11. Why do three hexagons near downtown look cool from space?

They are AA-10, Y-9 and Y-10, all dense blocks near downtown. None is on the shore, so water does not explain it. Our hypothesis is street level versus rooftop. Heat Watch measured air at street level from a car. Landsat sees roofs and ground from above. Tall buildings can make the two disagree. That is a hypothesis, not a finding. So we flag them for a field check.

## 12. Why are so few plant hexagons in the five focus neighborhoods?

The plant list follows the 2019 heat, which is worst near the harbor. Only 23 percent of plant hexagons sit in the focus neighborhoods. That compares with 35 percent of all screened hexagons. Lower income hexagons do run hotter than average, but many sit below the cutoff. That is why we recommend reading the list next to the priority zones.
