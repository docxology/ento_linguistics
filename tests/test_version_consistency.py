"""Check package, citation, and changelog versions agree."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_lock_matches_editable_project() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    packages = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))["package"]
    editable = [p for p in packages if p["source"].get("editable") == "."]
    assert [(p["name"], p["version"]) for p in editable] == [(project["name"], project["version"])]


def test_version_metadata_agrees() -> None:
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    init_text = (ROOT / "src" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'(?m)^__version__\s*=\s*"([^"]+)"', init_text)
    assert match and match.group(1) == version
    citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    cited = re.search(r'(?m)^version:\s*"?([^"\s]+)', citation)
    assert cited and cited.group(1) == version
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert version in changelog
    assert json.loads((ROOT / "codemeta.json").read_text(encoding="utf-8"))["version"] == version


def test_development_keeps_published_paper_identity() -> None:
    """The published edition's DOI and date belong to the paper citation."""
    cff = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    assert "doi" not in cff and "date-released" not in cff
    paper = cff["preferred-citation"]
    assert paper["version"] == "1.3.1"
    assert str(paper["date-released"]) == "2026-10-10"
    assert paper["doi"] == "10.5281/zenodo.23287623"


def test_unreleased_software_is_separate_from_the_preprint() -> None:
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    draft = yaml.safe_load((ROOT / "docs/manuscript/config.yaml").read_text(encoding="utf-8"))
    software = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))
    archive = ROOT / "docs/releases/v1.3.1"
    preprint = json.loads((archive / "zenodo-preprint.json").read_text(encoding="utf-8"))
    published = yaml.safe_load((archive / "paper.yaml").read_text(encoding="utf-8"))
    paper = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))["preferred-citation"]
    assert draft["paper"]["version"] == draft["publication"]["intended_version"] == software["version"] == version
    assert draft["publication"]["release_status"] == "unreleased"
    assert not {"doi", "version_doi", "zenodo_record_url"} & draft["publication"].keys()
    assert software["upload_type"] == "software" and "doi" not in software
    assert preprint["publication_type"] == "preprint"
    assert preprint["version"] == published["paper"]["version"] == paper["version"] == "1.3.1"
    assert published["publication"]["version_doi"] == paper["doi"]
    assert any(ref["identifier"] == paper["doi"] for ref in software["related_identifiers"])
    assert f"## [{version}] (planned)" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").splitlines()
