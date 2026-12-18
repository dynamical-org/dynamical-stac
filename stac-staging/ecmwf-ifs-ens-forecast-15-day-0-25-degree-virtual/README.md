# ECMWF IFS ENS forecast, 15 day, 0.25 degree, virtual

The Integrated Forecasting System (IFS) is a global forecast model developed by ECMWF. ENS is an ensemble configuration of IFS: 51 ensemble members in the medium range and 101 in the sub-seasonal (extended) range. IFS consists of a numerical model of the Earth system, which includes an atmospheric model at its heart, coupled with models of other Earth system components such as the ocean. The data assimilation system combines the latest weather observations with a recent forecast to obtain the best possible estimate of the current state of the Earth system.

This dataset is an archive of past and present ECMWF IFS ENS forecasts at 0.25 degree resolution, optimized for spatial (map) access patterns. Forecasts are identified by an initialization time (`init_time`) denoting the start time of the model run as well as by the `ensemble_member`, and step forward along the `lead_time` dimension out to 15 days.

Use this dataset for the full 15-day forecasts initialized at 00 and 12 UTC. For all four daily runs, use [ecmwf-ifs-ens-forecast-6-day-0-25-degree-virtual](https://dynamical.org/catalog/ecmwf-ifs-ens-forecast-6-day-0-25-degree-virtual/), which includes the first 6 days of the 00 and 12 UTC runs and the full 6-day forecasts initialized at 06 and 18 UTC.

Variables on pressure levels live in the `pressure_level` group.

Note: `dynamical-catalog>=1.0.0` (or `zarr>=3.2 icechunk>=2.0 gribberish>=1.7`) is required.

## License

CC-BY-4.0.

- [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)
- [ECMWF Terms of Use (additional terms)](https://apps.ecmwf.int/datasets/licences/general/)

## Provenance

Produced by [ECMWF](https://www.ecmwf.int/). Processed and hosted by [dynamical.org](https://dynamical.org/).
Source: [ECMWF Open Data](https://www.ecmwf.int/en/forecasts/datasets/open-data).

## Details

### Source

The source grib files this archive references are provided by [ECMWF Open Data](https://www.ecmwf.int/en/forecasts/datasets/open-data). Data is read directly from ECMWF's copy on Google Cloud (`gs://ecmwf-open-data`) and AWS Open Data (`s3://ecmwf-forecasts`).

ECMWF does not provide user support for the free & open datasets. Users should refer to the public [User Forum](https://forum.ecmwf.int/) for any questions related to the source material.

### Data availability

Some variables and pressure levels cover only part of the archive, matching when ECMWF open data started or stopped publishing them, and are filled with NaNs outside that range. The [validation report](https://dynamical.org/catalog/ecmwf-ifs-ens-forecast-15-day-0-25-degree-virtual/validation/) lists the dates.

### Model updates

IFS is updated regularly. Find details of recent and upcoming
[changes to the forecasting system](https://confluence.ecmwf.int/display/FCST/Changes+to+the+forecasting+system)
on the ECMWF website.

### Storage

Storage for this dataset is generously provided by [AWS Open Data](https://aws.amazon.com/opendata/).

### Chunks

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk |
|---|---|
| init_time | 1 (12 hours) |
| lead_time | 1 (~3 hours) |
| ensemble_member | 1 |
| latitude | 721 (180.25°) |
| longitude | 1440 (360°) |
| **uncompressed** | 7.9 MiB |

### Validation report

Review the [validation report](https://dynamical.org/catalog/ecmwf-ifs-ens-forecast-15-day-0-25-degree-virtual/validation/) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.

## Links

- STAC collection: https://stac-staging.dynamical.org/ecmwf-ifs-ens-forecast-15-day-0-25-degree-virtual/collection.json
- Dataset documentation: https://dynamical.org/catalog/ecmwf-ifs-ens-forecast-15-day-0-25-degree-virtual/
- Validation report: https://dynamical.org/catalog/ecmwf-ifs-ens-forecast-15-day-0-25-degree-virtual/validation/
