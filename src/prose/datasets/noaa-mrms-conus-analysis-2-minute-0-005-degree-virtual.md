### Construction

NOAA issues the MRMS products used here about every two minutes, on a schedule that differs by product. This dataset places every variable on a single `time` dimension with a step every two minutes. Each source file is assigned to the step nearest its observation time, at most one minute away. In rare cases where two files fall on the same step, only one is used. A step with no source file is NaN.

Each variable has a `<variable>_precise_time` coordinate holding the exact observation time of that variable's data at each step. For the two azimuthal shear variables it is typically about 16 seconds after `time`. For the four rotation track variables it equals `time` exactly.

### Source

The virtual dataset references the original radar files in the
[NOAA MRMS archive on AWS Open Data](https://registry.opendata.aws/noaa-mrms-pds/), provided by
[NOAA Open Data Dissemination (NODD)](https://www.noaa.gov/information-technology/open-data-dissemination).

### Storage

{{ storage_aws_open_data }}

### Chunks

{{ chunking_unsharded }}

### Validation report

{{ validation_report }}
