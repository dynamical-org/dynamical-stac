"""Check published validation reports for committed production and staging collections.

Production collections link to validation pages on dynamical.org. The website
builds those pages from the published ``validation_summary.md`` files, which can
be checked before the production pages go live.

Staging-only collections with accepted reports link directly to the published
HTML. Fetch the links in their committed collections. Draft reports have a
separate review link and are outside these checks.
"""

from __future__ import annotations

import json
import pathlib
import urllib.error
import urllib.request
from concurrent.futures import Future, ThreadPoolExecutor

import pytest

from catalog import CATALOG_ITEMS

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
COMMITTED_STAC = REPO_ROOT / "stac"

_VALIDATION_LINK_TITLE = "Validation report"
_REPORTS_BASE_URL = "https://dataset-validation-reports.dynamical.org"


def _production_collections() -> list[tuple[str, str]]:
    """(id, validation report href) for each committed collection."""
    out: list[tuple[str, str]] = []
    for path in sorted(COMMITTED_STAC.glob("*/collection.json")):
        collection = json.loads(path.read_text())
        hrefs = [
            link["href"]
            for link in collection["links"]
            if link.get("title") == _VALIDATION_LINK_TITLE
        ]
        assert len(hrefs) == 1, (
            f"{path.parent.name} has {len(hrefs)} {_VALIDATION_LINK_TITLE!r} links"
        )
        out.append((collection["id"], hrefs[0]))
    return out


_PRODUCTION_COLLECTIONS = _production_collections()

assert _PRODUCTION_COLLECTIONS, "no committed collections found"


def _fetch(url: str) -> str:
    req = urllib.request.Request(url)  # noqa: S310
    req.add_header("User-Agent", "dynamical-stac-tests")
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310
        return resp.read().decode("utf-8", errors="replace")


def _report_url(collection_id: str) -> str:
    return f"{_REPORTS_BASE_URL}/{collection_id}/latest/validation_summary.md"


@pytest.fixture(scope="module")
def validation_reports() -> dict[str, Future[str]]:
    """Prefetch all report URLs, even under -k, retaining per-item exceptions."""
    with ThreadPoolExecutor(max_workers=8) as executor:
        return {
            collection_id: executor.submit(_fetch, _report_url(collection_id))
            for collection_id, _ in _PRODUCTION_COLLECTIONS
        }


@pytest.mark.integration
@pytest.mark.parametrize(
    ("collection_id", "href"),
    _PRODUCTION_COLLECTIONS,
    ids=[c[0] for c in _PRODUCTION_COLLECTIONS],
)
def test_validation_report_is_published(
    collection_id: str, href: str, validation_reports: dict[str, Future[str]]
) -> None:
    assert href == f"https://dynamical.org/catalog/{collection_id}/validation/"

    report_url = _report_url(collection_id)
    try:
        markdown = validation_reports[collection_id].result()
    except urllib.error.HTTPError as e:
        pytest.fail(
            f"{report_url} returned {e.code}; the website renders "
            f"{href} from this report, so publish it for {collection_id!r} "
            f"(or republish it under that id if the dataset was renamed)"
        )

    assert "\n## Summary\n" in markdown, f"{report_url} is missing the Summary section"


@pytest.mark.integration
@pytest.mark.parametrize(
    "collection_id",
    [
        item.id
        for item in CATALOG_ITEMS
        if "staging" in item.environments
        and "production" not in item.environments
        and item.draft_validation_report_url is None
    ],
)
def test_staging_validation_report_is_published(collection_id: str) -> None:
    path = REPO_ROOT / "stac-staging" / collection_id / "collection.json"
    collection = json.loads(path.read_text())
    hrefs = [
        link["href"]
        for link in collection["links"]
        if link["rel"] == "about" and link.get("title") == _VALIDATION_LINK_TITLE
    ]
    assert hrefs == [
        f"{_REPORTS_BASE_URL}/{collection_id}/latest/validation_report.html"
    ]
    _fetch(hrefs[0])
