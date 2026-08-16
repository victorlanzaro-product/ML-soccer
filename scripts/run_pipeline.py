#!/usr/bin/env python3
"""Run the deterministic Radar do 9 fixture-to-publication pipeline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.pipeline import PipelineConfig, build_dataset, stable_json  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-minutes", type=int, default=900)
    parser.add_argument("--raw", type=Path, default=ROOT / "data" / "raw" / "synthetic_fixtures.json")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "raw" / "manifest.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data" / "processed" / "current")
    args = parser.parse_args()
    config = PipelineConfig(min_minutes=args.min_minutes)
    dataset, model_report, quality_report = build_dataset(args.raw, args.manifest, config)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    outputs = {
        "dataset.json": dataset,
        "model_report.json": model_report,
        "quality_report.json": quality_report,
        "team_spells.json": json.loads(args.raw.read_text(encoding="utf-8"))["player_seasons"],
    }
    for filename, payload in outputs.items():
        (args.output_dir / filename).write_text(stable_json(payload) + "\n", encoding="utf-8")
    print(
        f'wrote {args.output_dir / "dataset.json"} '
        f'sha256={dataset["metadata"]["content_hash"]} rankings={len(dataset["rankings"])}'
    )


if __name__ == "__main__":
    main()
