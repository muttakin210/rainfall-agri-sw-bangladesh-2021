# Disclosure of AI tool use

As permitted by the assessment, an AI coding assistant was used to help draft the pipeline code,
the notebook structure and an initial version of the report. All methods, data-source choices,
units and conclusions were reviewed and are the applicant's own responsibility.

How the outputs were checked:

* **Data sources** were verified directly against the providers: ERA5-Land monthly-means variable
  meanings and units (`total_precipitation` as a mean daily accumulation in metres, converted to a
  monthly total; `2m_temperature` in kelvin; `volumetric_soil_water_layer_1` as a 0–1 fraction)
  against the Copernicus CDS catalogue, with the values spot-checked for physical plausibility
  (June monsoon ≈ 474 mm, July ≈ 419 mm and ≈ 28 °C; dry-winter months near 0 mm); the WorldPop
  2021 constrained 1 km filename against the WorldPop hub directory listing; the ESA WorldCover
  tiles against the public S3 bucket; and the ADM2 boundary resource against the HDX CKAN API. The
  submitted dataset uses ERA5-Land (0.1°) exactly as specified; a login-free ERA5 (0.25°) script
  and an Earth-Engine ERA5-Land notebook are also provided as alternatives.
* **Units and ranges** were confirmed by the notebook's validation cell (rainfall ≥ 0, air
  temperature 10–40 °C, soil moisture 0–1, land-cover percentages summing to ≤ 100, annual
  rainfall within a plausible coastal-Bangladesh band).
* **Results** (rankings, correlations, seasonal contrasts) were recomputed from the saved
  `dataset_...csv` and sanity-checked against the known monsoon climatology of the region.
