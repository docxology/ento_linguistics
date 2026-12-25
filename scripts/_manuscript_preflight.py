#!/usr/bin/env python3
"""Preflight checks for manuscript assets.

Validates that referenced figures exist, glossary markers are present,
and references boilerplate is intact before PDF rendering.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

# Ensure src/ is at the FRONT of sys.path so project core/ isn't shadowed
# by infrastructure/core/ when PYTHONPATH includes infrastructure/
project_root = Path(__file__).resolve().parent.parent
src_path = str(project_root / "src")
if src_path in sys.path:
    sys.path.remove(src_path)
sys.path.insert(0, src_path)

from core.logging import get_logger
from core.validation_utils import validate_markdown, validate_pdf_rendering, verify_output_integrity

logger = get_logger(__name__)

# Try to import build module (may not exist)
try:
    from infrastructure.build.quality_checker import analyze_document_quality

    _BUILD_MODULE_AVAILABLE = True
except (ImportError, ModuleNotFoundError):
    _BUILD_MODULE_AVAILABLE = False

    def analyze_document_quality(path):
        return {
            "status": "skipped",
            "reason": "infrastructure.build module not available",
        }


FIGURE_PATTERN = re.compile(r"\\includegraphics[^{}]*\{([^}]+)\}")
GLOSSARY_BEGIN = "<!-- BEGIN: AUTO-API-GLOSSARY -->"
GLOSSARY_END = "<!-- END: AUTO-API-GLOSSARY -->"


@dataclass
class CheckResult:
    missing_figures: list[str]
    missing_glossary_markers: bool
    missing_references_block: bool

    def is_clean(self) -> bool:
        return not self.missing_figures and not self.missing_glossary_markers and not self.missing_references_block


def _find_markdown_files(manuscript_dir: Path) -> list[Path]:
    return sorted(f for f in manuscript_dir.glob("*.md") if f.is_file())


def _collect_figure_paths(markdown_files: list[Path]) -> list[tuple[Path, str]]:
    found: list[tuple[Path, str]] = []
    for md_file in markdown_files:
        for line in md_file.read_text(encoding="utf-8").splitlines():
            match = FIGURE_PATTERN.search(line)
            if match:
                found.append((md_file, match.group(1)))
    return found


def run_checks(manuscript_dir: Path) -> CheckResult:
    markdown_files = _find_markdown_files(manuscript_dir)

    figure_refs = _collect_figure_paths(markdown_files)
    missing_figs: list[str] = []
    for md_file, ref in figure_refs:
        # Figure refs are written relative to the legacy project/manuscript/
        # location ("../output/figures/..."); resolve against the project
        # root as well as the referencing file's directory.
        ref_clean = ref
        while ref_clean.startswith("../"):
            ref_clean = ref_clean[3:]
        candidates = [
            (md_file.parent / ref).resolve(),
            (project_root / ref_clean).resolve(),
        ]
        if not any(c.exists() for c in candidates):
            missing_figs.append(f"{md_file.name}: {ref}")

    glossary_path = manuscript_dir / "98_symbols_glossary.md"
    glossary_text = glossary_path.read_text(encoding="utf-8") if glossary_path.exists() else ""
    missing_glossary = not (GLOSSARY_BEGIN in glossary_text and GLOSSARY_END in glossary_text)

    references_path = manuscript_dir / "99_references.md"
    references_text = references_path.read_text(encoding="utf-8") if references_path.exists() else ""
    missing_references_block = "\\bibliography{references}" not in references_text

    return CheckResult(
        missing_figures=missing_figs,
        missing_glossary_markers=missing_glossary,
        missing_references_block=missing_references_block,
    )


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run manuscript preflight checks.")
    parser.add_argument(
        "--manuscript-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "docs" / "manuscript",
        help="Path to manuscript directory (default: project/docs/manuscript)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with non-zero status on any issue.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit JSON output for CI consumption.",
    )
    return parser.parse_args(argv)


def main() -> None:
    args = _parse_args()
    result = run_checks(args.manuscript_dir)
    validation_messages: list[str] = []
    validation_errors: list[str] = []

    # Run additional validation passes
    try:
        markdown_result = validate_markdown(str(args.manuscript_dir), strict=args.strict)
        if markdown_result.get("status") == "error":
            error = markdown_result.get("error", "unknown error")
            validation_messages.append(f"Markdown validation unavailable: {error}")
            validation_errors.append(f"Markdown validation unavailable: {error}")
        markdown_issues = markdown_result.get("issues") or []
        if markdown_issues:
            message = f"Markdown validation issues: {len(markdown_issues)}"
            validation_messages.append(message)
            validation_errors.append(message)
    except Exception as exc:
        validation_messages.append(f"Markdown validation skipped: {exc}")

    try:
        # If combined PDF exists, validate rendering quality
        combined_pdf = project_root / "output" / "pdf" / "ento_linguistics_combined.pdf"
        if combined_pdf.exists():
            pdf_report = validate_pdf_rendering(combined_pdf)
            if pdf_report.get("status") == "error":
                error = pdf_report.get("error", "unknown error")
                validation_messages.append(f"PDF validation unavailable: {error}")
                validation_errors.append(f"PDF validation unavailable: {error}")
            pdf_issues = pdf_report.get("issues", {}).get("total_issues", 0)
            if pdf_issues > 0:
                message = f"PDF validation found issues: {pdf_issues}"
                validation_messages.append(message)
                validation_errors.append(message)
    except Exception as exc:
        validation_messages.append(f"PDF validation skipped: {exc}")

    try:
        verify_output_integrity(project_root / "output")
    except Exception as exc:
        validation_messages.append(f"Output integrity check warning: {exc}")

    try:
        quality = analyze_document_quality(args.manuscript_dir)
        if quality:
            validation_messages.append("Quality metrics computed")
    except Exception as exc:
        validation_messages.append(f"Quality check skipped: {exc}")

    if args.json:
        payload = asdict(result)
        payload["validation_messages"] = validation_messages
        payload["validation_errors"] = validation_errors
        print(json.dumps(payload, indent=2))  # Keep JSON output as-is for machine consumption
    else:
        logger.info(f"Manuscript dir: {args.manuscript_dir}")
        if result.missing_figures:
            logger.error("❌ Missing figures:")
            for entry in result.missing_figures:
                logger.error(f"  - {entry}")
        else:
            logger.info("✅ All referenced figures exist")

        if result.missing_glossary_markers:
            logger.error("❌ Glossary markers missing in 98_symbols_glossary.md")
        else:
            logger.info("✅ Glossary markers present")

        if result.missing_references_block:
            logger.error("❌ References block missing in 99_references.md")
        else:
            logger.info("✅ References block present")
        for msg in validation_messages:
            logger.info(f"ℹ️  {msg}")

    if args.strict and (not result.is_clean() or validation_errors):
        sys.exit(1)


if __name__ == "__main__":
    main()
