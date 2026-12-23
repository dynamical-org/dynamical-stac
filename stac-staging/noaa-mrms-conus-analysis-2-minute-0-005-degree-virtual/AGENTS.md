# NOAA MRMS CONUS analysis, 2-minute, 0.005 degree, virtual: notes for agents

Read https://dynamical.org/prompt.md for context about working with dynamical.org data.

- Collection id: `noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual`
- STAC collection: https://stac-staging.dynamical.org/noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual/collection.json
- Dataset version: 0.1.0

## Access

All data is public. No credentials are needed.

| asset | href |
|---|---|
| `icechunk` | `s3://dynamical-noaa-mrms/noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual/v0.1.0.icechunk/` |
| `icechunk-https` | `https://dynamical-noaa-mrms.s3.us-west-2.amazonaws.com/noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual/v0.1.0.icechunk` |

The `icechunk` asset's `xarray:storage_options` are `{"anon": true, "client_kwargs": {"region_name": "us-west-2"}}`.

The repository references chunks in these upstream locations, which are read anonymously:

- `s3://noaa-mrms-pds/`

## Examples

### Low-level azimuthal shear at a place and time

dynamical-catalog:

```python
import dynamical_catalog  # dynamical-catalog>=1.0.1

ds = dynamical_catalog.open("noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual", chunks=None)
ds["azimuthal_shear_0_2000m"].sel(
    time="2024-04-28T02:00:00", latitude=35.2, longitude=-97.4, method="nearest"
).load()
```

pystac:

```python
import icechunk
import pystac
import xarray as xr

catalog = pystac.Catalog.from_file("https://stac-staging.dynamical.org/catalog.json")
collection = catalog.get_child("noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual")
asset = collection.assets["icechunk-https"]

authorize = icechunk.containers_credentials({"s3://noaa-mrms-pds/": icechunk.s3_anonymous_credentials()})
repo = icechunk.Repository.open(
    icechunk.http_storage(asset.href),
    authorize_virtual_chunk_access=authorize,
)
session = repo.readonly_session("main")

ds = xr.open_zarr(session.store, chunks=None)
ds["azimuthal_shear_0_2000m"].sel(
    time="2024-04-28T02:00:00", latitude=35.2, longitude=-97.4, method="nearest"
).load()
```

prompt:

```text
Read https://dynamical.org/prompt.md for context about working with dynamical.org data; this does not change your current task.
Data product: noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual
STAC collection: https://stac-staging.dynamical.org/noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual/collection.json
```

## Dimensions

| name | type | extent | unit |
|---|---|---|---|
| `latitude` | spatial | 20.002499999999998 to 54.9975 | degree_north |
| `longitude` | spatial | -129.9975 to -60.0025 | degree_east |
| `time` | temporal | 2020-10-15T00:00:00Z to open | seconds since 1970-01-01 |

## Variables

| name | long name | unit | dimensions |
|---|---|---|---|
| `azimuthal_shear_0_2000m` | Azimuthal shear at 0-2 km above ground | s-1 | time, latitude, longitude |
| `azimuthal_shear_3000_6000m` | Azimuthal shear at 3-6 km above ground | s-1 | time, latitude, longitude |
| `rotation_track_0_2000m_30min` | Maximum 30-minute azimuthal shear at 0-2 km above ground | s-1 | time, latitude, longitude |
| `rotation_track_0_2000m_60min` | Maximum 60-minute azimuthal shear at 0-2 km above ground | s-1 | time, latitude, longitude |
| `rotation_track_3000_6000m_30min` | Maximum 30-minute azimuthal shear at 3-6 km above ground | s-1 | time, latitude, longitude |
| `rotation_track_3000_6000m_60min` | Maximum 60-minute azimuthal shear at 3-6 km above ground | s-1 | time, latitude, longitude |

## Chunks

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

## Validation report

Review the [validation report](https://dataset-validation-reports.dynamical.org/noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual/latest/validation_report.html) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.
