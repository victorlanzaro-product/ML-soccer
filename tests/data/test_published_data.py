from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from backend.app.data_validation import DataValidationError, validate_fixture, validate_published_files, validate_published_dataset
from ml.pipeline import PipelineConfig, build_dataset, stable_json


ROOT = Path(__file__).resolve().parents[2]
RAW_PATH = ROOT / "data/raw/synthetic_fixtures.json"
MANIFEST_PATH = ROOT / "data/raw/manifest.json"
DATASET_PATH = ROOT / "data/processed/current/dataset.json"
QUALITY_PATH = ROOT / "data/processed/current/quality_report.json"


def test_versioned_fixture_and_publication_pass_executable_validation() -> None:
    validate_published_files(RAW_PATH, MANIFEST_PATH, DATASET_PATH, QUALITY_PATH)


def test_fixture_schema_and_provenance_are_explicitly_synthetic() -> None:
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert raw["data_kind"] == "synthetic"
    assert raw["data_origin"] == "synthetic_fixture"
    assert raw["is_synthetic"] is True
    assert manifest["data_kind"] == "synthetic"
    assert manifest["data_origin"] == "synthetic_fixture"
    assert manifest["is_synthetic"] is True
    assert manifest["source_snapshot_id"]
    assert all(row["data_kind"] == "synthetic" for row in raw["player_seasons"])
    assert all(row["data_origin"] == "synthetic_fixture" for row in raw["player_seasons"])
    validate_fixture(raw, manifest)


def test_published_provenance_markers_are_explicit_and_referenced() -> None:
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    source_ids = {source["source_snapshot_id"] for source in dataset["sources"]}
    assert source_ids
    assert all(
        source["data_kind"] == "synthetic"
        and source["data_origin"] == "synthetic_fixture"
        and source["is_synthetic"] is True
        for source in dataset["sources"]
    )
    assert all(
        row["data_kind"] == "synthetic"
        and row["data_origin"] == "synthetic_fixture"
        and row["is_synthetic"] is True
        and row["source_snapshot_id"] in source_ids
        for row in dataset["player_seasons"]
    )
    assert all(
        ranking["data_kind"] == "synthetic"
        and ranking["data_origin"] == "synthetic_fixture"
        and ranking["is_synthetic"] is True
        and ranking["source_snapshot_id"] in source_ids
        for ranking in dataset["rankings"]
    )


def test_missing_source_is_nullable_and_never_zero() -> None:
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    missing = [
        row["metric_values"]["non_penalty_xg"]
        for row in dataset["player_seasons"]
        if row["metric_values"]["non_penalty_xg"]["coverage_status"] == "missing_source"
    ]
    assert missing
    assert all(metric["raw_value"] is None for metric in missing)
    assert all(metric["per90_value"] is None for metric in missing)
    assert all(metric["adjusted_value"] is None for metric in missing)
    assert all(metric["percentile"] is None for metric in missing)

    mutated = copy.deepcopy(dataset)
    missing_row = next(
        row
        for row in mutated["player_seasons"]
        if row["metric_values"]["non_penalty_xg"]["coverage_status"] == "missing_source"
    )
    missing_row["metric_values"]["non_penalty_xg"]["raw_value"] = 0
    with pytest.raises(DataValidationError, match="never zero"):
        validate_published_dataset(
            mutated, json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        )


def test_npxg_is_non_negative_and_negative_mutation_fails() -> None:
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    values = [
        metric["raw_value"]
        for row in dataset["player_seasons"]
        for name, metric in row["metric_values"].items()
        if name == "non_penalty_xg" and metric["raw_value"] is not None
    ]
    assert values and min(values) >= 0

    mutated = copy.deepcopy(dataset)
    mutated["player_seasons"][0]["metric_values"]["non_penalty_xg"]["raw_value"] = -0.01
    with pytest.raises(DataValidationError, match="non-negative"):
        validate_published_dataset(mutated, json.loads(MANIFEST_PATH.read_text(encoding="utf-8")))


def test_per90_recomposition_and_zero_minutes_boundary(tmp_path: Path) -> None:
    dataset, _, _ = build_dataset(RAW_PATH, MANIFEST_PATH, PipelineConfig(min_minutes=0))
    checked = 0
    for row in dataset["player_seasons"]:
        metric = row["metric_values"]["goals"]
        if row["minutes"] > 0 and metric["raw_value"] is not None:
            assert metric["per90_value"] == pytest.approx(
                metric["raw_value"] * 90 / row["minutes"], abs=1e-8
            )
            checked += 1
    assert checked > 0

    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    raw["player_seasons"][0]["minutes"] = 0
    raw["player_seasons"][0]["appearances"] = 0
    raw["player_seasons"][0]["starts"] = 0
    raw_bytes = (stable_json(raw) + "\n").encode("utf-8")
    raw_path = tmp_path / "zero_minutes_fixture.json"
    manifest_path = tmp_path / "zero_minutes_manifest.json"
    raw_path.write_bytes(raw_bytes)
    manifest["content_hash"] = hashlib.sha256(raw_bytes).hexdigest()
    manifest_path.write_text(stable_json(manifest) + "\n", encoding="utf-8")
    zero_dataset, _, _ = build_dataset(raw_path, manifest_path, PipelineConfig(min_minutes=900))
    zero_row = next(row for row in zero_dataset["player_seasons"] if row["minutes"] == 0)
    assert zero_row["metric_values"]["goals"]["raw_value"] is not None
    assert zero_row["metric_values"]["goals"]["per90_value"] is None


def test_non_penalty_goals_recompose_from_goals_and_penalties() -> None:
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    checked = 0
    for row in dataset["player_seasons"]:
        metrics = row["raw_metrics"]
        if metrics["goals"] is not None and metrics["penalty_goals"] is not None:
            assert metrics["non_penalty_goals"] == metrics["goals"] - metrics["penalty_goals"]
            assert metrics["non_penalty_goals"] >= 0
            checked += 1
    assert checked > 0


@pytest.mark.parametrize(
    ("minimum", "expected_rankings"),
    [(899, 36), (900, 33), (901, 30)],
)
def test_configurable_minute_threshold_boundaries(minimum: int, expected_rankings: int) -> None:
    dataset, _, _ = build_dataset(RAW_PATH, MANIFEST_PATH, PipelineConfig(min_minutes=minimum))
    ranked_ids = {row["player_season_id"] for row in dataset["rankings"]}
    boundary_rows = [row for row in dataset["player_seasons"] if row["minutes"] in {899, 900}]
    assert len(dataset["rankings"]) == expected_rankings
    assert all((row["minutes"] >= minimum) == (row["player_season_id"] in ranked_ids) for row in boundary_rows)
