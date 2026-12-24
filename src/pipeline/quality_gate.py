"""Local quality gate: tests, coverage and content-receipt validation.

Hosted CI is unavailable in this repository, so contributors need one
runnable command that checks the full test suite with the configured
coverage floor and validates the checked-in analysis and extension receipts.
"""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from core.provenance import validate_analysis_manifest

__all__ = ["GateResult", "main", "run_test_suite", "validate_receipts"]


@dataclass(frozen=True)
class GateResult:
    """Outcome of one validation check."""

    name: str
    passed: bool
    detail: str


def validate_receipts(project_root: Path) -> list[GateResult]:
    """Validate the analysis manifest and both extension receipts.

    Args:
        project_root: Repository root containing checked-in analysis data.

    Returns:
        One result per receipt; failures carry the validation error message.
    """
    from research.network_reading.study import ensure as ensure_network_reading
    from research.network_robustness.receipt import validate_receipt
    from research.network_robustness.study import Protocol

    project_root = Path(project_root).resolve()
    checks = [
        (
            "analysis_manifest",
            lambda: validate_analysis_manifest(project_root),
        ),
        (
            "network_robustness",
            lambda: validate_receipt(
                project_root,
                project_root / "output/extensions/network_robustness",
                Protocol(),
            ),
        ),
        (
            "network_robustness_sensitivity",
            lambda: validate_receipt(
                project_root,
                project_root / "output/extensions/network_robustness/sensitivity",
                Protocol(samples_per_chain=100, burn_sweeps=20, spacing_sweeps=2, seeds=(52, 53, 54)),
            ),
        ),
        (
            "network_reading",
            lambda: ensure_network_reading(project_root),
        ),
    ]
    results: list[GateResult] = []
    for name, check in checks:
        try:
            check()
        except Exception as exc:
            results.append(GateResult(name, False, f"{type(exc).__name__}: {exc}"))
        else:
            results.append(GateResult(name, True, "validated"))
    return results


def run_test_suite(project_root: Path) -> int:
    """Run the documented test suite with the configured coverage floor.

    Args:
        project_root: Repository root used as the subprocess working directory.

    Returns:
        The pytest process exit code (nonzero on failures or low coverage).
    """
    command = [
        sys.executable,
        "-m",
        "pytest",
        "tests/",
        "--cov=src",
        "--cov-report=term-missing",
    ]
    return subprocess.run(command, cwd=Path(project_root).resolve()).returncode


def main(project_root: Path, *, skip_tests: bool = False) -> int:
    """Run the complete local gate and return a process exit code.

    Args:
        project_root: Repository root.
        skip_tests: Skip the pytest invocation when only receipts are needed.

    Returns:
        ``0`` when every enabled check passes, otherwise ``1``.
    """
    results = validate_receipts(project_root)
    for result in results:
        marker = "PASS" if result.passed else "FAIL"
        print(f"[{marker}] {result.name}: {result.detail}")
    if skip_tests:
        return 0 if all(result.passed for result in results) else 1
    returncode: int = run_test_suite(project_root)
    if returncode:
        print(f"[FAIL] pytest exited with status {returncode}")
    elif not all(result.passed for result in results):
        print("[FAIL] receipt validation failed")
    else:
        print("[PASS] tests, coverage and receipts")
    return returncode or (0 if all(result.passed for result in results) else 1)
