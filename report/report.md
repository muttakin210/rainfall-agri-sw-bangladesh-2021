# Rainfall and Agricultural Areas of Coastal South-West Bangladesh: a district-by-month dataset for 2021

## 1. Introduction

This report describes a spatial dataset for six coastal districts in south-west Bangladesh:
Satkhira, Khulna, Bagerhat, Pirojpur, Barguna, and Patuakhali. The dataset covers all twelve months
of 2021. The region lies in the Ganges–Brahmaputra delta, next to the Sundarbans. The land is low
and flat, most of it is farmed, and the weather follows a strong monsoon cycle.

The task gave two options. I chose Task 2, on rainfall and agricultural areas, rather than Task 1.
The main reason is that this region is almost fully rural. Built-up land is only about 0.3 to 1.2
percent in each district. A study of temperature against built-up area would have very little to
work with across only six units. Rainfall, topsoil moisture, and cropland are the strong and
related signals here, and they change a lot between the dry and wet seasons.

The main output is a simple table. It has one row for each district in each month, so 72 rows in
total. Each row holds the six required variables: rainfall, air temperature, topsoil moisture,
cropland percent, tree-cover percent, and population density. The report then gives the required
analysis. This includes district rankings, Pearson correlations, a comparison of the dry and
monsoon seasons, a monthly rainfall chart, and a map of annual rainfall.

## 2. Data sources

| Variable | Product | Access | Resolution |
|---|---|---|---|
| Rainfall (mm) | ERA5-Land monthly means, `total_precipitation` | Copernicus CDS | 0.1° (~11 km) |
| Air temperature (°C) | ERA5-Land monthly means, `2m_temperature` | Copernicus CDS | 0.1° |
| Topsoil moisture (m³/m³) | ERA5-Land monthly means, `volumetric_soil_water_layer_1` (0–7 cm) | Copernicus CDS | 0.1° |
| Cropland % / Tree % | ESA WorldCover 2021 v200 (classes 40 / 10) | ESA public S3 bucket | 10 m |
| Population density | WorldPop 2021, constrained, UN-adjusted, 1 km (R2025A) | WorldPop hub (direct) | 1 km |
| District boundaries | Bangladesh COD-AB, ADM2 | HDX CKAN API | vector |

**Climate source.** The climate variables come from ERA5-Land monthly averaged data at 0.1 degree
resolution. This is the product named in the task. I downloaded it from the Copernicus Climate Data
Store with the `cdsapi` client. A second script (`src/build_dataset.py`) builds the same three
variables from the public Google ARCO-ERA5 store, which is ERA5 at 0.25 degree. That version needs
no account and is kept as a fallback, not as the submitted source. All data used here is open and
free, and every download is done in code, with no manual editing in a GIS.

## 3. Dataset construction

### 3.1 Area of interest

I located the district boundaries through the HDX CKAN API, using the COD-AB package for Bangladesh,
instead of a fixed download link. This way the code still works if the files are updated later.
GeoPandas reads the ADM2 layer. I picked the six districts by name and merged each one into a single
polygon. The boundaries stay in geographic coordinates (EPSG:4326) for the overlay with the climate
grid. A second copy is projected to UTM zone 45N (EPSG:32645) to measure each district's area in
square kilometres. This area is used for population density and as a check. District areas go from
1,266 km² in Pirojpur to 3,636 km² in Khulna.

### 3.2 Monthly climate (ERA5-Land, CDS)

The climate data uses the ERA5-Land monthly averaged product for 2021. I requested a small box
around the study area (21.2–23.4° N, 88.6–91.2° E) as one NetCDF file. The product is already a
monthly mean, so each month has one value in each grid cell. There is no need to average over time
by hand.

* **Rainfall.** In this product, `total_precipitation` is the mean daily rainfall in metres. I
  multiply it by the number of days in the month, and by 1,000, to get millimetres per month. Annual
  rainfall is the sum of the twelve months.
* **Air temperature.** `2m_temperature` is a monthly mean in kelvin. I subtract 273.15 to get
  degrees Celsius.
* **Topsoil moisture.** `volumetric_soil_water_layer_1` (0–7 cm) is a monthly mean. I use it as it
  is, as a fraction between 0 and 1.

Each monthly grid is then turned into district values by area weighting. I convert the 0.1 degree
cells into small squares, cut them against each district, and weight each cell by the area it shares
with that district. ERA5-Land covers land only, so cells over the sea and large rivers are empty. I
drop these empty cells and take the average over the land cells that fall inside each district. This
is a weighted zonal mean. It handles cells that sit on a district border, and it gives the 72
monthly climate values.

### 3.3 Land cover (ESA WorldCover 2021, 10 m)

Cropland and tree cover come from the ESA WorldCover map for 2021, at 10 metre resolution, read
straight from ESA's public S3 bucket. The study area falls in two tiles (N21E087 and N21E090). For
each district I count the class pixels across both tiles and turn them into percentages of the
classified pixels. Cropland is class 40 and tree cover is class 10. I also keep built-up (class 50)
and mangrove (class 95) for context. Mangrove matters here because it covers much of the Sundarbans
edge (40.7 percent in Bagerhat, 39.3 percent in Khulna, 30.1 percent in Satkhira). Without it, that
land would look like missing tree cover. No resampling is used, so the map stays at 10 metres.
Land-cover values are yearly and repeat across the twelve months.

### 3.4 Population density (WorldPop 2021)

Population comes from the WorldPop 2021 constrained, UN-adjusted, 1 km count grid (release R2025A,
`bgd_pop_2021_CN_1km_R2025A_UA_v1.tif`). I download it from the WorldPop hub and sum it inside each
district with `rasterstats` zonal statistics, respecting the nodata value. Population density is the
total population divided by the district area in square kilometres (UTM 45N). This is a yearly value
and repeats across the months.

### 3.5 Assembly, units, and missing data

The monthly climate table is joined to the yearly land-cover and population tables by district. This
gives the final table of 72 rows, with these fields: district, year, month, month name, rainfall,
air temperature, topsoil moisture, cropland percent, tree percent, built-up percent, mangrove
percent, population, population density, and area. A few points on method:

* **Aggregation.** Area-weighted means for the climate fields, class shares for land cover, and sums
  for population. Each choice matches what the variable means.
* **Units.** Metres to millimetres for rainfall, and kelvin to Celsius for temperature. Soil
  moisture and the percentages are already unitless.
* **Missing data.** Any negative rainfall from rounding is set to zero and counted. No district-month
  is missing, so no gap filling is needed.

The table is saved as `dataset_rainfall_agri_sw_bgd_2021.csv`.

## 4. Validation checks and outcomes

I run a set of checks and record the result of each one.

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

Two more checks also passed. Monsoon rainfall (June to September, about 380 to 420 mm per month) is
far higher than dry-season rainfall (January to March, about 1 to 3 mm per month) in every district.
District areas also match the published BBS sizes, within rounding.

## 5. Results

The table below reduces the 72-row dataset to one row per district. The rankings, correlations, and
seasonal figures that follow are all taken from it and from the monthly table.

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

By annual rainfall (mm): Patuakhali 2,114, Bagerhat 2,097, Barguna 2,017, Pirojpur 2,008, Khulna
2,001, Satkhira 1,968. Rainfall is a little higher towards the open coast in the south-east, and
lowest in Satkhira, the driest district in the west. The four middle districts are very close
together, from 2,001 to 2,017 mm.

By cropland percent: Patuakhali 54.5, Barguna 51.6, Pirojpur 37.8, Khulna 31.0, Satkhira 27.7,
Bagerhat 26.1. Cropland is highest in the open-coast districts. It is lowest where mangrove and open
water take up much of the land, as in Bagerhat and Khulna.

### 5.2 Correlations (n = 6)

* Annual rainfall and cropland percent: r = +0.36 (p = 0.49). This is a weak positive link, and it
  is not significant.
* Annual rainfall and annual mean topsoil moisture: r = −0.34 (p = 0.51). This is a weak negative
  link, and it is also not significant.

With only six districts, neither result is significant. The negative sign for soil moisture still
deserves a short note. Annual rainfall changes by only about 7 percent across the six districts
(1,968 to 2,114 mm). So the small differences in soil moisture depend more on soil type and drainage
than on rainfall. The two driest districts, Satkhira and Khulna, have some of the highest topsoil
moisture, because their soils are clay-rich and often waterlogged near the mangrove belt. The
wettest district, Patuakhali, and also Pirojpur have the lowest, because their soils are sandier and
drain better. With so few districts, this is enough to flip the sign one might expect. It is a clear
example of the small-sample limit that the task points out.

### 5.3 Seasonal comparison (Jan–Mar vs Jun–Sep)

Average monthly rainfall rises from 2.3 mm in the dry season to 390 mm in the monsoon. Topsoil
moisture rises from 0.190 to 0.439 m³/m³. So rainfall grows by about 170 times, and soil water more
than doubles. The largest rainfall rise is in Patuakhali (+410 mm per month). The largest
soil-moisture rise is in Barguna (+0.270 m³/m³).

### 5.4 Figures

* **Figure 1 — Monthly rainfall by district (2021):** `fig_monthly_rainfall.png`. It shows one clear
  monsoon peak: near zero from January to March, a rise in May, the highest values in June and July,
  and a wet tail into December.
* **Figure 2 — Annual rainfall map:** `fig_annual_rainfall_map.png`.

## 6. Discussion and limitations

The dataset shows the climate pattern we expect in the delta. The winter is dry, rainfall rises in
May, the peak runs from June to September, and soil moisture follows rainfall through the year.
Cropland and rainfall are only loosely linked, because the wettest districts also have the most
mangrove and water. So more rain does not mean more cropland here.

There are some limits. First, with only six districts, the correlations are a guide, not a strong
result. They can change with a single district, as the soil-moisture sign shows, and the p-values
are not significant. Second, ERA5-Land at 0.1 degree (about 11 km) is the product the task asks for,
but it is still a model. Each small district is covered by only a few dozen land cells, and both
ERA5 and ERA5-Land tend to under-count the heaviest monsoon rain, so the monsoon totals may be a
little low. Third, ESA WorldCover is a single map for 2021, and it can confuse cropland, grassland,
and wetland in the delta. Fourth, WorldPop numbers are modelled, not counted on the ground. I have
stated these limits rather than hide them, and the validation step shows that the data is consistent
within itself.

## 7. Reproduction

**Exact-spec route (used for this submission).** Run `src/build_era5land_cds.py` (requirements are in
`requirements.txt`). It downloads the boundaries (HDX), ESA WorldCover (S3), WorldPop (hub), and
ERA5-Land monthly data (Copernicus CDS). Then it builds and checks the 72-row table and writes the
CSV, GeoPackage, result tables, chart, and map to `outputs/`. It needs a free CDS account: register,
accept the ERA5-Land licence once, and put your token in `~/.cdsapirc`. After that the script runs
on its own.

**Login-free fallback.** `src/build_dataset.py` runs the same steps, but takes the climate from the
public Google ARCO-ERA5 store (ERA5 at 0.25 degree). It needs no account. It is a lower-resolution
option, not the submitted source. A third route, the notebook
`notebooks/rainfall_agri_sw_bangladesh_2021.ipynb`, builds ERA5-Land through Google Earth Engine for
anyone who prefers that.

**AI-tool disclosure.** I used an AI coding assistant to help write the pipeline code, set up the
notebook, and draft an early version of this report. I reviewed every data source, unit, method, and
conclusion myself. I checked the ERA5-Land variables and units against the provider, and tested a few
values for sense (June rainfall about 474 mm, July about 419 mm and about 28 °C, and near-zero rain
in the dry months). I also recomputed all results from the saved dataset, and the checks in Section 4
confirm them. The full disclosure, with how I checked each output, is in `AI_DISCLOSURE.md`.
