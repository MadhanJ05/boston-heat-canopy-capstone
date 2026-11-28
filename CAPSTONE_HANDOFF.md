# ALY6980 Capstone Handoff

**Project:** Urban Heat Exposure and Tree Canopy in Boston
**Student:** Madhan Jothimani, Northeastern MPS Analytics, Fall 2026
**Handoff written:** 13 October 2026
**Purpose:** carry this work from a chat session into Claude Code without losing context

---

## 1. How to read this document

Claims below are marked:

- **[VERIFIED]** — read directly from a source document or data listing
- **[INFERRED]** — derived by reasoning, usually from file sizes. Plausible, not confirmed. Check before relying on it.
- **[OPEN]** — unresolved. Resolve early, these gate the analysis.

Do not promote an INFERRED item to a finding in any deliverable without checking it against the actual data first.

---

## 2. The sponsor project

Boston has invested in tree canopy expansion as heat mitigation. The City's Canopy Change Assessment publishes canopy and land-cover measures alongside July 2019 temperature and heat-index metrics for the same geographic units, across two assessment periods.

The brief asks learners to examine spatial association between canopy, land cover and published heat metrics; quantify canopy gain and loss; and produce a screening tool identifying areas warranting further assessment for canopy protection or expansion.

### Core tasks from the brief

- Acquire source data independently and establish provenance, **including how the heat surface was generated and the distinction between measured and modeled values**
- Build a reproducible pipeline documenting keys, join coverage, units, denominators, missingness, anomalous records
- Model a designated primary heat outcome against canopy and land cover: OLS baseline, residual spatial autocorrelation diagnostics, one justified alternative specification
- **Validate using geographically separated splits rather than random splits**
- Quantify canopy gain and loss, distinguishing percentage-point from relative change
- Build a screening tool with transparent criteria and weight sensitivity analysis; test whether its dimensions count the same underlying pattern more than once
- Design a dashboard communicating screening scenarios and their limitations

The two bolded items are where this project is aimed.

### Deliverables

Provenance memo · Data audit memo · Dashboard prototype · Written report · 15-minute consulting presentation · Reproducible source code

R or Python both acceptable.

### Scope limits — non-negotiable

Work products and any public description are prohibited from asserting:

- causal cooling effects
- health outcomes
- institutional affiliation
- comparison against any operational system

The brief also states the project is scored on **defensibility of reasoning rather than model complexity**. Do not reach for deep learning. With 682 observations it buys nothing and signals a misread of the assignment.

---

## 3. The central thesis

The published heat values are model output, not measurements, and the model that produced them used land cover as a primary input.

So regressing heat on canopy using the published surface partly recovers the heat model's own assumptions rather than an independent relationship. Everyone in the cohort will write one sentence acknowledging this. Nobody will measure it.

This project measures it.

**Research question:** How does the published Boston heat surface perform when validated the way the sponsor's brief requires, and where across the city can its values be trusted?

This stays inside scope. It makes no causal claim. It describes agreement between a model and the measurements it was built from, and reports where coverage is thin.

---

## 4. Data sources

### 4.1 Sponsor data (primary)

**Canopy Change Assessment**, City of Boston Parks and Recreation, on Analyze Boston:
`https://data.boston.gov/dataset/tree-canopy-change-assessment`

- **[VERIFIED]** Two assessment periods published: 2014–2019 and 2019–2024
- Analysis-ready core: three hexagon-level files, 682 records each
  - Heat metrics, earlier period (`HEX19_Heat`)
  - Land and canopy metrics, earlier period (`HEX19_Land_Tree_Metrics`)
  - Land and canopy metrics, later period
- Hexagons are nominal 25-hectare cells clipped to the city boundary
- Heat fields: morning, afternoon, evening, as both temperature and heat index, °F
- Canopy fields: area and percentage both periods; gain, loss, change; nine land-cover classes as area and percentage
- All GeoJSON, **EPSG:2249**
- Equivalent files exist at census tract, block group and precinct geography
- Full package also includes parcel-level metrics (`ParcelsFY19_LandUse`), tree crowns, forest patches, land-cover and canopy-change rasters
- Data dictionary is a public Google Doc linked from the portal page

Acquire this yourself. No copy is distributed. Acquisition is documented at milestone 1 and the pipeline is audited at milestone 2.

### 4.2 Heat Watch campaign data (the find)

CAPA's own public download page lists only Reno 2017, Portsmouth 2018, Portland 2019, Asheville 2022. **Boston is not there.** Do not go looking for it on capastrategies.com.

NOAA hosts it instead, via heat.gov → UHI Campaign Reports → Boston and Cambridge, MA, which redirects to:

**`https://osf.io/tdsy7`** — Heat Watch Campaigns (2019), CAPA/NIHHIS, published on OSF

Structure: parent project with one folder per 2019 campaign city (Boise, Boston, Fort Lauderdale, Honolulu, Los Angeles, Oakland-Berkeley, Sacramento).

Inside **Boston, MA**:

| Item | Size | Notes |
|---|---|---|
| `All Data_Boston_Heat Watch 2019.zip` | 72.4 MB | download this one |
| `READ ME_NOAA_Data.txt` | 200 B | download, see §6 |
| `Final Report_Heat Watch Boston_100419.pdf` | — | already in hand |
| Traverse Points (Boston, MA) | folder | shapefiles |
| Surface Models (Boston, MA) | folder | GeoTIFFs |

Citation for the provenance memo:

> CAPA/NIHHIS. (2020). *Heat Watch Campaigns (2019)* [Data set]. OSF. https://osf.io/tdsy7

Created 14 Aug 2020, updated 8 Sep 2023, hosted by Center for Open Science.

**[VERIFIED]** Metadata description says "six campaign cities" but the listing shows seven folders. Note the discrepancy in the memo rather than repeating the claim.

### 4.3 Campaign facts

- **[VERIFIED]** Volunteers traversed ten study areas across Boston, Cambridge and Brookline on **29 and 30 July 2019** (two days, not one)
- **[VERIFIED]** Max measured 102.3°F near Boston Harbor; highest concurrent differential 15°F
- **[VERIFIED]** Sensors log GPS, temperature and humidity at one-second intervals during each one-hour traverse
- **[VERIFIED]** Point counts: 20,185 morning / 17,129 afternoon / 20,270 evening
- **[VERIFIED]** Campaign organised by Museum of Science Boston with the Helmuth Lab at Northeastern; published map shows modeled air temperature at 3pm

### 4.4 Fallback source

Harvard Dataverse, BARI **Urban Land Cover and Urban Heat Island Effect Database** for Metropolitan Boston. Nine-layer raster stack at native Landsat 30 m grid, CC0, DOI `10.7910/DVN/GLOJVA`. Only needed if the OSF data disappoints.

---

## 5. What the CAPA report establishes

Source: `Final Report_Heat Watch Boston_100419.pdf`, CAPA Strategies, Summer 2019.

### 5.1 The accuracy claim

| Traverse | Temperature R² | Heat Index R² |
|---|---|---|
| 6–7 am | 0.98 | 0.98 |
| 3–4 pm | 0.96 | 0.95 |
| 7–8 pm | 0.98 | 0.97 |

Validation method, quoted in substance: a 70:30 holdout cross-validation, predicting 30% of the data from the remaining 70%, **selected randomly**.

### 5.2 Why that validation is the project

Sensors recorded every second along driven routes. At typical urban speeds that is a point roughly every 10–15 metres. A random 30% holdout therefore places almost every test point within metres of a training point recorded seconds earlier on the same street.

The model is interpolating between neighbours it has already seen, not predicting unseen locations. The reported R² measures memorisation, not generalisation.

This is the exact failure mode documented in Ploton et al. (2020), where a random forest on a forest inventory showed over half the variance explained under nonspatial validation and close to no predictive power under spatial validation.

The sponsor's brief independently requires geographically separated splits. So re-running CAPA's validation correctly is both a legitimate critique and a literal task requirement.

### 5.3 Method, as documented by the vendor

CAPA integrates cleaned sensor data with 10 m satellite imagery describing land use and land cover. Fifteen concentric buffer rings at varying radii across ten spectral bands are combined to find the most influential LULC variable per measurement. A machine learning algorithm then predicts temperature and humidity cell by cell across the study area, including where volunteers never drove.

Land cover is not merely an input. It is the dominant input. The circularity concern is confirmed by the vendor's own description.

### 5.4 CAPA's own caveat

The report states that because the maps come from a predictive model, each map extends beyond where data was collected, and recommends interpreting heat index values outside traversed areas with caution.

Nobody downstream carried that warning forward. Making it visible and quantitative is a deliverable in itself.

### 5.5 Documentation quality issues (for the provenance memo)

- Page 4 thanks organisers of the campaign **in San Juan, Puerto Rico**, and refers to "the aim of the San Juan campaign." In a Boston report. Template text not replaced.
- Methodology says routes driven at "6 a.m., 2 p.m., and 7 p.m." while every figure header says 3–4 PM
- Summary table says max temperature 102.2°F; adjacent text box says 102.3°F

None of this invalidates the data. It establishes that documentation received limited review, which justifies verifying every documented claim independently.

### 5.6 Method paper — read before modelling

> Voelkel, J., & Shandas, V. (2017). Towards systematic prediction of urban heat islands: Grounding measurements, assessing modeling techniques. *Climate, 5*(2), 41.

Peer-reviewed, cited by the report as the basis of the approach. Check whether the random-split choice is defended there. If it is, the critique has to engage with that defence.

---

## 6. The readme, and what it gets wrong

Full contents of `READ ME_NOAA_Data.txt` (200 bytes):

```
am = morning
af = afternoon
ev = pm = evening

ranger = random forest library
trav = traverse points

t_f = predictive temperature model in degrees F
hi_f = predictive temperature model in degrees F
```

### 6.1 Algorithm confirmed

**[VERIFIED]** `ranger` is the fast random forest implementation in R. The Boston heat surface is a random forest fit in R. Same model class as Ploton et al.

### 6.2 The naming key is misleading

No file is named `af`. The three traverse files are `Boston_am`, `Boston_pm_revised`, `Boston_ev`.

Read literally, the readme says `pm` = evening. But `Boston_ev` is already evening. Point counts resolve it. Shapefile point records are a fixed 28 bytes, so `.shp` size implies record count:

| File | `.shp` | Implied points **[INFERRED]** | Report |
|---|---|---|---|
| `Boston_am` | 562 KB | ~20,070 | 20,185 morning |
| `Boston_pm_revised` | 477 KB | ~17,030 | 17,129 afternoon |
| `Boston_ev` | 567 KB | ~20,250 | 20,270 evening |

**`Boston_pm_revised` is the AFTERNOON file.** Confirm on open. Following the readme literally would mislabel it as evening and silently corrupt everything downstream.

Note also the implied counts run slightly below the published figures in all three cases. **[INFERRED]** and derived from rounded sizes, so possibly an artifact. If the shipped files genuinely contain fewer points than the report states, that is a real provenance discrepancy.

### 6.3 Copy-paste error

`t_f` and `hi_f` carry identical definitions. `hi_f` is heat index, not temperature.

### 6.4 The "revised" anomaly

Only the afternoon file carries that suffix, and it differs from the other two in four ways:

| | `Boston_am` | `Boston_ev` | `Boston_pm_revised` |
|---|---|---|---|
| `.cpg` | 9 B | 9 B | **5 B** |
| `.prj` | 143 B | 143 B | **145 B** |
| `.shp.xml` | absent | absent | **present, 8 KB** |
| points | ~20,070 | ~20,250 | ~17,030 |

Different encoding declaration, different projection string, extra metadata file, 15% fewer points.

**[INFERRED]** The afternoon traverse was reprocessed separately, likely in a different software session.

This matters more than it looks. The afternoon traverse is the hottest period, it is the 3pm surface the Museum of Science published, it is most likely the layer feeding the sponsor's hexagon heat fields, and it carries CAPA's lowest accuracy score (0.96 vs 0.98). The report never mentions the reprocessing.

Diff the two `.prj` files first thing.

---

## 7. Open questions, in priority order

**[OPEN 1] What columns are in the traverse attribute tables?**

`Boston_am.dbf` is 4.5 MB over roughly 20,000 records, about 220 bytes per row. Coordinates, temperature, humidity and a timestamp need a fraction of that. There are likely 15–20 columns.

This determines which analysis path you are on. See §8.

Specifically: does `t_f` / `hi_f` appear in the **point** attribute tables? The readme defines them as model output. If the model's prediction already sits next to each measurement, the core comparison becomes a subtraction with no raster sampling at all.

```python
import geopandas as gpd
gdf = gpd.read_file("Boston_am.shp")
print(gdf.columns.tolist())
print(gdf.head())
print(len(gdf))
```

**[OPEN 2] What do the two `.prj` files say?** Diff `Boston_am.prj` against `Boston_pm_revised.prj`. Two bytes apart.

**[OPEN 3] Does the traverse data carry a route or period identifier?** Needed to build geographic holdouts by route. If absent, fall back to spatial blocks.

**[OPEN 4] Which routes ran on 29 July vs 30 July?** Two campaign days means the "snapshot" may have a seam. Check for a date or timestamp field, and pull NWS observations for both days from the Boston station.

**[OPEN 5] Why did the afternoon traverse lose ~15% of its points?** Equipment failure, QC removal, a dropped route. Related to the "revised" suffix.

**[OPEN 6] Do all six rasters exist?** The folder listing cut off mid-Morning. Need Morning / Afternoon / Evening × Temperature / HeatIndex.

**[OPEN 7] Does `HEX19_Heat` carry only the earlier period?** There appears to be no heat observation for 2019–2024. If so, no before/after heat analysis is possible and that constraint belongs up front in the provenance memo, not buried in limitations.

---

## 8. Analysis plan

### Path A — if predictor columns are present

Refit CAPA's specification using `ranger` with the shipped predictors, then validate two ways:

1. Random 70:30, reproducing their stated R²
2. Geographically separated holdout: whole routes or spatial blocks held out

Report the gap. If 0.98 becomes 0.6, that is a quantified finding about a surface the City is using to target planting.

### Path B — if only measurements are present (more likely, and arguably the better deliverable)

Do not refit. Sample the published raster at every traverse point location and compute a residual:

```
residual = measured_temperature - raster_value_at_that_point
```

That gives roughly 57,000 residuals across three periods. Then:

1. **Residual vs distance to nearest observation.** Compute, for every point and every hexagon, distance to the nearest real measurement. Plot error growth against that distance. The resulting curve converts CAPA's qualitative caveat into a quantitative confidence statement.

2. **Do residuals correlate with canopy?** If the model systematically under-predicts temperature in high-canopy hexagons relative to what was measured there, that is direct evidence it overstates the canopy effect. Test, do not assume.

3. **Build the confidence map.** For each of the 682 hexagons report: number of traverse points inside, distance to nearest measurement, and implied error band. Classify into trust / caution / extrapolated.

Path B needs no predictors, no refitting, and produces something a planner can actually use. Prefer it even if Path A is available. Run both if time permits.

### Then, on top

Modelling per the brief: OLS baseline on the designated primary heat outcome, Moran's I on residuals, one justified alternative (spatial error or spatial lag, chosen by diagnostic rather than preference), geographic splits throughout.

Screening tool with Dirichlet-sampled weights. Instead of one ranked list, report per-hexagon probability of landing in the priority set across the full space of defensible weightings. Separate the stable core from the contested set.

---

## 9. Traps

**Road bias.** Volunteers drove streets. The model predicts everywhere including rooftops, backyards, parks. Comparing measured against modeled inside a hexagon compares a road-biased sample against a full-area prediction. Valid claim: "where volunteers drove, here is how well the model matched." Invalid claim: "the model is wrong across this hexagon." Write this distinction into the methodology.

**Compositional land cover.** Nine classes as percentages within a hexagon are bounded and near-constant-sum. All of them in one OLS gives near-perfect collinearity. Use a reference class or a log-ratio transform. See Aitchison (1982).

**Clipped hexagons.** Nominal 25 ha but clipped to the city boundary. Roughly 190 of 682 have less than half a full hexagon's land area **[reported by a classmate, verify]**. Percentages on slivers are unstable. Prefer area-weighted least squares over exclusion.

**Zero heat values.** A classmate reports 37 hexagons with heat exactly 0, not water, with real land area and normal canopy. Almost certainly traverse coverage gaps. They will not be missing at random, since volunteers drove routes. Map them and run a LISA cluster test before dropping anything, and report excluded area as a stated coverage limit.

**Naming mismatch across datasets.** Rasters use Morning / Afternoon / Evening. Points use am / pm / ev. Joins will fail silently.

**Projection.** Hexagons are EPSG:2249. Traverse points unknown. Reproject explicitly, never assume.

**MAUP.** Results shift with geography. Run at hexagon and tract level and report the spread as acknowledged uncertainty rather than picking the cleaner one. Fotheringham and Wong (1991) found the effect is considerably worse in multivariate models.

**Six correlated heat fields.** Designate one primary outcome before modelling. Testing all six invites fishing.

---

## 10. References collected

```
Aitchison, J. (1982). The statistical analysis of compositional data.
  Journal of the Royal Statistical Society: Series B (Methodological),
  44(2), 139–160. https://doi.org/10.1111/j.2517-6161.1982.tb01195.x

Anselin, L. (1995). Local indicators of spatial association: LISA.
  Geographical Analysis, 27(2), 93–115.
  https://doi.org/10.1111/j.1538-4632.1995.tb00338.x

Bao, J., Li, X., & Yu, C. (2015). The construction and validation of the
  heat vulnerability index, a review. International Journal of
  Environmental Research and Public Health, 12(7), 7220–7234.
  https://doi.org/10.3390/ijerph120707220

Carmichael, C. E., & McDonough, M. H. (2019). Community stories:
  Explaining resistance to street tree-planting programs in Detroit,
  Michigan, USA. Society & Natural Resources, 32(5), 588–605.
  https://doi.org/10.1080/08941920.2018.1550229

City of Boston Parks and Recreation. (2026). Canopy change assessment
  [Data set]. Analyze Boston.
  https://data.boston.gov/dataset/tree-canopy-change-assessment

CAPA/NIHHIS. (2020). Heat Watch Campaigns (2019) [Data set]. OSF.
  https://osf.io/tdsy7

Eshetie, S. M. (2024). Exploring urban land surface temperature using
  spatial modelling techniques: A case study of Addis Ababa city,
  Ethiopia. Scientific Reports, 14, 6323.
  https://doi.org/10.1038/s41598-024-55121-6

Fotheringham, A. S., & Wong, D. W. S. (1991). The modifiable areal unit
  problem in multivariate statistical analysis. Environment and
  Planning A, 23(7), 1025–1044. https://doi.org/10.1068/a231025

Locke, D. H., Hall, B., Grove, J. M., Pickett, S. T. A., Ogden, L. A.,
  Aoki, C., Boone, C. G., & O'Neil-Dunne, J. P. M. (2021). Residential
  housing segregation and urban tree canopy in 37 US cities. npj Urban
  Sustainability, 1, 15. https://doi.org/10.1038/s42949-021-00022-0

Ploton, P., Mortier, F., Réjou-Méchain, M., Barbier, N., Picard, N.,
  Rossi, V., Dormann, C., Cornu, G., Viennois, G., Bayol, N.,
  Lyapustin, A., Gourlet-Fleury, S., & Pélissier, R. (2020). Spatial
  validation reveals poor predictive performance of large-scale
  ecological mapping models. Nature Communications, 11, 4540.
  https://doi.org/10.1038/s41467-020-18321-y

Voelkel, J., & Shandas, V. (2017). Towards systematic prediction of
  urban heat islands: Grounding measurements, assessing modeling
  techniques. Climate, 5(2), 41.

Ziter, C. D., Pedersen, E. J., Kucharik, C. J., & Turner, M. G. (2019).
  Scale-dependent interactions between tree canopy cover and impervious
  surfaces reduce daytime urban heat during summer. Proceedings of the
  National Academy of Sciences, 116(15), 7575–7580.
  https://doi.org/10.1073/pnas.1817561116
```

APA 7 throughout. Peer-reviewed sources score highest on the research criterion.

---

## 11. Working preferences

- Casual and direct. No em dashes.
- Flag disagreement rather than smoothing it over. Say when something will not work.
- Present drafts as drafts, with the editorial calls left open.
- Distinguish verified from inferred every time. Do not let an inference become a finding by repetition.

---

## 12. First session in Claude Code

1. Unzip `All Data_Boston_Heat Watch 2019.zip`, confirm both traverse points and surface models are inside
2. Resolve OPEN 1: print the column list for all three traverse shapefiles
3. Resolve OPEN 2: diff the two `.prj` files
4. Confirm actual point counts against 20,185 / 17,129 / 20,270
5. Confirm `Boston_pm_revised` is afternoon
6. Confirm all six rasters present
7. Acquire the sponsor hexagon files from Analyze Boston
8. Decide Path A or Path B

Then build the pipeline.
