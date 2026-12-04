from __future__ import annotations

import json
import pathlib
import re

import pystac
import pytest

from sidecars import collection_agents

ROOT = pathlib.Path(__file__).resolve().parents[1]
STAC = ROOT / "stac"
WEATHERNEXT_COLLECTIONS = sorted(ROOT.glob("stac*/google-weathernext*/collection.json"))
COLLECTION = STAC / "noaa-gfs-analysis" / "collection.json"
ALL_COLLECTIONS = sorted(ROOT.glob("stac*/*/collection.json"))


def _readme(collection_path: pathlib.Path) -> str:
    collection = json.loads(collection_path.read_text())
    link = next(link for link in collection["links"] if link["rel"] == "describedby")
    return (collection_path.parent / link["href"]).read_text()


def _license_section(readme: str) -> str:
    return readme.split("## License\n\n", 1)[1].split("\n\n## ", 1)[0]


def test_linked_readme_identifies_the_license_and_source_for_mirrored_data() -> None:
    collection = json.loads(COLLECTION.read_text())
    links = collection["links"]
    readme_link = next(link for link in links if link["rel"] == "describedby")
    readme = (COLLECTION.parent / readme_link["href"]).read_text()

    assert collection["license"] in readme
    for link in links:
        if link["rel"] == "via":
            assert link["href"] in readme
    for provider in collection["providers"]:
        assert provider["url"] in readme


def test_readme_puts_the_model_description_before_the_dataset_summary() -> None:
    collection = json.loads(COLLECTION.read_text())
    readme = _readme(COLLECTION)
    assert readme.index(collection["description_model"]) < readme.index(
        collection["description_summary"]
    )


def test_readme_license_is_a_bare_link_when_it_is_the_only_license_link() -> None:
    collection = json.loads(COLLECTION.read_text())
    (link,) = [link for link in collection["links"] if link["rel"] == "license"]
    assert _license_section(_readme(COLLECTION)) == f"[{link['title']}]({link['href']})"


def test_readme_lists_license_links_when_there_are_additional_terms() -> None:
    path = STAC / "ecmwf-ifs-ens-forecast-15-day-0-25-degree" / "collection.json"
    collection = json.loads(path.read_text())
    links = [link for link in collection["links"] if link["rel"] == "license"]
    assert len(links) > 1
    assert _license_section(_readme(path)) == "\n".join(
        [
            f"{collection['license']}.",
            "",
            *(f"- [{link['title']}]({link['href']})" for link in links),
        ]
    )


def test_weathernext_collections_cover_every_published_tree() -> None:
    trees = {path.parents[1].name for path in WEATHERNEXT_COLLECTIONS}
    assert trees == {"stac", "stac-staging", "stac-test"}
    assert len(WEATHERNEXT_COLLECTIONS) == 6 * len(trees)


@pytest.mark.parametrize(
    "path",
    WEATHERNEXT_COLLECTIONS,
    ids=[f"{p.parents[1].name}/{p.parent.name}" for p in WEATHERNEXT_COLLECTIONS],
)
def test_readme_license_keeps_an_attribution_with_a_copyright_notice(
    path: pathlib.Path,
) -> None:
    attribution = json.loads(path.read_text())["attribution"]
    assert "©" in attribution
    assert _license_section(_readme(path)).endswith(f"\n\n{attribution}")


def test_readme_drops_an_attribution_without_a_copyright_notice() -> None:
    attribution = json.loads(COLLECTION.read_text())["attribution"]
    assert attribution not in _readme(COLLECTION)


def test_linked_agent_notes_include_repository_urls_and_examples() -> None:
    collection = json.loads(COLLECTION.read_text())
    agents_link = next(link for link in collection["links"] if link["rel"] == "agents")
    agents = (COLLECTION.parent / agents_link["href"]).read_text()

    for asset in collection["assets"].values():
        assert asset["href"] in agents
    for example in collection["examples"]:
        for variant in example["variants"]:
            assert variant["code"] in agents


@pytest.mark.parametrize(
    "path",
    ALL_COLLECTIONS,
    ids=[f"{p.parents[1].name}/{p.parent.name}" for p in ALL_COLLECTIONS],
)
def test_agent_notes_repeat_the_readme_chunk_and_validation_sections(
    path: pathlib.Path,
) -> None:
    readme = (path.parent / "README.md").read_text()
    agents = (path.parent / "AGENTS.md").read_text()
    for heading in ("Chunks and shards", "Chunks", "Validation report"):
        in_readme = re.search(rf"^### {heading}[ \t]*$", readme, re.MULTILINE)
        marker = f"\n## {heading}\n\n"
        assert (marker in agents) == bool(in_readme), heading
        if in_readme:
            body = agents.split(marker, 1)[1].split("\n## ", 1)[0].rstrip("\n")
            assert body in readme[in_readme.end() :], heading


_PROSE = """### Source

Upstream text.

### Chunks and shards\x20\x20\x20

Intro paragraph.

    indented = "code block"

```python
### align reads with the chunk grid
ds = ds.isel(time=slice(0, 60))
```

After the fence.

#### Table

| a | b |

## Unrelated

Not part of any section.

### Validation report

Review the report.
"""


def _agents_for(details: str) -> str:
    collection = pystac.Collection.from_file(str(COLLECTION))
    collection.extra_fields["description_details"] = details
    return collection_agents(collection)


def test_agent_notes_copy_sections_whole_through_fences_and_subheadings() -> None:
    agents = _agents_for(_PROSE)
    chunks = agents.split("\n## Chunks and shards\n\n", 1)[1]
    assert chunks.startswith(
        "Intro paragraph.\n\n"
        '    indented = "code block"\n\n'
        "```python\n### align reads with the chunk grid\n"
    )
    assert (
        "After the fence.\n\n#### Table\n\n| a | b |\n\n## Validation report" in chunks
    )
    assert "Not part of any section." not in agents
    assert agents.endswith("\n## Validation report\n\nReview the report.\n")


def test_agent_notes_omit_sections_the_prose_lacks() -> None:
    agents = _agents_for("### Source\n\nUpstream text.\n")
    assert "\n## Chunks" not in agents
    assert "\n## Validation report" not in agents
