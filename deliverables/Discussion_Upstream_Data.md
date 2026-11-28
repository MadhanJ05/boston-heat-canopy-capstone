Our group project uses the City's Tree Canopy Change Assessment; my proposal adds raw Heat Watch readings, Sentinel-2 imagery, and census data. I focus on the two sources behind the City's table, which look identical but have very different upstream stories.

The heat data originates with volunteers who drove sensor-equipped cars on July 29 and 30, 2019, recording temperature every second along street routes. CAPA Strategies cleaned the readings, fit a random forest, and estimated temperature for every 10 m cell. The City then averaged those maps per hexagon and published them on Analyze Boston, while NOAA separately posted CAPA's files on OSF (CAPA/NIHHIS, 2020). Users include planners, researchers, and students like us. Honestly, governance is thin: a vendor report, a 200-byte readme, and a data dictionary. Pain points cluster at the hand-offs. Nothing marks the values as modeled, the afternoon file was revised two weeks before the vendor's report without mention, and the dictionary describes the 3 p.m. field as an all-day average.

The canopy data originates from aerial photos and LiDAR scans, which the University of Vermont classified into seven land-cover types for 2019 and 2024 (City of Boston Parks and Recreation, 2026). The City aggregates the maps per hexagon for Parks and Recreation staff, planners, and the public. Governance is stronger here because the work was commissioned and documented, but issues remain. The 2019 baseline was reprocessed between packages, the join key changes from GRID_ID to Hexagons_2, areas documented in acres are actually in square feet, and the license is unspecified. In both cases, controls stop at publication, with no check that documentation matches the files.

References

CAPA/NIHHIS. (2020). Heat Watch campaigns (2019) [Data set]. OSF. https://osf.io/tdsy7

City of Boston Parks and Recreation. (2026). Tree canopy change assessment [Data set]. Analyze Boston. https://data.boston.gov/dataset/tree-canopy-change-assessment
