# Google WeatherNext 2 forecast, operational, virtual

WeatherNext 2 is Google's second-generation, global, medium-range, probabilistic weather forecasting model.

This data product is an archive of past and present Google WeatherNext 2 forecasts from 2025 onward, optimized for spatial (map) access patterns. Forecasts are identified by an initialization time (`init_time`) denoting the start time of the model run as well as by the `ensemble_member`, and step forward along the `lead_time` dimension. A new forecast is initialized every 6 hours.

Variables on pressure levels live in the `pressure_level` group. The spatial dimensions `y` and `x` hold latitude and 0-360 degree longitude.

## License

other.

- [GDM Real-Time Weather Forecasting Experimental Data Terms of Use for Real-Time Data & Forecasts](https://storage.googleapis.com/weathernext-public/terms-of-use.pdf)
- [CC BY 4.0 for Historical Data](https://creativecommons.org/licenses/by/4.0/)

Google WeatherNext 2 forecast data processed by dynamical.org from Google's WeatherNext 2 experimental data. Copyright 2024-6 Google LLC. © 2024-6 Google LLC, whose machine learning models were used to create the experimental data made available under the following licence terms https://storage.googleapis.com/weathernext-public/terms-of-use.pdf. This data is intended for experimental modelling only and is not intended, validated, or approved for real world use.

## Provenance

Produced by [Google DeepMind](https://deepmind.google/). Processed and hosted by [dynamical.org](https://dynamical.org/).
Source: [WeatherNext 2 experimental forecast dataset](https://developers.google.com/earth-engine/datasets/catalog/projects_gcp-public-data-weathernext_assets_weathernext_2_0_0).

## Details

### Source

This data product is built from Google's [WeatherNext 2 experimental forecast dataset](https://developers.google.com/earth-engine/datasets/catalog/projects_gcp-public-data-weathernext_assets_weathernext_2_0_0). WeatherNext 2 is a global, medium-range ensemble forecast produced by an operational version of Google DeepMind's Functional Generative Network (FGN) weather model. The [Acknowledgements](https://developers.google.com/earth-engine/datasets/catalog/projects_gcp-public-data-weathernext_assets_weathernext_2_0_0#description) on Google's dataset page list third-party materials whose terms may also apply.

**Modifications.** dynamical.org restructures the source into an Icechunk virtual data product with dynamical.org's variable and dimension names, and converts units as the data is read: temperatures from kelvin to degrees Celsius, geopotential to geopotential height (divided by standard gravity), and total precipitation from metres of water to kg m⁻². Values are otherwise the unchanged model output.

### Data availability

This data product starts with the 2025-01-01T00 UTC initialization and is updated four times a day. Forecasts include steps whose valid time is in the future. Recent initializations may be incomplete while source files arrive or await a subsequent update; unpublished steps read as NaN.

Forecasts initialized from 2022 through 2024 are in the [historical WeatherNext 2 data product](https://dynamical.org/catalog/google-weathernext2-forecast-historical-virtual/). It has the same variables, dimensions and coordinates, so the two can be concatenated along `init_time`.

### Chunks

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk |
|---|---|
| init_time | 1 (6 hours) |
| ensemble_member | 1 |
| lead_time | 1 (6 hours) |
| y | 721 (180.25°) |
| x | 1440 (360°) |
| **uncompressed** | 4.0 MiB |

### Validation report

Review the [validation report](https://dynamical.org/catalog/google-weathernext2-forecast-operational-virtual/validation/) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.

## Links

- STAC collection: https://stac-staging.dynamical.org/google-weathernext2-forecast-operational-virtual/collection.json
- Dataset documentation: https://dynamical.org/catalog/google-weathernext2-forecast-operational-virtual/
- Validation report: https://dynamical.org/catalog/google-weathernext2-forecast-operational-virtual/validation/
