# Disclosure of AI tool use

As permitted by the assessment, an AI coding assistant was used to help draft the pipeline code,
the notebook structure and an initial version of the report. All methods, data-source choices,
units and conclusions were reviewed and are the applicant's own responsibility.

How the outputs were checked:

* **Data sources** were verified directly against the providers: ERA5 variable meanings and units
  (`total_precipitation_6hr` in metres summed to monthly totals; `2m_temperature` in kelvin;
  `volumetric_soil_water_layer_1` as a 0–1 fraction) against the Google ARCO-ERA5 store, with the
  values spot-checked for physical plausibility (July monsoon ≈ 495 mm, 28.8 °C; dry-winter months
  near 0 mm); the WorldPop 2021 constrained 1 km filename against the WorldPop hub directory
  listing; the ESA WorldCover tiles against the public S3 bucket; and the ADM2 boundary resource
  against the HDX CKAN API. The climate source was switched from ERA5-Land to parent ERA5 only to
  avoid a login; this is disclosed in the report and an ERA5-Land notebook is provided.
* **Units and ranges** were confirmed by the notebook's validation cell (rainfall ≥ 0, air
  temperature 10–40 °C, soil moisture 0–1, land-cover percentages summing to ≤ 100, annual
  rainfall within a plausible coastal-Bangladesh band).
* **Results** (rankings, correlations, seasonal contrasts) were recomputed from the saved
  `dataset_...csv` and sanity-checked against the known monsoon climatology of the region.
