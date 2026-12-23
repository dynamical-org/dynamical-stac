# NOAA MRMS CONUS analysis, 2-minute, 0.005 degree, virtual

The NOAA Multi-Radar/Multi-Sensor System (MRMS) integrates data from multiple radars and radar networks, surface observations, numerical weather prediction (NWP) models, and climatology to generate seamless, high spatio-temporal resolution mosaics at low latency focused on hail, wind, tornado, quantitative precipitation estimations, convection, icing, and turbulence.

This dataset provides instantaneous azimuthal shear and trailing rotation tracks over the contiguous United States on the native 0.005-degree grid at two-minute intervals. The [hourly MRMS dataset](https://dynamical.org/catalog/noaa-mrms-conus-analysis-hourly/) focuses on precipitation analyses.

Note: `dynamical-catalog>=1.0.1` and `gribberish>=1.8.4` (or `zarr>=3.2 icechunk>=2.0 gribberish>=1.8.4`) are required.

## License

[CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)

## Provenance

Produced by [NOAA NWS NCEP](https://www.weather.gov/ncep/). Processed and hosted by [dynamical.org](https://dynamical.org/).
Source: [NOAA MRMS on NOAA Open Data Dissemination](https://registry.opendata.aws/noaa-mrms-pds/).

## Details

### Source

The virtual dataset references the original radar files in the
[NOAA MRMS archive](https://registry.opendata.aws/noaa-mrms-pds/), provided by
[NOAA Open Data Dissemination (NODD)](https://www.noaa.gov/information-technology/open-data-dissemination).
Reading a time step retrieves the corresponding data directly from that archive.

### Storage

Storage for this dataset is generously provided by [AWS Open Data](https://aws.amazon.com/opendata/).

### Chunks

Each chunk is one full map of 98 million grid cells for a single variable and
time step.

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk |
|---|---|
| time | 1 (2 minutes) |
| latitude | 7000 (35°) |
| longitude | 14000 (70°) |
| **uncompressed** | 373.8 MiB |

### Validation report

Review the [validation report](https://dataset-validation-reports.dynamical.org/noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual/latest/validation_report.html) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.

## Links

- STAC collection: https://stac-staging.dynamical.org/noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual/collection.json
- Dataset documentation: https://dynamical.org/catalog/noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual/
- Validation report: https://dataset-validation-reports.dynamical.org/noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual/latest/validation_report.html
