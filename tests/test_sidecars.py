from __future__ import annotations

import json
import pathlib

COLLECTION = (
    pathlib.Path(__file__).resolve().parents[1]
    / "stac"
    / "noaa-gfs-analysis"
    / "collection.json"
)


def test_linked_readme_identifies_the_license_and_source_for_mirrored_data() -> None:
    collection = json.loads(COLLECTION.read_text())
    links = collection["links"]
    readme_link = next(link for link in links if link["rel"] == "describedby")
    readme = (COLLECTION.parent / readme_link["href"]).read_text()

    assert collection["license"] in readme
    assert collection["attribution"] in readme
    for link in links:
        if link["rel"] == "via":
            assert link["href"] in readme
    for provider in collection["providers"]:
        assert provider["url"] in readme


def test_linked_agent_notes_include_repository_urls_and_examples() -> None:
    collection = json.loads(COLLECTION.read_text())
    agents_link = next(link for link in collection["links"] if link["rel"] == "agents")
    agents = (COLLECTION.parent / agents_link["href"]).read_text()

    for asset in collection["assets"].values():
        assert asset["href"] in agents
    for example in collection["examples"]:
        for variant in example["variants"]:
            assert variant["code"] in agents
