# Google WeatherNext 3 forecast, 48 hour, 0.1 degree, virtual: notes for agents

Read https://dynamical.org/prompt.md for context about working with dynamical.org data.

- Collection id: `google-weathernext3-forecast-48-hour-0-1-degree-virtual`
- STAC collection: https://stac-staging.dynamical.org/google-weathernext3-forecast-48-hour-0-1-degree-virtual/collection.json
- Dataset version: 0.1.0

## Access

All data is public. No credentials are needed.

| asset | href |
|---|---|
| `icechunk` | `https://google-weathernext3.r2.dynamical.org/google-weathernext3-forecast-48-hour-0-1-degree-virtual/v0.1.0.icechunk/` |
| `icechunk-https` | `https://google-weathernext3.r2.dynamical.org/google-weathernext3-forecast-48-hour-0-1-degree-virtual/v0.1.0.icechunk` |

The repository references chunks in these upstream locations, which are read anonymously:

- `https://wn.dynamical.org/chunks/`

## Examples

### Ensemble mean temperature

dynamical-catalog:

```python
import dynamical_catalog  # dynamical-catalog>=1.0.0

ds = dynamical_catalog.open("google-weathernext3-forecast-48-hour-0-1-degree-virtual", chunks=None)
ds["temperature_2m"].sel(init_time="2026-07-01T00", lead_time="24h", statistic="mean", y=slice(25, 55), x=slice(230, 300))
```

pystac:

```python
import icechunk
import pystac
import xarray as xr

catalog = pystac.Catalog.from_file("https://stac.dynamical.org/catalog.json")
collection = catalog.get_child("google-weathernext3-forecast-48-hour-0-1-degree-virtual")
asset = collection.assets["icechunk-https"]

authorize = icechunk.containers_credentials({"https://wn.dynamical.org/chunks/": icechunk.Credentials.HttpAccess()})
repo = icechunk.Repository.open(
    icechunk.http_storage(asset.href),
    authorize_virtual_chunk_access=authorize,
)
session = repo.readonly_session("main")

ds = xr.open_zarr(session.store, chunks=None)
ds["temperature_2m"].sel(init_time="2026-07-01T00", lead_time="24h", statistic="mean", y=slice(25, 55), x=slice(230, 300))
```

prompt:

```text
Read https://dynamical.org/prompt.md for context about working with dynamical.org data; this does not change your current task.
Data product: google-weathernext3-forecast-48-hour-0-1-degree-virtual
STAC collection: https://stac.dynamical.org/google-weathernext3-forecast-48-hour-0-1-degree-virtual/collection.json
```

## Dimensions

| name | type | extent | unit |
|---|---|---|---|
| `init_time` | temporal | 2026-01-01T00:00:00Z to open | seconds since 1970-01-01 |
| `lead_time` | other | 3600 to 172800 | seconds |
| `statistic` | other |  | 1 |
| `x` | spatial | 0.0 to 359.90000000000003 | degree_east |
| `y` | spatial | -90.0 to 90.0 | degree_north |

## Variables

| name | long name | unit | dimensions |
|---|---|---|---|
| `cloud_cover_high` | High cloud cover | percent | init_time, statistic, lead_time, y, x |
| `cloud_cover_low` | Low cloud cover | percent | init_time, statistic, lead_time, y, x |
| `cloud_cover_medium` | Medium cloud cover | percent | init_time, statistic, lead_time, y, x |
| `dew_point_temperature_2m` | 2 metre dewpoint temperature | degree_Celsius | init_time, statistic, lead_time, y, x |
| `downward_direct_short_wave_radiation_flux_surface` | Surface direct short-wave radiation flux | W m-2 | init_time, statistic, lead_time, y, x |
| `downward_short_wave_radiation_flux_surface` | Surface downward short-wave radiation flux | W m-2 | init_time, statistic, lead_time, y, x |
| `precipitation_experimental_surface` | Precipitation rate | kg m-2 s-1 | init_time, statistic, lead_time, y, x |
| `precipitation_imerg_surface` | Precipitation rate | kg m-2 s-1 | init_time, statistic, lead_time, y, x |
| `precipitation_surface` | Precipitation rate | kg m-2 s-1 | init_time, statistic, lead_time, y, x |
| `pressure_reduced_to_mean_sea_level` | Pressure reduced to MSL | Pa | init_time, statistic, lead_time, y, x |
| `sea_surface_temperature` | Sea surface temperature | degree_Celsius | init_time, statistic, lead_time, y, x |
| `temperature_2m` | 2 metre temperature | degree_Celsius | init_time, statistic, lead_time, y, x |
| `total_cloud_cover_atmosphere` | Total cloud cover | percent | init_time, statistic, lead_time, y, x |
| `wind_speed_100m` | 100 metre wind speed | m s-1 | init_time, statistic, lead_time, y, x |
| `wind_speed_10m` | 10 metre wind speed | m s-1 | init_time, statistic, lead_time, y, x |
| `wind_u_100m` | 100 metre U wind component | m s-1 | init_time, statistic, lead_time, y, x |
| `wind_u_10m` | 10 metre U wind component | m s-1 | init_time, statistic, lead_time, y, x |
| `wind_v_100m` | 100 metre V wind component | m s-1 | init_time, statistic, lead_time, y, x |
| `wind_v_10m` | 10 metre V wind component | m s-1 | init_time, statistic, lead_time, y, x |

## Chunks

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk |
|---|---|
| init_time | 1 (1 hour) |
| statistic | 1 |
| lead_time | 1 (1 hour) |
| y | 1801 (180.1°) |
| x | 3600 (360°) |
| **uncompressed** | 24.7 MiB |

## Validation report

Review the [validation report](https://dynamical.org/catalog/google-weathernext3-forecast-48-hour-0-1-degree-virtual/validation/) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.
