"""Check the portable registry's separation of visible captions and alt text."""

import json
from pathlib import Path
from runpy import run_path

import pytest


ROOT = Path(__file__).resolve().parents[1]
PREPARE = run_path(str(ROOT / "scripts/_prepare_template_manuscript.py"))


@pytest.mark.parametrize(
    ("label", "caption", "expected_topic"),
    [
        (
            "fig:terminology_network",
            r"Visual edge weights (Eq.~\ref{eq:network_edge_weight}).",
            "co-occurrence",
        ),
        (
            "fig:domain_overlap",
            r"Overlap (Eq.~\ref{eq:overlap_coefficient}).",
            "Heatmap",
        ),
        (
            "fig:domain_patterns_grid",
            r"Same classifier as Figure \ref{fig:unit_individuality_patterns}.",
            "single words",
        ),
        (
            "fig:concept_hierarchy",
            r"Weighted degree (Eq.~\ref{eq:overlap_coefficient}).",
            "summed vocabulary overlap",
        ),
    ],
)
def test_cross_referenced_caption_has_independent_alt(label, caption, expected_topic):
    record = PREPARE["portable_figure_record"]("figure.png", label, caption, "abc")
    assert record["caption"] == caption
    assert expected_topic in record["alt_text"]
    assert "\\" not in record["alt_text"]
    assert record["metadata"] == {"sha256": "abc"}


def test_plain_caption_remains_the_default_alt():
    caption = "Counts by category."
    record = PREPARE["portable_figure_record"]("figure.png", "fig:counts", caption, "def")
    assert record["alt_text"] == caption


def test_generated_roster_uses_the_retained_edition() -> None:
    """Keep native resolved pages and the edition DOI out of the Template roster."""
    import yaml

    source = (ROOT / "docs/manuscript/config.yaml").read_text(encoding="utf-8")
    retained = (ROOT / "docs/releases/v1.3.1/paper.yaml").read_text(encoding="utf-8")
    historical = yaml.safe_load(retained)
    result = PREPARE["portable_config"](source, retained)
    assert result.splitlines()[:2] == ["# Project-resolved config", "# Generated manuscript ordering"]
    config = yaml.safe_load(result)
    assert "files" not in config
    assert config["publication"] == {"doi": historical["publication"]["doi"]}
    assert historical["publication"]["version_doi"] not in result
    assert config["paper"]["version"] == historical["paper"]["version"]
    assert config["paper"]["date"] == "Template reproduction from retained v1.3.1 evidence"
    assert config["render"] == yaml.safe_load(source)["render"]


def test_template_numeric_evidence_preserves_bounds_and_zero() -> None:
    values = {"count": "0", "estimate": "-0.5000", "p": "<0.0001", "label": "no", "note": "value 31"}
    assert PREPARE["numeric_evidence"](values) == {
        "count": 0,
        "estimate": -0.5,
        "p": {"relation": "<", "bound": 0.0001},
    }
    assert values["estimate"] == "-0.5000"


def test_retained_hash_rejects_replaced_bytes() -> None:
    import hashlib

    data = (ROOT / "docs/manuscript/01_abstract.md").read_bytes()
    expected = hashlib.sha256(data).hexdigest()
    path = Path("output/figures/test.png")
    PREPARE["verify_hash"](data, expected, path)
    with pytest.raises(ValueError, match="did not match its receipt"):
        PREPARE["verify_hash"](data + b"!", expected, path)


def test_reader_refuses_an_existing_output_directory(tmp_path: Path) -> None:
    """The reader must not replace the current analysis or a previous build."""
    import shutil
    import subprocess
    import sys

    script = tmp_path / "scripts/_prepare_template_manuscript.py"
    script.parent.mkdir()
    shutil.copyfile(ROOT / script.relative_to(tmp_path), script)
    existing = tmp_path / "output/figures/figure_registry.json"
    existing.parent.mkdir(parents=True)
    existing.write_text("{}\n", encoding="utf-8")
    result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=False)
    assert result.returncode != 0
    assert "clean sparse worktree" in result.stderr
    assert existing.read_text(encoding="utf-8") == "{}\n"


def test_fulltext_caption_reports_the_analyzed_population() -> None:
    """Check the authored and generated caption against the current PMC export."""
    manuscript = ROOT / "docs/manuscript"
    section = "S02_supplemental_results.md"

    def caption(path: Path) -> str:
        captions = [
            text
            for _, text, label in PREPARE["FIGURE"].findall(path.read_text(encoding="utf-8"))
            if label == "fig:fulltext_analysis"
        ]
        assert len(captions) == 1
        return captions[0]

    source = caption(manuscript / section)
    report = json.loads((ROOT / "output/data/fulltext_analysis.json").read_text(encoding="utf-8"))
    counts = {
        "FULLTEXT_DOCUMENTS": report["n_documents"],
        "FULLTEXT_STORED_RECORDS": report["stored_records"],
        "FULLTEXT_EXCLUDED_NOTICES": len(report["excluded_editorial_notices"]),
    }
    assert counts["FULLTEXT_STORED_RECORDS"] == (
        counts["FULLTEXT_DOCUMENTS"] + counts["FULLTEXT_EXCLUDED_NOTICES"]
    )
    assert set(PREPARE["TOKEN"].findall(source)) == set(counts)
    resolved = PREPARE["TOKEN"].sub(lambda match: str(counts[match[1]]), source)
    assert caption(manuscript / "resolved" / section) == resolved
    assert "over all stored records" not in resolved
