from __future__ import annotations

import pathlib
from enum import StrEnum
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

from environments import STAC_ENVIRONMENTS, stac_environment

ALL_STAC_ENVIRONMENTS = tuple(environment.name for environment in STAC_ENVIRONMENTS)

PROSE_DIR = pathlib.Path(__file__).parent / "prose"

REFORMATTERS_ROOT = (
    "https://github.com/dynamical-org/reformatters/blob/main/src/reformatters"
)
REFORMATTERS_REPO = "https://github.com/dynamical-org/reformatters/"

# Prepended to every example snippet so users see the required package version.
# `_example` takes a higher floor for datasets the 0.8.0 reader can't open
# (gs://, az:// and https:// repositories need 1.0.0; sources that need
# gribberish>=1.8.4 need 1.0.1).
_DEFAULT_MIN_DYNAMICAL_CATALOG = "0.8.0"


def _dynamical_catalog_import(min_version: str) -> str:
    return f"import dynamical_catalog  # dynamical-catalog>={min_version}"


# Storage schemes a repository (or a virtual chunk container) may use: the
# object stores `s3`, `gs` and `az`, plus `https` for a repository or container
# served anonymously over plain HTTPS. All are readable anonymously by the
# generator and by dynamical-catalog.
StorageScheme = Literal["s3", "gs", "az", "https"]

_STORAGE_SCHEMES: tuple[StorageScheme, ...] = ("s3", "gs", "az", "https")


def url_scheme(href: str) -> StorageScheme:
    """Scheme of a supported storage URL, i.e. ``s3``, ``gs``, ``az`` or ``https``."""
    scheme = href.split("://", 1)[0]
    for supported in _STORAGE_SCHEMES:
        if scheme == supported:
            return supported
    expected = ", ".join(f"{s}://" for s in _STORAGE_SCHEMES)
    raise ValueError(f"unsupported storage URL {href!r}: expected {expected}")


def s3_to_https_url(s3_href: str, region: str) -> str:
    """Convert an ``s3://bucket/key`` URL to a virtual-hosted-style HTTPS URL
    with the AWS region in the domain, e.g.

        s3://dynamical-noaa-gefs/noaa-gefs-forecast-35-day/v0.2.0.icechunk/
        -> https://dynamical-noaa-gefs.s3.us-west-2.amazonaws.com/noaa-gefs-forecast-35-day/v0.2.0.icechunk

    Any trailing slash is stripped: ``icechunk.http_storage`` rejects a
    ``base_url`` ending in ``/`` ("the repository doesn't exist").
    """
    parsed = urlparse(s3_href)
    key = parsed.path.strip("/")
    return f"https://{parsed.netloc}.s3.{region}.amazonaws.com/{key}"


def gs_to_https_url(gs_href: str) -> str:
    """Convert a ``gs://bucket/key`` URL to its public HTTPS URL, e.g.

        gs://dynamical-icechunk-gcs-demo/test-gcs-virtual/v0.1.0.icechunk/
        -> https://storage.googleapis.com/dynamical-icechunk-gcs-demo/test-gcs-virtual/v0.1.0.icechunk

    Any trailing slash is stripped for the same reason as
    :func:`s3_to_https_url`: ``icechunk.http_storage`` rejects a ``base_url``
    ending in ``/`` ("the repository doesn't exist").
    """
    parsed = urlparse(gs_href)
    key = parsed.path.strip("/")
    return f"https://storage.googleapis.com/{parsed.netloc}/{key}"


def az_to_https_url(az_href: str, account: str) -> str:
    """Convert an ``az://container/key`` URL to its public HTTPS URL, e.g.

        az://dynamical-icechunk-azure-demo/test-azure-virtual/v0.1.0.icechunk/
        -> https://dynamicalicechunktest.blob.core.windows.net/dynamical-icechunk-azure-demo/test-azure-virtual/v0.1.0.icechunk

    The storage account is not part of the ``az://`` URL, so it is passed
    separately (see ``CatalogItem.icechunk_account``). Any trailing slash is
    stripped for the same reason as :func:`s3_to_https_url`:
    ``icechunk.http_storage`` rejects a ``base_url`` ending in ``/`` ("the
    repository doesn't exist").
    """
    parsed = urlparse(az_href)
    key = parsed.path.strip("/")
    return f"https://{account}.blob.core.windows.net/{parsed.netloc}/{key}"


class DatasetLicense(StrEnum):
    CC_BY_4_0 = "CC-BY-4.0"
    OTHER = "other"


class AdditionalTerms(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    href: HttpUrl
    title: str = Field(min_length=1)


WEATHERNEXT_LICENSE = (
    "Real-Time Data & Forecasts: GDM Real-Time Weather Forecasting Experimental Data Terms of Use "
    "(https://storage.googleapis.com/weathernext-public/terms-of-use.pdf). "
    "Historical Data: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)."
)
WEATHERNEXT_LICENSE_LINKS: tuple[AdditionalTerms, ...] = (
    AdditionalTerms(
        href="https://storage.googleapis.com/weathernext-public/terms-of-use.pdf",  # type: ignore[arg-type]
        title="GDM Real-Time Weather Forecasting Experimental Data Terms of Use for Real-Time Data & Forecasts",
    ),
    AdditionalTerms(
        href="https://creativecommons.org/licenses/by/4.0/",  # type: ignore[arg-type]
        title="CC BY 4.0 for Historical Data",
    ),
)


class Provider(BaseModel):
    """An organization named in a collection's STAC ``providers``."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str = Field(min_length=1)
    url: HttpUrl


# Processor and host of every collection, listed last in its providers.
DYNAMICAL_ORG = Provider(name="dynamical.org", url="https://dynamical.org/")  # type: ignore[arg-type]

NOAA_NCEP = Provider(name="NOAA NWS NCEP", url="https://www.weather.gov/ncep/")  # type: ignore[arg-type]
ECMWF = Provider(name="ECMWF", url="https://www.ecmwf.int/")  # type: ignore[arg-type]


class UpstreamSource(BaseModel):
    """Where dynamical.org gets a dataset's data, rendered as its ``via`` link."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    href: HttpUrl
    title: str = Field(min_length=1)


class Model(BaseModel):
    """Model-level metadata shared by every CatalogItem with the same model_id."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    # The organization that runs the model: the collection's `producer`.
    producer: Provider


class DatasetExample(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    title: str = Field(min_length=1)
    code: str = Field(min_length=1)
    language: Literal["python"] = "python"


_QUICKSTART_TITLE = "Quickstart"


class DatasetNotebook(BaseModel):
    """A Jupyter notebook hosted under dynamical-org/notebooks.

    ``slug`` is the notebook filename (without the ``.ipynb`` suffix), used to
    build the GitHub and Colab URLs. ``title`` is the human label shown next
    to the link on dataset pages.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    slug: str = Field(min_length=1, pattern=r"^[A-Za-z0-9._+\-]+$")
    title: str = Field(min_length=1)


def _example(
    title: str, body: str, min_version: str = _DEFAULT_MIN_DYNAMICAL_CATALOG
) -> DatasetExample:
    """Build an example, prepending the standard dynamical_catalog import preamble.

    ``min_version`` is the oldest dynamical-catalog release that can open the
    dataset; it is rendered into the import comment users copy.
    """
    return DatasetExample(
        title=title, code=f"{_dynamical_catalog_import(min_version)}\n\n{body}"
    )


# Shared prose fragments, substituted into markdown files via {{ name }} tokens.
# Each value is inlined here (rather than a named module-level constant) because
# the markdown files are the only consumers.
FRAGMENTS: dict[str, str] = {
    "storage": (
        "Storage for this dataset is generously provided by "
        "[Source Cooperative](https://source.coop/), "
        "a [Radiant Earth](https://radiant.earth/) initiative. "
        "Icechunk storage generously provided by [AWS Open Data](https://aws.amazon.com/opendata/)."
    ),
    "storage_aws_open_data": (
        "Storage for this dataset is generously provided by "
        "[AWS Open Data](https://aws.amazon.com/opendata/)."
    ),
    "nodd_source_gfs": (
        "The source grib files this archive is constructed from are provided by "
        "[NOAA Open Data Dissemination (NODD)](https://www.noaa.gov/information-technology/open-data-dissemination) "
        "and accessed from the [AWS Open Data Registry](https://registry.opendata.aws/noaa-gfs-bdp-pds/). "
        "Operational data is additionally accessed from [NOAA NOMADS](https://nomads.ncep.noaa.gov/)."
    ),
    "nodd_source_hrrr": (
        "The source grib files this archive is constructed from are provided by "
        "[NOAA Open Data Dissemination (NODD)](https://www.noaa.gov/information-technology/open-data-dissemination) "
        "and accessed from the [AWS Open Data Registry](https://registry.opendata.aws/noaa-hrrr-pds/). "
        "Operational data is additionally accessed from [NOAA NOMADS](https://nomads.ncep.noaa.gov/)."
    ),
    "nodd_source_rrfs": (
        "The source grib files this archive is constructed from are provided by "
        "[NOAA Open Data Dissemination (NODD)](https://www.noaa.gov/information-technology/open-data-dissemination) "
        "and accessed from the [AWS Open Data Registry](https://registry.opendata.aws/noaa-rrfs-ops/)."
    ),
    "ecmwf_source": (
        "The source grib files this archive is constructed from are provided by "
        "[ECMWF Open Data](https://www.ecmwf.int/en/forecasts/datasets/open-data) "
        "and accessed from the [AWS Open Data Registry](https://registry.opendata.aws/ecmwf-forecasts/).\n\n"
        "ECMWF does not provide user support for the free & open datasets. Users should refer to the public "
        "[User Forum](https://forum.ecmwf.int/) for any questions related to the source material."
    ),
    "chunking": (
        "This dataset is stored in [Zarr](https://zarr.dev/) format, which "
        "splits each variable into a grid of **chunks** — the smallest "
        "unit read from storage. Chunks are grouped into larger **shards** (the objects actually "
        "written to storage), which keeps the object count manageable for "
        "long-archive datasets. When possible, aligning your reads with this "
        "dataset's chunk grid can significantly improve data access speed.\n\n"
        "The element count and coordinate span of this dataset:\n\n"
        "{{ chunking_table }}"
    ),
    "chunking_unsharded": (
        "This dataset is stored in [Zarr](https://zarr.dev/) format, which "
        "splits each variable into a grid of **chunks** — the smallest "
        "unit read from storage. When possible, aligning your reads with this "
        "dataset's chunk grid can significantly improve data access speed.\n\n"
        "The element count and coordinate span of this dataset:\n\n"
        "{{ chunking_table }}"
    ),
    # References {{ validation_url }} — supplied per-dataset at load time.
    "validation_report": (
        "Review the [validation report]({{ validation_url }}) for variable "
        "availability, missing data, known quirks, fill values, value "
        "distributions, and sample plots."
    ),
    # References {{ reformatter_url }} — supplied per-dataset at load time.
    "compression": (
        "The data values in this dataset have been rounded in their binary "
        "floating point representation to improve compression. See "
        "[Klöwer et al. 2021](https://www.nature.com/articles/s43588-021-00156-2) "
        "for more information on this approach. The exact number of rounded bits "
        "can be found in our [reformatting code]({{ reformatter_url }})."
    ),
    # Appended after {{ compression }} in both IMERG datasets' prose.
    "compression_imerg_note": (
        "NASA distributes IMERG precipitation values already rounded to "
        "0.01 mm/hr. Our rounding is relative rather than absolute, and adds "
        "less than 0.5% error to each value."
    ),
}


def _load_prose(path: str, **extra: str) -> str:
    """Read a prose file and expand ``{{ name }}`` tokens.

    Fragments are expanded first; any ``{{ name }}`` tokens introduced by the
    fragment text (e.g. ``{{ reformatter_url }}`` inside ``{{ compression }}``)
    are then expanded from ``extra`` in a second pass.
    """
    text = (PROSE_DIR / path).read_text().strip()
    for name, value in FRAGMENTS.items():
        text = text.replace(f"{{{{ {name} }}}}", value)
    for name, value in extra.items():
        text = text.replace(f"{{{{ {name} }}}}", value)
    return text


MODELS: dict[str, Model] = {
    "noaa-gfs": Model(
        id="noaa-gfs",
        name="NOAA GFS",
        description=(
            "The Global Forecast System (GFS) is a National Oceanic and Atmospheric Administration "
            "(NOAA) National Centers for Environmental Prediction (NCEP) weather forecast model that "
            "generates data for dozens of atmospheric and land-soil variables, including temperatures, "
            "winds, precipitation, soil moisture, and atmospheric ozone concentration. The system "
            "couples four separate models (atmosphere, ocean model, land/soil model, and sea ice) that "
            "work together to depict weather conditions."
        ),
        producer=NOAA_NCEP,
    ),
    "noaa-gefs": Model(
        id="noaa-gefs",
        name="NOAA GEFS",
        description=(
            "The Global Ensemble Forecast System (GEFS) is a National Oceanic and Atmospheric "
            "Administration (NOAA) National Centers for Environmental Prediction (NCEP) weather "
            "forecast model. GEFS creates 31 separate forecasts (ensemble members) to describe the "
            "range of forecast uncertainty."
        ),
        producer=NOAA_NCEP,
    ),
    "noaa-rtma": Model(
        id="noaa-rtma",
        name="NOAA RTMA",
        description=(
            "The Real-Time Mesoscale Analysis (RTMA) is NOAA's analysis of near-surface "
            "weather conditions, combining observations with a model background. "
            "NOAA publishes hourly RTMA analyses about an hour after analysis time. "
            "Its Rapid Update variant, RTMA-RU, produces analyses every 15 minutes "
            "with about 15 minutes of latency. Their sibling, URMA, incorporates "
            "later-arriving observations for a more complete historical analysis."
        ),
        producer=NOAA_NCEP,
    ),
    "noaa-urma": Model(
        id="noaa-urma",
        name="NOAA URMA",
        description=(
            "The Unrestricted Mesoscale Analysis (URMA) is NOAA's analysis of near-surface "
            "weather conditions incorporating observations that arrive too late for RTMA. "
            "NOAA runs URMA about six hours after analysis time, allowing it to provide "
            "a more complete historical analysis than the faster RTMA and RTMA-RU products. "
            "URMA serves as the National Weather Service's analysis of record for "
            "forecast verification."
        ),
        producer=NOAA_NCEP,
    ),
    "noaa-hrrr": Model(
        id="noaa-hrrr",
        name="NOAA HRRR",
        description=(
            "The High-Resolution Rapid Refresh (HRRR) is a NOAA real-time 3-km resolution, hourly "
            "updated, cloud-resolving, convection-allowing atmospheric model, initialized by 3km grids "
            "with 3km radar assimilation. Radar data is assimilated in the HRRR every 15 min over a "
            "1-h period adding further detail to that provided by the hourly data assimilation from "
            "the 13km radar-enhanced Rapid Refresh."
        ),
        producer=NOAA_NCEP,
    ),
    "noaa-rrfs": Model(
        id="noaa-rrfs",
        name="NOAA RRFS",
        description=(
            "The Rapid Refresh Forecast System (RRFS) is a National Oceanic and Atmospheric "
            "Administration (NOAA) National Centers for Environmental Prediction (NCEP) "
            "convection-allowing weather forecast model with a 3 km grid, built on the Unified "
            "Forecast System. The RRFS ensemble (RRFS ENS) adds five perturbed members to this "
            "deterministic forecast, and REFS combines both with HRRR into ensemble products.\n\n"
            "NOAA RRFS is pre-operational, so expect changes to the model data and to the "
            "structure of this dataset."
        ),
        producer=NOAA_NCEP,
    ),
    "noaa-rrfs-ens": Model(
        id="noaa-rrfs-ens",
        name="NOAA RRFS ENS",
        description=(
            "The Rapid Refresh Forecast System ensemble (RRFS ENS) is a National Oceanic and "
            "Atmospheric Administration (NOAA) National Centers for Environmental Prediction "
            "(NCEP) convection-allowing ensemble with a 3 km grid. Five members run with different "
            "initial conditions, lateral boundary conditions and model physics from the "
            "deterministic RRFS forecast, to better cover the range of forecast possibilities. "
            "REFS combines these members with the deterministic RRFS and HRRR into ensemble "
            "products.\n\n"
            "NOAA RRFS ENS is pre-operational, so expect changes to the model data and to the "
            "structure of this dataset."
        ),
        producer=NOAA_NCEP,
    ),
    "noaa-refs": Model(
        id="noaa-refs",
        name="NOAA REFS",
        description=(
            "The RRFS Ensemble Forecast System (REFS) is a National Oceanic and Atmospheric "
            "Administration (NOAA) National Centers for Environmental Prediction (NCEP) ensemble "
            "product system. It produces ensemble products on a 3 km grid, including means, "
            "spreads and probabilities of exceeding thresholds, from the current and 6 hour old "
            "cycles of the deterministic Rapid Refresh Forecast System (RRFS) and its ensemble "
            "(RRFS ENS), plus two HRRR members over the continental United States.\n\n"
            "NOAA REFS is pre-operational, so expect changes to the model data and to the "
            "structure of this dataset."
        ),
        producer=NOAA_NCEP,
    ),
    "noaa-mrms": Model(
        id="noaa-mrms",
        name="NOAA MRMS",
        description=(
            "The NOAA Multi-Radar/Multi-Sensor System (MRMS) integrates data from multiple radars "
            "and radar networks, surface observations, numerical weather prediction (NWP) models, and "
            "climatology to generate seamless, high spatio-temporal resolution mosaics at low latency "
            "focused on hail, wind, tornado, quantitative precipitation estimations, convection, "
            "icing, and turbulence."
        ),
        producer=NOAA_NCEP,
    ),
    "ecmwf-aifs-single": Model(
        id="ecmwf-aifs-single",
        name="ECMWF AIFS Single",
        description=(
            "The Artificial Intelligence Forecasting System (AIFS) is a data driven forecast model "
            "developed by the European Centre for Medium-Range Weather Forecasts (ECMWF). This is the "
            "non-ensemble configuration of AIFS that produces a single forecast trace. AIFS is trained "
            "on ECMWF's ERA5 re-analysis and ECMWF's operational numerical weather prediction (NWP) "
            "analyses."
        ),
        producer=ECMWF,
    ),
    "ecmwf-aifs-ens": Model(
        id="ecmwf-aifs-ens",
        name="ECMWF AIFS ENS",
        description=(
            "The Artificial Intelligence Forecasting System (AIFS) is a data driven forecast model "
            "developed by the European Centre for Medium-Range Weather Forecasts (ECMWF). AIFS ENS is "
            "the ensemble configuration of AIFS, containing 51 ensemble members. AIFS is trained on "
            "ECMWF's ERA5 re-analysis and ECMWF's operational numerical weather prediction (NWP) "
            "analyses."
        ),
        producer=ECMWF,
    ),
    "ecmwf-ifs-ens": Model(
        id="ecmwf-ifs-ens",
        name="ECMWF IFS ENS",
        description=(
            "The Integrated Forecasting System (IFS) is a global forecast model developed by ECMWF. "
            "ENS is an ensemble configuration of IFS: 51 ensemble members in the medium range and "
            "101 in the sub-seasonal (extended) range. IFS consists of "
            "a numerical model of the Earth system, which includes an atmospheric model at its heart, "
            "coupled with models of other Earth system components such as the ocean. The data "
            "assimilation system combines the latest weather observations with a recent forecast to "
            "obtain the best possible estimate of the current state of the Earth system."
        ),
        producer=ECMWF,
    ),
    "ecmwf-ifs-subs": Model(
        id="ecmwf-ifs-subs",
        name="ECMWF IFS SUBS",
        description=(
            "ECMWF now publishes the extended-range forecast of its Integrated Forecasting "
            "System (IFS) ensemble as SUBS. This global forecast covers the sub-seasonal "
            "range, up to 46 days ahead."
        ),
        producer=ECMWF,
    ),
    "google-pardig": Model(
        id="google-pardig",
        name="Google PARDIG",
        description=(
            "PARDIG is an experimental precipitation analysis from Google DeepMind "
            "and Google Research. The model learns from precipitation measurements "
            "by the NASA/JAXA Global Precipitation Measurement mission and estimates "
            "precipitation from satellite observations and atmospheric analyses. "
            "Long-Record (LR) uses historical satellite observations and ECMWF ERA5. "
            "Near-Real-Time (NRT) uses SatWeave satellite imagery and ECMWF HRES."
        ),
        producer=Provider(
            name="Google DeepMind and Google Research",
            url="https://developers.google.com/weathernext/guides/pardig",  # type: ignore[arg-type]
        ),
    ),
    "google-weathernext2": Model(
        id="google-weathernext2",
        name="Google WeatherNext 2",
        description=(
            "WeatherNext 2 is Google's second-generation, global, "
            "medium-range, probabilistic weather forecasting model."
        ),
        producer=Provider(
            name="Google DeepMind",
            url="https://deepmind.google/",  # type: ignore[arg-type]
        ),
    ),
    "google-weathernext3": Model(
        id="google-weathernext3",
        name="Google WeatherNext 3",
        description=(
            "WeatherNext 3 is Google's global probabilistic weather forecasting "
            "model. It combines atmospheric analyses with satellite observations "
            "and produces forecasts trained against gridded fields and weather "
            "station observations."
        ),
        producer=Provider(
            name="Google DeepMind",
            url="https://deepmind.google/",  # type: ignore[arg-type]
        ),
    ),
    "dwd-icon-eu": Model(
        id="dwd-icon-eu",
        name="DWD ICON-EU",
        description=(
            "ICON-EU is a regional weather forecast model operated by Deutscher Wetterdienst (DWD), "
            "Germany's national meteorological service. ICON-EU is a nested configuration of DWD's global "
            "ICON (Icosahedral Non-hydrostatic) model that provides high-resolution forecasts over Europe."
        ),
        producer=Provider(
            name="Deutscher Wetterdienst (DWD)",
            url="https://www.dwd.de/",  # type: ignore[arg-type]
        ),
    ),
    "nasa-imerg": Model(
        id="nasa-imerg",
        name="NASA IMERG",
        description=(
            "The Integrated Multi-satellitE Retrievals for GPM (IMERG) is a NASA algorithm that merges "
            "precipitation estimates from the constellation of passive microwave satellites in the Global "
            "Precipitation Measurement (GPM) mission with microwave-calibrated infrared estimates and "
            "monthly gauge analyses to produce a global, gridded, half-hourly precipitation "
            "record. IMERG intercalibrates, merges, and interpolates these inputs onto a 0.1 degree grid "
            "spanning the TRMM and GPM satellite eras."
        ),
        producer=Provider(
            name="NASA",
            url="https://gpm.nasa.gov/",  # type: ignore[arg-type]
        ),
    ),
    "ucsb-chc-chirps": Model(
        id="ucsb-chc-chirps",
        name="UCSB CHC CHIRPS",
        description=(
            "The Climate Hazards Center Infrared Precipitation with Stations "
            "(CHIRPS) version 3 combines satellite estimates and station observations "
            "into a precipitation record over land."
        ),
        producer=Provider(
            name="UCSB Climate Hazards Center",
            url="https://www.chc.ucsb.edu/",  # type: ignore[arg-type]
        ),
    ),
    "eccc-hrdps": Model(
        id="eccc-hrdps",
        name="ECCC HRDPS",
        description=(
            "The High Resolution Deterministic Prediction System (HRDPS) is the 2.5 km limited-area "
            "weather forecast model operated by Environment and Climate Change Canada (ECCC), Canada's "
            "national meteorological service. Its continental domain covers Canada and the northern "
            "United States at a resolution that captures fine-scale weather features."
        ),
        producer=Provider(
            name="Environment and Climate Change Canada (ECCC)",
            url="https://eccc-msc.github.io/open-data/readme_en/",  # type: ignore[arg-type]
        ),
    ),
    "dynamical-test": Model(
        id="dynamical-test",
        name="dynamical.org test fixtures",
        description=(
            "These are tiny synthetic datasets used to exercise dynamical-catalog's read "
            "paths against real generator output; they are not weather data."
        ),
        producer=DYNAMICAL_ORG,
    ),
}


class CatalogItem(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(min_length=1)
    # The netloc is the bucket for `s3://` and `gs://`, the blob *container* for
    # `az://` (Azure's storage account lives in `icechunk_account`, not in the
    # URL), and the host for `https://` (a repository served anonymously over
    # plain HTTPS, e.g. from an R2 custom domain; advertised with its trailing
    # slash stripped, as `icechunk.http_storage` requires).
    icechunk_href: str = Field(pattern=r"^(s3|gs|az|https)://[^/]+/.+$")
    # S3 only: the region is part of the store's HTTPS domain and of the reader's
    # storage options. GCS, Azure and HTTPS have no region in either, so `gs://`,
    # `az://` and `https://` items omit it. Enforced by `_region_matches_scheme`.
    icechunk_region: Literal["us-west-2"] | None = None  # add additional as needed
    # Azure only: the storage account that owns the container. It is absent from
    # the `az://` URL but needed for both the HTTPS domain and the reader's
    # storage options. Enforced by `_account_matches_scheme`.
    icechunk_account: str | None = None
    # Virtual datasets reference chunks in public source stores; readers must be
    # told which container prefixes to authorize anonymously to resolve them.
    virtual_chunk_container_prefixes: tuple[str, ...] = ()
    model_id: str = Field(min_length=1)
    description_summary: str = Field(min_length=1)
    reformatter_url: str = Field(min_length=1)
    examples: tuple[DatasetExample, ...] = Field(min_length=1)
    # Optional only while a dataset is unreleased: a staging item may have no
    # notebook written yet. Enforced non-empty for production items by
    # `_production_items_have_notebooks`.
    notebooks: tuple[DatasetNotebook, ...] = ()
    draft_validation_report_url: HttpUrl | None = None
    additional_terms: AdditionalTerms | None = None
    license_links: tuple[AdditionalTerms, ...] = ()
    # Required unless dynamical.org produced the data. See `_mirror_names_source`.
    source: UpstreamSource | None = None
    # Required, explicit publication membership; environments never imply others.
    environments: tuple[str, ...] = Field(min_length=1)

    @property
    def icechunk_scheme(self) -> StorageScheme:
        return url_scheme(self.icechunk_href)

    @property
    def icechunk_bucket(self) -> str:
        """Netloc of the icechunk href: the bucket for S3/GCS, the container for Azure."""
        return urlparse(self.icechunk_href).netloc

    @property
    def icechunk_container(self) -> str:
        """Azure alias for :attr:`icechunk_bucket` (Azure names the netloc a container)."""
        return self.icechunk_bucket

    @property
    def icechunk_prefix(self) -> str:
        return urlparse(self.icechunk_href).path.lstrip("/")

    @property
    def icechunk_https_href(self) -> str:
        """Public HTTPS URL for the icechunk store.

        Advertised as the ``icechunk-https`` asset so datasets can be opened
        with only ``pystac`` + ``icechunk`` (no ``dynamical-catalog``); see
        ``icechunk.http_storage``. S3 stores put the region in the domain; GCS
        stores are served from a single ``storage.googleapis.com`` host; Azure
        stores put the storage account in the domain; an ``https://`` store is
        already public HTTPS and is advertised unchanged apart from stripping
        any trailing slash.
        """
        if self.icechunk_scheme == "https":
            return self.icechunk_href.rstrip("/")
        if self.icechunk_scheme == "gs":
            return gs_to_https_url(self.icechunk_href)
        if self.icechunk_scheme == "az":
            assert self.icechunk_account is not None  # _account_matches_scheme
            return az_to_https_url(self.icechunk_href, self.icechunk_account)
        assert self.icechunk_region is not None  # _region_matches_scheme
        return s3_to_https_url(self.icechunk_href, self.icechunk_region)

    @property
    def catalog_url(self) -> str:
        """Prefer production, then staging, then test for runnable examples."""
        return next(
            environment.catalog_url
            for environment in STAC_ENVIRONMENTS
            if environment.name in self.environments
        )

    @property
    def validation_url(self) -> str:
        if self.draft_validation_report_url is not None:
            return str(self.draft_validation_report_url)
        if "staging" in self.environments and "production" not in self.environments:
            return (
                "https://dataset-validation-reports.dynamical.org/"
                f"{self.id}/latest/validation_report.html"
            )
        return f"https://dynamical.org/catalog/{self.id}/validation/"

    def description_details(self, chunking_table: str | None = None) -> str:
        """Long-form prose from ``prose/datasets/{id}.md``.

        ``chunking_table`` is the rendered per-dataset chunk/shard table. If the
        prose references it (every dataset does) but none was computed — the
        store lacks chunk/shard encoding — this raises rather than shipping a
        dataset page with a dangling table.
        """
        text = _load_prose(
            f"datasets/{self.id}.md",
            reformatter_url=self.reformatter_url,
            validation_url=self.validation_url,
        )
        if "{{ chunking_table }}" in text:
            if chunking_table is None:
                raise ValueError(
                    f"{self.id} prose references the chunk/shard table but the "
                    f"store has no chunk/shard encoding to render it"
                )
            text = text.replace("{{ chunking_table }}", chunking_table)
        return text

    @model_validator(mode="after")
    def _environments_are_valid(self) -> CatalogItem:
        for name in self.environments:
            stac_environment(name)
        if len(self.environments) != len(set(self.environments)):
            raise ValueError(
                f"CatalogItem {self.id!r} environments must not contain duplicates"
            )
        return self

    @model_validator(mode="after")
    def _region_matches_scheme(self) -> CatalogItem:
        """``icechunk_region`` is required for S3 stores and absent for the rest."""
        if self.icechunk_scheme == "s3" and self.icechunk_region is None:
            raise ValueError(
                f"CatalogItem {self.id!r} has an s3:// icechunk_href, so it must "
                f"set icechunk_region"
            )
        if self.icechunk_scheme != "s3" and self.icechunk_region is not None:
            raise ValueError(
                f"CatalogItem {self.id!r} has a {self.icechunk_scheme}:// "
                f"icechunk_href, which has no region; leave icechunk_region unset "
                f"(got {self.icechunk_region!r})"
            )
        return self

    @model_validator(mode="after")
    def _account_matches_scheme(self) -> CatalogItem:
        """``icechunk_account`` is required for Azure stores and absent for the rest."""
        if self.icechunk_scheme == "az" and self.icechunk_account is None:
            raise ValueError(
                f"CatalogItem {self.id!r} has an az:// icechunk_href, so it must "
                f"set icechunk_account (the Azure storage account owning the "
                f"container)"
            )
        if self.icechunk_scheme != "az" and self.icechunk_account is not None:
            raise ValueError(
                f"CatalogItem {self.id!r} has a {self.icechunk_scheme}:// "
                f"icechunk_href, which has no storage account; leave "
                f"icechunk_account unset (got {self.icechunk_account!r})"
            )
        return self

    @model_validator(mode="after")
    def _draft_report_is_unreleased(self) -> CatalogItem:
        if (
            "production" in self.environments
            and self.draft_validation_report_url is not None
        ):
            raise ValueError("Production items cannot link a draft validation report")
        return self

    @model_validator(mode="after")
    def _production_items_have_notebooks(self) -> CatalogItem:
        """Every dataset in the production catalog links a real notebook.

        Items outside production are exempt: an unreleased dataset can be
        previewed on stac-staging before its notebook exists, and a test fixture
        has no notebook to write. Adding ``production`` to environments fails
        validation until a notebook is added.
        """
        if "production" in self.environments and not self.notebooks:
            raise ValueError(
                f"CatalogItem {self.id!r} is in the production catalog, so it "
                f"must declare at least one notebook (notebooks may only be "
                f"omitted outside production)"
            )
        return self

    @model_validator(mode="after")
    def _quickstart_slug_matches_id(self) -> CatalogItem:
        for notebook in self.notebooks:
            if notebook.title == _QUICKSTART_TITLE and notebook.slug != self.id:
                raise ValueError(
                    f"Quickstart notebook slug {notebook.slug!r} must equal "
                    f"CatalogItem id {self.id!r}"
                )
        return self

    @model_validator(mode="after")
    def _id_matches_href_path(self) -> CatalogItem:
        first = self.icechunk_prefix.split("/", 1)[0]
        if first != self.id:
            raise ValueError(
                f"id {self.id!r} must be the first path fragment of icechunk_href "
                f"(got {first!r} from {self.icechunk_href!r})"
            )
        return self

    @model_validator(mode="after")
    def _virtual_chunk_container_prefixes_are_supported(self) -> CatalogItem:
        for prefix in self.virtual_chunk_container_prefixes:
            if not prefix.startswith(("s3://", "gs://", "az://", "https://")):
                raise ValueError(
                    f"{self.id} virtual chunk container {prefix!r} must be an "
                    f"s3://, gs://, az:// or https:// URL: dynamical-catalog only "
                    f"authorizes anonymous S3, GCS, Azure and HTTPS virtual chunk "
                    f"access (gs://, az:// and https:// need dynamical-catalog "
                    f">= 1.0.0), so a source on any other backend "
                    f"can be advertised but never read. Extend dynamical-catalog's "
                    f"reader first to use one here."
                )
        return self

    @model_validator(mode="after")
    def _model_id_is_registered(self) -> CatalogItem:
        if self.model_id not in MODELS:
            raise ValueError(
                f"model_id {self.model_id!r} is not registered in MODELS; "
                f"known ids: {sorted(MODELS)}"
            )
        return self

    @model_validator(mode="after")
    def _mirror_names_source(self) -> CatalogItem:
        """A dataset dynamical.org did not produce links the source it mirrors.

        Its collection lists the model's producer and dynamical.org as host, so
        it is a mirror and carries a ``via`` link to ``source``. A dataset
        dynamical.org produced (the test fixtures) is its own source.
        """
        model = MODELS.get(self.model_id)
        if model is None:
            return self  # _model_id_is_registered reports it
        if model.producer != DYNAMICAL_ORG and self.source is None:
            raise ValueError(
                f"CatalogItem {self.id!r} mirrors data produced by "
                f"{model.producer.name}, so it must set source"
            )
        if model.producer == DYNAMICAL_ORG and self.source is not None:
            raise ValueError(
                f"CatalogItem {self.id!r} is produced by dynamical.org, so it "
                f"has no upstream source; leave source unset"
            )
        return self


ECMWF_TERMS = AdditionalTerms(
    href="https://apps.ecmwf.int/datasets/licences/general/",  # type: ignore[arg-type]
    title="ECMWF Terms of Use (additional terms)",
)

ECCC_TERMS = AdditionalTerms(
    href="https://eccc-msc.github.io/open-data/licence/readme_en/",  # type: ignore[arg-type]
    title="ECCC Data Servers End-use Licence (additional terms)",
)

# Cross-model notebook referenced by multiple datasets.
_GFS_AIFS_HDD_NOTEBOOK = DatasetNotebook(
    slug="noaa-gfs+ecmwf-aifs-hdd",
    title="Heating degree days: GFS vs AIFS",
)

_CHIRPS_PRELIMINARY_FINAL_NOTEBOOK = DatasetNotebook(
    slug="ucsb-chc-chirps-analysis",
    title="CHIRPS preliminary and final",
)

# One notebook covers all four GEFS virtual datasets.
_GEFS_VIRTUAL_NOTEBOOK = DatasetNotebook(
    slug="noaa-gefs-forecast-analysis-virtual",
    title="GEFS forecasts and analysis, virtual",
)

# One notebook covers the GFS forecast and analysis virtual datasets.
_GFS_VIRTUAL_NOTEBOOK = DatasetNotebook(
    slug="noaa-gfs-forecast-analysis-virtual",
    title="GFS forecast and analysis, virtual",
)

# One notebook covers the RRFS and REFS virtual datasets.
_RRFS_REFS_VIRTUAL_NOTEBOOK = DatasetNotebook(
    slug="noaa-rrfs-refs-forecast-virtual",
    title="RRFS and REFS forecasts, virtual",
)

# Shared notebook for the MRMS 2-minute analyses.
_MRMS_2_MINUTE_VIRTUAL_NOTEBOOK = DatasetNotebook(
    slug="noaa-mrms-conus-analysis-2-minute-virtual",
    title="MRMS CONUS 2-minute analyses, virtual",
)

# Both ENS 46-day collections link to the notebook for their SUBS replacements.
_ECMWF_IFS_SUBS_46_DAY_NOTEBOOK = DatasetNotebook(
    slug="ecmwf-ifs-subs-forecast-46-day-1-5-degree",
    title="ECMWF IFS SUBS 46-day forecasts (daily and 6-hourly)",
)

# One notebook covers the AIFS Single and AIFS ENS virtual datasets.
_AIFS_VIRTUAL_NOTEBOOK = DatasetNotebook(
    slug="ecmwf-aifs-forecast-virtual",
    title="ECMWF AIFS forecasts, virtual",
)

# One notebook covers the four IFS ENS virtual datasets.
_IFS_ENS_VIRTUAL_NOTEBOOK = DatasetNotebook(
    slug="ecmwf-ifs-ens-forecast-virtual",
    title="ECMWF IFS ENS forecasts, virtual",
)

# One notebook covers the four PARDIG Long-Record and Near-Real-Time datasets.
_PARDIG_NOTEBOOK = DatasetNotebook(
    slug="google-pardig-lr+nrt-analysis",
    title="Google PARDIG Long-Record and Near-Real-Time analyses",
)

# One notebook covers the historical and operational WeatherNext 2 datasets.
_WEATHERNEXT2_NOTEBOOK = DatasetNotebook(
    slug="google-weathernext2-forecast-historical+operational-virtual",
    title="WeatherNext 2 forecasts, historical and operational, virtual",
)

# One notebook covers the four WeatherNext 3 datasets.
_WEATHERNEXT3_NOTEBOOK = DatasetNotebook(
    slug="google-weathernext3-forecast-virtual",
    title="WeatherNext 3 forecasts, virtual",
)


# Upstream sources, rendered as each collection's `via` link.
_NODD_GFS = UpstreamSource(
    href="https://registry.opendata.aws/noaa-gfs-bdp-pds/",  # type: ignore[arg-type]
    title="NOAA GFS on NOAA Open Data Dissemination",
)
_NODD_GEFS = UpstreamSource(
    href="https://registry.opendata.aws/noaa-gefs/",  # type: ignore[arg-type]
    title="NOAA GEFS on NOAA Open Data Dissemination",
)
_NODD_HRRR = UpstreamSource(
    href="https://registry.opendata.aws/noaa-hrrr-pds/",  # type: ignore[arg-type]
    title="NOAA HRRR on NOAA Open Data Dissemination",
)
_NODD_MRMS = UpstreamSource(
    href="https://registry.opendata.aws/noaa-mrms-pds/",  # type: ignore[arg-type]
    title="NOAA MRMS on NOAA Open Data Dissemination",
)
_NODD_RRFS = UpstreamSource(
    href="https://registry.opendata.aws/noaa-rrfs-ops/",  # type: ignore[arg-type]
    title="NOAA RRFS and REFS on NOAA Open Data Dissemination",
)
_ECMWF_OPEN_DATA = UpstreamSource(
    href="https://www.ecmwf.int/en/forecasts/datasets/open-data",  # type: ignore[arg-type]
    title="ECMWF Open Data",
)
_ECMWF_DATA_STORE = UpstreamSource(
    href="https://ecds.ecmwf.int/",  # type: ignore[arg-type]
    title="ECMWF Data Store (ECDS)",
)
_PARDIG_LR = UpstreamSource(
    href="https://developers.google.com/earth-engine/datasets/catalog/projects_gcp-public-data-weathernext_assets_PARDIG_1_LR",  # type: ignore[arg-type]
    title="Google PARDIG Long-Record (LR)",
)
_PARDIG_NRT = UpstreamSource(
    href="https://developers.google.com/earth-engine/datasets/catalog/projects_gcp-public-data-weathernext_assets_PARDIG_1_NRT",  # type: ignore[arg-type]
    title="Google PARDIG Near-Real-Time (NRT)",
)
_WEATHERNEXT2 = UpstreamSource(
    href="https://developers.google.com/earth-engine/datasets/catalog/projects_gcp-public-data-weathernext_assets_weathernext_2_0_0",  # type: ignore[arg-type]
    title="WeatherNext 2 experimental forecast dataset",
)
_WEATHERNEXT3 = UpstreamSource(
    href="https://developers.google.com/weathernext/guides/gcs",  # type: ignore[arg-type]
    title="WeatherNext 3 statistics on Google Cloud Storage",
)
_DWD_OPEN_DATA = UpstreamSource(
    href="https://www.dwd.de/EN/ourservices/opendata/opendata.html",  # type: ignore[arg-type]
    title="DWD Open Data",
)
_IMERG_EARLY = UpstreamSource(
    href="https://disc.gsfc.nasa.gov/datasets/GPM_3IMERGHHE_07/summary",  # type: ignore[arg-type]
    title="GPM IMERG Early Run (GPM_3IMERGHHE) at NASA GES DISC",
)
_IMERG_LATE = UpstreamSource(
    href="https://disc.gsfc.nasa.gov/datasets/GPM_3IMERGHHL_07/summary",  # type: ignore[arg-type]
    title="GPM IMERG Late Run (GPM_3IMERGHHL) at NASA GES DISC",
)
_CHIRPS = UpstreamSource(
    href="https://www.chc.ucsb.edu/data/chirps3",  # type: ignore[arg-type]
    title="CHIRPS v3 at the UCSB Climate Hazards Center",
)
_ECCC_HRDPS = UpstreamSource(
    href="https://eccc-msc.github.io/open-data/msc-data/nwp_hrdps/readme_hrdps-datamart_en/",  # type: ignore[arg-type]
    title="HRDPS on ECCC MSC Open Data",
)


def _quickstart_notebook(slug: str) -> DatasetNotebook:
    """Build the default per-dataset ``{id}.ipynb`` notebook.

    ``CatalogItem._quickstart_slug_matches_id`` enforces that the slug passed
    here matches the owning ``CatalogItem.id``.
    """
    return DatasetNotebook(slug=slug, title=_QUICKSTART_TITLE)


CATALOG_ITEMS: list[CatalogItem] = [
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="noaa-gfs-analysis",
        icechunk_href="s3://dynamical-noaa-gfs/noaa-gfs-analysis/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="noaa-gfs",
        source=_NODD_GFS,
        description_summary=(
            "This analysis dataset is an archive of the model's best estimate "
            "of past weather. It is created by concatenating the first few "
            "hours of each historical forecast to provide a dataset with "
            "dimensions time, latitude, and longitude."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/gfs/analysis/template_config.py",
        examples=(
            _example(
                "Temperature at a place and time",
                'ds = dynamical_catalog.open("noaa-gfs-analysis", chunks=None)\n'
                'ds["temperature_2m"].sel(time="2026-01-01T00", latitude=0, longitude=0)',
            ),
        ),
        notebooks=(_quickstart_notebook("noaa-gfs-analysis"),),
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="noaa-gfs-forecast",
        icechunk_href="s3://dynamical-noaa-gfs/noaa-gfs-forecast/v0.2.7.icechunk/",
        icechunk_region="us-west-2",
        model_id="noaa-gfs",
        source=_NODD_GFS,
        description_summary=(
            "This dataset is an archive of past and present GFS forecasts. "
            "Forecasts are identified by an initialization time (`init_time`) "
            "denoting the start time of the model run. Each forecast steps "
            "forward in time along the `lead_time` dimension."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/gfs/forecast/template_config.py",
        examples=(
            _example(
                "Maximum temperature",
                'ds = dynamical_catalog.open("noaa-gfs-forecast", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2025-01-01T00", latitude=0, longitude=0).max()',
            ),
        ),
        notebooks=(
            _quickstart_notebook("noaa-gfs-forecast"),
            _GFS_AIFS_HDD_NOTEBOOK,
        ),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "0.7.0-0.8.0", "1.0.0-1.0.0"],
        id="noaa-gfs-analysis-virtual",
        icechunk_href="s3://dynamical-noaa-gfs/noaa-gfs-analysis-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-gfs-bdp-pds/",),
        model_id="noaa-gfs",
        source=_NODD_GFS,
        description_summary=(
            "This analysis dataset is an archive of the model's best estimate "
            "of past weather, optimized for spatial (map) access patterns. It "
            "is created by concatenating the shortest available step of each "
            "historical forecast to provide a dataset with dimensions time, "
            "latitude, and longitude.\n\n"
            "Variables on pressure levels and fixed heights above mean sea "
            "level live in the `pressure_level` and "
            "`height_above_mean_sea_level` groups.\n\n"
            "Note: `dynamical-catalog>=0.8.0` (or `zarr>=3.2 icechunk>=2.0 "
            "gribberish>=1.5`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/gfs/analysis_virtual/template_config.py",
        examples=(
            _example(
                "Temperature map",
                'ds = dynamical_catalog.open("noaa-gfs-analysis-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(time="2025-01-01T00")\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level\n"
                "# and height_above_mean_sea_level groups\n"
                'ds_pressure = dynamical_catalog.open("noaa-gfs-analysis-virtual", group="pressure_level", chunks=None)\n'
                'ds_height = dynamical_catalog.open("noaa-gfs-analysis-virtual", group="height_above_mean_sea_level", chunks=None)\n'
                "\n"
                'ds_pressure["temperature"].sel(time="2025-01-01T00", pressure_level=500)',
            ),
        ),
        notebooks=(_GFS_VIRTUAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "0.7.0-0.8.0", "1.0.0-1.0.0"],
        id="noaa-gfs-forecast-virtual",
        icechunk_href="s3://dynamical-noaa-gfs/noaa-gfs-forecast-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-gfs-bdp-pds/",),
        model_id="noaa-gfs",
        source=_NODD_GFS,
        description_summary=(
            "This dataset is an archive of past and present GFS forecasts, "
            "optimized for spatial (map) access "
            "patterns. Forecasts are identified by an initialization time "
            "(`init_time`) denoting the start time of the model run, and step "
            "forward along the `lead_time` dimension. A new forecast is "
            "initialized every 6 hours.\n\n"
            "Variables on pressure levels and fixed heights above mean sea "
            "level live in the `pressure_level` and "
            "`height_above_mean_sea_level` groups.\n\n"
            "Note: `dynamical-catalog>=0.8.0` (or `zarr>=3.2 icechunk>=2.0 "
            "gribberish>=1.5`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/gfs/forecast_virtual/template_config.py",
        examples=(
            _example(
                "Temperature map",
                'ds = dynamical_catalog.open("noaa-gfs-forecast-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2025-01-01T00", lead_time="24h")\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level\n"
                "# and height_above_mean_sea_level groups\n"
                'ds_pressure = dynamical_catalog.open("noaa-gfs-forecast-virtual", group="pressure_level", chunks=None)\n'
                'ds_height = dynamical_catalog.open("noaa-gfs-forecast-virtual", group="height_above_mean_sea_level", chunks=None)\n'
                "\n"
                'ds_pressure["temperature"].sel(init_time="2025-01-01T00", lead_time="24h", pressure_level=500)',
            ),
        ),
        notebooks=(_GFS_VIRTUAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="noaa-gefs-forecast-35-day",
        icechunk_href="s3://dynamical-noaa-gefs/noaa-gefs-forecast-35-day/v0.2.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="noaa-gefs",
        source=_NODD_GEFS,
        description_summary=(
            "This dataset is an archive of past and present GEFS forecasts. "
            "Forecasts are identified by an initialization time (`init_time`) "
            "denoting the start time of the model run as well as by the "
            "`ensemble_member`. Each forecast has a 3 hourly forecast step "
            "along the `lead_time` dimension. This dataset contains only the "
            "00 hour UTC initialization times which produce the full length, "
            "35 day forecast."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/gefs/common_gefs_template_config.py",
        examples=(
            _example(
                "Maximum ensemble temperature",
                'ds = dynamical_catalog.open("noaa-gefs-forecast-35-day", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2025-01-01T00", latitude=0, longitude=0).max()',
            ),
        ),
        notebooks=(_quickstart_notebook("noaa-gefs-forecast-35-day"),),
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="noaa-gefs-analysis",
        icechunk_href="s3://dynamical-noaa-gefs/noaa-gefs-analysis/v0.1.2.icechunk/",
        icechunk_region="us-west-2",
        model_id="noaa-gefs",
        source=_NODD_GEFS,
        description_summary=(
            "This analysis dataset is an archive of the model's best estimate "
            "of past weather. It is created by concatenating the first few "
            "hours of each historical forecast to provide a dataset with "
            "dimensions time, latitude, and longitude."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/gefs/common_gefs_template_config.py",
        examples=(
            _example(
                "Temperature at a place and time",
                'ds = dynamical_catalog.open("noaa-gefs-analysis", chunks=None)\n'
                'ds["temperature_2m"].sel(time="2025-01-01T00", latitude=0, longitude=0)',
            ),
        ),
        notebooks=(_quickstart_notebook("noaa-gefs-analysis"),),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "0.7.0-0.8.0", "1.0.0-1.0.0"],
        id="noaa-gefs-analysis-0-25-degree-virtual",
        icechunk_href="s3://dynamical-noaa-gefs/noaa-gefs-analysis-0-25-degree-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-gefs-pds/",),
        model_id="noaa-gefs",
        source=_NODD_GEFS,
        description_summary=(
            "This analysis dataset is an archive of the model's best estimate "
            "of past weather, optimized for spatial (map) access patterns. It "
            "is created by concatenating the shortest available step of each "
            "historical forecast to provide a dataset with dimensions time, "
            "latitude, and longitude.\n\n"
            "Note: `dynamical-catalog>=0.8.0` (or `zarr>=3.2 icechunk>=2.0 "
            "gribberish>=1.5`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/gefs/analysis_0_25_degree_virtual/template_config.py",
        examples=(
            _example(
                "Temperature map",
                'ds = dynamical_catalog.open("noaa-gefs-analysis-0-25-degree-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(time="2025-01-01T00")',
            ),
        ),
        notebooks=(_GEFS_VIRTUAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "0.7.0-0.8.0", "1.0.0-1.0.0"],
        id="noaa-gefs-forecast-10-day-0-25-degree-virtual",
        icechunk_href="s3://dynamical-noaa-gefs/noaa-gefs-forecast-10-day-0-25-degree-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-gefs-pds/",),
        model_id="noaa-gefs",
        source=_NODD_GEFS,
        description_summary=(
            "This dataset is an archive of past and present GEFS forecasts at "
            "0.25 degree resolution, optimized for spatial (map) access "
            "patterns. Forecasts are identified by an initialization time "
            "(`init_time`) denoting the start time of the model run as well as "
            "by the `ensemble_member`, and step forward 3 hourly along the "
            "`lead_time` dimension out to 10 days.\n\n"
            "Note: `dynamical-catalog>=0.8.0` (or `zarr>=3.2 icechunk>=2.0 "
            "gribberish>=1.5`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/gefs/forecast_10_day_0_25_degree_virtual/template_config.py",
        examples=(
            _example(
                "Ensemble mean temperature map",
                'ds = dynamical_catalog.open("noaa-gefs-forecast-10-day-0-25-degree-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2025-01-01T00", lead_time="24h").mean("ensemble_member")',
            ),
        ),
        notebooks=(_GEFS_VIRTUAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "0.7.0-0.8.0", "1.0.0-1.0.0"],
        id="noaa-gefs-forecast-16-day-0-5-degree-virtual",
        icechunk_href="s3://dynamical-noaa-gefs/noaa-gefs-forecast-16-day-0-5-degree-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-gefs-pds/",),
        model_id="noaa-gefs",
        source=_NODD_GEFS,
        description_summary=(
            "This dataset is an archive of past and present GEFS forecasts at "
            "0.5 degree resolution, optimized for spatial (map) access "
            "patterns. Forecasts are identified by an initialization time "
            "(`init_time`) denoting the start time of the model run as well as "
            "by the `ensemble_member`, and step forward along the `lead_time` "
            "dimension. A new forecast is initialized every 6 hours.\n\n"
            "Variables on pressure levels, model levels and fixed heights above "
            "mean sea level live in the `pressure_level`, `model_level` and "
            "`height_above_mean_sea_level` groups.\n\n"
            "Note: `dynamical-catalog>=0.8.0` (or `zarr>=3.2 icechunk>=2.2.2 "
            "gribberish>=1.5`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/gefs/forecast_16_day_0_5_degree_virtual/template_config.py",
        examples=(
            _example(
                "Ensemble mean temperature map",
                'ds = dynamical_catalog.open("noaa-gefs-forecast-16-day-0-5-degree-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2025-01-01T00", lead_time="24h").mean("ensemble_member")\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level, model_level\n"
                "# and height_above_mean_sea_level groups\n"
                'ds_pressure = dynamical_catalog.open("noaa-gefs-forecast-16-day-0-5-degree-virtual", group="pressure_level", chunks=None)\n'
                'ds_model = dynamical_catalog.open("noaa-gefs-forecast-16-day-0-5-degree-virtual", group="model_level", chunks=None)\n'
                'ds_height = dynamical_catalog.open("noaa-gefs-forecast-16-day-0-5-degree-virtual", group="height_above_mean_sea_level", chunks=None)\n'
                "\n"
                'ds_pressure["geopotential_height"].sel(init_time="2025-01-01T00", lead_time="24h", pressure_level=500).mean("ensemble_member")',
            ),
        ),
        notebooks=(_GEFS_VIRTUAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "0.7.0-0.8.0", "1.0.0-1.0.0"],
        id="noaa-gefs-forecast-35-day-0-5-degree-virtual",
        icechunk_href="s3://dynamical-noaa-gefs/noaa-gefs-forecast-35-day-0-5-degree-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-gefs-pds/",),
        model_id="noaa-gefs",
        source=_NODD_GEFS,
        description_summary=(
            "This dataset is an archive of past and present GEFS forecasts at "
            "0.5 degree resolution, optimized for spatial (map) access "
            "patterns. Forecasts are identified by an initialization time "
            "(`init_time`) denoting the start time of the model run as well as "
            "by the `ensemble_member`, and step forward along the `lead_time` "
            "dimension. This dataset contains only the 00 hour UTC initialization times, which produce the full length 35 day forecast.\n\n"
            "Variables on pressure levels, model levels and fixed heights above "
            "mean sea level live in the `pressure_level`, `model_level` and "
            "`height_above_mean_sea_level` groups.\n\n"
            "Note: `dynamical-catalog>=0.8.0` (or `zarr>=3.2 icechunk>=2.2.2 "
            "gribberish>=1.5`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/gefs/forecast_35_day_0_5_degree_virtual/template_config.py",
        examples=(
            _example(
                "Ensemble mean temperature map",
                'ds = dynamical_catalog.open("noaa-gefs-forecast-35-day-0-5-degree-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2025-01-01T00", lead_time="24h").mean("ensemble_member")\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level, model_level\n"
                "# and height_above_mean_sea_level groups\n"
                'ds_pressure = dynamical_catalog.open("noaa-gefs-forecast-35-day-0-5-degree-virtual", group="pressure_level", chunks=None)\n'
                'ds_model = dynamical_catalog.open("noaa-gefs-forecast-35-day-0-5-degree-virtual", group="model_level", chunks=None)\n'
                'ds_height = dynamical_catalog.open("noaa-gefs-forecast-35-day-0-5-degree-virtual", group="height_above_mean_sea_level", chunks=None)\n'
                "\n"
                'ds_pressure["geopotential_height"].sel(init_time="2025-01-01T00", lead_time="24h", pressure_level=500).mean("ensemble_member")',
            ),
        ),
        notebooks=(_GEFS_VIRTUAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "0.7.0-0.8.0", "1.0.0-1.0.0"],
        id="noaa-hrrr-forecast-18-hour-virtual",
        icechunk_href="s3://dynamical-noaa-hrrr/noaa-hrrr-forecast-18-hour-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-hrrr-bdp-pds/",),
        model_id="noaa-hrrr",
        source=_NODD_HRRR,
        description_summary=(
            "This dataset is an archive of past and present HRRR forecasts, "
            "optimized for spatial (map) access patterns. Forecasts are "
            "identified by an initialization time (`init_time`) denoting the "
            "start time of the model run, and step forward hourly along the "
            "`lead_time` dimension out to 18 hours. A new forecast is "
            "initialized every hour.\n\n"
            "This dataset uses the native HRRR Lambert Conformal Conic "
            "projection, with spatial indexing along the `x` and `y` "
            "dimensions. The example notebook shows how to use the embedded "
            "spatial reference to select geographic areas of interest.\n\n"
            "Note: `dynamical-catalog>=0.8.0` (or `zarr>=3.2 icechunk>=2.0 "
            "gribberish>=1.5`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/hrrr/forecast_18_hour_virtual/template_config.py",
        examples=(
            _example(
                "Temperature map",
                'ds = dynamical_catalog.open("noaa-hrrr-forecast-18-hour-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2025-01-01T00", lead_time="12h")\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level and model_level groups\n"
                'ds_pressure = dynamical_catalog.open("noaa-hrrr-forecast-18-hour-virtual", group="pressure_level", chunks=None)\n'
                'ds_model = dynamical_catalog.open("noaa-hrrr-forecast-18-hour-virtual", group="model_level", chunks=None)\n'
                "\n"
                'ds_pressure["temperature"].sel(pressure_level=500)',
            ),
        ),
        notebooks=(_quickstart_notebook("noaa-hrrr-forecast-18-hour-virtual"),),
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="noaa-hrrr-forecast-48-hour",
        icechunk_href="s3://dynamical-noaa-hrrr/noaa-hrrr-forecast-48-hour/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="noaa-hrrr",
        source=_NODD_HRRR,
        description_summary=(
            "This dataset is an archive of past and present HRRR forecasts. "
            "Forecasts are identified by an initialization time (`init_time`) "
            "denoting the start time of the model run. Each forecast has an "
            "hourly forecast step along the `lead_time` dimension. This "
            "dataset contains only the 00, 06, 12, and 18 hour UTC "
            "initialization times which produce the full length, 48 hour "
            "forecast.\n\nThis dataset uses the native HRRR Lambert Conformal "
            "Conic projection, with spatial indexing along the `x` and `y` "
            "dimensions. The example notebook shows how to use the embedded "
            "spatial reference to select geographic areas of interest."
        ),
        reformatter_url=REFORMATTERS_REPO,
        examples=(
            _example(
                "Maximum temperature",
                'ds = dynamical_catalog.open("noaa-hrrr-forecast-48-hour", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2025-01-01T00", x=0, y=0, method="nearest").max()',
            ),
        ),
        notebooks=(_quickstart_notebook("noaa-hrrr-forecast-48-hour"),),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "0.7.0-0.8.0", "1.0.0-1.0.0"],
        id="noaa-hrrr-forecast-48-hour-virtual",
        icechunk_href="s3://dynamical-noaa-hrrr/noaa-hrrr-forecast-48-hour-virtual/v0.5.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-hrrr-bdp-pds/",),
        model_id="noaa-hrrr",
        source=_NODD_HRRR,
        description_summary=(
            "This dataset is an archive of past and present HRRR forecasts, "
            "optimized for spatial (map) access patterns. Forecasts are "
            "identified by an initialization time (`init_time`) denoting the "
            "start time of the model run, and step forward hourly along the "
            "`lead_time` dimension out to 48 hours. This dataset contains only "
            "the 00, 06, 12, and 18 hour UTC initialization times which produce "
            "the full length, 48 hour forecast.\n\n"
            "This dataset uses the native HRRR Lambert Conformal Conic "
            "projection, with spatial indexing along the `x` and `y` "
            "dimensions. The example notebook shows how to use the embedded "
            "spatial reference to select geographic areas of interest.\n\n"
            "Note: `dynamical-catalog>=0.8.0` (or `zarr>=3.2 icechunk>=2.0 "
            "gribberish>=1.5`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/hrrr/forecast_48_hour_virtual/template_config.py",
        examples=(
            _example(
                "Temperature map",
                'ds = dynamical_catalog.open("noaa-hrrr-forecast-48-hour-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2025-01-01T00", lead_time="24h")\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level and model_level groups\n"
                'ds_pressure = dynamical_catalog.open("noaa-hrrr-forecast-48-hour-virtual", group="pressure_level", chunks=None)\n'
                'ds_model = dynamical_catalog.open("noaa-hrrr-forecast-48-hour-virtual", group="model_level", chunks=None)\n'
                "\n"
                'ds_pressure["temperature"].sel(pressure_level=500)',
            ),
        ),
        notebooks=(_quickstart_notebook("noaa-hrrr-forecast-48-hour-virtual"),),
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="noaa-hrrr-analysis",
        icechunk_href="s3://dynamical-noaa-hrrr/noaa-hrrr-analysis/v0.2.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="noaa-hrrr",
        source=_NODD_HRRR,
        description_summary=(
            "This analysis dataset is an archive of the model's best estimate "
            "of past weather. It is created by concatenating the first hour "
            "of each historical forecast to provide a dataset with dimensions "
            "time, x, and y.\n\nThis dataset uses the native HRRR Lambert "
            "Conformal Conic projection, with spatial indexing along the `x` "
            "and `y` dimensions. The example notebook shows how to use the "
            "embedded spatial reference to select geographic areas of "
            "interest."
        ),
        reformatter_url=REFORMATTERS_REPO,
        examples=(
            _example(
                "Temperature at a place and time",
                'ds = dynamical_catalog.open("noaa-hrrr-analysis", chunks=None)\n'
                'ds["temperature_2m"].sel(time="2025-01-01T00", x=0, y=0, method="nearest")',
            ),
        ),
        notebooks=(_quickstart_notebook("noaa-hrrr-analysis"),),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "0.7.0-0.8.0", "1.0.0-1.0.0"],
        id="noaa-rtma-analysis-virtual",
        icechunk_href="s3://dynamical-noaa-rtma/noaa-rtma-analysis-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-rtma-pds/",),
        model_id="noaa-rtma",
        source=UpstreamSource(
            href="https://registry.opendata.aws/noaa-rtma/",  # type: ignore[arg-type]
            title="NOAA RTMA on NOAA Open Data Dissemination",
        ),
        description_summary=(
            "This analysis dataset provides near-surface weather fields on spatial "
            "dimensions `x` and `y`, with new analyses appended along the `time` "
            "dimension as they become available. This virtual dataset references "
            "NOAA's GRIB files and is optimized for spatial (map) access."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/rtma/analysis_virtual/template_config.py",
        examples=(
            _example(
                "Temperature map",
                'ds = dynamical_catalog.open("noaa-rtma-analysis-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(time="2025-01-01T00")',
            ),
        ),
        notebooks=(
            DatasetNotebook(
                slug="noaa-rtma-rtma-ru-urma-analysis-virtual",
                title="RTMA, RTMA-RU and URMA analyses",
            ),
        ),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "0.7.0-0.8.0", "1.0.0-1.0.0"],
        id="noaa-rtma-ru-analysis-virtual",
        icechunk_href="s3://dynamical-noaa-rtma/noaa-rtma-ru-analysis-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-rtma-pds/",),
        model_id="noaa-rtma",
        source=UpstreamSource(
            href="https://registry.opendata.aws/noaa-rtma/",  # type: ignore[arg-type]
            title="NOAA RTMA on NOAA Open Data Dissemination",
        ),
        description_summary=(
            "This analysis dataset provides near-surface weather fields on spatial "
            "dimensions `x` and `y`, with new analyses appended along the `time` "
            "dimension as they become available. This virtual dataset references "
            "NOAA's GRIB files and is optimized for spatial (map) access."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/rtma_ru/analysis_virtual/template_config.py",
        examples=(
            _example(
                "Temperature map",
                'ds = dynamical_catalog.open("noaa-rtma-ru-analysis-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(time="2025-01-01T00:15")',
            ),
        ),
        notebooks=(
            DatasetNotebook(
                slug="noaa-rtma-rtma-ru-urma-analysis-virtual",
                title="RTMA, RTMA-RU and URMA analyses",
            ),
        ),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "0.7.0-0.8.0", "1.0.0-1.0.0"],
        id="noaa-urma-analysis-virtual",
        icechunk_href="s3://dynamical-noaa-urma/noaa-urma-analysis-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-urma-pds/",),
        model_id="noaa-urma",
        source=UpstreamSource(
            href="https://registry.opendata.aws/noaa-rtma/",  # type: ignore[arg-type]
            title="NOAA URMA on NOAA Open Data Dissemination",
        ),
        description_summary=(
            "This analysis dataset provides near-surface weather fields on spatial "
            "dimensions `x` and `y`, with new analyses appended along the `time` "
            "dimension as they become available. This virtual dataset references "
            "NOAA's GRIB files and is optimized for spatial (map) access."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/urma/analysis_virtual/template_config.py",
        examples=(
            _example(
                "Temperature map",
                'ds = dynamical_catalog.open("noaa-urma-analysis-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(time="2025-01-01T00")',
            ),
        ),
        notebooks=(
            DatasetNotebook(
                slug="noaa-rtma-rtma-ru-urma-analysis-virtual",
                title="RTMA, RTMA-RU and URMA analyses",
            ),
        ),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "0.7.0-0.8.0", "1.0.0-1.0.0"],
        id="noaa-hrrr-analysis-virtual",
        icechunk_href="s3://dynamical-noaa-hrrr/noaa-hrrr-analysis-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-hrrr-bdp-pds/",),
        model_id="noaa-hrrr",
        source=_NODD_HRRR,
        description_summary=(
            "This analysis dataset is an archive of the model's best estimate "
            "of past weather, optimized for spatial (map) access patterns. It "
            "is created by concatenating the first hour of each historical "
            "forecast to provide a dataset with dimensions time, x, and y.\n\n"
            "This dataset uses the native HRRR Lambert Conformal Conic "
            "projection, with spatial indexing along the `x` and `y` "
            "dimensions. The example notebook shows how to use the embedded "
            "spatial reference to select geographic areas of interest.\n\n"
            "Note: `dynamical-catalog>=0.8.0` (or `zarr>=3.2 icechunk>=2.0 "
            "gribberish>=1.5`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/hrrr/analysis_virtual/template_config.py",
        examples=(
            _example(
                "Temperature map",
                'ds = dynamical_catalog.open("noaa-hrrr-analysis-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(time="2025-01-01T00")\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level and model_level groups\n"
                'ds_pressure = dynamical_catalog.open("noaa-hrrr-analysis-virtual", group="pressure_level", chunks=None)\n'
                'ds_model = dynamical_catalog.open("noaa-hrrr-analysis-virtual", group="model_level", chunks=None)\n'
                "\n"
                'ds_pressure["temperature"].sel(pressure_level=500)',
            ),
        ),
        notebooks=(_quickstart_notebook("noaa-hrrr-analysis-virtual"),),
    ),
    CatalogItem(
        environments=["production", "staging", "test"],
        id="noaa-rrfs-forecast-sub-hourly-virtual",
        icechunk_href="s3://dynamical-noaa-rrfs/noaa-rrfs-forecast-sub-hourly-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-rrfs-ops-pds/",),
        model_id="noaa-rrfs",
        source=_NODD_RRFS,
        description_summary=(
            "This dataset is an archive of past and present RRFS forecasts, "
            "optimized for spatial (map) access patterns. Forecasts are "
            "identified by an initialization time (`init_time`) denoting the "
            "start time of the model run, and step forward every 15 minutes "
            "along the `lead_time` dimension.\n\n"
            "This dataset uses the native RRFS Lambert Conformal Conic "
            "projection, with spatial indexing along the `x` and `y` "
            "dimensions. The example notebook shows how to use the embedded "
            "spatial reference to select geographic areas of interest.\n\n"
            "Note: `dynamical-catalog>=1.0.1` and `gribberish>=1.8.4` (or "
            "`zarr>=3.2 icechunk>=2.0 gribberish>=1.8.4`) are required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/rrfs/forecast_sub_hourly_virtual/template_config.py",
        examples=(
            _example(
                "Reflectivity map",
                'ds = dynamical_catalog.open("noaa-rrfs-forecast-sub-hourly-virtual", chunks=None)\n'
                'ds["composite_reflectivity"].sel(init_time="2026-09-16T12", lead_time="2h15min")',
                min_version="1.0.1",  # gribberish>=1.8.4
            ),
        ),
        notebooks=(_RRFS_REFS_VIRTUAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test"],
        id="noaa-rrfs-forecast-18-hour-virtual",
        icechunk_href="s3://dynamical-noaa-rrfs/noaa-rrfs-forecast-18-hour-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-rrfs-ops-pds/",),
        model_id="noaa-rrfs",
        source=_NODD_RRFS,
        description_summary=(
            "This dataset is an archive of past and present RRFS forecasts, "
            "optimized for spatial (map) access patterns. Forecasts are "
            "identified by an initialization time (`init_time`) denoting the "
            "start time of the model run, and step forward hourly along the "
            "`lead_time` dimension out to 18 hours.\n\n"
            "This dataset uses the native RRFS Lambert Conformal Conic "
            "projection, with spatial indexing along the `x` and `y` "
            "dimensions. The example notebook shows how to use the embedded "
            "spatial reference to select geographic areas of interest.\n\n"
            "Variables on pressure levels, fixed heights above mean sea "
            "level and soil depths live in the `pressure_level`, "
            "`height_above_mean_sea_level` and `depth_below_ground` groups.\n\n"
            "Note: `dynamical-catalog>=1.0.1` and `gribberish>=1.8.4` (or "
            "`zarr>=3.2 icechunk>=2.0 gribberish>=1.8.4`) are required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/rrfs/forecast_18_hour_virtual/template_config.py",
        examples=(
            _example(
                "Temperature map",
                'ds = dynamical_catalog.open("noaa-rrfs-forecast-18-hour-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-09-16T12", lead_time="12h")\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level,\n"
                "# height_above_mean_sea_level and depth_below_ground groups\n"
                'ds_pressure = dynamical_catalog.open("noaa-rrfs-forecast-18-hour-virtual", group="pressure_level", chunks=None)\n'
                "\n"
                'ds_pressure["temperature"].sel(init_time="2026-09-16T12", lead_time="12h", pressure_level=500)',
                min_version="1.0.1",  # gribberish>=1.8.4
            ),
        ),
        notebooks=(_RRFS_REFS_VIRTUAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test"],
        id="noaa-rrfs-forecast-84-hour-virtual",
        icechunk_href="s3://dynamical-noaa-rrfs/noaa-rrfs-forecast-84-hour-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-rrfs-ops-pds/",),
        model_id="noaa-rrfs",
        source=_NODD_RRFS,
        description_summary=(
            "This dataset is an archive of past and present RRFS forecasts, "
            "optimized for spatial (map) access patterns. Forecasts are "
            "identified by an initialization time (`init_time`) denoting the "
            "start time of the model run, and step forward hourly along the "
            "`lead_time` dimension out to 84 hours.\n\n"
            "This dataset uses the native RRFS Lambert Conformal Conic "
            "projection, with spatial indexing along the `x` and `y` "
            "dimensions. The example notebook shows how to use the embedded "
            "spatial reference to select geographic areas of interest.\n\n"
            "Variables on pressure levels, fixed heights above mean sea "
            "level and soil depths live in the `pressure_level`, "
            "`height_above_mean_sea_level` and `depth_below_ground` groups.\n\n"
            "Note: `dynamical-catalog>=1.0.1` and `gribberish>=1.8.4` (or "
            "`zarr>=3.2 icechunk>=2.0 gribberish>=1.8.4`) are required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/rrfs/forecast_84_hour_virtual/template_config.py",
        examples=(
            _example(
                "Temperature map",
                'ds = dynamical_catalog.open("noaa-rrfs-forecast-84-hour-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-09-16T12", lead_time="12h")\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level,\n"
                "# height_above_mean_sea_level and depth_below_ground groups\n"
                'ds_pressure = dynamical_catalog.open("noaa-rrfs-forecast-84-hour-virtual", group="pressure_level", chunks=None)\n'
                "\n"
                'ds_pressure["temperature"].sel(init_time="2026-09-16T12", lead_time="12h", pressure_level=500)',
                min_version="1.0.1",  # gribberish>=1.8.4
            ),
        ),
        notebooks=(_RRFS_REFS_VIRTUAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test"],
        id="noaa-rrfs-ens-forecast-virtual",
        icechunk_href="s3://dynamical-noaa-rrfs-ens/noaa-rrfs-ens-forecast-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-rrfs-ops-pds/",),
        model_id="noaa-rrfs-ens",
        source=_NODD_RRFS,
        description_summary=(
            "This dataset is an archive of past and present RRFS ensemble "
            "forecasts, optimized for spatial (map) access patterns. "
            "Forecasts are identified by an initialization time (`init_time`) "
            "denoting the start time of the model run, and step forward hourly "
            "along the `lead_time` dimension out to 60 hours. Each forecast "
            "has six members along the `ensemble_member` dimension: member 0 "
            "is the deterministic RRFS forecast and members 1 to 5 are "
            "perturbed.\n\n"
            "This dataset uses the native RRFS Lambert Conformal Conic "
            "projection, with spatial indexing along the `x` and `y` "
            "dimensions. The example notebook shows how to use the embedded "
            "spatial reference to select geographic areas of interest.\n\n"
            "Variables on pressure levels live in the `pressure_level` group.\n\n"
            "Note: `dynamical-catalog>=1.0.1` and `gribberish>=1.8.4` (or "
            "`zarr>=3.2 icechunk>=2.0 gribberish>=1.8.4`) are required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/rrfs_ens/forecast_virtual/template_config.py",
        examples=(
            _example(
                "Temperature map",
                'ds = dynamical_catalog.open("noaa-rrfs-ens-forecast-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-09-16T12", lead_time="24h", ensemble_member=0)\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level group\n"
                'ds_pressure = dynamical_catalog.open("noaa-rrfs-ens-forecast-virtual", group="pressure_level", chunks=None)\n'
                "\n"
                'ds_pressure["temperature"].sel(init_time="2026-09-16T12", lead_time="24h", pressure_level=500).mean("ensemble_member")',
                min_version="1.0.1",  # gribberish>=1.8.4
            ),
        ),
        notebooks=(_RRFS_REFS_VIRTUAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test"],
        id="noaa-refs-forecast-hourly-virtual",
        icechunk_href="s3://dynamical-noaa-refs/noaa-refs-forecast-hourly-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-rrfs-ops-pds/",),
        model_id="noaa-refs",
        source=_NODD_RRFS,
        description_summary=(
            "This dataset is an archive of past and present REFS ensemble "
            "products, optimized for spatial (map) access patterns. Forecasts "
            "are identified by an initialization time (`init_time`) denoting "
            "the start time of the model run, and step forward hourly along "
            "the `lead_time` dimension from 1 hour out to 60 hours.\n\n"
            "Ensemble means and standard deviations are stored along the "
            "`statistic` dimension. Other products, such as probabilities of "
            "exceeding a threshold, are separate variables.\n\n"
            "This dataset uses the native RRFS Lambert Conformal Conic "
            "projection, with spatial indexing along the `x` and `y` "
            "dimensions. The example notebook shows how to use the embedded "
            "spatial reference to select geographic areas of interest.\n\n"
            "Note: `dynamical-catalog>=1.0.1` and `gribberish>=1.8.4` (or "
            "`zarr>=3.2 icechunk>=2.0 gribberish>=1.8.4`) are required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/refs/forecast_hourly_virtual/template_config.py",
        examples=(
            _example(
                "Temperature map",
                'ds = dynamical_catalog.open("noaa-refs-forecast-hourly-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-09-16T12", lead_time="24h", statistic="mean")',
                min_version="1.0.1",  # gribberish>=1.8.4
            ),
        ),
        notebooks=(_RRFS_REFS_VIRTUAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test"],
        id="noaa-refs-forecast-3-hourly-virtual",
        icechunk_href="s3://dynamical-noaa-refs/noaa-refs-forecast-3-hourly-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-rrfs-ops-pds/",),
        model_id="noaa-refs",
        source=_NODD_RRFS,
        description_summary=(
            "This dataset is an archive of past and present REFS ensemble "
            "products, optimized for spatial (map) access patterns. Forecasts "
            "are identified by an initialization time (`init_time`) denoting "
            "the start time of the model run, and step forward every 3 hours "
            "along the `lead_time` dimension from 3 hours out to 60 hours.\n\n"
            "Ensemble means and standard deviations are stored along the "
            "`statistic` dimension. Other products, such as probabilities of "
            "exceeding a threshold, are separate variables.\n\n"
            "This dataset uses the native RRFS Lambert Conformal Conic "
            "projection, with spatial indexing along the `x` and `y` "
            "dimensions. The example notebook shows how to use the embedded "
            "spatial reference to select geographic areas of interest.\n\n"
            "Note: `dynamical-catalog>=1.0.1` and `gribberish>=1.8.4` (or "
            "`zarr>=3.2 icechunk>=2.0 gribberish>=1.8.4`) are required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/noaa/refs/forecast_3_hourly_virtual/template_config.py",
        examples=(
            _example(
                "Precipitation map",
                'ds = dynamical_catalog.open("noaa-refs-forecast-3-hourly-virtual", chunks=None)\n'
                'ds["total_precipitation_3_hour_surface"].sel(init_time="2026-09-16T12", lead_time="24h", statistic="mean")',
                min_version="1.0.1",  # gribberish>=1.8.4
            ),
        ),
        notebooks=(_RRFS_REFS_VIRTUAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="noaa-mrms-conus-analysis-hourly",
        icechunk_href="s3://dynamical-noaa-mrms/noaa-mrms-conus-analysis-hourly/v0.3.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="noaa-mrms",
        source=_NODD_MRMS,
        description_summary=(
            "This analysis dataset is an archive of MRMS radar and "
            "multi-sensor precipitation and weather analyses over the "
            "contiguous United States (CONUS)."
        ),
        reformatter_url=REFORMATTERS_REPO,
        examples=(
            _example(
                "Precipitation at a place and time",
                'ds = dynamical_catalog.open("noaa-mrms-conus-analysis-hourly", chunks=None)\n'
                'ds["precipitation_surface"].sel(time="2026-01-01T00", latitude=40, longitude=-90, method="nearest")',
            ),
        ),
        notebooks=(_quickstart_notebook("noaa-mrms-conus-analysis-hourly"),),
    ),
    CatalogItem(
        environments=["production", "staging", "test"],
        id="noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual",
        icechunk_href=(
            "s3://dynamical-noaa-mrms/"
            "noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual/v0.1.0.icechunk/"
        ),
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-mrms-pds/",),
        model_id="noaa-mrms",
        source=_NODD_MRMS,
        description_summary=(
            "This dataset provides instantaneous azimuthal shear and trailing "
            "rotation tracks over the contiguous United States on the native "
            "0.005-degree grid at two-minute intervals. The "
            "[0.01° dataset](https://dynamical.org/catalog/noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual/) "
            "provides reflectivity, precipitation, hail and other radar products.\n\n"
            "Note: `dynamical-catalog>=1.0.1` and `gribberish>=1.8.4` (or "
            "`zarr>=3.2 icechunk>=2.0 gribberish>=1.8.4`) are required."
        ),
        reformatter_url=(
            f"{REFORMATTERS_ROOT}/noaa/mrms/conus_analysis_2_minute_virtual/"
            "grid_005/template_config.py"
        ),
        examples=(
            _example(
                "Low-level azimuthal shear at a place and time",
                'ds = dynamical_catalog.open("noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual", chunks=None)\n'
                'ds["azimuthal_shear_0_2000m"].sel(time="2024-04-28T02:00:00", latitude=35.2, longitude=-97.4, method="nearest")',
                min_version="1.0.1",  # Older releases pin incompatible GRIB decoders.
            ),
        ),
        notebooks=(_MRMS_2_MINUTE_VIRTUAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test"],
        id="noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual",
        icechunk_href=(
            "s3://dynamical-noaa-mrms/"
            "noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual/v0.1.0.icechunk/"
        ),
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("s3://noaa-mrms-pds/",),
        model_id="noaa-mrms",
        source=_NODD_MRMS,
        description_summary=(
            "This dataset provides two-minute radar analyses over the contiguous "
            "United States on the native 0.01-degree grid, including reflectivity, "
            "precipitation, and hail products. The "
            "[0.005° dataset](https://dynamical.org/catalog/noaa-mrms-conus-analysis-2-minute-0-005-degree-virtual/) "
            "provides azimuthal shear and rotation tracks at higher resolution.\n\n"
            "Note: `dynamical-catalog>=1.0.1` and `gribberish>=1.8.4` (or "
            "`zarr>=3.2 icechunk>=2.0 gribberish>=1.8.4`) are required."
        ),
        reformatter_url=(
            f"{REFORMATTERS_ROOT}/noaa/mrms/conus_analysis_2_minute_virtual/"
            "grid_01/template_config.py"
        ),
        examples=(
            _example(
                "Low-level reflectivity near Sulphur, Oklahoma",
                'ds = dynamical_catalog.open("noaa-mrms-conus-analysis-2-minute-0-01-degree-virtual", chunks=None)\n'
                'ds["reflectivity_at_lowest_altitude"].sel(time="2024-04-28T03:28:00", latitude=34.5, longitude=-96.97, method="nearest")',
                min_version="1.0.1",  # Older releases pin incompatible GRIB decoders.
            ),
        ),
        notebooks=(_MRMS_2_MINUTE_VIRTUAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="ecmwf-aifs-single-forecast",
        icechunk_href="s3://dynamical-ecmwf-aifs-single/ecmwf-aifs-single-forecast/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="ecmwf-aifs-single",
        source=_ECMWF_OPEN_DATA,
        description_summary=(
            "This dataset is an archive of past and present ECMWF AIFS Single "
            "forecasts. Forecasts are identified by an initialization time "
            "(`init_time`) denoting the start time of the model run. Each "
            "forecast steps forward in time along the `lead_time` dimension, "
            "from 0 to 360 hours (15 days) at a 6 hourly step."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ecmwf/aifs_single/forecast/template_config.py",
        examples=(
            _example(
                "Maximum temperature",
                'ds = dynamical_catalog.open("ecmwf-aifs-single-forecast", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2025-01-01T00", latitude=0, longitude=0).max()',
            ),
        ),
        notebooks=(
            _quickstart_notebook("ecmwf-aifs-single-forecast"),
            _GFS_AIFS_HDD_NOTEBOOK,
        ),
        additional_terms=ECMWF_TERMS,
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="ecmwf-aifs-single-forecast-virtual",
        icechunk_href="s3://dynamical-ecmwf-aifs-single/ecmwf-aifs-single-forecast-virtual/v0.2.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=(
            "gs://ecmwf-open-data/",
            "s3://ecmwf-forecasts/",
        ),
        model_id="ecmwf-aifs-single",
        source=_ECMWF_OPEN_DATA,
        description_summary=(
            "This dataset is an archive of past and present ECMWF AIFS Single "
            "forecasts, optimized for spatial (map) access patterns. Forecasts "
            "are identified by an initialization time (`init_time`) denoting "
            "the start time of the model run, and step forward along the "
            "`lead_time` dimension from 0 to 360 hours (15 days) at a 6 hourly "
            "step.\n\n"
            "Chunks reference the bytes of ECMWF's original GRIB files and are "
            "decoded on read, so this archive carries every variable ECMWF "
            "publishes for AIFS Single. Surface and single-level variables are "
            "at the dataset root; variables carried on pressure levels are in "
            "the `pressure_level` group.\n\n"
            "Note: `dynamical-catalog>=1.0.0` (or `zarr>=3.2 icechunk>=2.0 "
            "gribberish>=1.5`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ecmwf/aifs_single/forecast_virtual/template_config.py",
        examples=(
            _example(
                "Temperature map",
                'ds = dynamical_catalog.open("ecmwf-aifs-single-forecast-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-03-01T00", lead_time="24h")\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level group\n"
                'ds_pressure = dynamical_catalog.open("ecmwf-aifs-single-forecast-virtual", group="pressure_level", chunks=None)\n'
                'ds_pressure["geopotential_height"].sel(pressure_level=500)',
                min_version="1.0.0",  # gs:// virtual chunk container
            ),
        ),
        notebooks=(_AIFS_VIRTUAL_NOTEBOOK,),
        additional_terms=ECMWF_TERMS,
        # Not in the legacy environments: dynamical-catalog <= 0.8.0 rejects
        # the gs:// virtual chunk container and parses every collection up
        # front, so listing it in their roots would make every dataset
        # unopenable for those releases.
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="ecmwf-aifs-ens-forecast",
        icechunk_href="s3://dynamical-ecmwf-aifs-ens/ecmwf-aifs-ens-forecast/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="ecmwf-aifs-ens",
        source=_ECMWF_OPEN_DATA,
        description_summary=(
            "This dataset is an archive of past and present ECMWF AIFS ENS "
            "forecasts. Forecasts are identified by an initialization time "
            "(`init_time`) denoting the start time of the model run, as well "
            "as by the `ensemble_member`. Each forecast steps forward in time "
            "along the `lead_time` dimension."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ecmwf/aifs_ens/forecast/template_config.py",
        examples=(
            _example(
                "Maximum ensemble temperature",
                'ds = dynamical_catalog.open("ecmwf-aifs-ens-forecast", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2025-08-01T00", latitude=0, longitude=0).max()',
            ),
        ),
        notebooks=(_quickstart_notebook("ecmwf-aifs-ens-forecast"),),
        additional_terms=ECMWF_TERMS,
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="ecmwf-aifs-ens-forecast-virtual",
        icechunk_href="s3://dynamical-ecmwf-aifs-ens/ecmwf-aifs-ens-forecast-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=("gs://ecmwf-open-data/",),
        model_id="ecmwf-aifs-ens",
        source=_ECMWF_OPEN_DATA,
        description_summary=(
            "This dataset is an archive of past and present ECMWF AIFS ENS "
            "forecasts, optimized for spatial (map) access patterns. "
            "Forecasts are identified by an initialization time (`init_time`) "
            "denoting the start time of the model run as well as by the "
            "`ensemble_member`, and step forward along the `lead_time` "
            "dimension out to 15 days. A new forecast is initialized every 6 "
            "hours.\n\n"
            "Variables on pressure levels live in the `pressure_level` "
            "group.\n\n"
            "Note: `dynamical-catalog>=1.0.0` (or `zarr>=3.2 icechunk>=2.0 "
            "gribberish>=1.7`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ecmwf/aifs_ens/forecast_virtual/template_config.py",
        examples=(
            _example(
                "Global average temperature, control member",
                'ds = dynamical_catalog.open("ecmwf-aifs-ens-forecast-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-11-01T00", lead_time="24h", ensemble_member=0).mean()\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level group\n"
                'ds_pressure = dynamical_catalog.open("ecmwf-aifs-ens-forecast-virtual", group="pressure_level", chunks=None)\n'
                'ds_pressure["geopotential_height"].sel(init_time="2026-11-01T00", lead_time="120h", pressure_level=500, ensemble_member=0).mean()',
                min_version="1.0.0",  # gs:// virtual chunk container
            ),
        ),
        notebooks=(_AIFS_VIRTUAL_NOTEBOOK,),
        additional_terms=ECMWF_TERMS,
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="ecmwf-ifs-ens-forecast-15-day-0-25-degree",
        icechunk_href="s3://dynamical-ecmwf-ifs-ens/ecmwf-ifs-ens-forecast-15-day-0-25-degree/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="ecmwf-ifs-ens",
        source=_ECMWF_OPEN_DATA,
        description_summary=(
            "This dataset is an archive of past and present ECMWF IFS ENS "
            "forecasts. Forecasts are identified by an initialization time "
            "(`init_time`) denoting the start time of the model run, as well "
            "as by the `ensemble_member`. Along the `lead_time` dimension, "
            "each forecast begins at a 3 hourly forecast step (0-144 hours) "
            "and switches to a 6 hourly step for days 6 through 15 of the "
            "forecast (hours 144-360). This dataset contains the 00 UTC "
            "initialization times only."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ecmwf/ifs_ens/forecast_15_day_0_25_degree/template_config.py",
        examples=(
            _example(
                "Maximum ensemble temperature",
                'ds = dynamical_catalog.open("ecmwf-ifs-ens-forecast-15-day-0-25-degree", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2025-01-01T00", latitude=0, longitude=0).max()',
            ),
        ),
        notebooks=(_quickstart_notebook("ecmwf-ifs-ens-forecast-15-day-0-25-degree"),),
        additional_terms=ECMWF_TERMS,
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="ecmwf-ifs-ens-forecast-46-day-daily-1-5-degree",
        icechunk_href="s3://dynamical-ecmwf-ifs-ens/ecmwf-ifs-ens-forecast-46-day-daily-1-5-degree/v0.2.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="ecmwf-ifs-ens",
        source=_ECMWF_DATA_STORE,
        description_summary=(
            "**The last forecast published will be the 2027-01-15 00Z run. "
            "No new forecasts will be initialized from 2027-01-16 onward.** Use the "
            "[ECMWF IFS SUBS daily forecast]"
            "(https://dynamical.org/catalog/ecmwf-ifs-subs-forecast-46-day-daily-1-5-degree/).\n\n"
            "This dataset is an archive of ECMWF IFS ENS sub-seasonal-range "
            "forecasts. Forecasts are identified by an initialization time "
            "(`init_time`) denoting the start time of the model run, as well "
            "as by the `ensemble_member`. Each forecast steps forward along "
            "the `lead_time` dimension from 0 to 1104 hours (0 to 46 days) at "
            "a 24 hourly step, and carries 101 ensemble members on a global "
            "1.5 degree grid. This dataset contains the 00 UTC initialization "
            "times only.\n\n"
            "Because the step is 24 hourly, most surface variables are daily "
            "means or rates rather than instantaneous values — hence the "
            "`average_` prefixes. Surface and single-level variables are at "
            "the dataset root; the six variables carried on pressure levels "
            "are in the `pressure_level` group.\n\n"
            "Note: ECMWF's licence holds sub-seasonal-range forecasts back for "
            "48 hours, so this is not a real-time dataset — each "
            "initialization becomes available about two days after its "
            "`init_time`."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ecmwf/ifs_ens/forecast_46_day_1_5_degree/template_config.py",
        examples=(
            _example(
                "Maximum ensemble temperature",
                'ds = dynamical_catalog.open("ecmwf-ifs-ens-forecast-46-day-daily-1-5-degree", chunks=None)\n'
                'ds["average_temperature_2m"].sel(init_time="2026-08-01T00", latitude=0, longitude=0).max()\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level group\n"
                'ds_pressure = dynamical_catalog.open("ecmwf-ifs-ens-forecast-46-day-daily-1-5-degree", group="pressure_level", chunks=None)\n'
                'ds_pressure["geopotential_height"].sel(init_time="2026-08-01T00", lead_time="10D", pressure_level=500).std("ensemble_member")',
            ),
        ),
        notebooks=(_ECMWF_IFS_SUBS_46_DAY_NOTEBOOK,),
        additional_terms=ECMWF_TERMS,
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="ecmwf-ifs-ens-forecast-46-day-6-hourly-1-5-degree",
        icechunk_href="s3://dynamical-ecmwf-ifs-ens/ecmwf-ifs-ens-forecast-46-day-6-hourly-1-5-degree/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="ecmwf-ifs-ens",
        source=_ECMWF_DATA_STORE,
        description_summary=(
            "**The last forecast published will be the 2027-01-15 00Z run. "
            "No new forecasts will be initialized from 2027-01-16 onward.** Use the "
            "[ECMWF IFS SUBS 6-hourly forecast]"
            "(https://dynamical.org/catalog/ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree/).\n\n"
            "This dataset is an archive of ECMWF IFS ENS sub-seasonal-range "
            "forecasts. Forecasts are identified by an initialization time "
            "(`init_time`) denoting the start time of the model run, as well "
            "as by the `ensemble_member`. Each forecast steps forward along "
            "the `lead_time` dimension from 0 to 1104 hours (0 to 46 days) at "
            "a 6 hourly step, and carries 101 ensemble members on a global "
            "1.5 degree grid. This dataset contains the 00 UTC initialization "
            "times only.\n\n"
            "This is the 6 hourly companion to the daily 46 day dataset. It "
            "carries five surface variables: the 10 metre wind components, "
            "and the precipitation rate and maximum and minimum 2 metre "
            "temperature over the previous 6 hours.\n\n"
            "Note: ECMWF's licence holds sub-seasonal-range forecasts back for "
            "48 hours, so this is not a real-time dataset — each "
            "initialization becomes available about two days after its "
            "`init_time`."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ecmwf/ifs_ens/forecast_46_day_6_hourly_1_5_degree/template_config.py",
        examples=(
            _example(
                "Maximum ensemble temperature",
                'ds = dynamical_catalog.open("ecmwf-ifs-ens-forecast-46-day-6-hourly-1-5-degree", chunks=None)\n'
                'ds["maximum_temperature_2m"].sel(init_time="2026-08-01T00", latitude=0, longitude=0).max()',
            ),
        ),
        notebooks=(_ECMWF_IFS_SUBS_46_DAY_NOTEBOOK,),
        additional_terms=ECMWF_TERMS,
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="ecmwf-ifs-subs-forecast-46-day-daily-1-5-degree",
        icechunk_href="s3://dynamical-ecmwf-ifs-subs/ecmwf-ifs-subs-forecast-46-day-daily-1-5-degree/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="ecmwf-ifs-subs",
        source=_ECMWF_DATA_STORE,
        description_summary=(
            "This archive contains daily fields from the 46-day forecast. Many surface "
            "fields summarize the preceding 24 hours. Open the `pressure_level` group "
            "for variables on pressure levels.\n\n"
            "ECMWF's licence delays release by at least 48 hours after initialization."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ecmwf/ifs_subs/forecast_46_day_daily_1_5_degree/template_config.py",
        examples=(
            _example(
                "Daily mean 2 m temperature and 500 hPa geopotential height",
                'ds = dynamical_catalog.open("ecmwf-ifs-subs-forecast-46-day-daily-1-5-degree", chunks=None)\n'
                'point = dict(init_time="2026-12-01", ensemble_member=0, lead_time="1D", latitude=0, longitude=0)\n'
                'temperature = ds["average_temperature_2m"].sel(**point).item()\n'
                "\n"
                'ds_pressure = dynamical_catalog.open("ecmwf-ifs-subs-forecast-46-day-daily-1-5-degree", group="pressure_level", chunks=None)\n'
                'height = ds_pressure["geopotential_height"].sel(**point, pressure_level=500).item()\n'
                "temperature, height",
            ),
        ),
        notebooks=(_ECMWF_IFS_SUBS_46_DAY_NOTEBOOK,),
        additional_terms=ECMWF_TERMS,
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree",
        icechunk_href="s3://dynamical-ecmwf-ifs-subs/ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="ecmwf-ifs-subs",
        source=_ECMWF_DATA_STORE,
        description_summary=(
            "This companion to the daily archive provides surface forecasts at six-hour "
            "intervals. The temperature extremes and precipitation rates describe the "
            "preceding six hours.\n\n"
            "ECMWF's licence delays release by at least 48 hours after initialization."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ecmwf/ifs_subs/forecast_46_day_6_hourly_1_5_degree/template_config.py",
        examples=(
            _example(
                "Six-hour maximum 2 m temperature",
                'ds = dynamical_catalog.open("ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree", chunks=None)\n'
                'temperature = ds["maximum_temperature_2m"].sel(\n'
                '    init_time="2026-12-01", ensemble_member=0, lead_time="6h", latitude=0, longitude=0\n'
                ").item()\n"
                "temperature",
            ),
        ),
        notebooks=(_ECMWF_IFS_SUBS_46_DAY_NOTEBOOK,),
        additional_terms=ECMWF_TERMS,
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="ecmwf-ifs-ens-forecast-6-day-0-25-degree-virtual",
        icechunk_href="s3://dynamical-ecmwf-ifs-ens/ecmwf-ifs-ens-forecast-6-day-0-25-degree-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=(
            "gs://ecmwf-open-data/",
            "s3://ecmwf-forecasts/",
        ),
        model_id="ecmwf-ifs-ens",
        source=_ECMWF_OPEN_DATA,
        description_summary=(
            "This dataset is an archive of past and present ECMWF IFS ENS "
            "forecasts at 0.25 degree resolution, optimized for spatial "
            "(map) access patterns. Forecasts are identified by an "
            "initialization time (`init_time`) denoting the start time of "
            "the model run as well as by the "
            "`ensemble_member`, and step forward along the "
            "`lead_time` dimension out to 6 days.\n\n"
            "This dataset contains the 6-day forecasts ENS produces at all four "
            "daily initializations (00, 06, 12, and 18 UTC). The full 15-day "
            "forecast is available for the 00 and 12 UTC initializations in "
            "[ecmwf-ifs-ens-forecast-15-day-0-25-degree-virtual]"
            "(https://dynamical.org/catalog/ecmwf-ifs-ens-forecast-15-day-0-25-degree-virtual/).\n\n"
            "Variables on pressure levels live in the `pressure_level` "
            "group.\n\n"
            "Note: `dynamical-catalog>=1.0.0` (or `zarr>=3.2 icechunk>=2.0 "
            "gribberish>=1.7`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ecmwf/ifs_ens/forecast_6_day_0_25_degree_virtual/template_config.py",
        examples=(
            _example(
                "Global average temperature, control member",
                'ds = dynamical_catalog.open("ecmwf-ifs-ens-forecast-6-day-0-25-degree-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-11-01T00", lead_time="24h", ensemble_member=0).mean()\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level group\n"
                'ds_pressure = dynamical_catalog.open("ecmwf-ifs-ens-forecast-6-day-0-25-degree-virtual", group="pressure_level", chunks=None)\n'
                'ds_pressure["geopotential_height"].sel(init_time="2026-11-01T00", lead_time="120h", pressure_level=500, ensemble_member=0).mean()',
                min_version="1.0.0",  # gs:// virtual chunk container
            ),
        ),
        notebooks=(_IFS_ENS_VIRTUAL_NOTEBOOK,),
        additional_terms=ECMWF_TERMS,
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="ecmwf-ifs-ens-forecast-6-day-0-1-degree-virtual",
        icechunk_href="s3://dynamical-ecmwf-ifs-ens/ecmwf-ifs-ens-forecast-6-day-0-1-degree-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=(
            "gs://ecmwf-open-data/",
            "s3://ecmwf-forecasts/",
        ),
        model_id="ecmwf-ifs-ens",
        source=_ECMWF_OPEN_DATA,
        description_summary=(
            "This dataset is an archive of past and present ECMWF IFS ENS "
            "forecasts at 0.1 degree resolution, optimized for spatial "
            "(map) access patterns. Forecasts are identified by an "
            "initialization time (`init_time`) denoting the start time of "
            "the model run as well as by the "
            "`ensemble_member`, and step forward along the "
            "`lead_time` dimension out to 6 days.\n\n"
            "This dataset contains the 6-day forecasts ENS produces at all four "
            "daily initializations (00, 06, 12, and 18 UTC). The full 15-day "
            "forecast is available for the 00 and 12 UTC initializations in "
            "[ecmwf-ifs-ens-forecast-15-day-0-1-degree-virtual]"
            "(https://dynamical.org/catalog/ecmwf-ifs-ens-forecast-15-day-0-1-degree-virtual/).\n\n"
            "Variables on pressure levels live in the `pressure_level` "
            "group.\n\n"
            "Note: `dynamical-catalog>=1.0.0` (or `zarr>=3.2 icechunk>=2.0 "
            "gribberish>=1.7`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ecmwf/ifs_ens/forecast_6_day_0_1_degree_virtual/template_config.py",
        examples=(
            _example(
                "Global average temperature, control member",
                'ds = dynamical_catalog.open("ecmwf-ifs-ens-forecast-6-day-0-1-degree-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-11-01T00", lead_time="24h", ensemble_member=0).mean()\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level group\n"
                'ds_pressure = dynamical_catalog.open("ecmwf-ifs-ens-forecast-6-day-0-1-degree-virtual", group="pressure_level", chunks=None)\n'
                'ds_pressure["geopotential_height"].sel(init_time="2026-11-01T00", lead_time="120h", pressure_level=500, ensemble_member=0).mean()',
                min_version="1.0.0",  # gs:// virtual chunk container
            ),
        ),
        notebooks=(_IFS_ENS_VIRTUAL_NOTEBOOK,),
        additional_terms=ECMWF_TERMS,
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="ecmwf-ifs-ens-forecast-15-day-0-25-degree-virtual",
        icechunk_href="s3://dynamical-ecmwf-ifs-ens/ecmwf-ifs-ens-forecast-15-day-0-25-degree-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=(
            "gs://ecmwf-open-data/",
            "s3://ecmwf-forecasts/",
        ),
        model_id="ecmwf-ifs-ens",
        source=_ECMWF_OPEN_DATA,
        description_summary=(
            "This dataset is an archive of past and present ECMWF IFS ENS "
            "forecasts at 0.25 degree resolution, optimized for spatial "
            "(map) access patterns. Forecasts are identified by an "
            "initialization time (`init_time`) denoting the start time of "
            "the model run as well as by the "
            "`ensemble_member`, and step forward along the `lead_time` "
            "dimension out to 15 days.\n\n"
            "This dataset contains the 00 and 12 UTC initialization times, which "
            "produce the full-length 15-day forecast. All four daily "
            "initializations (00, 06, 12, and 18 UTC) are available in "
            "[ecmwf-ifs-ens-forecast-6-day-0-25-degree-virtual]"
            "(https://dynamical.org/catalog/ecmwf-ifs-ens-forecast-6-day-0-25-degree-virtual/).\n\n"
            "Variables on pressure levels live in the `pressure_level` "
            "group.\n\n"
            "Note: `dynamical-catalog>=1.0.0` (or `zarr>=3.2 icechunk>=2.0 "
            "gribberish>=1.7`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ecmwf/ifs_ens/forecast_15_day_0_25_degree_virtual/template_config.py",
        examples=(
            _example(
                "Global average temperature, control member",
                'ds = dynamical_catalog.open("ecmwf-ifs-ens-forecast-15-day-0-25-degree-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-11-01T00", lead_time="24h", ensemble_member=0).mean()\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level group\n"
                'ds_pressure = dynamical_catalog.open("ecmwf-ifs-ens-forecast-15-day-0-25-degree-virtual", group="pressure_level", chunks=None)\n'
                'ds_pressure["geopotential_height"].sel(init_time="2026-11-01T00", lead_time="120h", pressure_level=500, ensemble_member=0).mean()',
                min_version="1.0.0",  # gs:// virtual chunk container
            ),
        ),
        notebooks=(_IFS_ENS_VIRTUAL_NOTEBOOK,),
        additional_terms=ECMWF_TERMS,
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="ecmwf-ifs-ens-forecast-15-day-0-1-degree-virtual",
        icechunk_href="s3://dynamical-ecmwf-ifs-ens/ecmwf-ifs-ens-forecast-15-day-0-1-degree-virtual/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        virtual_chunk_container_prefixes=(
            "gs://ecmwf-open-data/",
            "s3://ecmwf-forecasts/",
        ),
        model_id="ecmwf-ifs-ens",
        source=_ECMWF_OPEN_DATA,
        description_summary=(
            "This dataset is an archive of past and present ECMWF IFS ENS "
            "forecasts at 0.1 degree resolution, optimized for spatial "
            "(map) access patterns. Forecasts are identified by an "
            "initialization time (`init_time`) denoting the start time of "
            "the model run as well as by the "
            "`ensemble_member`, and step forward along the `lead_time` "
            "dimension out to 15 days.\n\n"
            "This dataset contains the 00 and 12 UTC initialization times, which "
            "produce the full-length 15-day forecast. All four daily "
            "initializations (00, 06, 12, and 18 UTC) are available in "
            "[ecmwf-ifs-ens-forecast-6-day-0-1-degree-virtual]"
            "(https://dynamical.org/catalog/ecmwf-ifs-ens-forecast-6-day-0-1-degree-virtual/).\n\n"
            "Variables on pressure levels live in the `pressure_level` "
            "group.\n\n"
            "Note: `dynamical-catalog>=1.0.0` (or `zarr>=3.2 icechunk>=2.0 "
            "gribberish>=1.7`) is required."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ecmwf/ifs_ens/forecast_15_day_0_1_degree_virtual/template_config.py",
        examples=(
            _example(
                "Global average temperature, control member",
                'ds = dynamical_catalog.open("ecmwf-ifs-ens-forecast-15-day-0-1-degree-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-11-01T00", lead_time="24h", ensemble_member=0).mean()\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level group\n"
                'ds_pressure = dynamical_catalog.open("ecmwf-ifs-ens-forecast-15-day-0-1-degree-virtual", group="pressure_level", chunks=None)\n'
                'ds_pressure["geopotential_height"].sel(init_time="2026-11-01T00", lead_time="120h", pressure_level=500, ensemble_member=0).mean()',
                min_version="1.0.0",  # gs:// virtual chunk container
            ),
        ),
        notebooks=(_IFS_ENS_VIRTUAL_NOTEBOOK,),
        additional_terms=ECMWF_TERMS,
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="google-pardig-lr-analysis",
        icechunk_href=(
            "https://google-pardig.r2.dynamical.org/"
            "google-pardig-lr-analysis/v0.1.0.icechunk/"
        ),
        model_id="google-pardig",
        source=_PARDIG_LR,
        description_summary=(
            "The fixed PARDIG Long-Record precipitation archive, optimized for "
            "reading time series at a point or over a small area."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/google/pardig/template_config.py",
        examples=(
            _example(
                "Historical precipitation time series at a point",
                'ds = dynamical_catalog.open("google-pardig-lr-analysis", chunks=None)\n'
                'rate = ds["precipitation_rate_surface"].sel(latitude=9.9, longitude=278.1, method="nearest")\n'
                'rate.sel(time=slice("2023-11-16T12:00", "2023-11-16T18:00")).load()',
                min_version="1.0.0",
            ),
        ),
        notebooks=(_PARDIG_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="google-pardig-lr-analysis-virtual",
        icechunk_href=(
            "https://google-pardig.r2.dynamical.org/"
            "google-pardig-lr-analysis-virtual/v0.2.0.icechunk/"
        ),
        virtual_chunk_container_prefixes=(
            "gs://pardig_1/LR/zarr/1999_to_2023/predictions.zarr/precipitation/c/",
        ),
        model_id="google-pardig",
        source=_PARDIG_LR,
        description_summary=(
            "The fixed PARDIG Long-Record precipitation archive, optimized for "
            "reading maps at individual times."
        ),
        reformatter_url=(
            f"{REFORMATTERS_ROOT}/google/pardig/lr_analysis_virtual/template_config.py"
        ),
        examples=(
            _example(
                "Historical precipitation map over Central America",
                'ds = dynamical_catalog.open("google-pardig-lr-analysis-virtual", chunks=None)\n'
                'ds["precipitation_rate_surface"].sel(time="2023-11-15T12:00", latitude=slice(5, 20), longitude=slice(265, 285)).load()',
                min_version="1.0.0",
            ),
        ),
        notebooks=(_PARDIG_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="google-pardig-nrt-analysis",
        icechunk_href=(
            "https://google-pardig.r2.dynamical.org/"
            "google-pardig-nrt-analysis/v0.1.0.icechunk/"
        ),
        model_id="google-pardig",
        source=_PARDIG_NRT,
        description_summary=(
            "The PARDIG Near-Real-Time precipitation record from 2016 onward, "
            "optimized for reading time series at a point or over a small area."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/google/pardig/template_config.py",
        examples=(
            _example(
                "Near-real-time precipitation time series at a point",
                'ds = dynamical_catalog.open("google-pardig-nrt-analysis", chunks=None)\n'
                'rate = ds["precipitation_rate_surface"].sel(latitude=9.9, longitude=278.1, method="nearest")\n'
                'rate.sel(time=slice("2026-12-05T12:00", "2026-12-05T18:00")).load()',
                min_version="1.0.0",
            ),
        ),
        notebooks=(_PARDIG_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="google-pardig-nrt-analysis-virtual",
        icechunk_href=(
            "https://google-pardig.r2.dynamical.org/"
            "google-pardig-nrt-analysis-virtual/v0.2.0.icechunk/"
        ),
        virtual_chunk_container_prefixes=("gs://pardig_1/NRT/zarr/2026_to_present/",),
        model_id="google-pardig",
        source=_PARDIG_NRT,
        description_summary=(
            "The PARDIG Near-Real-Time precipitation record from 2026 onward, "
            "optimized for reading maps at individual times."
        ),
        reformatter_url=(
            f"{REFORMATTERS_ROOT}/google/pardig/nrt_analysis_virtual/template_config.py"
        ),
        examples=(
            _example(
                "Near-real-time precipitation map over Central America",
                'ds = dynamical_catalog.open("google-pardig-nrt-analysis-virtual", chunks=None)\n'
                'ds["precipitation_rate_surface"].sel(time="2026-12-05T12:00", latitude=slice(5, 20), longitude=slice(265, 285)).load()',
                min_version="1.0.0",
            ),
        ),
        notebooks=(_PARDIG_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="google-weathernext2-forecast-historical-virtual",
        icechunk_href=(
            "https://google-weathernext2.r2.dynamical.org/"
            "google-weathernext2-forecast-historical-virtual/v0.1.0.icechunk/"
        ),
        virtual_chunk_container_prefixes=("https://wn.dynamical.org/chunks/",),
        model_id="google-weathernext2",
        source=_WEATHERNEXT2,
        description_summary=(
            "This data product is the fixed 2022-2024 archive of Google "
            "WeatherNext 2 forecasts, optimized for spatial (map) access "
            "patterns. Forecasts are identified by an initialization time "
            "(`init_time`) denoting the start time of the model run as well "
            "as by the `ensemble_member`, and step forward along the "
            "`lead_time` dimension. A new forecast was initialized every 6 "
            "hours.\n\n"
            "Variables on pressure levels live in the `pressure_level` group. "
            "The spatial dimensions `y` and `x` hold latitude and 0-360 "
            "degree longitude."
        ),
        reformatter_url=(
            f"{REFORMATTERS_ROOT}/google/weathernext2/"
            "forecast_historical_virtual/template_config.py"
        ),
        examples=(
            _example(
                "Hurricane Beryl ensemble pressure",
                'ds = dynamical_catalog.open("google-weathernext2-forecast-historical-virtual", chunks=None)\n'
                'ds["pressure_reduced_to_mean_sea_level"].sel(init_time="2024-07-04T00", lead_time="96h", ensemble_member=slice(0, 3), y=slice(10, 35), x=slice(255, 305))\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level group\n"
                'ds_pressure = dynamical_catalog.open("google-weathernext2-forecast-historical-virtual", group="pressure_level", chunks=None)\n'
                "\n"
                'ds_pressure["geopotential_height"].sel(init_time="2024-07-04T00", lead_time="96h", pressure_level=500).mean("ensemble_member")',
                min_version="1.0.0",  # https:// repository
            ),
        ),
        notebooks=(_WEATHERNEXT2_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="google-weathernext2-forecast-operational-virtual",
        license_links=WEATHERNEXT_LICENSE_LINKS,
        icechunk_href=(
            "https://google-weathernext2.r2.dynamical.org/"
            "google-weathernext2-forecast-operational-virtual/v0.1.0.icechunk/"
        ),
        virtual_chunk_container_prefixes=("https://wn.dynamical.org/chunks/",),
        model_id="google-weathernext2",
        source=_WEATHERNEXT2,
        description_summary=(
            "This data product is an archive of past and present Google "
            "WeatherNext 2 forecasts from 2025 onward, optimized for spatial "
            "(map) access patterns. Forecasts are identified by an "
            "initialization time (`init_time`) denoting the start time of the "
            "model run as well as by the `ensemble_member`, and step forward "
            "along the `lead_time` dimension. A new forecast is initialized "
            "every 6 hours.\n\n"
            "Variables on pressure levels live in the `pressure_level` group. "
            "The spatial dimensions `y` and `x` hold latitude and 0-360 "
            "degree longitude."
        ),
        reformatter_url=(
            f"{REFORMATTERS_ROOT}/google/weathernext2/"
            "forecast_operational_virtual/template_config.py"
        ),
        examples=(
            _example(
                "Day-10 ensemble wind scenarios",
                'ds = dynamical_catalog.open("google-weathernext2-forecast-operational-virtual", chunks=None)\n'
                'day10 = ds.sel(init_time=ds.init_time[-1], lead_time="240h", ensemble_member=slice(0, 3), y=slice(25, 75), x=slice(270, 359.75))\n'
                '(day10["wind_u_100m"] ** 2 + day10["wind_v_100m"] ** 2) ** 0.5\n'
                "\n"
                "# Variables with a vertical dimension live in the pressure_level group\n"
                'ds_pressure = dynamical_catalog.open("google-weathernext2-forecast-operational-virtual", group="pressure_level", chunks=None)\n'
                "\n"
                'ds_pressure["geopotential_height"].sel(init_time="2026-01-01T00", lead_time="24h", pressure_level=500).mean("ensemble_member")',
                min_version="1.0.0",  # https:// repository
            ),
        ),
        notebooks=(_WEATHERNEXT2_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="google-weathernext3-forecast-15-day-0-1-degree-virtual",
        license_links=WEATHERNEXT_LICENSE_LINKS,
        icechunk_href=(
            "https://google-weathernext3.r2.dynamical.org/"
            "google-weathernext3-forecast-15-day-0-1-degree-virtual/v0.2.0.icechunk/"
        ),
        virtual_chunk_container_prefixes=("https://wn.dynamical.org/chunks/",),
        model_id="google-weathernext3",
        source=_WEATHERNEXT3,
        description_summary="This data product provides 15-day forecasts of gridded surface weather fields. Google's precomputed ensemble mean and percentiles are selected along the `statistic` dimension. The spatial dimensions `y` and `x` hold latitude and 0-360 degree longitude.",
        reformatter_url=(
            f"{REFORMATTERS_ROOT}/google/weathernext3/"
            "forecast_15_day_0_1_degree_virtual/template_config.py"
        ),
        examples=(
            _example(
                "Ensemble mean temperature",
                'ds = dynamical_catalog.open("google-weathernext3-forecast-15-day-0-1-degree-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-07-01T00", lead_time="24h", statistic="mean", y=slice(25, 55), x=slice(230, 300))',
                min_version="1.0.0",
            ),
        ),
        notebooks=(_WEATHERNEXT3_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="google-weathernext3-forecast-15-day-0-05-degree-virtual",
        license_links=WEATHERNEXT_LICENSE_LINKS,
        icechunk_href=(
            "https://google-weathernext3.r2.dynamical.org/"
            "google-weathernext3-forecast-15-day-0-05-degree-virtual/v0.2.0.icechunk/"
        ),
        virtual_chunk_container_prefixes=("https://wn.dynamical.org/chunks/",),
        model_id="google-weathernext3",
        source=_WEATHERNEXT3,
        description_summary="This data product provides 15-day forecasts from the station-trained temperature and dew point head, evaluated on a global grid. These fields are distinct from the gridded fields in the 0.1 degree products. Google's precomputed ensemble mean and percentiles are selected along the `statistic` dimension. The spatial dimensions `y` and `x` hold latitude and 0-360 degree longitude.",
        reformatter_url=(
            f"{REFORMATTERS_ROOT}/google/weathernext3/"
            "forecast_15_day_0_05_degree_virtual/template_config.py"
        ),
        examples=(
            _example(
                "Ensemble mean temperature",
                'ds = dynamical_catalog.open("google-weathernext3-forecast-15-day-0-05-degree-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-07-01T00", lead_time="24h", statistic="mean", y=slice(25, 55), x=slice(230, 300))',
                min_version="1.0.0",
            ),
        ),
        notebooks=(_WEATHERNEXT3_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="google-weathernext3-forecast-48-hour-0-1-degree-virtual",
        license_links=WEATHERNEXT_LICENSE_LINKS,
        icechunk_href=(
            "https://google-weathernext3.r2.dynamical.org/"
            "google-weathernext3-forecast-48-hour-0-1-degree-virtual/v0.1.0.icechunk/"
        ),
        virtual_chunk_container_prefixes=("https://wn.dynamical.org/chunks/",),
        model_id="google-weathernext3",
        source=_WEATHERNEXT3,
        description_summary="This data product provides 48-hour forecasts of gridded surface weather fields. Google's precomputed ensemble mean and percentiles are selected along the `statistic` dimension. The spatial dimensions `y` and `x` hold latitude and 0-360 degree longitude.",
        reformatter_url=(
            f"{REFORMATTERS_ROOT}/google/weathernext3/"
            "forecast_48_hour_0_1_degree_virtual/template_config.py"
        ),
        examples=(
            _example(
                "Ensemble mean temperature",
                'ds = dynamical_catalog.open("google-weathernext3-forecast-48-hour-0-1-degree-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-07-01T00", lead_time="24h", statistic="mean", y=slice(25, 55), x=slice(230, 300))',
                min_version="1.0.0",
            ),
        ),
        notebooks=(_WEATHERNEXT3_NOTEBOOK,),
    ),
    CatalogItem(
        environments=["production", "staging", "test", "1.0.0-1.0.0"],
        id="google-weathernext3-forecast-48-hour-0-05-degree-virtual",
        license_links=WEATHERNEXT_LICENSE_LINKS,
        icechunk_href=(
            "https://google-weathernext3.r2.dynamical.org/"
            "google-weathernext3-forecast-48-hour-0-05-degree-virtual/v0.1.0.icechunk/"
        ),
        virtual_chunk_container_prefixes=("https://wn.dynamical.org/chunks/",),
        model_id="google-weathernext3",
        source=_WEATHERNEXT3,
        description_summary="This data product provides 48-hour forecasts from the station-trained temperature and dew point head, evaluated on a global grid. These fields are distinct from the gridded fields in the 0.1 degree products. Google's precomputed ensemble mean and percentiles are selected along the `statistic` dimension. The spatial dimensions `y` and `x` hold latitude and 0-360 degree longitude.",
        reformatter_url=(
            f"{REFORMATTERS_ROOT}/google/weathernext3/"
            "forecast_48_hour_0_05_degree_virtual/template_config.py"
        ),
        examples=(
            _example(
                "Ensemble mean temperature",
                'ds = dynamical_catalog.open("google-weathernext3-forecast-48-hour-0-05-degree-virtual", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-07-01T00", lead_time="24h", statistic="mean", y=slice(25, 55), x=slice(230, 300))',
                min_version="1.0.0",
            ),
        ),
        notebooks=(_WEATHERNEXT3_NOTEBOOK,),
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="dwd-icon-eu-forecast-5-day",
        icechunk_href="s3://dynamical-dwd-icon-eu/dwd-icon-eu-forecast-5-day/v0.2.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="dwd-icon-eu",
        source=_DWD_OPEN_DATA,
        description_summary=(
            "This dataset is no longer updated: DWD stopped publishing "
            "ICON-EU data on the regular latitude-longitude grid it is built "
            "from in early December 2026. For current forecasts, use "
            "[DWD ICON-EU forecast, 5 day, icosahedral](https://dynamical.org/catalog/dwd-icon-eu-forecast-5-day-icosahedral/), "
            "which is built from DWD's native icosahedral grid. This dataset "
            "starts in February 2026, eight months before the icosahedral "
            "one, so it remains the source for earlier ICON-EU forecasts."
            "\n\nThis dataset is an archive of ICON-EU forecasts. "
            "Forecasts are identified by an initialization time (`init_time`) "
            "denoting the start time of the model run and step forward in time "
            "along the `lead_time` dimension. This dataset contains only the "
            "00, 06, 12, and 18 hour UTC initialization times which produce "
            "the full length, 5 day forecast."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/dwd/icon_eu/forecast_5_day/template_config.py",
        examples=(
            _example(
                "Maximum temperature",
                'ds = dynamical_catalog.open("dwd-icon-eu-forecast-5-day", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-04-01T00", latitude=50, longitude=10).max()',
            ),
        ),
        notebooks=(_quickstart_notebook("dwd-icon-eu-forecast-5-day"),),
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="dwd-icon-eu-forecast-5-day-icosahedral",
        icechunk_href="s3://dynamical-dwd-icon-eu/dwd-icon-eu-forecast-5-day-icosahedral/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="dwd-icon-eu",
        source=_DWD_OPEN_DATA,
        description_summary=(
            "This dataset is an archive of past and present ICON-EU forecasts. "
            "Forecasts are identified by an initialization time (`init_time`) "
            "denoting the start time of the model run and step forward in time "
            "along the `lead_time` dimension. This dataset contains only the "
            "00, 06, 12, and 18 hour UTC initialization times which produce "
            "the full length, 5 day forecast."
            "\n\nICON-EU uses a triangular grid, laid out along a single `cell` "
            "dimension. The [quickstart notebook](https://github.com/dynamical-org/notebooks/blob/main/dwd-icon-eu-forecast-5-day-icosahedral.ipynb) "
            "demonstrates spatial selection and regridding."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/dwd/icon_eu/forecast_5_day_icosahedral/template_config.py",
        examples=(
            _example(
                "Maximum temperature",
                'ds = dynamical_catalog.open("dwd-icon-eu-forecast-5-day-icosahedral", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-11-01T00", cell=0).max()',
            ),
        ),
        notebooks=(_quickstart_notebook("dwd-icon-eu-forecast-5-day-icosahedral"),),
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="nasa-imerg-analysis-early",
        icechunk_href="s3://dynamical-nasa-imerg/nasa-imerg-analysis-early/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="nasa-imerg",
        source=_IMERG_EARLY,
        description_summary=(
            "This analysis dataset is an archive of global half-hourly "
            "precipitation estimates from NASA GPM IMERG, version 07, on a "
            "0.1 degree grid with dimensions time, latitude, and longitude. "
            "This is the Early Run, a low-latency product published about 4 "
            "hours after observation time, suited to time-sensitive "
            "applications."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/nasa/imerg/template_config.py",
        examples=(
            _example(
                "Precipitation at a place and time",
                'ds = dynamical_catalog.open("nasa-imerg-analysis-early", chunks=None)\n'
                'ds["precipitation_surface"].sel(time="2026-01-01T00:00", latitude=0, longitude=0, method="nearest")',
            ),
        ),
        notebooks=(_quickstart_notebook("nasa-imerg-analysis-early"),),
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="nasa-imerg-analysis-late",
        icechunk_href="s3://dynamical-nasa-imerg/nasa-imerg-analysis-late/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="nasa-imerg",
        source=_IMERG_LATE,
        description_summary=(
            "This analysis dataset is an archive of global half-hourly "
            "precipitation estimates from NASA GPM IMERG, version 07, on a "
            "0.1 degree grid with dimensions time, latitude, and longitude. "
            "This is the Late Run, which incorporates additional satellite "
            "sensor input for higher quality, published about 14 hours "
            "after observation time."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/nasa/imerg/template_config.py",
        examples=(
            _example(
                "Precipitation at a place and time",
                'ds = dynamical_catalog.open("nasa-imerg-analysis-late", chunks=None)\n'
                'ds["precipitation_surface"].sel(time="2026-01-01T00:00", latitude=0, longitude=0, method="nearest")',
            ),
        ),
        notebooks=(_quickstart_notebook("nasa-imerg-analysis-late"),),
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="ucsb-chc-chirps-analysis-final",
        icechunk_href="s3://dynamical-ucsb-chc-chirps/ucsb-chc-chirps-analysis-final/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="ucsb-chc-chirps",
        source=_CHIRPS,
        description_summary=(
            "This is the final CHIRPS product. It begins in 1981 and is released "
            "monthly, usually two to three weeks after "
            "the month ends."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ucsb_chc/chirps/template_config.py",
        examples=(
            _example(
                "Precipitation at a place and time",
                'ds = dynamical_catalog.open("ucsb-chc-chirps-analysis-final", chunks=None)\n'
                'ds["precipitation_surface"].sel(time="2025-01-01", latitude=-3, longitude=-60, method="nearest")',
            ),
        ),
        notebooks=(_CHIRPS_PRELIMINARY_FINAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="ucsb-chc-chirps-analysis-preliminary",
        icechunk_href="s3://dynamical-ucsb-chc-chirps/ucsb-chc-chirps-analysis-preliminary/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="ucsb-chc-chirps",
        source=_CHIRPS,
        description_summary=(
            "This preliminary product is the lowest latency CHIRPS data. It begins "
            "in 2025 and has a handful-of-days latency, updating about two days "
            "after each five-day period ends."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/ucsb_chc/chirps/template_config.py",
        examples=(
            _example(
                "Precipitation at a place and time",
                'ds = dynamical_catalog.open("ucsb-chc-chirps-analysis-preliminary", chunks=None)\n'
                'ds["precipitation_surface"].sel(time="2025-01-01", latitude=-3, longitude=-60, method="nearest")',
            ),
        ),
        notebooks=(_CHIRPS_PRELIMINARY_FINAL_NOTEBOOK,),
    ),
    CatalogItem(
        environments=ALL_STAC_ENVIRONMENTS,
        id="eccc-hrdps-forecast",
        icechunk_href="s3://dynamical-eccc-hrdps/eccc-hrdps-forecast/v0.1.0.icechunk/",
        icechunk_region="us-west-2",
        model_id="eccc-hrdps",
        source=_ECCC_HRDPS,
        description_summary=(
            "This dataset is an archive of past and present HRDPS continental "
            "forecasts. Forecasts are identified by four daily initialization "
            "times (`init_time`) denoting the start of the model run and step "
            "forward in time along the `lead_time` dimension, hourly out to "
            "48 hours."
        ),
        reformatter_url=f"{REFORMATTERS_ROOT}/eccc/hrdps/forecast/template_config.py",
        examples=(
            _example(
                "Temperature map at a time",
                'ds = dynamical_catalog.open("eccc-hrdps-forecast", chunks=None)\n'
                'ds["temperature_2m"].sel(init_time="2026-08-01T00", lead_time="12h")',
            ),
        ),
        notebooks=(_quickstart_notebook("eccc-hrdps-forecast"),),
        additional_terms=ECCC_TERMS,
    ),
    CatalogItem(
        environments=["test"],
        id="test-gcs-virtual",
        icechunk_href="gs://dynamical-icechunk-gcs-demo/test-gcs-virtual/v0.1.0.icechunk/",
        virtual_chunk_container_prefixes=(
            "gs://dynamical-icechunk-gcs-demo/test-gcs-virtual/source/",
        ),
        model_id="dynamical-test",
        description_summary=(
            "A synthetic 2x3x4 `temperature_2m` array on Google Cloud Storage "
            "whose single chunk is a virtual reference into the same bucket. "
            "Published only to the test catalog so dynamical-catalog can "
            "exercise anonymous GCS repository and virtual chunk reads against "
            "real generator output."
        ),
        # No reformatter builds this fixture; point at the consumer instead so
        # the {{ compression }} fragment's link (if ever used) still resolves.
        reformatter_url="https://github.com/dynamical-org/dynamical-catalog",
        examples=(
            _example(
                "Read the array",
                'ds = dynamical_catalog.open("test-gcs-virtual", chunks=None)\n'
                'ds["temperature_2m"].isel(time=0)',
                min_version="1.0.0",  # gs:// repository
            ),
        ),
        notebooks=(),
    ),
    CatalogItem(
        environments=["test"],
        id="test-azure-virtual",
        icechunk_href="az://dynamical-icechunk-azure-demo/test-azure-virtual/v0.1.0.icechunk/",
        icechunk_account="dynamicalicechunktest",
        virtual_chunk_container_prefixes=(
            "az://dynamical-icechunk-azure-demo/test-azure-virtual/source/",
        ),
        model_id="dynamical-test",
        description_summary=(
            "A synthetic 2x3x4 `temperature_2m` array on Azure Blob Storage "
            "whose single chunk is a virtual reference into the same container. "
            "Published only to the test catalog so dynamical-catalog can "
            "exercise anonymous Azure repository and virtual chunk reads "
            "against real generator output."
        ),
        # No reformatter builds this fixture; point at the consumer instead so
        # the {{ compression }} fragment's link (if ever used) still resolves.
        reformatter_url="https://github.com/dynamical-org/dynamical-catalog",
        examples=(
            _example(
                "Read the array",
                'ds = dynamical_catalog.open("test-azure-virtual", chunks=None)\n'
                'ds["temperature_2m"].isel(time=0)',
                min_version="1.0.0",  # az:// repository
            ),
        ),
        notebooks=(),
    ),
]


# Collection ids served by the staging catalog for read/browse integration tests.
_COLLECTION_IDS = [item.id for item in CATALOG_ITEMS if "staging" in item.environments]
