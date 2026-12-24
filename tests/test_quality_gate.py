"""Controls for the local quality gate: receipts and test subprocesses."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR / "src"))
sys.path.insert(0, str(PROJECT_DIR))

from pipeline.quality_gate import GateResult, main, run_test_suite, validate_receipts


def test_validate_receipts_exposes_every_required_receipt():
    results = validate_receipts(PROJECT_DIR)
    assert {result.name for result in results} == {
        "analysis_manifest",
        "network_robustness",
        "network_robustness_sensitivity",
        "network_reading",
    }
    assert all(isinstance(result, GateResult) for result in results)
    assert all(result.detail for result in results)


def test_validate_receipts_reports_missing_receipts_without_raising(tmp_path: Path):
    results = validate_receipts(tmp_path)
    assert all(isinstance(result, GateResult) for result in results)
    assert all(not result.passed for result in results)
    assert all(result.detail for result in results)


def test_main_skip_tests_returns_nonzero_for_broken_receipts(tmp_path: Path):
    assert main(tmp_path, skip_tests=True) == 1


def test_run_test_suite_propagates_pytest_failure(tmp_path: Path):
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_failure.py").write_text("def test_failure():\n    assert False\n", encoding="utf-8")
    (tmp_path / "src").mkdir()

    assert run_test_suite(tmp_path) != 0


def test_verify_script_exposes_skip_tests_mode():
    result = subprocess.run(
        [sys.executable, str(PROJECT_DIR / "scripts" / "verify.py"), "--skip-tests"],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_DIR),
    )
    assert result.returncode in (0, 1)
    assert "analysis_manifest" in result.stdout
