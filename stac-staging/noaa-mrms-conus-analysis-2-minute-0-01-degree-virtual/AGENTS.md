# NOAA MRMS CONUS analysis, 2-minute, 0.01 degree, virtual: notes for agents

Read https://dynamical.org/prompt.md for context about working with dynamical.org data.

- Collection id: `noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual`
- STAC collection: https://stac-staging.dynamical.org/noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual/collection.json
- Dataset version: 0.1.0

## Access

All data is public. No credentials are needed.

| asset | href |
|---|---|
| `icechunk` | `s3://dynamical-noaa-mrms/noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual/v0.1.0.icechunk/` |
| `icechunk-https` | `https://dynamical-noaa-mrms.s3.us-west-2.amazonaws.com/noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual/v0.1.0.icechunk` |

The `icechunk` asset's `xarray:storage_options` are `{"anon": true, "client_kwargs": {"region_name": "us-west-2"}}`.

The repository references chunks in these upstream locations, which are read anonymously:

- `s3://noaa-mrms-pds/`

## Examples

### Low-level reflectivity near Sulphur, Oklahoma

dynamical-catalog:

```python
import dynamical_catalog  # dynamical-catalog>=1.0.1

ds = dynamical_catalog.open("noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual", chunks=None)
ds["reflectivity_at_lowest_altitude"].sel(time="2024-04-28T03:28:00", latitude=34.5, longitude=-96.97, method="nearest")
```

pystac:

```python
import icechunk
import pystac
import xarray as xr

catalog = pystac.Catalog.from_file("https://stac-staging.dynamical.org/catalog.json")
collection = catalog.get_child("noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual")
asset = collection.assets["icechunk-https"]

authorize = icechunk.containers_credentials({"s3://noaa-mrms-pds/": icechunk.s3_anonymous_credentials()})
repo = icechunk.Repository.open(
    icechunk.http_storage(asset.href),
    authorize_virtual_chunk_access=authorize,
)
session = repo.readonly_session("main")

ds = xr.open_zarr(session.store, chunks=None)
ds["reflectivity_at_lowest_altitude"].sel(time="2024-04-28T03:28:00", latitude=34.5, longitude=-96.97, method="nearest")
```

prompt:

```text
Read https://dynamical.org/prompt.md for context about working with dynamical.org data; this does not change your current task.
Data product: noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual
STAC collection: https://stac-staging.dynamical.org/noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual/collection.json
```

## Dimensions

| name | type | extent | unit |
|---|---|---|---|
| `latitude` | spatial | 20.005000000000003 to 54.995 | degree_north |
| `longitude` | spatial | -129.995 to -60.004999999999995 | degree_east |
| `time` | temporal | 2020-10-15T00:00:00Z to open | seconds since 1970-01-01 |

## Variables

| name | long name | unit | dimensions |
|---|---|---|---|
| `base_reflectivity` | Base radar reflectivity | dBZ | time, latitude, longitude |
| `bright_band_bottom_height` | Bright band bottom height above ground | m | time, latitude, longitude |
| `bright_band_top_height` | Bright band top height above ground | m | time, latitude, longitude |
| `categorical_precipitation_type_surface` | Precipitation type | 1 | time, latitude, longitude |
| `composite_reflectivity` | Maximum/Composite radar reflectivity | dBZ | time, latitude, longitude |
| `composite_reflectivity_0_4000m` | Maximum/Composite radar reflectivity at 0-4000 m | dBZ | time, latitude, longitude |
| `composite_reflectivity_0_7315m` | Maximum/Composite radar reflectivity at 0-7315 m | dBZ | time, latitude, longitude |
| `composite_reflectivity_10058_18288m` | Maximum/Composite radar reflectivity at 10058-18288 m | dBZ | time, latitude, longitude |
| `composite_reflectivity_2000_4500m` | Maximum/Composite radar reflectivity at 2000-4500 m | dBZ | time, latitude, longitude |
| `composite_reflectivity_7315_18288m` | Maximum/Composite radar reflectivity at 7315-18288 m | dBZ | time, latitude, longitude |
| `composite_reflectivity_height` | Height of composite radar reflectivity above mean sea level | m | time, latitude, longitude |
| `composite_reflectivity_height_0_4000m` | Height of 0-4000 m composite radar reflectivity above mean sea level | m | time, latitude, longitude |
| `echo_top_height_18dbz` | 18 dBZ echo top height above mean sea level | m | time, latitude, longitude |
| `echo_top_height_30dbz` | 30 dBZ echo top height above mean sea level | m | time, latitude, longitude |
| `echo_top_height_50dbz` | 50 dBZ echo top height above mean sea level | m | time, latitude, longitude |
| `echo_top_height_50dbz_above_0c_isotherm` | 50 dBZ echo top height above 0 °C isotherm | m | time, latitude, longitude |
| `echo_top_height_50dbz_above_minus_20c_isotherm` | 50 dBZ echo top height above -20 °C isotherm | m | time, latitude, longitude |
| `echo_top_height_60dbz` | 60 dBZ echo top height above mean sea level | m | time, latitude, longitude |
| `echo_top_height_60dbz_above_0c_isotherm` | 60 dBZ echo top height above 0 °C isotherm | m | time, latitude, longitude |
| `echo_top_height_60dbz_above_minus_20c_isotherm` | 60 dBZ echo top height above -20 °C isotherm | m | time, latitude, longitude |
| `flash_qpe_ari_01h_surface` | FLASH QPE average recurrence interval 1 hour | years | time, latitude, longitude |
| `flash_qpe_ari_30m_surface` | FLASH QPE average recurrence interval 30 minutes | years | time, latitude, longitude |
| `flash_qpe_ffg_01h_surface` | FLASH QPE-to-FFG percentage 1 hour | percent | time, latitude, longitude |
| `flash_qpe_ffg_max_surface` | FLASH QPE-to-FFG percentage maximum | percent | time, latitude, longitude |
| `maximum_estimated_hail_size` | Maximum estimated hail size | m | time, latitude, longitude |
| `maximum_estimated_hail_size_30min` | Maximum estimated hail size over 30 minutes | m | time, latitude, longitude |
| `maximum_estimated_hail_size_60min` | Maximum estimated hail size over 60 minutes | m | time, latitude, longitude |
| `precipitation_radar_only_surface` | Precipitation rate from radar | kg m-2 s-1 | time, latitude, longitude |
| `precipitation_rate_surface` | Precipitation rate | kg m-2 s-1 | time, latitude, longitude |
| `probability_of_severe_hail` | Probability of severe hail | percent | time, latitude, longitude |
| `radar_quality_index` | Radar data quality index | 1 | time, latitude, longitude |
| `reflectivity_at_0c_isotherm` | Radar reflectivity at 0 °C isotherm | dBZ | time, latitude, longitude |
| `reflectivity_at_lowest_altitude` | Reflectivity at lowest altitude | dBZ | time, latitude, longitude |
| `reflectivity_at_minus_10c_isotherm` | Radar reflectivity at -10 °C isotherm | dBZ | time, latitude, longitude |
| `reflectivity_at_minus_15c_isotherm` | Radar reflectivity at -15 °C isotherm | dBZ | time, latitude, longitude |
| `reflectivity_at_minus_20c_isotherm` | Radar reflectivity at -20 °C isotherm | dBZ | time, latitude, longitude |
| `reflectivity_at_minus_5c_isotherm` | Radar reflectivity at -5 °C isotherm | dBZ | time, latitude, longitude |
| `seamless_hybrid_scan_reflectivity` | Seamless hybrid scan reflectivity | dBZ | time, latitude, longitude |
| `seamless_hybrid_scan_reflectivity_height` | Height of seamless hybrid scan reflectivity above ground | m | time, latitude, longitude |
| `severe_hail_index` | Severe hail index | J m-1 s-1 | time, latitude, longitude |
| `vertically_integrated_ice_atmosphere` | Vertically integrated ice | kg m-2 | time, latitude, longitude |
| `vertically_integrated_liquid_atmosphere` | Vertically-integrated liquid | kg m-2 | time, latitude, longitude |
| `vertically_integrated_liquid_density` | Vertically integrated liquid density | kg m-3 | time, latitude, longitude |

## Chunks

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk |
|---|---|
| time | 1 (2 minutes) |
| latitude | 3500 (35°) |
| longitude | 7000 (70°) |
| **uncompressed** | 93.5 MiB |

## Validation report

Review the [validation report](https://dataset-validation-reports.dynamical.org/noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual/latest/validation_report.html) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.
