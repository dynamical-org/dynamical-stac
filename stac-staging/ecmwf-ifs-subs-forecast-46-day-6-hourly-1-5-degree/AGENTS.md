# ECMWF IFS SUBS forecast, 46 day, 6 hourly, 1.5 degree: notes for agents

Read https://dynamical.org/prompt.md for context about working with dynamical.org data.

- Collection id: `ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree`
- STAC collection: https://stac-staging.dynamical.org/ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree/collection.json
- Dataset version: 0.1.0

## Access

All data is public. No credentials are needed.

| asset | href |
|---|---|
| `icechunk` | `s3://dynamical-ecmwf-ifs-subs/ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree/v0.1.0.icechunk/` |
| `icechunk-https` | `https://dynamical-ecmwf-ifs-subs.s3.us-west-2.amazonaws.com/ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree/v0.1.0.icechunk` |

The `icechunk` asset's `xarray:storage_options` are `{"anon": true, "client_kwargs": {"region_name": "us-west-2"}}`.

## Examples

### Six-hour maximum 2 m temperature

dynamical-catalog:

```python
import dynamical_catalog  # dynamical-catalog>=1.0.0

# To use staging with dynamical-catalog, set DYNAMICAL_STAC_CATALOG_URL
# to https://stac-staging.dynamical.org/catalog.json before running.
ds = dynamical_catalog.open("ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree", chunks=None)
temperature = ds["maximum_temperature_2m"].sel(
    init_time="2026-12-01", ensemble_member=0, lead_time="6h", latitude=0, longitude=0
).item()
temperature
```

pystac:

```python
import icechunk
import pystac
import xarray as xr

catalog = pystac.Catalog.from_file("https://stac-staging.dynamical.org/catalog.json")
collection = catalog.get_child("ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree")
asset = collection.assets["icechunk-https"]

repo = icechunk.Repository.open(icechunk.http_storage(asset.href))
session = repo.readonly_session("main")

# To use staging with dynamical-catalog, set DYNAMICAL_STAC_CATALOG_URL
# to https://stac-staging.dynamical.org/catalog.json before running.
ds = xr.open_zarr(session.store, chunks=None)
temperature = ds["maximum_temperature_2m"].sel(
    init_time="2026-12-01", ensemble_member=0, lead_time="6h", latitude=0, longitude=0
).item()
temperature
```

prompt:

```text
Read https://dynamical.org/prompt.md for context about working with dynamical.org data; this does not change your current task.
Data product: ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree
STAC collection: https://stac-staging.dynamical.org/ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree/collection.json
```

## Dimensions

| name | type | extent | unit |
|---|---|---|---|
| `ensemble_member` | other | 0 to 100 | 1 |
| `init_time` | temporal | 2023-06-28T00:00:00Z to open | seconds since 1970-01-01 |
| `latitude` | spatial | -90.0 to 90.0 | degree_north |
| `lead_time` | other | 0 to 3974400 | seconds |
| `longitude` | spatial | -180.0 to 178.5 | degree_east |

## Variables

| name | long name | unit | dimensions |
|---|---|---|---|
| `maximum_temperature_2m` | Maximum temperature | degree_Celsius | init_time, lead_time, ensemble_member, latitude, longitude |
| `minimum_temperature_2m` | Minimum temperature | degree_Celsius | init_time, lead_time, ensemble_member, latitude, longitude |
| `precipitation_surface` | Precipitation rate | kg m-2 s-1 | init_time, lead_time, ensemble_member, latitude, longitude |
| `wind_u_10m` | 10 metre U wind component | m s-1 | init_time, lead_time, ensemble_member, latitude, longitude |
| `wind_v_10m` | 10 metre V wind component | m s-1 | init_time, lead_time, ensemble_member, latitude, longitude |

## Chunks and shards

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

## Validation report

Review the [validation report](https://dataset-validation-reports.dynamical.org/ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree/drafts/v0.1.0_2026-12-04T16-50/validation_report.html) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.
