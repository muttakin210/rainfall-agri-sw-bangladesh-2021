# Disclosure of AI tool use

As permitted by the assessment, an AI coding assistant was used to help draft the pipeline code,
the notebook structure and an initial version of the report. All methods, data-source choices,
units and conclusions were reviewed and are the applicant's own responsibility.

How the outputs were checked:

* **Data sources** were verified directly against the providers: the ERA5-Land band meaning and
  units (`total_precipitation_sum` = monthly total in metres) against the Earth Engine catalogue;
  the WorldPop 2021 constrained 1 km filename against the WorldPop hub directory listing; and the
  ADM2 boundary resource against the HDX CKAN API.
* **Units and ranges** were confirmed by the notebook's validation cell (rainfall ≥ 0, air
  temperature 10–40 °C, soil moisture 0–1, land-cover percentages summing to ≤ 100, annual
  rainfall within a plausible coastal-Bangladesh band).
* **Results** (rankings, correlations, seasonal contrasts) were recomputed from the saved
  `dataset_...csv` and sanity-checked against the known monsoon climatology of the region.
