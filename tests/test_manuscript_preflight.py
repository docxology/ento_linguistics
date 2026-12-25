"""Tests for the _manuscript_preflight.py script.

Validates that preflight checks correctly detect missing figures,
absent glossary markers, and missing references blocks.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

SUBPROCESS_TIMEOUT_SECONDS = 1800


def run_subprocess(*args, **kwargs):
    """subprocess.run with a hard timeout; raises pytest.fail.TestFailed on expiry."""
    kwargs.setdefault("timeout", SUBPROCESS_TIMEOUT_SECONDS)
    try:
        return subprocess.run(*args, **kwargs)
    except subprocess.TimeoutExpired as exc:
        pytest.fail(f"Subprocess timed out after {SUBPROCESS_TIMEOUT_SECONDS}s: {exc.cmd}")


# Ensure the scripts directory is importable
PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR / "scripts"))
sys.path.insert(0, str(PROJECT_DIR / "src"))


# ---------------------------------------------------------------------------
# Import helpers — _manuscript_preflight registers its own sys.path entries
# so we just import the module directly.
# ---------------------------------------------------------------------------
import importlib

_preflight = importlib.import_module("_manuscript_preflight")
CheckResult = _preflight.CheckResult
_find_markdown_files = _preflight._find_markdown_files
_collect_figure_paths = _preflight._collect_figure_paths
run_checks = _preflight.run_checks


# ═══════════════════════════════════════════════════════════════════════
#  CheckResult dataclass
# ═══════════════════════════════════════════════════════════════════════


class TestCheckResult:
    """Tests for the CheckResult dataclass."""

    def test_clean_result(self):
        """A result with no issues reports is_clean() == True."""
        result = CheckResult(
            missing_figures=[],
            missing_glossary_markers=False,
            missing_references_block=False,
        )
        assert result.is_clean()

    def test_missing_figures_not_clean(self):
        """Missing figures should make the result not clean."""
        result = CheckResult(
            missing_figures=["04a_corpus_and_networks.md: fig/missing.png"],
            missing_glossary_markers=False,
            missing_references_block=False,
        )
        assert not result.is_clean()

    def test_missing_glossary_not_clean(self):
        """Missing glossary markers should make the result not clean."""
        result = CheckResult(
            missing_figures=[],
            missing_glossary_markers=True,
            missing_references_block=False,
        )
        assert not result.is_clean()

    def test_missing_references_not_clean(self):
        """Missing references block should make the result not clean."""
        result = CheckResult(
            missing_figures=[],
            missing_glossary_markers=False,
            missing_references_block=True,
        )
        assert not result.is_clean()

    def test_all_issues_not_clean(self):
        """All issues present should make the result not clean."""
        result = CheckResult(
            missing_figures=["test.md: fig.png"],
            missing_glossary_markers=True,
            missing_references_block=True,
        )
        assert not result.is_clean()


# ═══════════════════════════════════════════════════════════════════════
#  File discovery helpers
# ═══════════════════════════════════════════════════════════════════════


class TestFileDiscovery:
    """Tests for _find_markdown_files."""

    def test_finds_markdown_files(self, tmp_path: Path):
        """Should discover .md files in a directory."""
        (tmp_path / "01_abstract.md").write_text("# Abstract")
        (tmp_path / "02_intro.md").write_text("# Introduction")
        (tmp_path / "not_markdown.txt").write_text("plain text")

        files = _find_markdown_files(tmp_path)
        assert len(files) == 2
        assert all(f.suffix == ".md" for f in files)

    def test_empty_directory(self, tmp_path: Path):
        """Returns empty list for a directory with no .md files."""
        (tmp_path / "readme.txt").write_text("not markdown")
        assert _find_markdown_files(tmp_path) == []


class TestCollectFigurePaths:
    """Tests for _collect_figure_paths."""

    def test_detects_includegraphics(self, tmp_path: Path):
        """Should extract paths from \\includegraphics directives."""
        md = tmp_path / "04_results.md"
        md.write_text(r"\includegraphics[width=\textwidth]{output/figures/concept_map.png}")
        refs = _collect_figure_paths([md])
        assert len(refs) == 1
        assert refs[0][1] == "output/figures/concept_map.png"

    def test_no_figures(self, tmp_path: Path):
        """Returns empty when no figure references exist."""
        md = tmp_path / "01_abstract.md"
        md.write_text("Just plain text, no figures.")
        assert _collect_figure_paths([md]) == []


# ═══════════════════════════════════════════════════════════════════════
#  run_checks integration
# ═══════════════════════════════════════════════════════════════════════


class TestRunChecks:
    """Integration tests for the run_checks function."""

    def test_clean_manuscript(self, tmp_path: Path):
        """A well-formed manuscript directory passes all checks."""
        # Create figure that exists
        fig_dir = tmp_path / "output" / "figures"
        fig_dir.mkdir(parents=True)
        (fig_dir / "concept_map.png").write_text("fake png")

        # Create markdown that references existing figure
        (tmp_path / "04_results.md").write_text(r"\includegraphics{output/figures/concept_map.png}")

        # Create glossary with markers
        (tmp_path / "98_symbols_glossary.md").write_text(
            "<!-- BEGIN: AUTO-API-GLOSSARY -->\nglossary\n<!-- END: AUTO-API-GLOSSARY -->"
        )

        # Create references with bibliography
        (tmp_path / "99_references.md").write_text(r"\bibliography{references}")

        result = run_checks(tmp_path)
        assert result.is_clean()

    def test_missing_figure_detected(self, tmp_path: Path):
        """Missing figures are reported."""
        (tmp_path / "04_results.md").write_text(r"\includegraphics{output/figures/nonexistent.png}")
        (tmp_path / "98_symbols_glossary.md").write_text(
            "<!-- BEGIN: AUTO-API-GLOSSARY -->\n<!-- END: AUTO-API-GLOSSARY -->"
        )
        (tmp_path / "99_references.md").write_text(r"\bibliography{references}")

        result = run_checks(tmp_path)
        assert not result.is_clean()
        assert len(result.missing_figures) == 1

    def test_missing_glossary_markers_detected(self, tmp_path: Path):
        """Missing glossary markers are detected."""
        (tmp_path / "98_symbols_glossary.md").write_text("No markers here")
        (tmp_path / "99_references.md").write_text(r"\bibliography{references}")

        result = run_checks(tmp_path)
        assert result.missing_glossary_markers

    def test_missing_references_detected(self, tmp_path: Path):
        """Missing references block is detected."""
        (tmp_path / "98_symbols_glossary.md").write_text(
            "<!-- BEGIN: AUTO-API-GLOSSARY -->\n<!-- END: AUTO-API-GLOSSARY -->"
        )
        (tmp_path / "99_references.md").write_text("No bibliography here")

        result = run_checks(tmp_path)
        assert result.missing_references_block

    def test_no_glossary_file(self, tmp_path: Path):
        """Missing glossary file is treated as missing markers."""
        (tmp_path / "99_references.md").write_text(r"\bibliography{references}")
        result = run_checks(tmp_path)
        assert result.missing_glossary_markers

    def test_no_references_file(self, tmp_path: Path):
        """Missing references file is treated as missing block."""
        (tmp_path / "98_symbols_glossary.md").write_text(
            "<!-- BEGIN: AUTO-API-GLOSSARY -->\n<!-- END: AUTO-API-GLOSSARY -->"
        )
        result = run_checks(tmp_path)
        assert result.missing_references_block


# ═══════════════════════════════════════════════════════════════════════
#  Default paths / project-root derivation
# ═══════════════════════════════════════════════════════════════════════


class TestDefaultPaths:
    """Defaults must resolve from the project root, not the CWD."""

    def test_default_manuscript_dir_is_docs_manuscript(self):
        args = _preflight._parse_args([])
        assert args.manuscript_dir == PROJECT_DIR / "docs" / "manuscript"

    def test_explicit_manuscript_dir_override(self, tmp_path: Path):
        args = _preflight._parse_args(["--manuscript-dir", str(tmp_path)])
        assert args.manuscript_dir == tmp_path

    def test_real_manuscript_run_from_foreign_cwd(self, tmp_path: Path):
        """Running with default args from an unrelated CWD validates the real
        docs/manuscript directory and emits parseable JSON."""
        result = run_subprocess(
            [
                sys.executable,
                str(PROJECT_DIR / "scripts" / "_manuscript_preflight.py"),
                "--json",
            ],
            capture_output=True,
            text=True,
            cwd=str(tmp_path),
        )
        assert result.returncode == 0, f"stderr: {result.stderr}"

        payload = json.loads(result.stdout)
        assert set(payload) >= {
            "missing_figures",
            "missing_glossary_markers",
            "missing_references_block",
            "validation_messages",
        }


class TestStrictValidation:
    """Strict mode must surface unavailable validators instead of passing."""

    def test_validate_markdown_receives_explicit_strict_flag(self, tmp_path: Path, monkeypatch):
        (tmp_path / "98_symbols_glossary.md").write_text(
            "<!-- BEGIN: AUTO-API-GLOSSARY -->\n<!-- END: AUTO-API-GLOSSARY -->"
        )
        (tmp_path / "99_references.md").write_text(r"\bibliography{references}")
        seen = {}

        def fake_validate_markdown(markdown_path, strict=False):
            seen["markdown_path"] = markdown_path
            seen["strict"] = strict
            return {"status": "validated", "issues": []}

        monkeypatch.setattr(_preflight, "validate_markdown", fake_validate_markdown)
        monkeypatch.setattr(
            _preflight, "validate_pdf_rendering", lambda *args, **kwargs: {"status": "validated", "issues": {}}
        )
        monkeypatch.setattr(_preflight, "verify_output_integrity", lambda *args, **kwargs: None)
        monkeypatch.setattr(_preflight, "analyze_document_quality", lambda *args, **kwargs: {})
        monkeypatch.setattr(
            sys,
            "argv",
            ["_manuscript_preflight.py", "--manuscript-dir", str(tmp_path), "--strict"],
        )

        _preflight.main()

        assert seen["markdown_path"] == str(tmp_path)
        assert seen["strict"] is True

    def test_strict_exits_nonzero_when_validator_unavailable(self, tmp_path: Path, monkeypatch, caplog):
        (tmp_path / "98_symbols_glossary.md").write_text(
            "<!-- BEGIN: AUTO-API-GLOSSARY -->\n<!-- END: AUTO-API-GLOSSARY -->"
        )
        (tmp_path / "99_references.md").write_text(r"\bibliography{references}")
        monkeypatch.setattr(
            _preflight,
            "validate_markdown",
            lambda *args, **kwargs: {"status": "error", "error": "No module named 'infrastructure'"},
        )
        monkeypatch.setattr(_preflight, "verify_output_integrity", lambda *args, **kwargs: None)
        monkeypatch.setattr(_preflight, "analyze_document_quality", lambda *args, **kwargs: {})
        monkeypatch.setattr(
            sys,
            "argv",
            ["_manuscript_preflight.py", "--manuscript-dir", str(tmp_path), "--strict"],
        )

        with caplog.at_level("INFO"), pytest.raises(SystemExit) as excinfo:
            _preflight.main()

        assert excinfo.value.code == 1
        assert "Markdown validation unavailable" in caplog.text

    def test_non_strict_records_unavailable_validator_in_json(self, tmp_path: Path, monkeypatch, capsys):
        (tmp_path / "98_symbols_glossary.md").write_text(
            "<!-- BEGIN: AUTO-API-GLOSSARY -->\n<!-- END: AUTO-API-GLOSSARY -->"
        )
        (tmp_path / "99_references.md").write_text(r"\bibliography{references}")
        monkeypatch.setattr(
            _preflight,
            "validate_markdown",
            lambda *args, **kwargs: {"status": "error", "error": "No module named 'infrastructure'"},
        )
        monkeypatch.setattr(_preflight, "verify_output_integrity", lambda *args, **kwargs: None)
        monkeypatch.setattr(_preflight, "analyze_document_quality", lambda *args, **kwargs: {})
        monkeypatch.setattr(
            sys,
            "argv",
            ["_manuscript_preflight.py", "--manuscript-dir", str(tmp_path), "--json"],
        )

        _preflight.main()

        payload = json.loads(capsys.readouterr().out)
        assert any("Markdown validation unavailable" in message for message in payload["validation_messages"])
        assert any("Markdown validation unavailable" in message for message in payload["validation_errors"])

    def test_strict_exits_nonzero_when_markdown_issues_found(self, tmp_path: Path, monkeypatch, caplog):
        (tmp_path / "98_symbols_glossary.md").write_text(
            "<!-- BEGIN: AUTO-API-GLOSSARY -->\n<!-- END: AUTO-API-GLOSSARY -->"
        )
        (tmp_path / "99_references.md").write_text(r"\bibliography{references}")
        monkeypatch.setattr(
            _preflight,
            "validate_markdown",
            lambda *args, **kwargs: {"status": "issues_found", "issues": [{"message": "bad markdown"}]},
        )
        monkeypatch.setattr(
            _preflight, "validate_pdf_rendering", lambda *args, **kwargs: {"status": "validated", "issues": {}}
        )
        monkeypatch.setattr(_preflight, "verify_output_integrity", lambda *args, **kwargs: None)
        monkeypatch.setattr(_preflight, "analyze_document_quality", lambda *args, **kwargs: {})
        monkeypatch.setattr(_preflight, "project_root", tmp_path)
        monkeypatch.setattr(
            sys,
            "argv",
            ["_manuscript_preflight.py", "--manuscript-dir", str(tmp_path), "--strict"],
        )

        with caplog.at_level("INFO"), pytest.raises(SystemExit) as excinfo:
            _preflight.main()

        assert excinfo.value.code == 1
        assert "Markdown validation issues: 1" in caplog.text

    def test_non_strict_reports_markdown_issues_without_exiting(self, tmp_path: Path, monkeypatch, capsys):
        (tmp_path / "98_symbols_glossary.md").write_text(
            "<!-- BEGIN: AUTO-API-GLOSSARY -->\n<!-- END: AUTO-API-GLOSSARY -->"
        )
        (tmp_path / "99_references.md").write_text(r"\bibliography{references}")
        monkeypatch.setattr(
            _preflight,
            "validate_markdown",
            lambda *args, **kwargs: {"status": "issues_found", "issues": [{"message": "bad markdown"}]},
        )
        monkeypatch.setattr(
            _preflight, "validate_pdf_rendering", lambda *args, **kwargs: {"status": "validated", "issues": {}}
        )
        monkeypatch.setattr(_preflight, "verify_output_integrity", lambda *args, **kwargs: None)
        monkeypatch.setattr(_preflight, "analyze_document_quality", lambda *args, **kwargs: {})
        monkeypatch.setattr(_preflight, "project_root", tmp_path)
        monkeypatch.setattr(
            sys,
            "argv",
            ["_manuscript_preflight.py", "--manuscript-dir", str(tmp_path), "--json"],
        )

        _preflight.main()

        payload = json.loads(capsys.readouterr().out)
        assert any("Markdown validation issues: 1" in message for message in payload["validation_messages"])
        assert any("Markdown validation issues: 1" in message for message in payload["validation_errors"])

    def test_strict_exits_nonzero_when_pdf_validation_finds_issues(self, tmp_path: Path, monkeypatch, caplog):
        (tmp_path / "98_symbols_glossary.md").write_text(
            "<!-- BEGIN: AUTO-API-GLOSSARY -->\n<!-- END: AUTO-API-GLOSSARY -->"
        )
        (tmp_path / "99_references.md").write_text(r"\bibliography{references}")
        pdf_path = tmp_path / "output" / "pdf" / "ento_linguistics_combined.pdf"
        pdf_path.parent.mkdir(parents=True)
        pdf_path.write_bytes(b"%PDF-1.4\n")
        monkeypatch.setattr(
            _preflight, "validate_markdown", lambda *args, **kwargs: {"status": "validated", "issues": []}
        )
        monkeypatch.setattr(
            _preflight,
            "validate_pdf_rendering",
            lambda *args, **kwargs: {"status": "validated", "issues": {"total_issues": 2}},
        )
        monkeypatch.setattr(_preflight, "verify_output_integrity", lambda *args, **kwargs: None)
        monkeypatch.setattr(_preflight, "analyze_document_quality", lambda *args, **kwargs: {})
        monkeypatch.setattr(_preflight, "project_root", tmp_path)
        monkeypatch.setattr(
            sys,
            "argv",
            ["_manuscript_preflight.py", "--manuscript-dir", str(tmp_path), "--strict"],
        )

        with caplog.at_level("INFO"), pytest.raises(SystemExit) as excinfo:
            _preflight.main()

        assert excinfo.value.code == 1
        assert "PDF validation found issues: 2" in caplog.text
