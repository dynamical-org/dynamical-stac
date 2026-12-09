This dataset is available in the staging catalog. For the dynamical-catalog
example, set `DYNAMICAL_STAC_CATALOG_URL=https://stac-staging.dynamical.org/catalog.json`
before starting Python. The PySTAC example selects the staging catalog directly.

### Source

This archive uses ECMWF sub-seasonal forecasts retrieved from the
[ECMWF Data Store (ECDS)](https://ecds.ecmwf.int/) and held in the
[dynamical.org ECMWF IFS GRIB archive](https://source.coop/dynamical/ecmwf-ifs-grib)
on Source Cooperative.

Use the public [ECMWF User Forum](https://forum.ecmwf.int/) for questions about the
source data.

### Model updates

ECMWF publishes [changes to the forecasting system](https://confluence.ecmwf.int/display/FCST/Changes+to+the+forecasting+system).
See the validation report for changes that affect comparisons across model cycles.

### Storage

{{ storage }}

### Chunks and shards

{{ chunking }}

### Validation report

{{ validation_report }}

### Compression

{{ compression }}
