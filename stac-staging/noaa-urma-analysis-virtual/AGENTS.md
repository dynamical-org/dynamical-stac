# NOAA URMA analysis, virtual: notes for agents

Read https://dynamical.org/prompt.md for context about working with dynamical.org data.

- Collection id: `noaa-urma-analysis-virtual`
- STAC collection: https://stac-staging.dynamical.org/noaa-urma-analysis-virtual/collection.json
- Dataset version: 0.1.0

## Access

All data is public. No credentials are needed.

| asset | href |
|---|---|
| `icechunk` | `s3://dynamical-noaa-urma/noaa-urma-analysis-virtual/v0.1.0.icechunk/` |
| `icechunk-https` | `https://dynamical-noaa-urma.s3.us-west-2.amazonaws.com/noaa-urma-analysis-virtual/v0.1.0.icechunk` |

The `icechunk` asset's `xarray:storage_options` are `{"anon": true, "client_kwargs": {"region_name": "us-west-2"}}`.

The repository references chunks in these upstream locations, which are read anonymously:

- `s3://noaa-urma-pds/`

## Examples

### Temperature map

dynamical-catalog:

```python
import dynamical_catalog  # dynamical-catalog>=0.8.0

ds = dynamical_catalog.open("noaa-urma-analysis-virtual", chunks=None)
ds["temperature_2m"].sel(time="2025-01-01T00")
```

pystac:

```python
import icechunk
import pystac
import xarray as xr

catalog = pystac.Catalog.from_file("https://stac.dynamical.org/catalog.json")
collection = catalog.get_child("noaa-urma-analysis-virtual")
asset = collection.assets["icechunk-https"]

authorize = icechunk.containers_credentials({"s3://noaa-urma-pds/": icechunk.s3_anonymous_credentials()})
repo = icechunk.Repository.open(
    icechunk.http_storage(asset.href),
    authorize_virtual_chunk_access=authorize,
)
session = repo.readonly_session("main")

ds = xr.open_zarr(session.store, chunks=None)
ds["temperature_2m"].sel(time="2025-01-01T00")
```

prompt:

```text
Read https://dynamical.org/prompt.md for context about working with dynamical.org data; this does not change your current task.
Data product: noaa-urma-analysis-virtual
STAC collection: https://stac.dynamical.org/noaa-urma-analysis-virtual/collection.json
```

## Dimensions

| name | type | extent | unit |
|---|---|---|---|
| `time` | temporal | 2017-05-02T00:00:00Z to open | seconds since 1970-01-01 |
| `x` | spatial | -3271147.2882942613 to 2681916.543705739 | m |
| `y` | spatial | -263797.50271268317 to 3789568.4852873166 | m |

## Variables

| name | long name | unit | dimensions |
|---|---|---|---|
| `cloud_ceiling_height` | Ceiling | m | time, y, x |
| `dew_point_temperature_2m` | 2 metre dewpoint temperature | degree_Celsius | time, y, x |
| `geopotential_height_surface` | Geopotential height | m | time, y, x |
| `pressure_surface` | Surface pressure | Pa | time, y, x |
| `significant_wave_height_surface` | Significant height of combined wind waves and swell | m | time, y, x |
| `specific_humidity_2m` | Specific humidity | 1 | time, y, x |
| `temperature_2m` | 2 metre temperature | degree_Celsius | time, y, x |
| `total_cloud_cover_atmosphere` | Total cloud cover | percent | time, y, x |
| `visibility_surface` | Visibility | m | time, y, x |
| `wind_direction_10m` | 10 metre wind direction | degree | time, y, x |
| `wind_gust_10m` | Wind speed (gust) | m s-1 | time, y, x |
| `wind_speed_10m` | 10 metre wind speed | m s-1 | time, y, x |
| `wind_u_10m` | 10 metre U wind component | m s-1 | time, y, x |
| `wind_v_10m` | 10 metre V wind component | m s-1 | time, y, x |

## Chunks

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk |
|---|---|
| time | 1 (1 hour) |
| y | 1597 (4055.91 km) |
| x | 2345 (5955.6 km) |
| **uncompressed** | 28.6 MiB |

## Validation report

Review the [validation report](https://dynamical.org/catalog/noaa-urma-analysis-virtual/validation/) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.
