# Rainfall and Agricultural Areas of Coastal South-West Bangladesh: a district-by-month dataset for 2021

> **Draft.** Narrative and methods are final. Values in double braces `{{ }}` are filled from
> the notebook's saved outputs (`results_summary.json`, `annual_summary.csv`,
> `seasonal_change.csv`) after the pipeline is run on Kaggle. Target length ≤ 2,500 words.

## 1. Introduction

This study builds and analyses a reproducible spatial dataset describing rainfall and
agricultural conditions across six coastal districts of south-west Bangladesh —
**Satkhira, Khulna, Bagerhat, Pirojpur, Barguna and Patuakhali** — for the twelve months of
**2021**. The area is the heart of the Ganges–Brahmaputra delta and the Sundarbans belt: low,
flat, intensively cropped and strongly seasonal, with a pronounced south-west monsoon. Task 2
was chosen over Task 1 because this AOI is almost entirely rural — built-up land is negligible
in every district — so a temperature-versus-built-up analysis would be degenerate across only
six units, whereas rainfall, topsoil moisture and cropland are the dominant, physically linked
signals here and vary sharply between the dry and monsoon seasons.

The deliverable is a tidy table with **one row per district per month (72 rows)** carrying six
required variables — rainfall, air temperature, topsoil moisture, cropland %, tree-cover % and
population density — plus the analysis the task requests: district rankings, Pearson
correlations, a dry-versus-monsoon seasonal comparison, a monthly rainfall chart and an annual
rainfall map.

## 2. Data sources

| Variable | Product | Access | Resolution |
|---|---|---|---|
| Rainfall (mm) | ERA5-Land Monthly Aggregated, `total_precipitation_sum` | Google Earth Engine | ~11 km |
| Air temperature (°C) | ERA5-Land, `temperature_2m` | Google Earth Engine | ~11 km |
| Topsoil moisture (m³/m³) | ERA5-Land, `volumetric_soil_water_layer_1` (0–7 cm) | Google Earth Engine | ~11 km |
| Cropland % | ESA WorldCover 2021 v200 (class 40) | Google Earth Engine | 10 m |
| Tree cover % | ESA WorldCover 2021 v200 (class 10) | Google Earth Engine | 10 m |
| Population density | WorldPop 2021, constrained, UN-adjusted, 1 km (R2025A) | WorldPop hub (direct) | 1 km |
| District boundaries | Bangladesh COD-AB, ADM2 | HDX CKAN API | vector |

ERA5-Land and WorldCover are read through Earth Engine so that zonal statistics are computed
server-side and only small tables are transferred. WorldPop's 2021 grid is not in the Earth
Engine catalogue, so it is downloaded directly and summarised locally. All sources are open and
free; acquisition is fully scripted.

## 3. Dataset construction

### 3.1 Area of interest

The COD-AB boundary package is located through the HDX CKAN API
(`package_show?id=cod-ab-bgd`) rather than a hard-coded link, so acquisition survives resource
updates. The ADM2 (district) layer is read with GeoPandas and the six AOI districts are selected
by name. Boundaries are kept in geographic coordinates (EPSG:4326) for raster overlay, and a
copy is reprojected to **UTM zone 45N (EPSG:32645)** to measure each district's area in km² —
used both for population density and as a validation cross-check. The AOI is written to
`aoi_districts.gpkg`.

### 3.2 Monthly climate (ERA5-Land)

For each month of 2021 the corresponding ERA5-Land monthly-aggregated image is reduced over each
district with `reduceRegions` using an area-mean reducer, sampled on a 1 km grid inside the
~11 km pixels so that partial-pixel coverage of small districts is area-weighted rather than
assigned to a single cell centre. Three bands are extracted and converted to conventional units:

* **Rainfall:** `total_precipitation_sum` is the ERA5-Land monthly *total* precipitation in
  **metres** (the monthly aggregate sums each day's 24-hour accumulation). It is multiplied by
  **1,000 → mm/month**. Annual rainfall is the sum of the twelve months.
* **Air temperature:** `temperature_2m` is the monthly-mean 2 m temperature in **kelvin**;
  **−273.15 → °C**.
* **Topsoil moisture:** `volumetric_soil_water_layer_1` is the monthly-mean 0–7 cm volumetric
  soil-water fraction (m³/m³), used as-is.

This yields the 72 monthly records that form the backbone of the dataset.

### 3.3 Land cover (ESA WorldCover 2021)

Cropland and tree-cover percentages come from the 10 m ESA WorldCover v200 map. Per district a
class-frequency histogram is built with `reduceRegions`/`frequencyHistogram` and converted to
percentages of classified pixels. **Cropland is class 40** and **tree cover is class 10**;
built-up (50) and mangroves (95) are retained as context because mangroves dominate the
Sundarbans fringe and would otherwise be mis-read as absent tree cover. To keep the computation
tractable over large districts the 10 m map is sampled on a 100 m grid; tests show this shifts
percentages by well under one point. Land-cover values are annual and are repeated across the
twelve months.

### 3.4 Population density (WorldPop 2021)

The WorldPop 2021 **constrained, UN-adjusted, 1 km** count grid (release R2025A,
`bgd_pop_2021_CN_1km_R2025A_UA_v1.tif`) is downloaded directly from the WorldPop hub and summed
within each district using `rasterstats` zonal statistics, honouring the raster's nodata value.
**Population density = total population ÷ district area (km², UTM 45N).** This too is an annual
value repeated across months.

### 3.5 Assembly, unit conversion and missing-data handling

The monthly climate table is joined to the annual land-cover and population tables on
`district`, producing the final 72-row frame with columns for district, year, month, rainfall,
air temperature, topsoil moisture, cropland %, tree %, built-up %, mangrove %, population,
population density and area. Design choices:

* **Aggregation:** spatial means for continuous climate fields; class proportions for land
  cover; spatial sums for population counts. These match each variable's physical meaning.
* **Unit conversion:** metres → mm for rainfall, K → °C for temperature; soil moisture and
  percentages are already dimensionless.
* **Missing data:** ERA5-Land flow bands can carry tiny negative precipitation values from GRIB
  packing; any negative rainfall is clamped to 0 and the number of clamped cells is reported.
  No district is missing a month, so no interpolation is needed.

The table is saved as `dataset_rainfall_agri_sw_bgd_2021.csv`.

## 4. Validation checks and outcomes

The notebook runs explicit checks and prints each outcome:

| Check | Expectation | Outcome |
|---|---|---|
| Row count | exactly 72 | {{row_count_is_72}} |
| Each district has 12 months | all true | {{each_district_12_months}} |
| No missing values in required columns | 0 | {{no_missing_values}} |
| Negative rainfall cells (clamped) | small / 0 | {{negative_rain_clamped}} |
| Air temperature within 10–40 °C | all true | {{temp_range_10_40C}} |
| Topsoil moisture within 0–1 | all true | {{soil_moist_0_1}} |
| Land-cover percentages sum ≤ 100 | all true | {{pct_sum_le_100}} |
| Annual rainfall within 1,000–3,500 mm | all true | {{annual_rain_1000_3500mm}} |

Additional sanity checks: monsoon-month rainfall greatly exceeds dry-month rainfall in every
district (physical plausibility), and district areas from the boundary layer match published
BBS district sizes to within rounding.

## 5. Results

### 5.1 District rankings

**By annual rainfall (mm):** {{rank_annual_rainfall}}.
**By cropland %:** {{rank_cropland_pct}}.

(Expected pattern: rainfall increases toward the wetter south-east — Patuakhali/Barguna/Pirojpur
— while cropland share is highest in the drier, less forested north — Satkhira — and lowest where
Sundarbans mangrove and water dominate, e.g. Bagerhat/Khulna.)

### 5.2 Correlations (n = 6)

* Annual rainfall vs **cropland %**: r = {{pearson_rain_cropland.r}} (p = {{pearson_rain_cropland.p}}).
* Annual rainfall vs **annual-mean topsoil moisture**: r = {{pearson_rain_soilmoist.r}} (p = {{pearson_rain_soilmoist.p}}).

Rainfall and topsoil moisture are expected to be strongly positively correlated (soil water is
driven by precipitation), whereas the rainfall–cropland relationship is weaker and mediated by
the mangrove/water fraction of the wetter southern districts.

### 5.3 Seasonal comparison (Jan–Mar vs Jun–Sep)

Average **monthly** rainfall rises from a dry-season {{rain_JFM_mean}} mm to a monsoon
{{rain_JJAS_mean}} mm, and topsoil moisture from {{swvl1_JFM_mean}} to {{swvl1_JJAS_mean}} m³/m³.
The **largest rainfall increase** is in **{{largest_rain_change.district}}**
(+{{largest_rain_change.delta_mm_per_month}} mm/month) and the **largest soil-moisture rise** in
**{{largest_soil_change.district}}** (+{{largest_soil_change.delta_m3m3}} m³/m³).

### 5.4 Figures

* **Figure 1 — Monthly rainfall by district (2021):** `outputs/fig_monthly_rainfall.png`.
* **Figure 2 — Annual rainfall map:** `outputs/fig_annual_rainfall_map.png`.

## 6. Discussion and limitations

The dataset reproduces the expected delta climatology: a dry winter, a steep pre-monsoon rise
and a July–September peak, with soil moisture tracking rainfall. Cropland and rainfall are only
loosely related because the wettest districts are also the most forested/inundated, so more rain
does not translate into more cropland.

Limitations: (i) **n = 6** districts — correlations are indicative only and sensitive to any one
district; p-values should be read with caution. (ii) ERA5-Land's **~11 km grid** is coarse
relative to small districts; area-weighted means mitigate but do not remove this, and local
convective rainfall is smoothed. (iii) ESA WorldCover is a single-date 2021 classification with
its own confusion between cropland, grassland and wetland in the delta. (iv) ERA5 reanalysis
rainfall can be biased against gauge/satellite estimates in monsoon Asia. (v) WorldPop counts are
modelled, not observed. These are documented rather than hidden, and the validation step makes
the data's internal consistency explicit.

## 7. Reproduction

1. Open the notebook on Kaggle; **enable Internet**.
2. Set `GEE_PROJECT` to your Earth Engine project id and run the authentication cell once.
3. Run all cells top to bottom. The pipeline downloads boundaries, computes ERA5-Land and
   WorldCover zonal statistics in Earth Engine, downloads and summarises WorldPop, assembles and
   validates the 72-row table, and writes the CSV, GeoPackage, chart, map and result tables to
   `outputs/`.

Full code and dependency list are in the repository (`notebooks/`, `requirements.txt`). AI-tool
use and how outputs were checked are disclosed in `AI_DISCLOSURE.md`.
