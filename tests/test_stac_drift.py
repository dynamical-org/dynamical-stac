"""Every committed environment must match today's live generated catalogs.

The session-scoped ``generated`` fixture in conftest shares one live generation
of every environment with test_test_catalog.py. All consumers are read-only.
"""

from __future__ import annotations

import json
import pathlib

import pytest

from environments import STAC_ENVIRONMENTS
from generate import without_asset_file_sizes

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.mark.integration
@pytest.mark.parametrize(
    "environment_directory",
    sorted({environment.directory for environment in STAC_ENVIRONMENTS}),
)
def test_committed_stac_matches_generated(
    generated: pathlib.Path, environment_directory: str
) -> None:
    committed_dir = REPO_ROOT / environment_directory
    generated_dir = generated / environment_directory

    committed_files = {
        p.relative_to(committed_dir) for p in committed_dir.rglob("*") if p.is_file()
    }
    generated_files = {
        p.relative_to(generated_dir) for p in generated_dir.rglob("*") if p.is_file()
    }

    missing = generated_files - committed_files
    extra = committed_files - generated_files
    assert not missing, (
        f"Missing from {environment_directory}/: {sorted(missing)}. Run `scripts/generate`."
    )
    assert not extra, (
        f"Unexpected in {environment_directory}/: {sorted(extra)}. Run `scripts/generate`."
    )

    mismatches: list[str] = []
    for rel in sorted(committed_files):
        committed = (committed_dir / rel).read_text()
        generated_text = (generated_dir / rel).read_text()
        if rel.suffix == ".json":
            committed_json = json.loads(committed)
            generated_json = json.loads(generated_text)
            if rel.name == "collection.json":
                for directory, document in (
                    (committed_dir, committed_json),
                    (generated_dir, generated_json),
                ):
                    assets = document["assets"]
                    is_virtual = (
                        "icechunk:virtual_chunk_containers" in assets["icechunk"]
                    )
                    for key, asset in assets.items():
                        if key == "icechunk" and not is_virtual:
                            size = asset.get("file:size")
                            assert type(size) is int, (
                                f"{directory / rel}: {key} needs an integer file:size"
                            )
                            assert size > 0, (
                                f"{directory / rel}: {key} needs a positive file:size"
                            )
                        else:
                            assert "file:size" not in asset, (
                                f"{directory / rel}: {key} must omit file:size"
                            )
            committed_metadata = without_asset_file_sizes(committed_json)
            same = committed_metadata == without_asset_file_sizes(generated_json)
        else:
            same = committed == generated_text
        if not same:
            mismatches.append(str(rel))

    assert not mismatches, (
        f"Content drift vs {environment_directory}/ in: {mismatches}. Run `scripts/generate`."
    )
