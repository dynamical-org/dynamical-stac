"""Integration test: every link/href in the committed STAC tree resolves,
and the link graph reaches exactly the set of files on disk.

What this catches that the other tests miss:

* `test_stac_drift.py` checks committed-vs-regenerated equality but won't
  notice if both sides agree on a broken link.
* `test_stac_check.py` runs best-practice rules but does not verify that
  every `href` actually points somewhere real.
* `test_stac_browse.py` opens via pystac-client (which silently tolerates
  missing children) and only asserts collection IDs are present.
* `test_stac_schema_validation.py` validates each file's *shape* but not
  its *references*.

A 404'd `child` link, a `self` link that doesn't match its own filename,
or an orphaned committed `collection.json` with no parent link will cause
a generic STAC client (rust-stac, go-stac, QGIS) to either silently skip
the dataset or hard-error. Catch it here.
"""

from __future__ import annotations

import json
import pathlib
from collections import deque

import pystac
import pytest

from catalog import _COLLECTION_IDS
from environments import PRODUCTION, STAC_ENVIRONMENTS, StacEnvironment

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]

_SUBS_46_DAY_COLLECTION_IDS = (
    "ecmwf-ifs-subs-forecast-46-day-daily-1-5-degree",
    "ecmwf-ifs-subs-forecast-46-day-6-hourly-1-5-degree",
)

# Each committed tree uses ABSOLUTE_PUBLISHED hrefs, so every href under its
# environment's public base URL maps 1:1 onto a path inside that tree.
_PUBLIC_BASES = {
    REPO_ROOT / environment.directory: environment.root_href.rstrip("/") + "/"
    for environment in STAC_ENVIRONMENTS
}


def _tree_of(json_path: pathlib.Path) -> pathlib.Path:
    return next(tree for tree in _PUBLIC_BASES if json_path.is_relative_to(tree))


# Link rels whose targets must live inside our published tree. Other rels
# (`license`, `about`, `example`, etc.) point at external sites; we don't
# probe those over the network here — `tests/test_catalog_read.py` already
# HEADs notebook URLs.
_INTERNAL_LINK_RELS = frozenset({"root", "self", "parent", "child", "item"})


def _public_url_to_local_path(href: str, tree: pathlib.Path) -> pathlib.Path | None:
    """Map a publication URL back to its committed file.

    Returns None if `href` does not point inside our published tree (e.g.
    license/about/example links to external domains).
    """
    public_base = _PUBLIC_BASES[tree]
    if not href.startswith(public_base):
        return None
    return tree / href[len(public_base) :]


# --- Round-trip pystac parse + traversal ----------------------------------


@pytest.mark.integration
def test_pystac_round_trip_walks_every_collection(
    served_catalog: tuple[pathlib.Path, str],
) -> None:
    """`pystac.read_file()` followed by `get_children()` reaches every
    declared collection. This is the most common Python STAC client usage
    pattern; if it can't traverse the tree, neither can downstream tools
    that build on pystac (pystac-client, stactools, odc-stac).

    Reads from the freshly-generated, locally-served catalog rather than
    the committed tree — the committed tree carries absolute
    `https://stac.dynamical.org/...` hrefs that pystac would follow over
    the network, so a PR adding a new collection would always fail here
    until the deploy lands.
    """
    _, root_url = served_catalog
    catalog = pystac.read_file(f"{root_url}/catalog.json")
    assert isinstance(catalog, pystac.Catalog)

    children = list(catalog.get_children())
    reached = {c.id for c in children}
    assert reached == set(_COLLECTION_IDS), (
        f"pystac traversal mismatch. Expected {sorted(_COLLECTION_IDS)}, "
        f"got {sorted(reached)}."
    )

    # Each child must in turn be a fully-formed Collection — not a stub.
    for child in children:
        assert isinstance(child, pystac.Collection)
        assert child.title, f"{child.id}: missing title after pystac round-trip"
        assert child.extent.spatial.bboxes, f"{child.id}: missing spatial extent"
        assert child.extent.temporal.intervals, f"{child.id}: missing temporal extent"
        assert "icechunk" in child.assets, f"{child.id}: missing icechunk asset"


@pytest.mark.parametrize(
    "environment", STAC_ENVIRONMENTS, ids=lambda environment: environment.name
)
def test_published_roots_replace_ens_46_day_with_subs(
    environment: StacEnvironment,
) -> None:
    tree = REPO_ROOT / environment.directory
    catalog = pystac.Catalog.from_file(str(tree / environment.root_filename))
    child_hrefs = {link.get_href() for link in catalog.get_links("child")}
    retired_hrefs = {
        f"{environment.root_href}/ecmwf-ifs-ens-forecast-46-day-{cadence}-1-5-degree/collection.json"
        for cadence in ("daily", "6-hourly")
    }
    replacement_hrefs = {
        f"{environment.root_href}/{collection_id}/collection.json"
        for collection_id in _SUBS_46_DAY_COLLECTION_IDS
    }
    linked_retired = retired_hrefs & child_hrefs
    missing_replacements = replacement_hrefs - child_hrefs
    assert not linked_retired
    assert not missing_replacements


@pytest.mark.parametrize("collection_id", _SUBS_46_DAY_COLLECTION_IDS)
def test_production_subs_46_day_collections_link_to_shared_notebook(
    collection_id: str,
) -> None:
    path = REPO_ROOT / PRODUCTION.directory / collection_id / "collection.json"
    collection = pystac.Collection.from_file(str(path))
    notebook_href = (
        "https://github.com/dynamical-org/notebooks/blob/main/"
        "ecmwf-ifs-subs-forecast-46-day-1-5-degree.ipynb"
    )
    assert notebook_href in {
        link.get_href() for link in collection.get_links("example")
    }


# --- Link-by-link integrity ------------------------------------------------

_STAC_FILES = sorted(p for tree in _PUBLIC_BASES for p in tree.rglob("*.json"))


@pytest.mark.integration
@pytest.mark.parametrize(
    "json_path",
    _STAC_FILES,
    ids=[str(p.relative_to(REPO_ROOT)) for p in _STAC_FILES],
)
def test_internal_links_resolve_to_committed_files(
    json_path: pathlib.Path,
) -> None:
    """Every internal-rel link (root/self/parent/child/item) whose href
    falls under the public base URL maps to a file we actually committed.

    This catches: stale child links after a collection is removed, typoed
    hrefs, missing regeneration after an id change.
    """
    obj = json.loads(json_path.read_text())
    broken: list[str] = []
    for link in obj.get("links", []):
        rel = link.get("rel")
        if rel not in _INTERNAL_LINK_RELS:
            continue
        href = link.get("href", "")
        tree = _tree_of(json_path)
        target = _public_url_to_local_path(href, tree)
        # rel=root/self/parent/child/item that escapes its environment's publication
        # tree is a bug — the catalog should not be cross-linking to a
        # different STAC root, another environment's included.
        assert target is not None, (
            f"{json_path.relative_to(REPO_ROOT)}: rel={rel} "
            f"href={href!r} is not under {_PUBLIC_BASES[tree]!r}"
        )
        if not target.is_file():
            broken.append(f"rel={rel} href={href} -> {target} (missing)")

    assert not broken, (
        f"{json_path.relative_to(REPO_ROOT)} has dangling links:\n  "
        + "\n  ".join(broken)
    )


@pytest.mark.integration
@pytest.mark.parametrize(
    "json_path",
    _STAC_FILES,
    ids=[str(p.relative_to(REPO_ROOT)) for p in _STAC_FILES],
)
def test_self_link_matches_file_location(json_path: pathlib.Path) -> None:
    """The `self` link's href, mapped back through the public base URL,
    must point at the file containing it.

    A mismatch means the file got renamed/moved without regenerating —
    clients that trust `self` (notably pystac-client and many JS browsers)
    will follow it to a 404.
    """
    obj = json.loads(json_path.read_text())
    self_links = [link for link in obj.get("links", []) if link.get("rel") == "self"]
    assert len(self_links) == 1, (
        f"{json_path.relative_to(REPO_ROOT)}: expected exactly one "
        f"rel=self link, found {len(self_links)}"
    )
    href = self_links[0]["href"]
    target = _public_url_to_local_path(href, _tree_of(json_path))
    assert target is not None, (
        f"{json_path.relative_to(REPO_ROOT)}: self href {href!r} "
        f"is not under {_PUBLIC_BASES[_tree_of(json_path)]!r}"
    )
    assert target.resolve() == json_path.resolve(), (
        f"{json_path.relative_to(REPO_ROOT)}: self link points at "
        f"{target.relative_to(REPO_ROOT)}, not at itself"
    )


@pytest.mark.integration
@pytest.mark.parametrize(
    "json_path",
    _STAC_FILES,
    ids=[str(p.relative_to(REPO_ROOT)) for p in _STAC_FILES],
)
def test_root_link_points_to_catalog(json_path: pathlib.Path) -> None:
    """Every file declares the same `rel=root` href, pointing at the
    top-level catalog. STAC clients use this to discover the catalog from
    any single item; if it diverges, deep-linking breaks.
    """
    obj = json.loads(json_path.read_text())
    root_links = [link for link in obj.get("links", []) if link.get("rel") == "root"]
    assert len(root_links) == 1, (
        f"{json_path.relative_to(REPO_ROOT)}: expected exactly one "
        f"rel=root link, found {len(root_links)}"
    )
    expected = f"{_PUBLIC_BASES[_tree_of(json_path)]}catalog.json"
    assert root_links[0]["href"] == expected, (
        f"{json_path.relative_to(REPO_ROOT)}: root href "
        f"{root_links[0]['href']!r} != {expected!r}"
    )


# --- Whole-graph reachability ---------------------------------------------


@pytest.mark.integration
@pytest.mark.parametrize("tree", _PUBLIC_BASES, ids=lambda tree: tree.name)
def test_link_graph_reaches_every_committed_file(tree: pathlib.Path) -> None:
    """BFS from every environment root via `child`+`item` links must reach every
    *.json file in the environment's tree, and every reached file must exist on disk.

    Detects two failure modes a generic STAC reader can't recover from:
      * Orphaned files: committed but no parent links to them. A reader
        starting from the root catalog will never see them, so users won't
        either — silent loss.
      * Phantom children: a `child`/`item` link whose target was never
        committed. The reader 404s and either skips the entry or aborts.
    """
    on_disk = {p.resolve() for p in tree.rglob("*.json")}
    queue: deque[pathlib.Path] = deque(
        (tree / environment.root_filename).resolve()
        for environment in STAC_ENVIRONMENTS
        if environment.directory == tree.name
    )
    seen: set[pathlib.Path] = set()
    missing: list[str] = []

    while queue:
        path = queue.popleft()
        if path in seen:
            continue
        seen.add(path)
        if not path.is_file():
            missing.append(str(path.relative_to(REPO_ROOT)))
            continue
        obj = json.loads(path.read_text())
        for link in obj.get("links", []):
            if link.get("rel") not in {"child", "item"}:
                continue
            target = _public_url_to_local_path(link.get("href", ""), tree)
            if target is None:
                continue
            queue.append(target.resolve())

    assert not missing, (
        f"child/item links point to files not in the committed tree: {missing}"
    )

    orphans = on_disk - seen
    assert not orphans, (
        f"files in {tree.name}/ are unreachable from catalog.json via child/item "
        f"links: {sorted(p.relative_to(REPO_ROOT) for p in orphans)}"
    )
