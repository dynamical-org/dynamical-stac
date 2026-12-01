# NOAA RTMA-RU analysis, virtual

This analysis dataset provides near-surface weather fields on spatial dimensions `x` and `y`, with new analyses appended along the `time` dimension as they become available. This virtual dataset references NOAA's GRIB files and is optimized for spatial (map) access.

The Real-Time Mesoscale Analysis (RTMA) is NOAA's analysis of near-surface weather conditions, combining observations with a model background. NOAA publishes hourly RTMA analyses about an hour after analysis time. Its Rapid Update variant, RTMA-RU, produces analyses every 15 minutes with about 15 minutes of latency. Their sibling, URMA, incorporates later-arriving observations for a more complete historical analysis.

## License

CC-BY-4.0. NOAA NWS NCEP RTMA data processed by dynamical.org from NOAA Open Data Dissemination archives.

- [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)

## Provenance

Produced by [NOAA NWS NCEP](https://www.weather.gov/ncep/). Processed and hosted by [dynamical.org](https://dynamical.org/).
Source: [NOAA RTMA on NOAA Open Data Dissemination](https://registry.opendata.aws/noaa-rtma/).

## Details

### Source

Source files are provided by [NOAA Open Data Dissemination](https://www.noaa.gov/information-technology/open-data-dissemination)
in the public [NOAA RTMA archive](https://registry.opendata.aws/noaa-rtma/).

### Data availability

Total cloud cover is available from 2020-07-28 00:00 UTC. Earlier positions are missing.

### Storage

Storage for this dataset is generously provided by [AWS Open Data](https://aws.amazon.com/opendata/).

### Chunks

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk |
|---|---|
| time | 1 (15 minutes) |
| y | 1597 (4055.91 km) |
| x | 2345 (5955.6 km) |
| **uncompressed** | 28.6 MiB |

### Validation report

Review the [validation report](https://dynamical.org/catalog/noaa-rtma-ru-analysis-virtual/validation/) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.

## Links

- STAC collection: https://stac-staging.dynamical.org/noaa-rtma-ru-analysis-virtual/collection.json
- Dataset documentation: https://dynamical.org/catalog/noaa-rtma-ru-analysis-virtual/
- Validation report: https://dynamical.org/catalog/noaa-rtma-ru-analysis-virtual/validation/
