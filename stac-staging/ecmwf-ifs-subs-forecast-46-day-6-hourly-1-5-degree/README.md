# ECMWF IFS SUBS forecast, 46 day, 6 hourly, 1.5 degree

ECMWF now publishes the extended-range forecast of its Integrated Forecasting System (IFS) ensemble as SUBS. This global forecast covers the sub-seasonal range, up to 46 days ahead.

This companion to the daily archive provides surface forecasts at six-hour intervals. The temperature extremes and precipitation rates describe the preceding six hours.

ECMWF's licence delays release by at least 48 hours after initialization.

## License

CC-BY-4.0.

- [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)
- [ECMWF Terms of Use (additional terms)](https://apps.ecmwf.int/datasets/licences/general/)

## Provenance

Produced by [ECMWF](https://www.ecmwf.int/). Processed and hosted by [dynamical.org](https://dynamical.org/).
Source: [ECMWF Data Store (ECDS)](https://ecds.ecmwf.int/).

## Details

This dataset is available in the staging catalog. For the dynamical-catalog
example, set `DYNAMICAL_STAC_CATALOG_URL=https://stac-staging.dynamical.org/catalog.json`
before starting Python. The PySTAC example selects the staging catalog directly.

### Source

This archive uses ECMWF sub-seasonal forecasts retrieved from the
[ECMWF Data Store (ECDS)](https://ecds.ecmwf.int/) and held in the
[dynamical.org ECMWF IFS GRIB archive](https://source.coop/dynamical/ecmwf-ifs-grib)
on Source Cooperative.

Use the public [ECMWF User Forum](https://forum.ecmwf.int/) for questions about the
source data.

### Model updates

ECMWF publishes [changes to the forecasting system](https://confluence.ecmwf.int/display/FCST/Changes+to+the+forecasting+system).
See the validation report for changes that affect comparisons across model cycles.

### Storage

Storage for this dataset is generously provided by [Source Cooperative](https://source.coop/), a [Radiant Earth](https://radiant.earth/) initiative. Icechunk storage generously provided by [AWS Open Data](https://aws.amazon.com/opendata/).

### Chunks and shards

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. Chunks are grouped into larger **shards** (the objects actually written to storage), which keeps the object count manageable for long-archive datasets. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk | shard |
|---|---|---|
| init_time | 1 (1 day) | 1 (1 day) |
| lead_time | 93 (558 hours) | 186 (1110 hours) |
| ensemble_member | 51 | 102 |
| latitude | 32 (48°) | 128 (181.5°) |
| longitude | 30 (45°) | 120 (180°) |
| **uncompressed** | 17.4 MiB | 1.1 GiB |

### Validation report

Review the [validation report](https://dataset-validation-reports.dynamical.org/ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree/drafts/v0.1.0_2026-12-04T16-50/validation_report.html) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.

### Compression

The data values in this dataset have been rounded in their binary floating point representation to improve compression. See [Klöwer et al. 2021](https://www.nature.com/articles/s43588-021-00156-2) for more information on this approach. The exact number of rounded bits can be found in our [reformatting code](https://github.com/dynamical-org/reformatters/blob/main/src/reformatters/ecmwf/ifs_subs/forecast_46_day_6_hourly_1_5_degree/template_config.py).

## Links

- STAC collection: https://stac-staging.dynamical.org/ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree/collection.json
- Dataset documentation: https://dynamical.org/catalog/ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree/
- Draft validation report (unaccepted): https://dataset-validation-reports.dynamical.org/ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree/drafts/v0.1.0_2026-12-04T16-50/validation_report.html
