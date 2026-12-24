#!/usr/bin/env python3
"""Run the local quality gate: tests, coverage and content-receipt checks.

Thin orchestrator delegating validation and test execution to
``pipeline.quality_gate``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent
for path in (project_root, project_root / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from pipeline.quality_gate import main


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run tests, coverage and receipt validation.")
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Validate receipts only; skip the pytest and coverage run.",
    )
    args = parser.parse_args()
    raise SystemExit(main(project_root, skip_tests=args.skip_tests))
