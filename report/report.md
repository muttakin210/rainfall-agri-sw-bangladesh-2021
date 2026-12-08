# Rainfall and Agricultural Areas of Coastal South-West Bangladesh: a district-by-month dataset for 2021

## 1. Introduction

This study builds and analyses a reproducible spatial dataset describing rainfall and
agricultural conditions across six coastal districts of south-west Bangladesh —
**Satkhira, Khulna, Bagerhat, Pirojpur, Barguna and Patuakhali** — for the twelve months of
**2021**. The area is the heart of the Ganges–Brahmaputra delta and the Sundarbans belt: low,
flat, intensively cropped and strongly seasonal, with a pronounced south-west monsoon. Task 2
(Rainfall and Agricultural Areas) was chosen over Task 1 because this AOI is almost entirely
rural — built-up land is **0.3–1.2 %** in every district — so a temperature-versus-built-up
analysis would be degenerate across only six units, whereas rainfall, topsoil moisture and
cropland are the dominant, physically linked signals here and vary sharply between the dry and
monsoon seasons.

The deliverable is a tidy table with **one row per district per month (72 rows)** carrying the six
required variables — rainfall, air temperature, topsoil moisture, cropland %, tree-cover % and
population density — plus the requested analysis: district rankings, Pearson correlations, a
dry-versus-monsoon seasonal comparison, a monthly rainfall chart and an annual rainfall map.

## 2. Data sources

| Variable | Product | Access | Resolution |
|---|---|---|---|
| Rainfall (mm) | ERA5-Land monthly means, `total_precipitation` | Copernicus CDS | 0.1° (~11 km) |
| Air temperature (°C) | ERA5-Land monthly means, `2m_temperature` | Copernicus CDS | 0.1° |
| Topsoil moisture (m³/m³) | ERA5-Land monthly means, `volumetric_soil_water_layer_1` (0–7 cm) | Copernicus CDS | 0.1° |
| Cropland % / Tree % | ESA WorldCover 2021 v200 (classes 40 / 10) | ESA public S3 bucket | 10 m |
| Population density | WorldPop 2021, constrained, UN-adjusted, 1 km (R2025A) | WorldPop hub (direct) | 1 km |
| District boundaries | Bangladesh COD-AB, ADM2 | HDX CKAN API | vector |

**Note on the climate source.** The three climate variables are taken from **ERA5-Land monthly
averaged reanalysis** (`reanalysis-era5-land-monthly-means`, 0.1°) exactly as the task specifies,
retrieved programmatically from the Copernicus Climate Data Store (CDS) with the `cdsapi` client.
A fully **login-free alternative** that reproduces the same variables from the publicly readable
Google ARCO-ERA5 store (parent ERA5, 0.25°) is also provided (`src/build_dataset.py`), for anyone
who wants to run the pipeline without a CDS account; it is documented as a lower-resolution fallback,
not the submitted source. All sources are open and free; acquisition is fully scripted, with no
manual GIS editing.

## 3. Dataset construction

### 3.1 Area of interest

The COD-AB boundary package is located through the HDX CKAN API
(`package_show?id=cod-ab-bgd`) rather than a hard-coded link, so acquisition survives resource
updates. The ADM2 (district) layer is read with GeoPandas; the six AOI districts are selected by
name (`adm2_name`) and dissolved to one polygon each. Boundaries are kept in geographic
coordinates (EPSG:4326) for raster/grid overlay, and a copy is reprojected to **UTM zone 45N
(EPSG:32645)** to measure each district's area in km² — used for population density and as a
validation cross-check. The AOI is written to `aoi_districts.gpkg`. District areas range from
**1,266 km² (Pirojpur)** to **3,636 km² (Khulna)**.

### 3.2 Monthly climate (ERA5-Land, CDS)

Climate uses the **ERA5-Land monthly averaged reanalysis** (0.1°) for 2021, requested for a small
bounding box around the AOI (21.2–23.4° N, 88.6–91.2° E) as a single NetCDF through the CDS API.
Because the product is already a monthly mean, there is no temporal sub-sampling — each month has
exactly one value per grid cell:

* **Rainfall:** `total_precipitation` in the monthly-means product is the **mean daily
  accumulation** (metres). It is multiplied by the number of days in the month and ×1,000 →
  **mm/month**; annual rainfall is the sum of the twelve months.
* **Air temperature:** `2m_temperature` (kelvin monthly mean) −273.15 → **°C**.
* **Topsoil moisture:** `volumetric_soil_water_layer_1` (0–7 cm, monthly-mean m³/m³) is used
  directly as a dimensionless fraction.

Each monthly field is reduced to district values by **area weighting**: the 0.1° ERA5-Land cells
are turned into grid-cell polygons, intersected with each district, and each cell's contribution is
weighted by its intersection area (computed in UTM 45N). ERA5-Land is a land-only product, so cells
over sea and large open water are masked (`NaN`); these are dropped before weighting, and the mean
is renormalised over the land cells intersecting each district. This grid-equivalent zonal mean
correctly handles cells that straddle boundaries and produces the 72 monthly climate records.

### 3.3 Land cover (ESA WorldCover 2021, 10 m)

Cropland and tree-cover percentages come from the 10 m ESA WorldCover v200 map, read directly from
ESA's public S3 bucket. The AOI spans two 3°×3° tiles (N21E087, N21E090); per-district class pixel
counts are accumulated across both tiles and converted to percentages of classified pixels.
**Cropland is class 40** and **tree cover is class 10**; built-up (50) and mangroves (95) are
retained as context, because mangroves dominate the Sundarbans fringe (Bagerhat 40.7 %, Khulna
39.3 %, Satkhira 30.1 %) and would otherwise be mis-read as absent tree cover. Working at native
10 m, no resampling is applied. Land-cover values are annual and repeated across the twelve months.

### 3.4 Population density (WorldPop 2021)

The WorldPop 2021 **constrained, UN-adjusted, 1 km** count grid (release R2025A,
`bgd_pop_2021_CN_1km_R2025A_UA_v1.tif`) is downloaded directly from the WorldPop hub and summed
within each district using `rasterstats` zonal statistics, honouring the raster's nodata value.
**Population density = total population ÷ district area (km², UTM 45N).** Annual value, repeated
across months.

### 3.5 Assembly, unit conversion and missing-data handling

The monthly climate table is joined to the annual land-cover and population tables on `district`,
producing the final 72-row frame: district, year, month, month_name, rainfall, air temperature,
topsoil moisture, cropland %, tree %, built-up %, mangrove %, population, population density, area.
Design choices:

* **Aggregation:** area-weighted spatial means for continuous climate fields; class proportions for
  land cover; spatial sums for population counts — each matching the variable's physical meaning.
* **Unit conversion:** metres → mm for rainfall, K → °C for temperature; soil moisture and
  percentages are already dimensionless.
* **Missing data:** any negative rainfall from accumulation/packing artefacts is clamped to 0 and
  the count reported; no district–month is missing, so no interpolation is needed.

The table is saved as `dataset_rainfall_agri_sw_bgd_2021.csv`.

## 4. Validation checks and outcomes

Explicit checks are run and their outcomes recorded:

| Check | Expectation | Outcome |
|---|---|---|
| Row count | exactly 72 | **Pass** — 72 |
| Each district has 12 months | all true | **Pass** |
| No missing values in required columns | 0 | **Pass** — 0 |
| Negative rainfall cells (clamped) | small / 0 | 0 |
| Air temperature within 10–40 °C | all true | **Pass** — 19.5–29.8 °C |
| Topsoil moisture within 0–1 | all true | **Pass** — 0.13–0.46 |
| Land-cover percentages sum ≤ 100 | all true | **Pass** |
| Annual rainfall within 1,000–3,500 mm | all true | **Pass** — 1,968–2,114 mm |

Additional sanity checks passed: monsoon-month rainfall (Jun–Sep ≈ 380–420 mm/month) vastly
exceeds dry-month rainfall (Jan–Mar ≈ 1–3 mm/month) in every district, and district areas match
published BBS district sizes to within rounding.

## 5. Results

The district-level annual summary below condenses the 72-row dataset to one row per district; the
rankings, correlations and seasonal contrasts that follow are all computed from it and from the
monthly table.

**Table — district-level annual summary, 2021** (sorted by annual rainfall).

| District | Annual rainfall (mm) | Cropland (%) | Topsoil moisture (m³/m³, annual mean) | Air temp (°C, annual mean) | Pop. density (/km²) |
|---|---|---|---|---|---|
| Patuakhali | 2,114 | 54.5 | 0.285 | 25.9 | 691 |
| Bagerhat | 2,097 | 26.1 | 0.352 | 25.9 | 461 |
| Barguna | 2,017 | 51.6 | 0.330 | 25.9 | 722 |
| Pirojpur | 2,008 | 37.8 | 0.282 | 25.7 | 953 |
| Khulna | 2,001 | 31.0 | 0.354 | 26.0 | 728 |
| Satkhira | 1,968 | 27.7 | 0.354 | 26.1 | 652 |

### 5.1 District rankings

**By annual rainfall (mm):** Patuakhali 2,114 · Bagerhat 2,097 · Barguna 2,017 · Pirojpur 2,008 ·
Khulna 2,001 · Satkhira 1,968. Rainfall rises gently toward the open-coast south-east and is
lowest in Satkhira, the western-most, driest district; the four middle districts are tightly
bunched (2,001–2,017 mm).

**By cropland %:** Patuakhali 54.5 · Barguna 51.6 · Pirojpur 37.8 · Khulna 31.0 · Satkhira 27.7 ·
Bagerhat 26.1. Cropland is highest in the open-coast districts and lowest where Sundarbans mangrove
and open water dominate the land surface (Bagerhat, Khulna).

### 5.2 Correlations (n = 6)

* Annual rainfall vs **cropland %**: **r = +0.36 (p = 0.49)** — a weak, non-significant positive
  association.
* Annual rainfall vs **annual-mean topsoil moisture**: **r = −0.34 (p = 0.51)** — a weak,
  non-significant *negative* association.

Neither correlation is statistically significant at n = 6. The negative rainfall–soil-moisture sign
is nonetheless worth noting: annual rainfall varies by only ~7 % across these six districts
(1,968–2,114 mm), so district-to-district soil-moisture differences are governed less by that small
rainfall spread than by soil texture and hydrology. The two **driest** districts (Satkhira, Khulna)
have among the **highest** mean topsoil moisture (clay-rich, waterlogged, mangrove-fringed), while
the **wettest** (Patuakhali) and Pirojpur have the **lowest** (sandier open coast / better-drained).
With only six units this is enough to reverse the naively expected positive sign — a concrete
illustration of the small-sample limitation the task highlights.

### 5.3 Seasonal comparison (Jan–Mar vs Jun–Sep)

Average **monthly** rainfall rises from a dry-season **2.3 mm** to a monsoon **390 mm**, and
topsoil moisture from **0.190** to **0.439 m³/m³** — roughly a 170× jump in rainfall and more than a
doubling of soil water. The **largest rainfall increase** is in **Patuakhali (+410 mm/month)** and
the **largest soil-moisture rise** in **Barguna (+0.270 m³/m³)**.

### 5.4 Figures

* **Figure 1 — Monthly rainfall by district (2021):** `outputs/fig_monthly_rainfall.png` — a sharp
  monsoon pulse (near-zero Jan–Mar, pre-monsoon rise in May, Jun–Jul peak, with a wet tail into
  December).
* **Figure 2 — Annual rainfall map:** `outputs/fig_annual_rainfall_map.png`.

## 6. Discussion and limitations

The dataset reproduces the expected delta climatology: a dry winter, a steep pre-monsoon rise in
May, a June–September peak, and soil moisture tracking rainfall through the year. Cropland and
rainfall are only loosely related because the wettest districts are also the most mangrove/water
covered, so more rain does not translate into more cropland.

Limitations. (i) **n = 6** — correlations are indicative only and highly sensitive to any single
district; the rainfall–soil-moisture sign flip above makes this concrete, and p-values are not
significant. (ii) **ERA5-Land at 0.1° (~11 km)** is the specified product and is used here, but it
is still a reanalysis: each small district is covered by only a few dozen land cells, and both
reanalyses tend to under-represent the most intense convective monsoon rainfall, so absolute monsoon
totals may be conservative. (iii) ESA WorldCover is a single-date 2021 classification
with its own cropland/grassland/wetland confusion in the delta. (iv) WorldPop counts are modelled,
not observed. These are documented rather than hidden, and the validation step makes the data's
internal consistency explicit.

## 7. Reproduction

**Exact-spec route (used for this submission).** Run `src/build_era5land_cds.py` (dependencies in
`requirements.txt`). It downloads boundaries (HDX), ESA WorldCover (S3), WorldPop (hub) and
**ERA5-Land monthly means via the Copernicus CDS**, builds and validates the 72-row table, and
writes the CSV, GeoPackage, result tables, chart and map to `outputs/`. It needs a free CDS account:
register at the CDS, accept the ERA5-Land licence once, and put the Personal Access Token in
`~/.cdsapirc` — the script then runs unattended.

**Login-free fallback.** `src/build_dataset.py` reproduces the same pipeline with the climate taken
from the public Google ARCO-ERA5 store (parent ERA5, 0.25°), needing no account or key; it is a
lower-resolution alternative, not the submitted source. A third route,
`notebooks/rainfall_agri_sw_bangladesh_2021.ipynb`, reproduces ERA5-Land (0.1°) via Google Earth
Engine for users who prefer Earth Engine to the CDS.

**AI-tool disclosure.** As permitted by the assessment, an AI coding assistant was used to help
draft the pipeline code, the notebook structure and an initial version of this report. Every
data-source choice, unit conversion, method and conclusion was reviewed by the applicant: ERA5-Land
variable meanings and units were checked against the provider and spot-checked for physical
plausibility (June monsoon ≈ 474 mm, July ≈ 419 mm and ≈ 28 °C, near-zero dry-season rainfall), and all results
(rankings, correlations, seasonal contrasts) were recomputed from the saved dataset and verified by
the validation step in §4. The full disclosure, including how each output was checked, is in
`AI_DISCLOSURE.md`.
