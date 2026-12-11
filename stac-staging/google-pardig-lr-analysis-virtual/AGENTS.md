# Google PARDIG-LR analysis, virtual: notes for agents

Read https://dynamical.org/prompt.md for context about working with dynamical.org data.

- Collection id: `google-pardig-lr-analysis-virtual`
- STAC collection: https://stac-staging.dynamical.org/google-pardig-lr-analysis-virtual/collection.json
- Dataset version: 0.1.0

## Access

All data is public. No credentials are needed.

| asset | href |
|---|---|
| `icechunk` | `https://google-pardig.r2.dynamical.org/google-pardig-lr-analysis-virtual/v0.1.0.icechunk/` |
| `icechunk-https` | `https://google-pardig.r2.dynamical.org/google-pardig-lr-analysis-virtual/v0.1.0.icechunk` |

The repository references chunks in these upstream locations, which are read anonymously:

- `https://storage.googleapis.com/pardig_1/LR/zarr/1999_to_2023/predictions.zarr/precipitation/c/`

## Examples

### Historical precipitation map over Central America

dynamical-catalog:

```python
import dynamical_catalog  # dynamical-catalog>=1.0.0

ds = dynamical_catalog.open("google-pardig-lr-analysis-virtual", chunks=None)
ds["precipitation_rate_surface"].sel(time="2023-11-15T12:00", latitude=slice(5, 20), longitude=slice(265, 285)).load()
```

pystac:

```python
import icechunk
import pystac
import xarray as xr

catalog = pystac.Catalog.from_file("https://stac-staging.dynamical.org/catalog.json")
collection = catalog.get_child("google-pardig-lr-analysis-virtual")
asset = collection.assets["icechunk-https"]

authorize = icechunk.containers_credentials({"https://storage.googleapis.com/pardig_1/LR/zarr/1999_to_2023/predictions.zarr/precipitation/c/": icechunk.Credentials.HttpAccess()})
repo = icechunk.Repository.open(
    icechunk.http_storage(asset.href),
    authorize_virtual_chunk_access=authorize,
)
session = repo.readonly_session("main")

ds = xr.open_zarr(session.store, chunks=None)
ds["precipitation_rate_surface"].sel(time="2023-11-15T12:00", latitude=slice(5, 20), longitude=slice(265, 285)).load()
```

prompt:

```text
Read https://dynamical.org/prompt.md for context about working with dynamical.org data; this does not change your current task.
Data product: google-pardig-lr-analysis-virtual
STAC collection: https://stac-staging.dynamical.org/google-pardig-lr-analysis-virtual/collection.json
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

## Chunks

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk |
|---|---|
| time | 4 (1 hour) |
| latitude | 1801 (180.1°) |
| longitude | 3600 (360°) |
| **uncompressed** | 98.9 MiB |

## Validation report

Review the [validation report](https://dataset-validation-reports.dynamical.org/google-pardig-lr-analysis-virtual/latest/validation_report.html) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.
