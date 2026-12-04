"""Integration test: every committed STAC document must pass JSON Schema
validation against the official STAC 1.1.0 spec *and* every extension it
declares.

`pystac.Catalog.validate_all()` runs during `generate()` (src/generate.py),
but nothing asserts the *committed* `stac/` tree — what we actually ship —
still validates today. A drift between schema versions, a stale committed
file, or a hand-edit that omits a required field would slip through every
existing test (test_stac_drift.py compares JSON equality, test_stac_check.py
only flags best-practice warnings, test_stac_browse.py only checks pystac-
client can navigate the catalog).

This test is the contract: every JSON file under `stac/` validates against
the full set of schemas pystac claims it should, including every URI listed
in `stac_extensions`. If a generic STAC client (pystac, rust-stac, go-stac,
QGIS) refuses to read a file, this test should already have caught it.
"""

from __future__ import annotations

import json
import pathlib

import pystac
import pystac.errors
import pystac.validation
import pytest

from environments import STAC_ENVIRONMENTS

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
_STAC_FILES = sorted(
    {
        p
        for environment in STAC_ENVIRONMENTS
        for p in (REPO_ROOT / environment.directory).rglob("*.json")
    }
)


@pytest.mark.integration
@pytest.mark.parametrize(
    "json_path",
    _STAC_FILES,
    ids=[str(p.relative_to(REPO_ROOT)) for p in _STAC_FILES],
)
def test_committed_stac_validates_against_schemas(json_path: pathlib.Path) -> None:
    """Parse every file with PySTAC and validate its raw committed JSON,
    including every schema URI it declares in `stac_extensions`."""
    pystac.read_file(str(json_path))
    # Retain PySTAC parsing coverage, but validate the original committed JSON.
    # obj.validate() serializes it again, resolving its published root link over
    # HTTP once per document even though schema validation needs no traversal.
    document = json.loads(json_path.read_text())
    try:
        validated = pystac.validation.validate_dict(document, href=str(json_path))
    except pystac.errors.STACValidationError as e:
        pytest.fail(f"{json_path.relative_to(REPO_ROOT)} failed schema validation: {e}")

    # Core spec must always be among the validated schemas.
    assert validated, f"{json_path.relative_to(REPO_ROOT)}: no schemas validated"

    # The registry discovers the profile and collection extensions through these URIs.
    required = {"https://schemas.portolan-sdi.org/portolan/v0.3.0/schema.json"}
    if document["type"] == "Collection":
        required.update(
            {
                "https://stac-extensions.github.io/version/v1.2.0/schema.json",
                "https://stac-extensions.github.io/alternate-assets/v1.2.0/schema.json",
            }
        )
    assert required <= set(validated)

    # Every declared extension must have actually been validated, not silently
    # skipped (pystac will skip a schema URI it cannot fetch). A typo or a
    # 404'd extension URI would otherwise reach production unnoticed.
    declared = set(document.get("stac_extensions", []))
    missing = declared - set(validated)
    assert not missing, (
        f"{json_path.relative_to(REPO_ROOT)} declares extensions that pystac "
        f"did not validate: {sorted(missing)}. Either the schema URI is wrong "
        f"or the schema is unreachable."
    )


@pytest.mark.integration
def test_committed_catalog_validate_all_recursively(
    served_catalog: tuple[pathlib.Path, str],
) -> None:
    """`Catalog.validate_all()` walks every child/item and validates each.

    Reads from the freshly-generated, locally-served catalog rather than
    the committed tree — `pystac.read_file` would otherwise follow the
    committed tree's absolute `https://stac.dynamical.org/...` hrefs over
    the network, so a PR adding a new collection would always fail here
    until the deploy lands. `test_stac_drift.py` already enforces that
    the regenerated tree equals the committed tree, so this is equivalent.
    """
    _, root_url = served_catalog
    catalog = pystac.read_file(f"{root_url}/catalog.json")
    assert isinstance(catalog, pystac.Catalog)
    catalog.make_all_asset_hrefs_absolute()
    try:
        catalog.validate_all()
    except pystac.errors.STACValidationError as e:
        pytest.fail(f"catalog.validate_all() failed: {e}")
