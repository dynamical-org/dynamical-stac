from __future__ import annotations

import datetime as dt

import numpy as np
import pydantic
import pytest
import xarray as xr

from catalog import (
    CATALOG_ITEMS,
    DYNAMICAL_ORG,
    MODELS,
    NOAA_NCEP,
    WEATHERNEXT_LICENSE_LINKS,
    AdditionalTerms,
    CatalogItem,
    DatasetExample,
    DatasetLicense,
    DatasetNotebook,
    UpstreamSource,
)
from models import CollectionInput, CubeDimension, CubeVariable, _dim_entry


def _valid_input(**overrides: object) -> CollectionInput:
    defaults: dict[str, object] = {
        "id": "test-dataset",
        "name": "Test Dataset",
        "description": "A test dataset",
        "license": "CC-BY-4.0",
        "bbox": (-180.0, -90.0, 180.0, 90.0),
        "temporal_start": dt.datetime(2020, 1, 1, tzinfo=dt.UTC),
        "cube_dimensions": {
            "latitude": CubeDimension(
                type="spatial",
                axis="y",
                extent=[-90.0, 90.0],
                unit="degree_north",
                size=721,
            ),
        },
        "cube_variables": {
            "temp": CubeVariable(
                dimensions=["latitude"], unit="K", long_name="Temperature"
            ),
        },
        "icechunk_href": "s3://test-bucket/test-prefix/",
        "estimated_stored_size_bytes": 519,
        "icechunk_region": "us-west-2",
        "icechunk_https_href": "https://test-bucket.s3.us-west-2.amazonaws.com/test-prefix",
        "attribution": "Test Attribution",
        "version": "v0.0.0",
        "model_id": "noaa-gfs",
        "model_name": "NOAA GFS",
        "producer": NOAA_NCEP,
        "description_summary": "Test summary",
        "description_details": "### Section\n\ntest details",
        "description_model": "Test model description",
        "examples": (
            DatasetExample(
                title="Example",
                code='import dynamical_catalog\n\nds = dynamical_catalog.open("x", chunks=None)',
            ),
        ),
        "notebooks": (DatasetNotebook(slug="test-dataset", title="Quickstart"),),
    }
    defaults.update(overrides)
    return CollectionInput(**defaults)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "invalid_size", [0, True, np.int64(5)], ids=["zero", "boolean", "numpy-integer"]
)
def test_collection_input_rejects_nonpositive_or_non_native_size(
    invalid_size: object,
) -> None:
    with pytest.raises(pydantic.ValidationError):
        _valid_input(estimated_stored_size_bytes=invalid_size)


@pytest.mark.parametrize(
    ("virtual_prefixes", "stored_size"),
    [
        pytest.param((), None, id="materialized-without-size"),
        pytest.param(("s3://test-source/grib/",), 519, id="virtual-with-size"),
    ],
)
def test_collection_input_rejects_size_that_disagrees_with_repository_kind(
    virtual_prefixes: tuple[str, ...], stored_size: int | None
) -> None:
    with pytest.raises(pydantic.ValidationError):
        _valid_input(
            virtual_chunk_container_prefixes=virtual_prefixes,
            estimated_stored_size_bytes=stored_size,
        )


def test_no_notebooks_renders_no_example_links() -> None:
    # Staging-only datasets can be published before their notebook exists.
    collection = _valid_input(notebooks=()).to_pystac_collection()
    assert [link for link in collection.links if link.rel == "example"] == []


def test_notebook_links_pair_github_and_colab_per_notebook() -> None:
    c = _valid_input(
        notebooks=(
            DatasetNotebook(slug="alpha", title="Quickstart"),
            DatasetNotebook(slug="beta+gamma", title="Cross comparison"),
        ),
    )
    collection = c.to_pystac_collection()
    examples = [link for link in collection.links if link.rel == "example"]
    assert [link.target for link in examples] == [
        "https://github.com/dynamical-org/notebooks/blob/main/alpha.ipynb",
        "https://colab.research.google.com/github/dynamical-org/notebooks/blob/main/alpha.ipynb",
        "https://github.com/dynamical-org/notebooks/blob/main/beta%2Bgamma.ipynb",
        "https://colab.research.google.com/github/dynamical-org/notebooks/blob/main/beta%2Bgamma.ipynb",
    ]
    assert [link.title for link in examples] == [
        "Quickstart (GitHub)",
        "Quickstart (Colab)",
        "Cross comparison (GitHub)",
        "Cross comparison (Colab)",
    ]


def test_about_url_and_icechunk_href() -> None:
    c = _valid_input(id="ds", icechunk_href="s3://b/p/")
    assert c.about_url == "https://dynamical.org/catalog/ds/"
    assert c.icechunk_href == "s3://b/p/"


def test_about_links_cover_docs_and_validation_report() -> None:
    c = _valid_input(id="ds")
    collection = c.to_pystac_collection()
    about = [link for link in collection.links if link.rel == "about"]
    assert [(link.title, link.target) for link in about] == [
        ("Dataset documentation", "https://dynamical.org/catalog/ds/"),
        ("Validation report", "https://dynamical.org/catalog/ds/validation/"),
    ]


def test_every_dataset_details_links_to_its_validation_report() -> None:
    # Test-environment fixtures are synthetic, so they have no validation report to link.
    for item in (
        i
        for i in CATALOG_ITEMS
        if {"production", "staging"}.intersection(i.environments)
    ):
        section = (
            "### Validation report\n\n"
            f"Review the [validation report]({item.validation_url}) "
            "for variable availability, missing data, known quirks, fill values, "
            "value distributions, and sample plots."
        )
        details = item.description_details("chunking table")

        assert details.count("### Validation report") == 1
        assert section in details
        if "### Compression" in details:
            assert details.count("### Compression") == 1
            assert f"{section}\n\n### Compression" in details


# Use a real catalog id so ``CatalogItem.description_details`` can resolve its
# matching prose file; these tests don't inspect description content.
_TEST_ID = "noaa-gfs-analysis"

_PROSE_KWARGS: dict[str, object] = {
    "environments": ["production", "staging", "test"],
    "model_id": "noaa-gfs",
    "source": UpstreamSource(href="https://example.com/source", title="Source"),  # type: ignore[arg-type]
    "description_summary": "summary",
    "reformatter_url": "https://example.com/reformatter.py",
    "examples": (
        DatasetExample(
            title="Example",
            code='import dynamical_catalog\n\nds = dynamical_catalog.open("x", chunks=None)',
        ),
    ),
    "notebooks": (DatasetNotebook(slug=_TEST_ID, title="Quickstart"),),
}


def test_catalog_item_derives_bucket_and_prefix_from_href() -> None:
    item = CatalogItem(
        id=_TEST_ID,
        icechunk_href=f"s3://dynamical-noaa-gfs/{_TEST_ID}/v1.0.icechunk/",
        icechunk_region="us-west-2",
        **_PROSE_KWARGS,  # type: ignore[arg-type]
    )
    assert item.icechunk_bucket == "dynamical-noaa-gfs"
    assert item.icechunk_prefix == f"{_TEST_ID}/v1.0.icechunk/"


def test_icechunk_https_href_puts_region_in_domain_and_strips_trailing_slash() -> None:
    item = CatalogItem(
        id=_TEST_ID,
        icechunk_href=f"s3://dynamical-noaa-gfs/{_TEST_ID}/v1.0.icechunk/",
        icechunk_region="us-west-2",
        **_PROSE_KWARGS,  # type: ignore[arg-type]
    )
    assert item.icechunk_https_href == (
        f"https://dynamical-noaa-gfs.s3.us-west-2.amazonaws.com/{_TEST_ID}/v1.0.icechunk"
    )


def test_catalog_item_uses_https_icechunk_href_directly() -> None:
    href = f"https://data.example.org/{_TEST_ID}/v1.0.icechunk/"
    item = CatalogItem(
        id=_TEST_ID,
        icechunk_href=href,
        icechunk_region=None,
        **_PROSE_KWARGS,  # type: ignore[arg-type]
    )
    assert item.icechunk_https_href == href.rstrip("/")


def test_catalog_item_rejects_unsupported_icechunk_href() -> None:
    with pytest.raises(pydantic.ValidationError):
        CatalogItem(
            id=_TEST_ID,
            icechunk_href=f"http://not-public/{_TEST_ID}/",
            icechunk_region="us-west-2",
            **_PROSE_KWARGS,  # type: ignore[arg-type]
        )


def test_catalog_item_requires_region_for_s3_icechunk_href() -> None:
    with pytest.raises(pydantic.ValidationError, match="must set icechunk_region"):
        CatalogItem(
            id=_TEST_ID,
            icechunk_href=f"s3://bucket/{_TEST_ID}/v1.icechunk/",
            icechunk_region=None,
            **_PROSE_KWARGS,  # type: ignore[arg-type]
        )


def test_catalog_item_rejects_region_for_https_icechunk_href() -> None:
    with pytest.raises(pydantic.ValidationError, match="which has no region"):
        CatalogItem(
            id=_TEST_ID,
            icechunk_href=f"https://data.example.org/{_TEST_ID}/v1.icechunk/",
            icechunk_region="us-west-2",
            **_PROSE_KWARGS,  # type: ignore[arg-type]
        )


def test_catalog_item_rejects_unknown_model_id() -> None:
    with pytest.raises(pydantic.ValidationError, match="not registered in MODELS"):
        CatalogItem(
            id=_TEST_ID,
            icechunk_href=f"s3://bucket/{_TEST_ID}/v1.icechunk/",
            icechunk_region="us-west-2",
            **{**_PROSE_KWARGS, "model_id": "unknown-model"},  # type: ignore[arg-type]
        )


def test_catalog_item_rejects_quickstart_slug_not_matching_id() -> None:
    bad_notebook = DatasetNotebook(slug="some-other-slug", title="Quickstart")
    with pytest.raises(pydantic.ValidationError, match="Quickstart notebook slug"):
        CatalogItem(
            id=_TEST_ID,
            icechunk_href=f"s3://dynamical-noaa-gfs/{_TEST_ID}/v1.icechunk/",
            icechunk_region="us-west-2",
            **{**_PROSE_KWARGS, "notebooks": (bad_notebook,)},  # type: ignore[arg-type]
        )


def test_catalog_item_rejects_production_item_without_notebooks() -> None:
    with pytest.raises(
        pydantic.ValidationError, match="must declare at least one notebook"
    ):
        CatalogItem(
            id=_TEST_ID,
            icechunk_href=f"s3://dynamical-noaa-gfs/{_TEST_ID}/v1.icechunk/",
            icechunk_region="us-west-2",
            **{**_PROSE_KWARGS, "notebooks": ()},  # type: ignore[arg-type]
        )


def test_catalog_item_allows_staging_item_without_notebooks() -> None:
    item = CatalogItem(
        id=_TEST_ID,
        icechunk_href=f"s3://dynamical-noaa-gfs/{_TEST_ID}/v1.icechunk/",
        icechunk_region="us-west-2",
        **{  # type: ignore[arg-type]
            **_PROSE_KWARGS,
            "notebooks": (),
            "environments": ["staging", "test"],
        },
    )
    assert item.notebooks == ()


def test_catalog_item_allows_test_item_without_notebooks() -> None:
    item = CatalogItem(
        id=_TEST_ID,
        icechunk_href=f"s3://dynamical-noaa-gfs/{_TEST_ID}/v1.icechunk/",
        icechunk_region="us-west-2",
        **{  # type: ignore[arg-type]
            **_PROSE_KWARGS,
            "notebooks": (),
            "environments": ["test"],
        },
    )
    assert item.notebooks == ()


def test_catalog_item_accepts_gs_href_without_region() -> None:
    item = CatalogItem(
        id=_TEST_ID,
        icechunk_href=f"gs://dynamical-demo/{_TEST_ID}/v1.icechunk/",
        **_PROSE_KWARGS,  # type: ignore[arg-type]
    )
    assert item.icechunk_scheme == "gs"
    assert item.icechunk_region is None
    assert item.icechunk_https_href == (
        f"https://storage.googleapis.com/dynamical-demo/{_TEST_ID}/v1.icechunk"
    )


def test_catalog_item_rejects_gs_href_with_region() -> None:
    with pytest.raises(pydantic.ValidationError, match="which has no region"):
        CatalogItem(
            id=_TEST_ID,
            icechunk_href=f"gs://dynamical-demo/{_TEST_ID}/v1.icechunk/",
            icechunk_region="us-west-2",
            **_PROSE_KWARGS,  # type: ignore[arg-type]
        )


def test_catalog_item_rejects_s3_href_without_region() -> None:
    with pytest.raises(pydantic.ValidationError, match="must set icechunk_region"):
        CatalogItem(
            id=_TEST_ID,
            icechunk_href=f"s3://dynamical-noaa-gfs/{_TEST_ID}/v1.icechunk/",
            **_PROSE_KWARGS,  # type: ignore[arg-type]
        )


def test_catalog_item_accepts_az_href_with_account() -> None:
    item = CatalogItem(
        id=_TEST_ID,
        icechunk_href=f"az://dynamical-demo/{_TEST_ID}/v1.icechunk/",
        icechunk_account="dynamicaldemo",
        **_PROSE_KWARGS,  # type: ignore[arg-type]
    )
    assert item.icechunk_scheme == "az"
    assert item.icechunk_region is None
    # For az:// the href's netloc is the blob container, not a bucket.
    assert item.icechunk_container == "dynamical-demo"
    assert item.icechunk_https_href == (
        f"https://dynamicaldemo.blob.core.windows.net/dynamical-demo/{_TEST_ID}/v1.icechunk"
    )


def test_catalog_item_rejects_az_href_without_account() -> None:
    with pytest.raises(pydantic.ValidationError, match="must set icechunk_account"):
        CatalogItem(
            id=_TEST_ID,
            icechunk_href=f"az://dynamical-demo/{_TEST_ID}/v1.icechunk/",
            **_PROSE_KWARGS,  # type: ignore[arg-type]
        )


def test_catalog_item_rejects_az_href_with_region() -> None:
    with pytest.raises(pydantic.ValidationError, match="which has no region"):
        CatalogItem(
            id=_TEST_ID,
            icechunk_href=f"az://dynamical-demo/{_TEST_ID}/v1.icechunk/",
            icechunk_account="dynamicaldemo",
            icechunk_region="us-west-2",
            **_PROSE_KWARGS,  # type: ignore[arg-type]
        )


@pytest.mark.parametrize(
    ("icechunk_href", "extra"),
    [
        (
            f"s3://dynamical-noaa-gfs/{_TEST_ID}/v1.icechunk/",
            {"icechunk_region": "us-west-2"},
        ),
        (f"gs://dynamical-demo/{_TEST_ID}/v1.icechunk/", {}),
    ],
)
def test_catalog_item_rejects_account_on_non_azure_href(
    icechunk_href: str, extra: dict[str, str]
) -> None:
    with pytest.raises(pydantic.ValidationError, match="which has no storage account"):
        CatalogItem(
            id=_TEST_ID,
            icechunk_href=icechunk_href,
            icechunk_account="dynamicaldemo",
            **{**_PROSE_KWARGS, **extra},  # type: ignore[arg-type]
        )


def test_catalog_item_allows_non_quickstart_notebook_with_any_slug() -> None:
    extra = DatasetNotebook(slug="some+other-slug", title="Cross-model comparison")
    item = CatalogItem(
        id=_TEST_ID,
        icechunk_href=f"s3://dynamical-noaa-gfs/{_TEST_ID}/v1.icechunk/",
        icechunk_region="us-west-2",
        **{  # type: ignore[arg-type]
            **_PROSE_KWARGS,
            "notebooks": (
                DatasetNotebook(slug=_TEST_ID, title="Quickstart"),
                extra,
            ),
        },
    )
    assert item.notebooks[1] == extra


def test_bbox_validation_rejects_out_of_range() -> None:
    with pytest.raises(pydantic.ValidationError):
        _valid_input(bbox=(-181.0, -90.0, 180.0, 90.0))
    with pytest.raises(pydantic.ValidationError):
        _valid_input(bbox=(0.0, 90.0, 0.0, -90.0))


def test_temporal_start_rejects_naive_datetime() -> None:
    with pytest.raises(pydantic.ValidationError):
        _valid_input(temporal_start=dt.datetime(2020, 1, 1))


def test_temporal_start_normalizes_to_utc() -> None:
    tz = dt.timezone(dt.timedelta(hours=5))
    c = _valid_input(temporal_start=dt.datetime(2020, 1, 1, 12, tzinfo=tz))
    assert c.temporal_start.tzinfo is dt.UTC
    assert c.temporal_start.hour == 7


@pytest.mark.parametrize(
    "temporal_end",
    [dt.datetime(2021, 1, 1), dt.datetime(2019, 1, 1, tzinfo=dt.UTC)],
    ids=["naive", "before-start"],
)
def test_temporal_end_rejects_invalid_values(temporal_end: dt.datetime) -> None:
    with pytest.raises(pydantic.ValidationError):
        _valid_input(temporal_end=temporal_end)


def test_model_is_frozen() -> None:
    c = _valid_input()
    with pytest.raises(pydantic.ValidationError):
        c.id = "changed"  # type: ignore[misc]


def test_license_accepts_enum_and_string() -> None:
    assert _valid_input(license=DatasetLicense.CC_BY_4_0).license == "CC-BY-4.0"
    assert _valid_input(license="CC-BY-4.0").license == DatasetLicense.CC_BY_4_0


def test_license_rejects_unknown_value() -> None:
    with pytest.raises(pydantic.ValidationError):
        _valid_input(license="MIT")


def test_other_license_requires_links() -> None:
    with pytest.raises(pydantic.ValidationError, match="license_links"):
        _valid_input(license="other")


def test_spdx_license_forbids_custom_links() -> None:
    with pytest.raises(pydantic.ValidationError, match="license_links"):
        _valid_input(license_links=WEATHERNEXT_LICENSE_LINKS)


def test_other_license_forbids_additional_terms() -> None:
    with pytest.raises(pydantic.ValidationError, match="additional_terms"):
        _valid_input(
            license="other",
            license_links=WEATHERNEXT_LICENSE_LINKS,
            additional_terms=WEATHERNEXT_LICENSE_LINKS[0],
        )


def test_cube_variable_accepts_short_name_and_comment() -> None:
    v = CubeVariable(
        dimensions=["time"],
        unit="K",
        long_name="Temperature",
        standard_name="air_temperature",
        short_name="2t",
        comment="averaged",
    )
    assert v.short_name == "2t"
    assert v.comment == "averaged"
    assert v.standard_name == "air_temperature"


def test_dim_entry_temporal_extent_is_open_ended() -> None:
    times = np.array(["2021-05-01", "2022-01-01", "2023-06-15"], dtype="datetime64[ns]")
    coord = xr.DataArray(times, dims="time", name="time")
    d = _dim_entry("time", coord)
    assert d.type == "temporal"
    assert d.extent == ["2021-05-01T00:00:00Z", None]
    assert d.size is None


def test_dim_entry_rejects_a_declared_end_before_a_secondary_axis_starts() -> None:
    # Every datetime dimension honours its own declaration, not just the
    # collection's primary time axis.
    times = np.array(["2020-01-01", "2020-06-01"], dtype="datetime64[ns]")
    coord = xr.DataArray(times, dims="valid_day", name="valid_day")
    coord.attrs["statistics_approximate"] = {"max": "2010-01-01T00:00:00"}
    with pytest.raises(ValueError, match=r"valid_day statistics_approximate\.max"):
        _dim_entry("valid_day", coord)


def test_dim_entry_timedelta_extent_in_seconds() -> None:
    leads = np.array([0, 3600, 86400], dtype="timedelta64[s]").astype("timedelta64[ns]")
    coord = xr.DataArray(leads, dims="lead_time", name="lead_time")
    d = _dim_entry("lead_time", coord)
    assert d.type == "other"
    assert d.extent == [0, 86400]
    assert d.unit == "seconds"


@pytest.mark.parametrize(
    "extent",
    [
        ["2020-01-01T00:00:00Z", "2020-12-31T00:00:00Z"],
        [-90.0, 90.0],
        [0, 86400],
        [None, None],
    ],
)
def test_cube_dimension_extent_accepts_supported_shapes(
    extent: list[object],
) -> None:
    d = CubeDimension(type="other", extent=extent, size=2)  # type: ignore[arg-type]
    assert d.extent == extent


def test_cube_dimension_requires_extent_or_values() -> None:
    # Datacube v2.2.0: an Additional Dimension Object MUST specify `extent`
    # or `values`.
    with pytest.raises(pydantic.ValidationError, match="extent or values"):
        CubeDimension(type="other", size=2)


def test_string_dimension_serializes_values_and_validates() -> None:
    statistic = CubeDimension(
        type="other", values=["mean", "standard_deviation"], unit="1", size=2
    )
    collection = _valid_input(
        cube_dimensions={
            **_valid_input().cube_dimensions,
            "statistic": statistic,
        }
    ).to_pystac_collection()
    assert collection.extra_fields["cube:dimensions"]["statistic"] == {
        "type": "other",
        "values": ["mean", "standard_deviation"],
        "unit": "1",
        "size": 2,
    }
    collection.validate()


def test_cube_dimension_extent_rejects_mixed_types() -> None:
    with pytest.raises(pydantic.ValidationError):
        CubeDimension(type="other", extent=[1, "a"], size=2)  # type: ignore[list-item]


def test_collection_input_renders_license_link_only_without_terms() -> None:
    collection = _valid_input().to_pystac_collection()
    license_links = [link for link in collection.links if link.rel == "license"]
    assert len(license_links) == 1


def test_collection_input_renders_additional_terms_as_extra_license_link() -> None:
    terms = AdditionalTerms(
        href="https://example.org/terms",  # type: ignore[arg-type]
        title="Extra Terms",
    )
    collection = _valid_input(additional_terms=terms).to_pystac_collection()
    license_links = [link for link in collection.links if link.rel == "license"]
    assert len(license_links) == 2
    assert any(link.title == "Extra Terms" for link in license_links)


def test_additional_terms_rejects_empty_title() -> None:
    with pytest.raises(pydantic.ValidationError):
        AdditionalTerms(href="https://example.org/terms", title="")  # type: ignore[arg-type]


def test_example_import_comment_carries_per_dataset_reader_floor() -> None:
    """gs://, az:// and https:// datasets need dynamical-catalog 1.0.0; S3 keeps 0.8.0."""
    by_id = {item.id: item for item in CATALOG_ITEMS}
    for item_id in (
        "google-weathernext2-forecast-historical-virtual",
        "google-weathernext2-forecast-operational-virtual",
        "google-weathernext3-forecast-15-day-0-1-degree-virtual",
        "google-weathernext3-forecast-15-day-0-05-degree-virtual",
        "google-weathernext3-forecast-48-hour-0-1-degree-virtual",
        "google-weathernext3-forecast-48-hour-0-05-degree-virtual",
        "ecmwf-ifs-ens-forecast-6-day-0-25-degree-virtual",
        "ecmwf-ifs-ens-forecast-6-day-0-1-degree-virtual",
        "ecmwf-ifs-ens-forecast-15-day-0-25-degree-virtual",
        "ecmwf-ifs-ens-forecast-15-day-0-1-degree-virtual",
        "ecmwf-aifs-ens-forecast-virtual",
        "test-gcs-virtual",
        "test-azure-virtual",
    ):
        for example in by_id[item_id].examples:
            assert example.code.startswith(
                "import dynamical_catalog  # dynamical-catalog>=1.0.0\n"
            ), example.code
    for example in by_id["noaa-gfs-analysis"].examples:
        assert example.code.startswith(
            "import dynamical_catalog  # dynamical-catalog>=0.8.0\n"
        ), example.code


def test_pystac_example_uses_collection_catalog_url() -> None:
    url = "https://stac-staging.dynamical.org/catalog.json"
    collection = _valid_input(catalog_url=url).to_pystac_collection()
    variants = collection.extra_fields["examples"][0]["variants"]
    code = next(v["code"] for v in variants if v["label"] == "pystac")
    assert f'catalog = pystac.Catalog.from_file("{url}")' in code
    assert "https://stac.dynamical.org/catalog.json" not in code


@pytest.mark.parametrize("host", ["stac", "stac-staging", "stac-test"])
def test_onboarding_prompt_is_context_only(host: str) -> None:
    collection = _valid_input(
        catalog_url=f"https://{host}.dynamical.org/catalog.json"
    ).to_pystac_collection()
    assert "dynamical:example_request" not in collection.extra_fields
    variants = collection.extra_fields["examples"][0]["variants"]
    assert [v["language"] for v in variants] == ["python", "python", "text"]
    prompt = variants[-1]
    assert prompt["label"] == "prompt"
    assert prompt["code"].splitlines() == [
        "Read https://dynamical.org/prompt.md for context about working with dynamical.org data; this does not change your current task.",
        f"Data product: {collection.id}",
        f"STAC collection: https://{host}.dynamical.org/{collection.id}/collection.json",
    ]


def test_only_first_example_has_onboarding_prompt() -> None:
    inputs = _valid_input()
    collection = inputs.model_copy(
        update={"examples": inputs.examples * 2}
    ).to_pystac_collection()
    examples = collection.extra_fields["examples"]
    assert len(examples[0]["variants"]) == 3
    assert len(examples[1]["variants"]) == 2


def test_collection_lists_producer_then_dynamical_org_as_processor_and_host() -> None:
    providers = _valid_input().to_pystac_collection().providers
    assert providers is not None
    assert [(p.name, p.roles, p.url) for p in providers] == [
        ("NOAA NWS NCEP", ["producer"], "https://www.weather.gov/ncep/"),
        ("dynamical.org", ["processor", "host"], "https://dynamical.org/"),
    ]


def test_mirror_collection_links_its_source_as_via() -> None:
    source = UpstreamSource(href="https://example.org/source", title="Upstream")  # type: ignore[arg-type]
    collection = _valid_input(source=source).to_pystac_collection()
    via = [link for link in collection.links if link.rel == "via"]
    assert [(link.href, link.media_type, link.title) for link in via] == [
        ("https://example.org/source", "text/html", "Upstream")
    ]


def test_dynamical_org_produced_collection_is_official() -> None:
    collection = _valid_input(producer=DYNAMICAL_ORG).to_pystac_collection()
    providers = collection.providers
    assert providers is not None
    assert [(p.name, p.roles) for p in providers] == [
        ("dynamical.org", ["producer", "processor", "host"])
    ]
    assert not [link for link in collection.links if link.rel == "via"]


def test_catalog_item_rejects_mirror_without_source() -> None:
    with pytest.raises(pydantic.ValidationError, match="must set source"):
        CatalogItem(
            id=_TEST_ID,
            icechunk_href=f"s3://dynamical-noaa-gfs/{_TEST_ID}/v1.icechunk/",
            icechunk_region="us-west-2",
            **{**_PROSE_KWARGS, "source": None},  # type: ignore[arg-type]
        )


def test_catalog_item_rejects_source_on_dynamical_org_produced_data() -> None:
    with pytest.raises(pydantic.ValidationError, match="leave source unset"):
        CatalogItem(
            id=_TEST_ID,
            icechunk_href=f"s3://dynamical-noaa-gfs/{_TEST_ID}/v1.icechunk/",
            icechunk_region="us-west-2",
            **{**_PROSE_KWARGS, "model_id": "dynamical-test"},  # type: ignore[arg-type]
        )


def test_every_mirrored_catalog_item_names_its_source() -> None:
    for item in CATALOG_ITEMS:
        produced_here = MODELS[item.model_id].producer == DYNAMICAL_ORG
        assert (item.source is None) == produced_here, item.id


def test_staging_validation_report_links_use_draft() -> None:
    draft = "https://example.com/drafts/review/validation_report.html"
    item = CatalogItem(
        id=_TEST_ID,
        icechunk_href=f"s3://dynamical-noaa-gfs/{_TEST_ID}/v1.icechunk/",
        icechunk_region="us-west-2",
        **{  # type: ignore[arg-type]
            **_PROSE_KWARGS,
            "environments": ["staging", "test"],
            "draft_validation_report_url": draft,
        },
    )
    assert item.validation_url == draft
    assert f"[validation report]({draft})" in item.description_details("chunks")
    collection = _valid_input(draft_validation_report_url=draft).to_pystac_collection()
    links = [
        link
        for link in collection.links
        if link.title == "Draft validation report (unaccepted)"
    ]
    assert len(links) == 1
    assert links[0].target == draft


def test_production_rejects_draft_validation_report() -> None:
    with pytest.raises(pydantic.ValidationError, match="draft validation report"):
        CatalogItem(
            id=_TEST_ID,
            icechunk_href=f"s3://dynamical-noaa-gfs/{_TEST_ID}/v1.icechunk/",
            icechunk_region="us-west-2",
            **{  # type: ignore[arg-type]
                **_PROSE_KWARGS,
                "draft_validation_report_url": "https://example.com/drafts/report.html",
            },
        )


def test_icechunk_asset_offers_the_existing_https_endpoint_as_an_alternate() -> None:
    dataset = _valid_input()
    collection = dataset.to_pystac_collection().to_dict()
    assert (
        "https://stac-extensions.github.io/alternate-assets/v1.2.0/schema.json"
        in collection["stac_extensions"]
    )
    assets = collection["assets"]
    assert assets["icechunk"]["href"] == dataset.icechunk_href
    assert (
        assets["icechunk"]["alternate"]["https"]["href"]
        == assets["icechunk-https"]["href"]
        == dataset.icechunk_https_href
    )
