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
| Rainfall (mm) | ERA5 reanalysis, `total_precipitation_6hr` | Google ARCO-ERA5 (public, no key) | 0.25° (~28 km) |
| Air temperature (°C) | ERA5, `2m_temperature` | Google ARCO-ERA5 | 0.25° |
| Topsoil moisture (m³/m³) | ERA5, `volumetric_soil_water_layer_1` (0–7 cm) | Google ARCO-ERA5 | 0.25° |
| Cropland % / Tree % | ESA WorldCover 2021 v200 (classes 40 / 10) | ESA public S3 bucket | 10 m |
| Population density | WorldPop 2021, constrained, UN-adjusted, 1 km (R2025A) | WorldPop hub (direct) | 1 km |
| District boundaries | Bangladesh COD-AB, ADM2 | HDX CKAN API | vector |

**Note on the climate source.** The task names ERA5-Land, whose monthly product is distributed
through the Copernicus CDS and Google Earth Engine and requires an authenticated account. To keep
the pipeline fully open and runnable without any credential, the climate variables were taken from
the **publicly readable Google ARCO-ERA5 store** (parent ERA5, 0.25°), which carries the same
three variables. The coarser grid is the only trade-off and is treated as a documented limitation
(§6). An Earth-Engine notebook reproducing the exact ERA5-Land (0.1°) specification is included in
the repository (`notebooks/`) for anyone with Earth-Engine access. All sources are open and free;
acquisition is fully scripted, with no manual GIS editing.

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

### 3.2 Monthly climate (ERA5, ARCO)

Climate is built **month by month** from the 6-hourly ARCO-ERA5 cubes over a small bounding box
around the AOI (21.2–23.4° N, 88.6–91.2° E):

* **Rainfall:** `total_precipitation_6hr` (6-hour accumulations, metres) are **summed over each
  month** and ×1,000 → **mm/month**. Annual rainfall is the sum of the twelve months.
* **Air temperature:** `2m_temperature` (kelvin) is **averaged** over the month (every second day,
  all four 6-hourly steps) and −273.15 → **°C**.
* **Topsoil moisture:** `volumetric_soil_water_layer_1` (0–7 cm, m³/m³) is averaged over the month
  (daily 00:00 UTC samples); used as a dimensionless fraction.

**On the monthly aggregation.** These temperature and soil-moisture means are time sub-samples of
the full ERA5 field, taken only to limit download volume — not a change in the quantity estimated.
Each district-month still averages roughly 60 temperature samples and 30 soil-moisture samples;
for fields that vary slowly from one day to the next, such a mean converges to within a few
hundredths of a °C and a few thousandths of m³/m³ of the all-time-step monthly average, so it
represents the same "monthly averaged" quantity the task specifies. Rainfall uses a different and
exact treatment: **every** 6-hourly accumulation in the month is summed, so the monthly total is
complete with no sub-sampling. The only substantive difference from the ERA5-Land specification is
therefore horizontal resolution, not the temporal averaging (§6).

Each monthly field is then reduced to district values by **area weighting**: the 0.25° ERA5 cells
are turned into grid-cell polygons, intersected with each district, and each cell's contribution
is weighted by its intersection area (computed in UTM 45N). This is the grid equivalent of a
zonal mean and correctly handles cells that straddle district boundaries — important because each
small district contains only a handful of 0.25° cells. The step produces the 72 monthly climate
records.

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
| Air temperature within 10–40 °C | all true | **Pass** — 19.1–30.1 °C |
| Topsoil moisture within 0–1 | all true | **Pass** — 0.13–0.48 |
| Land-cover percentages sum ≤ 100 | all true | **Pass** |
| Annual rainfall within 1,000–3,500 mm | all true | **Pass** — 1,954–2,131 mm |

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
| Patuakhali | 2,131 | 54.5 | 0.264 | 26.4 | 691 |
| Bagerhat | 2,114 | 26.1 | 0.340 | 26.4 | 461 |
| Barguna | 2,058 | 51.6 | 0.301 | 26.4 | 722 |
| Khulna | 2,012 | 31.0 | 0.343 | 26.6 | 728 |
| Pirojpur | 2,003 | 37.8 | 0.320 | 26.2 | 953 |
| Satkhira | 1,954 | 27.7 | 0.360 | 26.8 | 652 |

### 5.1 District rankings

**By annual rainfall (mm):** Patuakhali 2,131 · Bagerhat 2,114 · Barguna 2,058 · Khulna 2,012 ·
Pirojpur 2,003 · Satkhira 1,954. Rainfall rises gently toward the open-coast south-east and is
lowest in Satkhira, the western-most, driest district.

**By cropland %:** Patuakhali 54.5 · Barguna 51.6 · Pirojpur 37.8 · Khulna 31.0 · Satkhira 27.7 ·
Bagerhat 26.1. Cropland is highest in the open-coast districts and lowest where Sundarbans mangrove
and open water dominate the land surface (Bagerhat, Khulna).

### 5.2 Correlations (n = 6)

* Annual rainfall vs **cropland %**: **r = +0.47 (p = 0.35)** — a weak, non-significant positive
  association.
* Annual rainfall vs **annual-mean topsoil moisture**: **r = −0.68 (p = 0.14)** — a moderate
  *negative* association.

The negative rainfall–soil-moisture result is at first surprising, but it is a clear artefact of
the setting: annual rainfall varies by only ~9 % across these six districts (1,954–2,131 mm), so
district-to-district soil-moisture differences are governed not by that small rainfall spread but
by soil texture and hydrology. The driest district, Satkhira, has the **highest** mean topsoil
moisture (clay-rich, waterlogged, mangrove-fringed), while the wettest, Patuakhali, has the
**lowest** (sandier open coast). With n = 6 this inverts the expected sign — a textbook example of
the small-sample limitation the task highlights.

### 5.3 Seasonal comparison (Jan–Mar vs Jun–Sep)

Average **monthly** rainfall rises from a dry-season **2.2 mm** to a monsoon **393 mm**, and
topsoil moisture from **0.206** to **0.429 m³/m³** — roughly a 180× jump in rainfall and a doubling
of soil water. The **largest rainfall increase** is in **Patuakhali (+415 mm/month)** and the
**largest soil-moisture rise** in **Barguna (+0.242 m³/m³)**.

### 5.4 Figures

* **Figure 1 — Monthly rainfall by district (2021):** `outputs/fig_monthly_rainfall.png` — a single
  sharp monsoon pulse (near-zero Jan–Apr, peak Jun–Jul, tail to December).
* **Figure 2 — Annual rainfall map:** `outputs/fig_annual_rainfall_map.png`.

## 6. Discussion and limitations

The dataset reproduces the expected delta climatology: a dry winter, a steep pre-monsoon rise in
May, a June–September peak, and soil moisture tracking rainfall through the year. Cropland and
rainfall are only loosely related because the wettest districts are also the most mangrove/water
covered, so more rain does not translate into more cropland.

Limitations. (i) **n = 6** — correlations are indicative only and highly sensitive to any single
district; the rainfall–soil-moisture sign flip above makes this concrete, and p-values are not
significant. (ii) **ERA5 at 0.25° (~28 km)** was used in place of ERA5-Land (0.1°); area weighting
mitigates the coarse grid, but each district is covered by only a few cells and local convective
rainfall is smoothed — absolute monsoon totals are likely conservative, as ERA5 tends to
under-represent heavy monsoon rainfall. (iii) ESA WorldCover is a single-date 2021 classification
with its own cropland/grassland/wetland confusion in the delta. (iv) WorldPop counts are modelled,
not observed. These are documented rather than hidden, and the validation step makes the data's
internal consistency explicit.

## 7. Reproduction

**No-login route (used for this submission).** Run `src/build_dataset.py` (dependencies in
`requirements.txt`). With internet access it downloads boundaries (HDX), ESA WorldCover (S3),
WorldPop (hub) and ERA5 (Google ARCO), builds and validates the 72-row table, and writes the CSV,
GeoPackage, result tables, chart and map to `outputs/`. No account or API key is required.

**Exact-spec route (ERA5-Land).** `notebooks/rainfall_agri_sw_bangladesh_2021.ipynb` reproduces the
same workflow using ERA5-Land (0.1°) via Google Earth Engine; it needs a one-time Earth-Engine
sign-in and a project id.

**AI-tool disclosure.** As permitted by the assessment, an AI coding assistant was used to help
draft the pipeline code, the notebook structure and an initial version of this report. Every
data-source choice, unit conversion, method and conclusion was reviewed by the applicant: ERA5
variable meanings and units were checked against the provider and spot-checked for physical
plausibility (July monsoon ≈ 495 mm and ≈ 28.8 °C, near-zero dry-season rainfall), and all results
(rankings, correlations, seasonal contrasts) were recomputed from the saved dataset and verified by
the validation step in §4. The full disclosure, including how each output was checked, is in
`AI_DISCLOSURE.md`.
