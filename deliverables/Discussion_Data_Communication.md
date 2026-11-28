My planned outputs are a screening dashboard and a final report, and looking at them honestly, three things are likely not to work.

The first is a design problem. My key chart shows how the heat model's accuracy fades with distance from a driven street, but its y-axis is "share of error removed relative to the city average." That is precise, yet a planner would need a minute of explanation before the chart says anything. The fix is to re-express it in the audience's units: typical error in °F at each distance, with a reference line for simply using the citywide average. Then the message, that a few hundred meters from a driven street the afternoon map is barely better than the city average, can go straight into the title.

The second is an audience problem. The dashboard's robustness view reports each hexagon's chance of making the top 10% across thousands of different weightings. Analysts like that number, but a planner who sees "63%" will not know whether to act. I plan to show it as three plain categories, such as "priority under almost any weighting," "depends on priorities," and "rarely a priority," and move the weight sliders behind an advanced option.

The third is a data problem that design can hide. The trust labels look crisp on a map, but they depend on draft cut-offs. Depending on the threshold, anywhere from 24 to 149 hexagons count as "trust" at 3 p.m. A clean three-color map would overstate that certainty, so I will keep the continuous confidence score next to each label and state the cut-off in the legend.

Across all three, the lesson is the same: the chart should make the argument, not the presenter.
