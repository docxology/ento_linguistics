#!/usr/bin/env python3
"""Install and verify the pinned NLTK data used by analysis receipts.

Thin orchestrator: delegates download, archive checksum verification and
resource fingerprint checks to ``core.nltk_setup``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent
src_path = str(project_root / "src")
if src_path not in sys.path:
    sys.path.insert(0, src_path)

from core.nltk_setup import install_pinned_nltk_data, verify_installed_nltk_data


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Install and verify pinned NLTK data.")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=project_root / ".venv" / "nltk_data",
        help="Destination NLTK data directory (default: .venv/nltk_data).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Only verify the installed pinned resources; do not download.",
    )
    return parser.parse_args(argv)


def main() -> None:
    args = _parse_args()
    if args.check:
        fingerprints = verify_installed_nltk_data(args.data_dir)
    else:
        fingerprints = install_pinned_nltk_data(args.data_dir)
    print(f"Verified pinned NLTK data at {args.data_dir}")
    for name, digest in sorted(fingerprints.items()):
        print(f"  {name}: {digest}")


if __name__ == "__main__":
    main()
