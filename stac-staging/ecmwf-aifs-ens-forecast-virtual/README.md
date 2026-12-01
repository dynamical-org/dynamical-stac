# ECMWF AIFS ENS forecast, virtual

This dataset is an archive of past and present ECMWF AIFS ENS forecasts, optimized for spatial (map) access patterns. Forecasts are identified by an initialization time (`init_time`) denoting the start time of the model run as well as by the `ensemble_member`, and step forward along the `lead_time` dimension out to 15 days. A new forecast is initialized every 6 hours.

Variables on pressure levels live in the `pressure_level` group.

Note: `dynamical-catalog>=1.0.0` (or `zarr>=3.2 icechunk>=2.0 gribberish>=1.7`) is required.

The Artificial Intelligence Forecasting System (AIFS) is a data driven forecast model developed by the European Centre for Medium-Range Weather Forecasts (ECMWF). AIFS ENS is the ensemble configuration of AIFS, containing 51 ensemble members. AIFS is trained on ECMWF's ERA5 re-analysis and ECMWF's operational numerical weather prediction (NWP) analyses.

## License

CC-BY-4.0. ECMWF AIFS ENS forecast data processed by dynamical.org from ECMWF Open Data.

- [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)
- [ECMWF Terms of Use (additional terms)](https://apps.ecmwf.int/datasets/licences/general/)

## Provenance

Produced by [ECMWF](https://www.ecmwf.int/). Processed and hosted by [dynamical.org](https://dynamical.org/).
Source: [ECMWF Open Data](https://www.ecmwf.int/en/forecasts/datasets/open-data).

## Details

### Source

The source grib files this archive references are provided by [ECMWF Open Data](https://www.ecmwf.int/en/forecasts/datasets/open-data). Data is read directly from ECMWF's copy on Google Cloud (`gs://ecmwf-open-data`).

ECMWF does not provide user support for the free & open datasets. Users should refer to the public [User Forum](https://forum.ecmwf.int/) for any questions related to the source material.

### Data availability

Some variables and pressure levels start partway through the archive, when ECMWF open data started publishing them, and are filled with NaNs before then. The [validation report](https://dynamical.org/catalog/ecmwf-aifs-ens-forecast-virtual/validation/) lists the dates.

### Model updates

AIFS ENS is updated annually. Find details of recent and upcoming
[changes to the forecasting system](https://confluence.ecmwf.int/display/FCST/Changes+to+the+forecasting+system)
on the ECMWF website.

### Storage

Storage for this dataset is generously provided by [AWS Open Data](https://aws.amazon.com/opendata/).

### Chunks

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk |
|---|---|
| init_time | 1 (6 hours) |
| lead_time | 1 (6 hours) |
| ensemble_member | 1 |
| latitude | 721 (180.25°) |
| longitude | 1440 (360°) |
| **uncompressed** | 7.9 MiB |

### Validation report

Review the [validation report](https://dynamical.org/catalog/ecmwf-aifs-ens-forecast-virtual/validation/) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.

## Links

- STAC collection: https://stac-staging.dynamical.org/ecmwf-aifs-ens-forecast-virtual/collection.json
- Dataset documentation: https://dynamical.org/catalog/ecmwf-aifs-ens-forecast-virtual/
- Validation report: https://dynamical.org/catalog/ecmwf-aifs-ens-forecast-virtual/validation/
