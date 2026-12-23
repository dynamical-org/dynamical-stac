### Source

The virtual dataset references the original radar files in the
[NOAA MRMS archive](https://registry.opendata.aws/noaa-mrms-pds/), provided by
[NOAA Open Data Dissemination (NODD)](https://www.noaa.gov/information-technology/open-data-dissemination).
Reading a time step retrieves the corresponding data directly from that archive.

### Storage

{{ storage_aws_open_data }}

### Chunks

Each chunk is one full map of 98 million grid cells for a single variable and
time step.

{{ chunking_unsharded }}

### Validation report

{{ validation_report }}
