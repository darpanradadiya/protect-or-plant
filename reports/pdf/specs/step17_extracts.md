## Literature Review (proposal Section 2, in full)

Six strands of research shape Phase 2. Together they explain how trees cool, who carries heat, and how to rank fairly. None used Boston data. Each guides the design but proves no local fact.


### Cooling depends on how much canopy, and at what scale

Tree cover does not cool a street in a straight line. Ziter et al. (2019) traced air heat by bicycle across a Midwest city. Cooling was greatest once canopy passed 40 percent. It was also strongest at the scale of a city block. Alonzo et al. (2021) saw a similar threshold in Washington, DC. There, canopy over open ground did little in the afternoon below about 40 percent. A pilot hexagon spans many blocks, so its average can hide hot streets. Decisions about where to plant therefore need data closer to block scale.


### Time of day changes what cools

Heat after dark follows different rules. In Ziter's city, canopy did little at night, while paving kept streets warm. Alonzo et al. (2021) found that canopy as a whole cooled at every time sampled. Forest patches cooled all day. Scattered canopy cooled the predawn and evening air through added shade. So a daytime heat map misses part of the picture. Our pilot had no night reading at all. Its tiers say nothing about heat after dark.


### Heat follows housing history

Heat is not shared evenly. Hoffman et al. (2020) set old redlining maps beside summer satellite heat. In 94 percent of the 108 urban areas, once redlined places were hotter. Nationally the gap was about 2.6°C. More paving and less canopy explained part of the difference. The study also showed that satellite surface heat can reveal such gaps. Our pilot met the same tension in Boston. Its plant list followed heat to the harbor and listed few lower income hexagons.


### Ranking choices change who is listed

Any ranked list rests on choices of cutoffs and weights. Saisana et al. (2005) proposed uncertainty and sensitivity analysis for composite indicators. They argue these tests add transparency and make policy claims easier to defend. The pilot used a simple version, changing one rule at a time. An equity view adds weights to those cutoffs. The same test then becomes essential, because weights can reorder a list quietly.


### Targeting needs bias checks and documentation

A score can carry bias through the measure it stands in for. Obermeyer et al. (2019) studied a health algorithm that used spending to judge need. At the same score, Black patients were considerably sicker than White patients. Correcting the bias would raise the share of Black patients flagged for help. That share would rise from 17.7 to 46.5 percent. In an equity view, income or one index could hide a proxy too. Documentation is the second safeguard. Gebru et al. (2021) propose datasheets to help dataset makers and users communicate. A datasheet records what a layer holds and where it may mislead.


### Small usability tests find most problems

A tool helps only if its users can read it. Nielsen (2000) argues that five users find most usability problems. He advises several small rounds over one large study. Each round fixes what the last one found. This suits a city team with little time for testing.


### What this means for the Phase 2 design

Together, these studies set six design choices. First, room to plant labels and field checks work near block scale. Second, night heat joins the evidence, since paving drives heat after dark. Third, an equity view sits beside the heat-first list. Fourth, its weights are tested, and it shows each measure, not one score. Fifth, the new layers ship with a datasheet. Sixth, planners test the dashboard in two small rounds. Field checks then confirm what the studies can only suggest for Boston.

## Annotated Bibliography (in full)

These five studies shape the Phase 2 design most directly. Entries follow alphabetical order.

**Alonzo, M., Baker, M. E., Gao, Y., & Shandas, V. (2021). Spatial configuration and time of day impact the magnitude of urban tree canopy cooling. *Environmental Research Letters, 16*(8), Article 084028. https://doi.org/10.1088/1748-9326/ac12f2**

The authors drove cars across Washington, DC, on one hot summer day. They logged over 70,000 air temperature readings in three drives: predawn, afternoon and evening. They split canopy into trees over paving and trees over open ground. Canopy over open ground was split again into narrow strips and solid patches. Canopy as a whole lowered air temperature in all three drives. Its cooling ran from 0.5°C before dawn to 1.8°C in the afternoon. Canopy over open ground did little in the afternoon until cover neared 40 percent. Forest patches cooled at all hours. Narrow strips cooled the predawn and evening air through added shade. The study covers one city on one day, so its numbers may not transfer. For Phase 2, it shows why night heat must join the evidence. Small plantings still help, and they are easier to site than patches. (143 words, by check_proposal.py)

**Hoffman, J. S., Shandas, V., & Pendleton, N. (2020). The effects of historical housing policies on resident exposure to intra-urban heat: A study of 108 US urban areas. *Climate, 8*(1), Article 12. https://doi.org/10.3390/cli8010012**

The authors asked whether old housing policy still shapes city heat today. Redlining meant refusing home loans or insurance to whole neighborhoods on racial grounds. They compared redlining maps with summer surface temperature in 108 US urban areas. In 94 percent of the areas, formerly redlined places were hotter than their neighbors. The gap reached 7°C in some cities and averaged about 2.6°C nationally. Southeast and Western cities showed the widest gaps, and Midwest cities the smallest. More paving and less canopy explained part of the pattern, but not all. The study measured ground surface heat, not the air temperature people feel. It also shows a broad pattern, not the exact cause in each city. For Phase 2, it supports an equity view beside the heat-first list. Heat alone may not show who has carried the burden longest. Its method also backs our use of satellite heat to compare neighborhoods. (150 words, by check_proposal.py)

**Obermeyer, Z., Powers, B., Vogeli, C., & Mullainathan, S. (2019). Dissecting racial bias in an algorithm used to manage the health of populations. *Science, 366*(6464), 447–453. https://doi.org/10.1126/science.aax2342**

The authors studied a widely used health algorithm that picks patients for extra help. At the same risk score, Black patients were considerably sicker than White patients. Removing the gap would change who gets help. The Black share of those helped would rise from 17.7 to 46.5 percent. The cause was the target, since the algorithm predicted spending rather than illness. Unequal access meant less spending on Black patients, so cost understated their illness. The study comes from health care, not city planning. It also tested one algorithm, though the authors call it typical of the industry. Its lesson still travels: a convenient proxy can carry hidden bias. For Phase 2, it warns that heat or income may stand in for need. So the equity view will show each measure, not only one blended score. Planners can then see what drives each ranking and question it. (146 words, by check_proposal.py)

**Saisana, M., Saltelli, A., & Tarantola, S. (2005). Uncertainty and sensitivity analysis techniques as tools for the quality assessment of composite indicators. *Journal of the Royal Statistical Society: Series A (Statistics in Society), 168*(2), 307–323. https://doi.org/10.1111/j.1467-985X.2005.00350.x**

The authors asked how far rankings built from composite indicators can be trusted. Such indicators blend several measures into one score, often to rank countries. Building one takes many choices, such as how much each measure counts. They proposed two checks for those choices. Uncertainty analysis rebuilds the score under many reasonable choices. Sensitivity analysis then shows which choices move the ranks most. They applied both to the United Nations technology achievement index. They argue the checks make rankings more open and policy claims easier to defend. The worked example ranks countries, not small city areas. The paper also offers a method, not a test of any city tool. Our pilot used a light version for its rule test and stable core. For Phase 2, the equity view needs the full approach. Workshops set its weights, so planners must see how far they move the list. (146 words, by check_proposal.py)

**Ziter, C. D., Pedersen, E. J., Kucharik, C. J., & Turner, M. G. (2019). Scale-dependent interactions between tree canopy cover and impervious surfaces reduce daytime urban heat during summer. *Proceedings of the National Academy of Sciences, 116*(15), 7575–7580. https://doi.org/10.1073/pnas.1817561116**

The authors rode a bicycle sensor through a midsized Upper Midwest city. It logged air temperature every 5 meters along 10 routes of about 7 km. Each route was sampled 3 to 12 times. They tested canopy and paving effects at radii from 10 to 90 meters. Daytime air temperature varied by 3.5°C on average across the city. Cooling was nonlinear and greatest where canopy cover passed 40 percent. It peaked at city block size, about 60 to 90 meters. Paving warmed the air steadily, but less than canopy cooled it. At night, canopy mattered little, and paving kept streets warm. The study covers one inland city, so its thresholds may shift in coastal Boston. For Phase 2, it sets the scale for room to plant and field checks. It also explains why night heat needs its own layer, apart from canopy. (142 words, by check_proposal.py)

## Reflection: the new paragraph

My last contribution was a redesign of the dashboard for first-time visitors. Our first audience became a Boston resident with no data background. So I replaced every internal code with a plain name. Plant 1 became "Plant trees: top priority." Protect A became "Save trees: top priority." The app calls each hexagon an "area." A three-step Start here guide opens on the first visit. Every listed area gets a reason in full sentences. I measured each change. Internal terms on screen fell from 90 to 0 outside the glossary. The reading grade of the reasons fell from 8.5 to 3.5. Against Nielsen's ten usability principles, our score rose from 26 to 40 of 50. Browser tests now run five first-visit tasks. Each one passes in a click or two.
