# Google PARDIG-NRT analysis, virtual

PARDIG is an experimental precipitation analysis from Google DeepMind and Google Research. The model learns from precipitation measurements by the NASA/JAXA Global Precipitation Measurement mission and estimates precipitation from satellite observations and atmospheric analyses. Long-Record (LR) uses historical satellite observations and ECMWF ERA5. Near-Real-Time (NRT) uses SatWeave satellite imagery and ECMWF HRES.

The PARDIG Near-Real-Time precipitation record from 2026 onward, optimized for reading maps at individual times.

## License

[CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)

Google PARDIG-NRT analysis data processed by dynamical.org from Google's experimental data. © 2026 Google LLC's machine learning models used to create the experimental data made available at https://developers.google.com/earth-engine/datasets/catalog/projects_gcp-public-data-weathernext_assets_PARDIG_1_NRT under CC BY 4.0 licence terms. This data is intended for experimental modelling only and is not intended, validated, or approved for real world use. Source data and products include those of ECMWF and the providers listed in the PARDIG acknowledgements (https://storage.googleapis.com/weathernext-public/pardig-attributions-acknowledgements.pdf). Third-party materials may be subject to separate terms.

## Provenance

Produced by [Google DeepMind and Google Research](https://developers.google.com/weathernext/guides/pardig). Processed and hosted by [dynamical.org](https://dynamical.org/).
Source: [Google PARDIG Near-Real-Time (NRT)](https://developers.google.com/earth-engine/datasets/catalog/projects_gcp-public-data-weathernext_assets_PARDIG_1_NRT).

## Details

### Construction

The virtual store references the live PARDIG-NRT map chunks on Google Cloud Storage and converts instantaneous precipitation rates from m/h to kg m⁻² s⁻¹ when read. For data from 2016–2025 and for point time series, open the [materialized PARDIG-NRT dataset](/catalog/google-pardig-nrt-analysis/).

### Chunks

This dataset is stored in [Zarr](https://zarr.dev/) format, which splits each variable into a grid of **chunks** — the smallest unit read from storage. When possible, aligning your reads with this dataset's chunk grid can significantly improve data access speed.

The element count and coordinate span of this dataset:

| dimension | chunk |
|---|---|
| time | 1 (15 minutes) |
| latitude | 1801 (180.1°) |
| longitude | 3600 (360°) |
| **uncompressed** | 24.7 MiB |

### Validation report

Review the [validation report](https://dataset-validation-reports.dynamical.org/google-pardig-nrt-analysis-virtual/latest/validation_report.html) for variable availability, missing data, known quirks, fill values, value distributions, and sample plots.

## Links

- STAC collection: https://stac-staging.dynamical.org/google-pardig-nrt-analysis-virtual/collection.json
- Dataset documentation: https://dynamical.org/catalog/google-pardig-nrt-analysis-virtual/
- Validation report: https://dataset-validation-reports.dynamical.org/google-pardig-nrt-analysis-virtual/latest/validation_report.html
