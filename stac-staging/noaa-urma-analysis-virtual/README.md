# NOAA URMA analysis, virtual

This analysis dataset provides near-surface weather fields on spatial dimensions `x` and `y`, with new analyses appended along the `time` dimension as they become available. This virtual dataset references NOAA's GRIB files and is optimized for spatial (map) access.

The Unrestricted Mesoscale Analysis (URMA) is NOAA's analysis of near-surface weather conditions incorporating observations that arrive too late for RTMA. NOAA runs URMA about six hours after analysis time, allowing it to provide a more complete historical analysis than the faster RTMA and RTMA-RU products. URMA serves as the National Weather Service's analysis of record for forecast verification.

## License

CC-BY-4.0. NOAA NWS NCEP URMA data processed by dynamical.org from NOAA Open Data Dissemination archives.

- [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)

## Provenance

Produced by [NOAA NWS NCEP](https://www.weather.gov/ncep/). Processed and hosted by [dynamical.org](https://dynamical.org/).
Source: [NOAA URMA on NOAA Open Data Dissemination](https://registry.opendata.aws/noaa-rtma/).

## Details

### Source

Source files are provided by [NOAA Open Data Dissemination](https://www.noaa.gov/information-technology/open-data-dissemination)
in the public [NOAA URMA archive](https://registry.opendata.aws/noaa-rtma/).

### Data availability

Significant wave height is available from 2018-12-03 12:00 UTC. Earlier fields
are excluded because they use zero for both land and calm water.
Great Lakes wave values are available from 2020-07-27 12:00 UTC.

### Storage

Storage for this dataset is generously provided by [AWS Open Data](https://aws.amazon.com/opendata/).

### Chunks

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk |
|---|---|
| time | 1 (1 hour) |
| y | 1597 (4055.91 km) |
| x | 2345 (5955.6 km) |
| **uncompressed** | 28.6 MiB |

### Validation report

Review the [validation report](https://dynamical.org/catalog/noaa-urma-analysis-virtual/validation/) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.

## Links

- STAC collection: https://stac-staging.dynamical.org/noaa-urma-analysis-virtual/collection.json
- Dataset documentation: https://dynamical.org/catalog/noaa-urma-analysis-virtual/
- Validation report: https://dynamical.org/catalog/noaa-urma-analysis-virtual/validation/
