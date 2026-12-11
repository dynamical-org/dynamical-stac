# Google PARDIG-LR analysis: notes for agents

Read https://dynamical.org/prompt.md for context about working with dynamical.org data.

- Collection id: `google-pardig-lr-analysis`
- STAC collection: https://stac-staging.dynamical.org/google-pardig-lr-analysis/collection.json
- Dataset version: 0.1.0

## Access

All data is public. No credentials are needed.

| asset | href |
|---|---|
| `icechunk` | `https://google-pardig.r2.dynamical.org/google-pardig-lr-analysis/v0.1.0.icechunk/` |
| `icechunk-https` | `https://google-pardig.r2.dynamical.org/google-pardig-lr-analysis/v0.1.0.icechunk` |

## Examples

### Historical precipitation time series at a point

dynamical-catalog:

```python
import dynamical_catalog  # dynamical-catalog>=1.0.0

ds = dynamical_catalog.open("google-pardig-lr-analysis", chunks=None)
rate = ds["precipitation_rate_surface"].sel(latitude=9.9, longitude=278.1, method="nearest")
rate.sel(time=slice("2023-11-15T12:00", "2023-11-15T18:00")).load()
```

pystac:

```python
import icechunk
import pystac
import xarray as xr

catalog = pystac.Catalog.from_file("https://stac-staging.dynamical.org/catalog.json")
collection = catalog.get_child("google-pardig-lr-analysis")
asset = collection.assets["icechunk-https"]

repo = icechunk.Repository.open(icechunk.http_storage(asset.href))
session = repo.readonly_session("main")

ds = xr.open_zarr(session.store, chunks=None)
rate = ds["precipitation_rate_surface"].sel(latitude=9.9, longitude=278.1, method="nearest")
rate.sel(time=slice("2023-11-15T12:00", "2023-11-15T18:00")).load()
```

prompt:

```text
Read https://dynamical.org/prompt.md for context about working with dynamical.org data; this does not change your current task.
Data product: google-pardig-lr-analysis
STAC collection: https://stac-staging.dynamical.org/google-pardig-lr-analysis/collection.json
```

## Dimensions

| name | type | extent | unit |
|---|---|---|---|
| `latitude` | spatial | -90.0 to 90.0 | degree_north |
| `longitude` | spatial | 0.0 to 359.9 | degree_east |
| `time` | temporal | 1999-01-01T00:00:00Z to 2023-12-31T23:45:00Z | seconds since 1970-01-01 |

## Variables

| name | long name | unit | dimensions |
|---|---|---|---|
| `precipitation_rate_surface` | Precipitation rate | kg m-2 s-1 | time, latitude, longitude |

## Chunks and shards

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. Chunks are grouped into larger **shards** (the objects actually written to storage), which keeps the object count manageable for long-archive datasets. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk | shard |
|---|---|---|
| time | 2400 (25 days) | 2400 (25 days) |
| latitude | 45 (4.5°) | 945 (94.5°) |
| longitude | 45 (4.5°) | 900 (~90°) |
| **uncompressed** | 18.5 MiB | 7.6 GiB |

## Validation report

Review the [validation report](https://dataset-validation-reports.dynamical.org/google-pardig-lr-analysis/latest/validation_report.html) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.
