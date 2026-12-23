# NOAA MRMS CONUS analysis, 2-minute, 0.01 degree, virtual

The NOAA Multi-Radar/Multi-Sensor System (MRMS) integrates data from multiple radars and radar networks, surface observations, numerical weather prediction (NWP) models, and climatology to generate seamless, high spatio-temporal resolution mosaics at low latency focused on hail, wind, tornado, quantitative precipitation estimations, convection, icing, and turbulence.

This dataset provides two-minute radar analyses over the contiguous United States on the native 0.01-degree grid, including reflectivity, precipitation, and hail products. The [0.005° dataset](https://dynamical.org/catalog/noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual/) provides azimuthal shear and rotation tracks at higher resolution.

Note: `dynamical-catalog>=1.0.1` and `gribberish>=1.8.4` (or `zarr>=3.2 icechunk>=2.0 gribberish>=1.8.4`) are required.

## License

[CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)

## Provenance

Produced by [NOAA NWS NCEP](https://www.weather.gov/ncep/). Processed and hosted by [dynamical.org](https://dynamical.org/).
Source: [NOAA MRMS on NOAA Open Data Dissemination](https://registry.opendata.aws/noaa-mrms-pds/).

## Details

### Construction

NOAA issues the MRMS products used here about every two minutes, on a schedule that differs by product. This dataset places every variable on a single `time` dimension with a step every two minutes. Each source file is assigned to the step nearest its observation time, at most one minute away. In rare cases where two files fall on the same step, only one is used. A step with no source file is NaN.

Each variable has a `<variable>_precise_time` coordinate holding the exact observation time of that variable's data at each step. For the reflectivity, echo top, hail and vertically integrated variables it is typically about 40 seconds after `time`, and for `base_reflectivity` about 7 seconds after. For the other variables, including precipitation, FLASH, seamless hybrid scan reflectivity and the 30- and 60-minute hail maxima, it equals `time` exactly.

### Source

The virtual dataset references the original radar files in the
[NOAA MRMS archive on AWS Open Data](https://registry.opendata.aws/noaa-mrms-pds/), provided by
[NOAA Open Data Dissemination (NODD)](https://www.noaa.gov/information-technology/open-data-dissemination).

### Storage

Storage for this dataset is generously provided by [AWS Open Data](https://aws.amazon.com/opendata/).

### Chunks

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk |
|---|---|
| time | 1 (2 minutes) |
| latitude | 3500 (35°) |
| longitude | 7000 (70°) |
| **uncompressed** | 93.5 MiB |

### Validation report

Review the [validation report](https://dynamical.org/catalog/noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual/validation/) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.

## Links

- STAC collection: https://stac-staging.dynamical.org/noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual/collection.json
- Dataset documentation: https://dynamical.org/catalog/noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual/
- Validation report: https://dynamical.org/catalog/noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual/validation/
