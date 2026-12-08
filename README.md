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
| Rainfall (mm) | ERA5 `total_precipitation_6hr` (Google ARCO-ERA5, public, no key) | 0.25° |
| Air temperature (°C) | ERA5 `2m_temperature` (Google ARCO-ERA5) | 0.25° |
| Topsoil moisture (m³/m³) | ERA5 `volumetric_soil_water_layer_1` 0–7 cm (Google ARCO-ERA5) | 0.25° |
| Cropland % / Tree % | ESA WorldCover 2021 v200, classes 40 / 10 (ESA public S3) | 10 m |
| Population density | WorldPop 2021 constrained 1 km, R2025A (direct) | 1 km |
| District boundaries | HDX COD-AB Bangladesh, ADM2 (CKAN API) | vector |

Annual land-cover and population values are repeated across the 12 months, as required.
The task names **ERA5-Land**; its monthly product needs an authenticated account (CDS / Earth
Engine), so the climate variables here use the **public ARCO-ERA5** store (parent ERA5, 0.25°) to
keep the whole pipeline login-free. The coarser grid is the only trade-off (documented in the
report). An exact-spec ERA5-Land (0.1°) notebook is also included.

## How to run

**No-login route (reproduces this submission):**
```
pip install -r requirements.txt
python src/build_dataset.py        # needs internet; ERA5 download ~30 min
```
Downloads boundaries, WorldCover, WorldPop and ERA5, builds + validates the 72-row table, and
writes the dataset, GeoPackage, result tables, chart and map to `outputs/`. No account or key.

**Exact-spec route (ERA5-Land via Earth Engine):** open
`notebooks/rainfall_agri_sw_bangladesh_2021.ipynb` on Kaggle, enable Internet, set `GEE_PROJECT`
and run the one Earth-Engine auth cell in Section 5; everything else is auth-free.

## Key results (2021)

* **Annual rainfall rank:** Patuakhali 2,131 > Bagerhat 2,114 > Barguna 2,058 > Khulna 2,012 >
  Pirojpur 2,003 > Satkhira 1,954 mm.
* **Cropland % rank:** Patuakhali 54.5 > Barguna 51.6 > Pirojpur 37.8 > Khulna 31.0 > Satkhira
  27.7 > Bagerhat 26.1.
* **Correlations (n=6):** rainfall–cropland r = +0.47 (p = 0.35); rainfall–topsoil-moisture
  r = −0.68 (p = 0.14) — the negative sign is a small-sample / soil-texture artefact (see report).
* **Seasonal (Jan–Mar → Jun–Sep):** mean monthly rainfall 2.2 → 393 mm; topsoil moisture
  0.206 → 0.429 m³/m³. Largest rainfall rise: Patuakhali (+415 mm/month).

## Outputs

* `outputs/dataset_rainfall_agri_sw_bgd_2021.csv` — the 72-row dataset
* `outputs/aoi_districts.gpkg` — district polygons + annual-summary layer (GeoPackage)
* `outputs/annual_summary.csv`, `seasonal_change.csv`, `results_summary.json`
* `outputs/fig_monthly_rainfall.png`, `outputs/fig_annual_rainfall_map.png`

## Repository layout

```
src/build_dataset.py                               no-login pipeline (used for submission)
notebooks/rainfall_agri_sw_bangladesh_2021.ipynb   exact-spec ERA5-Land (Earth Engine) pipeline
report/report.md                                   ≤2,500-word report (final)
outputs/                                           generated dataset, tables, figures
requirements.txt · AI_DISCLOSURE.md
```

## Notes / limitations

* Only six districts (n = 6): correlations are indicative, not statistically powerful.
* ERA5 0.25° (~28 km) is coarse relative to small districts; area-weighted zonal means are used,
  and monsoon totals are likely conservative. ERA5-Land (0.1°) notebook included for the exact spec.
* ESA WorldCover is a single-date 2021 classification (native 10 m used here).
