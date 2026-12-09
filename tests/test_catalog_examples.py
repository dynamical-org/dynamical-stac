"""Integration tests for published Python examples.

Each example advertises two variants — a dynamical-catalog snippet and a
library-free pystac + icechunk-over-HTTPS snippet. Both must run against the
live datasets.
"""

from __future__ import annotations

import ast
import json
import math
import pathlib
from collections.abc import Iterator
from concurrent.futures import Future, ThreadPoolExecutor

import pystac
import pytest

_STAC_DIR = pathlib.Path(__file__).parent.parent / "stac"

# The pystac variant hardcodes the production catalog URL (correct for users);
# rewrite it to the locally-generated catalog so the test exercises the current
# source rather than whatever prod happens to be serving.
_PROD_CATALOG_URL = "https://stac.dynamical.org/catalog.json"
_STAGING_CATALOG_URL = "https://stac-staging.dynamical.org/catalog.json"

# Import forms an example is allowed to use. The dynamical-catalog variant
# imports only dynamical_catalog; the pystac variant imports icechunk/pystac/
# xarray.
_ALLOWED_IMPORTS: set[tuple[str, str | None]] = {
    ("dynamical_catalog", None),
    ("icechunk", None),
    ("pystac", None),
    ("xarray", "xr"),
}


def _collect_python_examples() -> list[tuple[str, str, str, str]]:
    examples: list[tuple[str, str, str, str]] = []
    for collection_json in sorted(_STAC_DIR.glob("*/collection.json")):
        data = json.loads(collection_json.read_text())
        for ex in data.get("examples", []):
            examples.extend(
                (
                    collection_json.parent.name,
                    ex["title"],
                    variant["label"],
                    variant["code"],
                )
                for variant in ex.get("variants", [])
                if variant.get("language") == "python"
            )
    return examples


_PYTHON_EXAMPLES = _collect_python_examples()


def _assert_allowed_imports(code: str) -> None:
    """Gate exec(): every import must be on the allowlist; no `from` imports."""
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            raise AssertionError(f"disallowed `from` import: {ast.unparse(node)!r}")
        if isinstance(node, ast.Import):
            for alias in node.names:
                if (alias.name, alias.asname) not in _ALLOWED_IMPORTS:
                    raise AssertionError(f"disallowed import: {ast.unparse(node)!r}")


def _exec_example(
    collection_id: str,
    label: str,
    code: str,
    root_url: str,
    results: dict[str, object] | None = None,
) -> None:
    _assert_allowed_imports(code)
    local_code = code.replace(
        _PROD_CATALOG_URL, f"{root_url}/catalog-production.json"
    ).replace(_STAGING_CATALOG_URL, f"{root_url}/catalog.json")
    globals_ns = {} if results is None else results
    globals_ns["__name__"] = f"example::{collection_id}"
    exec(  # noqa: S102
        compile(local_code, f"<example:{collection_id}:{label}>", "exec"),
        globals_ns,
    )


@pytest.fixture(scope="module")
def example_results(
    served_production_catalog: object,
    served_catalog: tuple[pathlib.Path, str],
) -> dict[tuple[str, str, str, str], Future[None]]:
    """Prefetch the smaller examples with two workers, even under -k.

    Like URL prefetch, selection still runs all pooled cases when this fixture is used.
    Exceptions stay in futures for the original parametrized tests to report.
    """
    # served_catalog has opened/read every dataset and resolved its codecs.
    # Warm the client root on the main thread before workers open datasets.
    served_production_catalog.list()  # type: ignore[attr-defined]
    _, root_url = served_catalog
    # Joining here finishes all workers before the catalog URL patch tears down.
    with ThreadPoolExecutor(max_workers=2) as executor:
        return {
            (cid, title, label, code): executor.submit(
                _exec_example, cid, label, code, root_url
            )
            # Separate each collection's variants so their working sets are less
            # likely to overlap. Futures still map to the original test IDs.
            for cid, title, label, code in sorted(_PYTHON_EXAMPLES, key=lambda e: e[2])
        }


def test_examples_found() -> None:
    # Guard against silently skipping everything if globbing breaks.
    assert _PYTHON_EXAMPLES, "no python examples found under stac/*/collection.json"


@pytest.mark.integration
@pytest.mark.parametrize(
    ("collection_id", "title", "label", "code"),
    _PYTHON_EXAMPLES,
    ids=[f"{cid}:{title}:{label}" for cid, title, label, _ in _PYTHON_EXAMPLES],
)
def test_example_executes(  # noqa: PLR0917
    served_production_catalog: object,
    collection_id: str,
    title: str,
    label: str,
    code: str,
    example_results: dict[tuple[str, str, str, str], Future[None]],
) -> None:
    _assert_allowed_imports(code)
    assert served_production_catalog is not None
    example_results[collection_id, title, label, code].result()


@pytest.mark.integration
@pytest.mark.parametrize(
    ("cadence", "sample_names"),
    [("6-hourly", ("temperature",)), ("daily", ("temperature", "height"))],
)
def test_subs_staging_examples_read_forecast_values(
    served_catalog: tuple[pathlib.Path, str],
    monkeypatch: pytest.MonkeyPatch,
    cadence: str,
    sample_names: tuple[str, ...],
) -> None:
    dynamical_catalog = pytest.importorskip("dynamical_catalog")
    _, root_url = served_catalog
    staging_url = f"{root_url}/catalog.json"
    collection_id = f"ecmwf-ifs-subs-forecast-46-day-{cadence}-1-5-degree"
    collection = pystac.Catalog.from_file(staging_url).get_child(collection_id)
    assert collection is not None, f"{collection_id} is missing from the staging root"
    monkeypatch.setenv("DYNAMICAL_STAC_CATALOG_URL", staging_url)
    dynamical_catalog.clear_cache()
    try:
        snippets = {
            variant["label"]: variant["code"]
            for example in collection.extra_fields["examples"]
            for variant in example["variants"]
            if variant["language"] == "python"
        }
        for label in ("dynamical-catalog", "pystac"):
            results: dict[str, object] = {}
            _exec_example(collection_id, label, snippets[label], root_url, results)
            for name in sample_names:
                value = results[name]
                assert isinstance(value, float), (
                    f"{label} did not read a number for {name}"
                )
                assert math.isfinite(value), f"{label} returned {value!r} for {name}"
    finally:
        dynamical_catalog.clear_cache()


@pytest.fixture(scope="module")
def served_production_catalog(
    served_catalog: tuple[pathlib.Path, str],
) -> Iterator[object]:
    """Examples under stac/ must also work for production-only datasets."""
    dynamical_catalog = pytest.importorskip("dynamical_catalog")
    from dynamical_catalog import _stac  # noqa: PLC0415

    _, root_url = served_catalog
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(_stac, "STAC_CATALOG_URL", f"{root_url}/catalog-production.json")
        _stac.clear_cache()
        try:
            yield dynamical_catalog
        finally:
            _stac.clear_cache()
