"""Check package, citation, and changelog versions agree."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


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
