# Rainfall and Agricultural Areas of Coastal South-West Bangladesh (2021)

Assessment submission — **Task 2: Rainfall and Agricultural Areas**.
A reproducible pipeline that builds a **district-by-month** spatial dataset for six coastal
districts of south-west Bangladesh and runs the required rainfall / agriculture analysis.

**Study area:** Satkhira, Khulna, Bagerhat, Pirojpur, Barguna, Patuakhali
**Period:** January–December 2021
**Dataset shape:** 6 districts × 12 months = **72 rows**

## Why Task 2

The AOI is the coastal delta (Sundarbans belt). It is almost entirely rural: built-up land is
**0.3–1.2 %** in every district, which would make Task 1's temperature-vs-built-up correlation
degenerate across only six points. Rainfall, topsoil moisture and cropland are the dominant,
physically-linked signals here and show a sharp monsoon contrast.

## Variables and sources

| Variable | Source (via) | Resolution |
|---|---|---|
| Rainfall (mm) | ERA5-Land monthly means `total_precipitation` (Copernicus CDS) | 0.1° |
| Air temperature (°C) | ERA5-Land monthly means `2m_temperature` (Copernicus CDS) | 0.1° |
| Topsoil moisture (m³/m³) | ERA5-Land `volumetric_soil_water_layer_1` 0–7 cm (Copernicus CDS) | 0.1° |
| Cropland % / Tree % | ESA WorldCover 2021 v200, classes 40 / 10 (ESA public S3) | 10 m |
| Population density | WorldPop 2021 constrained 1 km, R2025A (direct) | 1 km |
| District boundaries | HDX COD-AB Bangladesh, ADM2 (CKAN API) | vector |

Annual land-cover and population values are repeated across the 12 months, as required.
The climate variables use **ERA5-Land monthly averaged reanalysis (0.1°)** exactly as the task
specifies, from the Copernicus CDS. A **login-free fallback** (`src/build_dataset.py`) reproduces
the same variables from the public ARCO-ERA5 store (parent ERA5, 0.25°) for anyone without a CDS
account, and an Earth-Engine notebook offers a third ERA5-Land route.

## How to run

**Exact-spec route — ERA5-Land via Copernicus CDS (reproduces this submission):**
```
pip install -r requirements.txt
# one-time: register at https://cds.climate.copernicus.eu, accept the ERA5-Land licence,
# and put your Personal Access Token in ~/.cdsapirc :
#   url: https://cds.climate.copernicus.eu/api
#   key: <your-token>
python src/build_era5land_cds.py
```
Downloads boundaries, WorldCover, WorldPop and ERA5-Land, builds + validates the 72-row table, and
writes the dataset, GeoPackage, result tables, chart and map to `outputs/`.

**Login-free fallback (ERA5 0.25°, no account):**
```
python src/build_dataset.py        # climate from public Google ARCO-ERA5; ERA5 download ~30 min
```

**Third route (ERA5-Land via Earth Engine):** open
`notebooks/rainfall_agri_sw_bangladesh_2021.ipynb` on Kaggle, enable Internet, set `GEE_PROJECT`
and run the one Earth-Engine auth cell in Section 5; everything else is auth-free.

## Key results (2021)

* **Annual rainfall rank:** Patuakhali 2,114 > Bagerhat 2,097 > Barguna 2,017 > Pirojpur 2,008 >
  Khulna 2,001 > Satkhira 1,968 mm.
* **Cropland % rank:** Patuakhali 54.5 > Barguna 51.6 > Pirojpur 37.8 > Khulna 31.0 > Satkhira
  27.7 > Bagerhat 26.1.
* **Correlations (n=6):** rainfall–cropland r = +0.36 (p = 0.49); rainfall–topsoil-moisture
  r = −0.34 (p = 0.51) — both non-significant; the negative sign is a small-sample / soil-texture
  artefact (see report).
* **Seasonal (Jan–Mar → Jun–Sep):** mean monthly rainfall 2.3 → 390 mm; topsoil moisture
  0.190 → 0.439 m³/m³. Largest rainfall rise: Patuakhali (+410 mm/month).

## Outputs

* `outputs/dataset_rainfall_agri_sw_bgd_2021.csv` — the 72-row dataset
* `outputs/aoi_districts.gpkg` — district polygons + annual-summary layer (GeoPackage)
* `outputs/annual_summary.csv`, `seasonal_change.csv`, `results_summary.json`
* `outputs/era5land_monthly_district.csv` — district monthly climate (ERA5-Land)
* `outputs/fig_monthly_rainfall.png`, `outputs/fig_annual_rainfall_map.png`

## Repository layout

```
src/build_era5land_cds.py                          exact-spec ERA5-Land (CDS) pipeline — SUBMITTED
src/build_dataset.py                               login-free fallback (ERA5 0.25°, Google ARCO)
notebooks/rainfall_agri_sw_bangladesh_2021.ipynb   third route: ERA5-Land via Earth Engine
report/report.md                                   ≤2,500-word report (final)
outputs/                                           generated dataset, tables, figures
requirements.txt · AI_DISCLOSURE.md
```

## Notes / limitations

* Only six districts (n = 6): correlations are indicative, not statistically powerful.
* ERA5-Land 0.1° (~11 km) is the specified product (used here); still coarse relative to small
  districts, so area-weighted zonal means are used and monsoon totals may be conservative.
* ESA WorldCover is a single-date 2021 classification (native 10 m used here).
