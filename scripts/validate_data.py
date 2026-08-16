#!/usr/bin/env python3
"""Validate the versioned Gate 2 synthetic data artifacts."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.data_validation import DataValidationError, validate_published_files  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=ROOT / "data/raw/synthetic_fixtures.json")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/raw/manifest.json")
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/processed/current/dataset.json")
    parser.add_argument("--quality-report", type=Path, default=ROOT / "data/processed/current/quality_report.json")
    args = parser.parse_args()
    try:
        validate_published_files(args.raw, args.manifest, args.dataset, args.quality_report)
    except (DataValidationError, OSError, ValueError) as exc:
        print(f"data validation failed: {exc}", file=sys.stderr)
        return 1
    print(f"validated synthetic fixture, manifest, dataset and quality report under {ROOT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
