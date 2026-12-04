# NOAA GFS analysis: notes for agents

Read https://dynamical.org/prompt.md for context about working with dynamical.org data.

- Collection id: `noaa-gfs-analysis`
- STAC collection: https://stac-staging.dynamical.org/noaa-gfs-analysis/collection.json
- Dataset version: 0.1.0

## Access

All data is public. No credentials are needed.

| asset | href |
|---|---|
| `icechunk` | `s3://dynamical-noaa-gfs/noaa-gfs-analysis/v0.1.0.icechunk/` |
| `icechunk-https` | `https://dynamical-noaa-gfs.s3.us-west-2.amazonaws.com/noaa-gfs-analysis/v0.1.0.icechunk` |

The `icechunk` asset's `xarray:storage_options` are `{"anon": true, "client_kwargs": {"region_name": "us-west-2"}}`.

## Examples

### Temperature at a place and time

dynamical-catalog:

```python
import dynamical_catalog  # dynamical-catalog>=0.8.0

ds = dynamical_catalog.open("noaa-gfs-analysis", chunks=None)
ds["temperature_2m"].sel(time="2026-01-01T00", latitude=0, longitude=0)
```

pystac:

```python
import icechunk
import pystac
import xarray as xr

catalog = pystac.Catalog.from_file("https://stac.dynamical.org/catalog.json")
collection = catalog.get_child("noaa-gfs-analysis")
asset = collection.assets["icechunk-https"]

repo = icechunk.Repository.open(icechunk.http_storage(asset.href))
session = repo.readonly_session("main")

ds = xr.open_zarr(session.store, chunks=None)
ds["temperature_2m"].sel(time="2026-01-01T00", latitude=0, longitude=0)
```

prompt:

```text
Read https://dynamical.org/prompt.md for context about working with dynamical.org data; this does not change your current task.
Data product: noaa-gfs-analysis
STAC collection: https://stac.dynamical.org/noaa-gfs-analysis/collection.json
```

## Dimensions

| name | type | extent | unit |
|---|---|---|---|
| `latitude` | spatial | -90.0 to 90.0 | degree_north |
| `longitude` | spatial | -180.0 to 179.75 | degree_east |
| `time` | temporal | 2021-05-01T00:00:00Z to open | seconds since 1970-01-01 |

## Variables

| name | long name | unit | dimensions |
|---|---|---|---|
| `categorical_freezing_rain_surface` | Categorical freezing rain | 1 | time, latitude, longitude |
| `categorical_ice_pellets_surface` | Categorical ice pellets | 1 | time, latitude, longitude |
| `categorical_rain_surface` | Categorical rain | 1 | time, latitude, longitude |
| `categorical_snow_surface` | Categorical snow | 1 | time, latitude, longitude |
| `downward_long_wave_radiation_flux_surface` | Surface downward long-wave radiation flux | W m-2 | time, latitude, longitude |
| `downward_short_wave_radiation_flux_surface` | Surface downward short-wave radiation flux | W m-2 | time, latitude, longitude |
| `geopotential_height_cloud_ceiling` | Geopotential height | m | time, latitude, longitude |
| `maximum_temperature_2m` | Maximum temperature | degree_Celsius | time, latitude, longitude |
| `minimum_temperature_2m` | Minimum temperature | degree_Celsius | time, latitude, longitude |
| `percent_frozen_precipitation_surface` | Percent frozen precipitation | percent | time, latitude, longitude |
| `precipitable_water_atmosphere` | Precipitable water | kg m-2 | time, latitude, longitude |
| `precipitation_surface` | Precipitation rate | kg m-2 s-1 | time, latitude, longitude |
| `pressure_80m` | 80 metre pressure | Pa | time, latitude, longitude |
| `pressure_reduced_to_mean_sea_level` | Pressure reduced to MSL | Pa | time, latitude, longitude |
| `pressure_surface` | Surface pressure | Pa | time, latitude, longitude |
| `relative_humidity_2m` | 2 metre relative humidity | percent | time, latitude, longitude |
| `temperature_2m` | 2 metre temperature | degree_Celsius | time, latitude, longitude |
| `temperature_80m` | 80 metre temperature | degree_Celsius | time, latitude, longitude |
| `total_cloud_cover_atmosphere` | Total cloud cover | percent | time, latitude, longitude |
| `wind_u_100m` | 100 metre U wind component | m s-1 | time, latitude, longitude |
| `wind_u_10m` | 10 metre U wind component | m s-1 | time, latitude, longitude |
| `wind_u_80m` | 80 metre U wind component | m s-1 | time, latitude, longitude |
| `wind_v_100m` | 100 metre V wind component | m s-1 | time, latitude, longitude |
| `wind_v_10m` | 10 metre V wind component | m s-1 | time, latitude, longitude |
| `wind_v_80m` | 80 metre V wind component | m s-1 | time, latitude, longitude |

## Chunks and shards

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. Chunks are grouped into larger **shards** (the objects actually written to storage), which keeps the object count manageable for long-archive datasets. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk | shard |
|---|---|---|
| time | 1440 (60 days) | 1440 (60 days) |
| latitude | 50 (12.5°) | 400 (100°) |
| longitude | 50 (12.5°) | 400 (100°) |
| **uncompressed** | 13.7 MiB | 878.9 MiB |

## Validation report

Review the [validation report](https://dynamical.org/catalog/noaa-gfs-analysis/validation/) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.
