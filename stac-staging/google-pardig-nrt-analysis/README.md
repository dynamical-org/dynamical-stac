# Google PARDIG-NRT analysis

PARDIG is an experimental precipitation analysis from Google DeepMind and Google Research. The model learns from precipitation measurements by the NASA/JAXA Global Precipitation Measurement mission and estimates precipitation from satellite observations and atmospheric analyses. Long-Record (LR) uses historical satellite observations and ECMWF ERA5. Near-Real-Time (NRT) uses SatWeave satellite imagery and ECMWF HRES.

The PARDIG Near-Real-Time precipitation record from 2016 onward, optimized for reading time series at a point or over a small area.

## License

[CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)

Google PARDIG-NRT analysis data processed by dynamical.org from Google's experimental data. © 2026 Google LLC's machine learning models used to create the experimental data made available at https://developers.google.com/earth-engine/datasets/catalog/projects_gcp-public-data-weathernext_assets_PARDIG_1_NRT under CC BY 4.0 licence terms. This data is intended for experimental modelling only and is not intended, validated, or approved for real world use. Source data and products include those of ECMWF and the providers listed in the PARDIG acknowledgements (https://storage.googleapis.com/weathernext-public/pardig-attributions-acknowledgements.pdf). Third-party materials may be subject to separate terms.

## Provenance

Produced by [Google DeepMind and Google Research](https://developers.google.com/weathernext/guides/pardig). Processed and hosted by [dynamical.org](https://dynamical.org/).
Source: [Google PARDIG Near-Real-Time (NRT)](https://developers.google.com/earth-engine/datasets/catalog/projects_gcp-public-data-weathernext_assets_PARDIG_1_NRT).

## Details

### Construction

dynamical.org combines Google's 2016–2025 archive with ongoing updates, converts instantaneous precipitation rates from m/h to kg m⁻² s⁻¹, and rechunks for time series. For maps from 2026 onward, open the [virtual PARDIG-NRT dataset](/catalog/google-pardig-nrt-analysis-virtual/).

### Chunks and shards

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. Chunks are grouped into larger **shards** (the objects actually written to storage), which keeps the object count manageable for long-archive datasets. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk | shard |
|---|---|---|
| time | 2400 (25 days) | 2400 (25 days) |
| latitude | 45 (4.5°) | 945 (94.5°) |
| longitude | 45 (4.5°) | 900 (~90°) |
| **uncompressed** | 18.5 MiB | 7.6 GiB |

### Validation report

Review the [validation report](https://dataset-validation-reports.dynamical.org/google-pardig-nrt-analysis/latest/validation_report.html) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.

### Compression

The data values in this dataset have been rounded in their binary floating point representation to improve compression. See [Klöwer et al. 2021](https://www.nature.com/articles/s43588-021-00156-2) for more information on this approach. The exact number of rounded bits can be found in our [reformatting code](https://github.com/dynamical-org/reformatters/blob/main/src/reformatters/google/pardig/template_config.py).

## Links

- STAC collection: https://stac-staging.dynamical.org/google-pardig-nrt-analysis/collection.json
- Dataset documentation: https://dynamical.org/catalog/google-pardig-nrt-analysis/
- Validation report: https://dataset-validation-reports.dynamical.org/google-pardig-nrt-analysis/latest/validation_report.html
