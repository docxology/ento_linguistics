"""Check package, citation, and changelog versions agree."""

from __future__ import annotations

import json
import re
import tomllib
from datetime import date
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def _matches_locked_version(declared: str, locked: str) -> bool:
    """Keep CalVer padding in metadata while checking uv's numeric release segments."""
    if not re.fullmatch(r"[0-9]{4}\.[0-9]{2}\.[0-9]{2}(?:\.[0-9]+)?", declared):
        return False
    try:
        date.fromisoformat(declared[:10].replace(".", "-"))
    except ValueError:
        return False
    return locked == ".".join(str(int(part)) for part in declared.split("."))


@pytest.mark.parametrize(
    ("declared", "locked"),
    [
        ("2027.01.03", "2027.1.3"),
        ("2028.02.29.2", "2028.2.29.2"),
        ("2027.12.31", "2027.12.31"),
    ],
)
def test_lock_accepts_normalized_calendar_versions(declared: str, locked: str) -> None:
    assert _matches_locked_version(declared, locked)


@pytest.mark.parametrize(
    ("declared", "locked"),
    [
        ("2027.1.3", "2027.1.3"),
        ("2027.02.29", "2027.2.29"),
        ("2027.01.03", "2027.1.4"),
        ("2027.01.03", "2027.01.03"),
        ("2027.01.03.2", "2027.1.3"),
        ("2027.01.03.2", "2027.1.3.3"),
    ],
)
def test_lock_rejects_invalid_dates_or_different_releases(declared: str, locked: str) -> None:
    assert not _matches_locked_version(declared, locked)


def test_lock_matches_editable_project() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    packages = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))["package"]
    editable = [p for p in packages if p["source"].get("editable") == "."]
    assert [p["name"] for p in editable] == [project["name"]]
    assert _matches_locked_version(project["version"], editable[0]["version"])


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
