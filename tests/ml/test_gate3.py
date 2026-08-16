"""Executable Gate 3 evidence against the documented ML methodology.

All inputs are the checked-in synthetic fixture.  These tests intentionally
exercise invariants and adversarial mutations, not sporting validity.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from ml import pipeline as pipeline_module
from ml.modeling import evaluate_temporal
from ml.pipeline import (
    ALL_METRICS,
    DIMENSION_WEIGHTS,
    PipelineConfig,
    aggregate_season_totals,
    build_dataset,
    midrank_percentiles,
    per90,
    score_rows,
    shrink_rate,
    stable_json,
    validate_fixture,
)


ROOT = Path(__file__).resolve().parents[2]
RAW_PATH = ROOT / "data/raw/synthetic_fixtures.json"
MANIFEST_PATH = ROOT / "data/raw/manifest.json"
SEED = 9


def _payload() -> dict[str, object]:
    return json.loads(RAW_PATH.read_text(encoding="utf-8"))


def _build() -> tuple[dict[str, object], dict[str, object], dict[str, object]]:
    return build_dataset(RAW_PATH, MANIFEST_PATH, PipelineConfig(random_seed=SEED))


def test_AC06_per90_and_npxg_invariants_preserve_unavailable_values() -> None:
    assert per90(30.0, 900.0) == pytest.approx(3.0)
    assert per90(None, 900.0) is None
    assert per90(30.0, 0.0) is None

    payload = _payload()
    validate_fixture(payload)
    rows = aggregate_season_totals(payload, "fixture-test")
    for row in rows:
        metrics = row["raw_metrics"]
        if metrics["goals"] is not None and metrics["penalty_goals"] is not None:
            assert metrics["non_penalty_goals"] == metrics["goals"] - metrics["penalty_goals"]
        if metrics["xg"] is not None and metrics["penalty_xg"] is not None:
            assert metrics["non_penalty_xg"] == pytest.approx(metrics["xg"] - metrics["penalty_xg"])

    # An aggregate xG without event-level penalty xG is unavailable, never a
    # fabricated zero or a constant subtraction.
    mutated = copy.deepcopy(payload)
    mutated["player_seasons"][0]["metrics"]["xg"] = 1.23
    mutated["player_seasons"][0]["metrics"]["penalty_xg"] = None
    mutated_rows = aggregate_season_totals(mutated, "fixture-test")
    first = next(row for row in mutated_rows if row["player_id"] == mutated["player_seasons"][0]["player_id"])
    assert first["raw_metrics"]["non_penalty_xg"] is None


def test_AC06_per90_values_recompose_for_all_eligible_records() -> None:
    dataset, _, _ = _build()
    eligible = [row for row in dataset["player_seasons"] if row["eligible_striker"] and row["minutes"] > 0]
    assert eligible
    for row in eligible:
        for metric_name in ("non_penalty_goals", "shots", "shots_on_target"):
            raw_value = row["raw_metrics"][metric_name]
            materialized = row["metric_values"][metric_name]["per90_value"]
            assert materialized == pytest.approx(per90(raw_value, row["minutes"]))


def test_AC06_zero_minutes_keeps_per90_none_when_minimum_is_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = _payload()
    target = next(row for row in payload["player_seasons"] if row["position_code"] == "CF")
    for source in payload["player_seasons"]:
        if source["player_id"] == target["player_id"] and source["season_id"] == target["season_id"]:
            source["minutes"] = 0
    validate_fixture(payload)
    rows = aggregate_season_totals(payload, "fixture-test")
    monkeypatch.setattr(pipeline_module, "_SOURCE_SPELLS", payload["player_seasons"])
    score_rows(rows, PipelineConfig(min_minutes=0))

    zero = next(row for row in rows if row["player_id"] == target["player_id"] and row["season_id"] == target["season_id"])
    metric_name = next(name for name, value in zero["raw_metrics"].items() if name not in ("shot_conversion", "aerial_duel_win_rate", "hold_up_success_rate") and value is not None)
    metric = zero["metric_values"][metric_name]
    assert metric["raw_value"] is not None
    assert metric["per90_value"] is None
    assert metric["coverage_status"] == "available"
    assert zero["sample_confidence"] == 0.0


def test_AC08_percentiles_are_midranked_within_each_reference_group() -> None:
    left = midrank_percentiles({"left-low": 1.0, "left-high": 3.0})
    right = midrank_percentiles({"right-low": 10.0, "right-high": 30.0})
    assert left == {"left-low": 25.0, "left-high": 75.0}
    assert right == {"right-low": 25.0, "right-high": 75.0}

    dataset, _, _ = _build()
    rows = dataset["player_seasons"]
    scored = [row for row in rows if row["performance_score"] is not None]
    assert scored
    for row in scored:
        assert row["reference_group_id"] == f'{row["competition_id"]}:{row["season_id"]}:CF'
        for metric in ALL_METRICS:
            percentile = row["metric_values"][metric]["percentile"]
            assert percentile is None or 0.0 <= percentile <= 100.0


def test_AC09_AC11_confidence_and_shrinkage_are_monotone_and_exposure_sensitive() -> None:
    observed, prior = 8.0, 2.0
    low = shrink_rate(observed, 900.0, prior, 900.0)
    high = shrink_rate(observed, 3000.0, prior, 900.0)
    assert abs(high - observed) < abs(low - observed)

    dataset, _, _ = _build()
    # Compare only equal-coverage eligible rows, so exposure is the changed
    # primitive and more minutes cannot reduce confidence.
    rows = [row for row in dataset["player_seasons"] if row["eligible_striker"]]
    required = [
        "non_penalty_goals", "shots_on_target", "touches_in_box", "shots_in_box",
        "assists", "key_passes", "aerial_duels_won", "aerial_duel_win_rate",
        "pressures", "offensive_recoveries",
    ]
    for left in rows:
        for right in rows:
            left_coverage = sum(left["raw_metrics"].get(name) is not None for name in required)
            right_coverage = sum(right["raw_metrics"].get(name) is not None for name in required)
            if (
                left["minutes"] < right["minutes"]
                and left["season_id"] == right["season_id"]
                and left_coverage == right_coverage
            ):
                if left["sample_confidence"] <= right["sample_confidence"]:
                    continue
                pytest.fail("sample_confidence decreased as minutes increased")


def test_AC10_dimension_and_opportunity_scores_recompose_exactly() -> None:
    dataset, _, _ = _build()
    assert sum(DIMENSION_WEIGHTS.values()) == pytest.approx(1.0)
    for row in dataset["player_seasons"]:
        performance = row["performance_score"]
        dimensions = row["dimension_scores"]
        if performance is not None:
            recomposed = sum(dimensions[name] * DIMENSION_WEIGHTS[name] for name in DIMENSION_WEIGHTS)
            assert performance == pytest.approx(recomposed, abs=1e-8)
        opportunity = row["opportunity_score"]
        if opportunity is not None:
            expected = (
                0.55 * row["performance_score"]
                + 0.15 * row["age_potential_score"]
                + 0.10 * row["consistency_score"]
                + 0.10 * row["confidence_score"]
                + 0.10 * row["cost_relative_score"]
            )
            assert opportunity == pytest.approx(expected, abs=1e-8)


def test_AC14_seeded_pipeline_is_byte_deterministic() -> None:
    first = _build()
    second = _build()
    assert stable_json(first) == stable_json(second)


def test_AC13_adversarial_future_available_at_is_rejected() -> None:
    dataset, _, _ = _build()
    rows = copy.deepcopy(dataset["player_seasons"])
    candidate = next(row for row in rows if row["season_label"] == "2024" and row["performance_score"] is not None)
    candidate["available_at"] = "2025-01-01T00:00:00Z"
    with pytest.raises(ValueError, match="temporal leakage"):
        evaluate_temporal(rows)


def test_AC13_temporal_split_has_ordered_availability_for_fixture() -> None:
    dataset, report, _ = _build()
    assert report["split"]["training_examples"]["feature_season"] < report["split"]["test_examples"]["feature_season"]
    train_times = [
        row["available_at"]
        for row in dataset["player_seasons"]
        if row["season_label"] == "2023" and row["performance_score"] is not None
    ]
    test_times = [
        row["available_at"]
        for row in dataset["player_seasons"]
        if row["season_label"] == "2024" and row["performance_score"] is not None
    ]
    assert train_times and test_times
    assert max(train_times) < min(test_times)
