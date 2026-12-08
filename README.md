# Rainfall and Agricultural Areas of Coastal South-West Bangladesh (2021)

Assessment submission — **Task 2: Rainfall and Agricultural Areas**.
A reproducible pipeline that builds a **district-by-month** spatial dataset for six coastal
districts of south-west Bangladesh and runs the required rainfall / agriculture analysis.

**Study area:** Satkhira, Khulna, Bagerhat, Pirojpur, Barguna, Patuakhali
**Period:** January–December 2021
**Dataset shape:** 6 districts × 12 months = **72 rows**

## Why Task 2

The AOI is the coastal delta (Sundarbans belt). It is almost entirely rural: built-up land is
near-zero in every district, which would make Task 1's temperature-vs-built-up correlation
degenerate across only six points. Rainfall, topsoil moisture and cropland are the dominant,
physically-linked signals here and show a sharp monsoon contrast, giving a cleaner and more
defensible analysis.

## Variables and sources

| Variable | Source (via) | Resolution | Cadence |
|---|---|---|---|
| Rainfall (mm) | ERA5-Land Monthly Aggregated `total_precipitation_sum` (Earth Engine) | ~11 km | monthly |
| Air temperature (°C) | ERA5-Land `temperature_2m` (Earth Engine) | ~11 km | monthly |
| Topsoil moisture (m³/m³) | ERA5-Land `volumetric_soil_water_layer_1` (0–7 cm, Earth Engine) | ~11 km | monthly |
| Cropland % | ESA WorldCover 2021 v200, class 40 (ESA S3, no auth) | 10 m | annual |
| Tree cover % | ESA WorldCover 2021 v200, class 10 (ESA S3, no auth) | 10 m | annual |
| Population density | WorldPop 2021 constrained 1 km, R2025A (direct download) | 1 km | annual |
| District boundaries | HDX COD-AB Bangladesh, ADM2 (CKAN API) | vector | — |

Annual land-cover and population values are repeated across the 12 months, as required.

## How to run (Kaggle)

1. Open `notebooks/rainfall_agri_sw_bangladesh_2021.ipynb` on Kaggle.
2. **Settings → Internet → On.**
3. Run Sections 1–4 (setup, boundaries, WorldCover, WorldPop) — **no authentication needed**.
4. In Section 5, set `GEE_PROJECT` to your Earth Engine / Google Cloud project id and run the
   auth cell once (this is the only sign-in). Then run the rest.
5. Outputs are written to `outputs/`.

Only the ERA5-Land climate section (5) uses Earth Engine; everything else is auth-free. No
manual GIS editing is required — acquisition, subsetting, zonal statistics, the dataset, the
chart and the map are all scripted.

## Outputs

* `outputs/dataset_rainfall_agri_sw_bgd_2021.csv` — the 72-row dataset
* `outputs/aoi_districts.gpkg` — district polygons + annual-summary layer (GeoPackage)
* `outputs/annual_summary.csv`, `outputs/seasonal_change.csv`, `outputs/results_summary.json`
* `outputs/fig_monthly_rainfall.png` — monthly rainfall chart (six districts)
* `outputs/fig_annual_rainfall_map.png` — annual rainfall map

## Repository layout

```
notebooks/rainfall_agri_sw_bangladesh_2021.ipynb   main pipeline
report/report.md                                    2,500-word report (draft)
requirements.txt                                    dependencies
outputs/                                            generated artefacts
AI_DISCLOSURE.md                                    AI-use disclosure
```

## Notes / limitations

* Only six districts (n = 6): correlations are indicative, not statistically powerful.
* ERA5-Land's ~11 km grid is coarse relative to small districts; area-weighted means are used.
* ESA WorldCover is sampled at 100 m for tractability (sub-1-point effect on percentages).
* ERA5-Land flow bands can carry tiny negative values from GRIB packing; these are clamped to 0
  and reported by the validation step.
