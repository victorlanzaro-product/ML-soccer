"""Executable validation rules for the synthetic Gate 2 data artifacts.

The validator deliberately lives beside the backend so the published dataset and
the API consumer share the same executable checks without requiring a database or
an external schema package.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping
from pathlib import Path
from typing import Any


CANONICAL_METRICS = (
    "goals",
    "penalty_goals",
    "non_penalty_goals",
    "assists",
    "xg",
    "penalty_xg",
    "non_penalty_xg",
    "xa",
    "shots",
    "shots_on_target",
    "shots_in_box",
    "touches_in_box",
    "key_passes",
    "aerial_duels_won",
    "aerial_duels_attempted",
    "possessions_lost",
    "successful_hold_ups",
    "hold_ups_attempted",
    "pressures",
    "offensive_recoveries",
    "shot_conversion",
    "aerial_duel_win_rate",
    "hold_up_success_rate",
)

_SCORE_FIELDS = (
    "performance_score",
    "age_potential_score",
    "consistency_score",
    "cost_relative_score",
    "opportunity_score",
)


class DataValidationError(ValueError):
    """Raised when a published artifact violates a Gate 2 invariant."""

    def __init__(self, errors: list[str] | str):
        self.errors = [errors] if isinstance(errors, str) else errors
        super().__init__("; ".join(self.errors))


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _require(condition: bool, errors: list[str], path: str, message: str) -> None:
    if not condition:
        errors.append(f"{path}: {message}")


def _unique_ids(rows: Any, key: str, path: str, errors: list[str]) -> set[str]:
    _require(isinstance(rows, list), errors, path, "must be an array")
    if not isinstance(rows, list):
        return set()
    values = [str(row.get(key)) for row in rows if isinstance(row, Mapping) and row.get(key) is not None]
    duplicates = sorted({value for value in values if values.count(value) > 1})
    _require(not duplicates, errors, path, f"duplicate {key}: {duplicates}")
    return set(values)


def _validate_non_negative_metrics(metrics: Any, path: str, errors: list[str]) -> None:
    _require(isinstance(metrics, Mapping), errors, path, "must be an object")
    if not isinstance(metrics, Mapping):
        return
    for name, value in metrics.items():
        if value is not None:
            _require(_number(value), errors, f"{path}.{name}", "must be a finite number or null")
            if _number(value):
                _require(float(value) >= 0, errors, f"{path}.{name}", "must be non-negative")
    goals = metrics.get("goals")
    penalties = metrics.get("penalty_goals")
    shots = metrics.get("shots")
    on_target = metrics.get("shots_on_target")
    aerial_won = metrics.get("aerial_duels_won")
    aerial_attempted = metrics.get("aerial_duels_attempted")
    hold_success = metrics.get("successful_hold_ups")
    hold_attempted = metrics.get("hold_ups_attempted")
    if goals is not None and penalties is not None:
        _require(float(penalties) <= float(goals), errors, f"{path}.penalty_goals", "cannot exceed goals")
    if shots is not None and on_target is not None:
        _require(float(on_target) <= float(shots), errors, f"{path}.shots_on_target", "cannot exceed shots")
    if aerial_won is not None and aerial_attempted is not None:
        _require(float(aerial_won) <= float(aerial_attempted), errors, f"{path}.aerial_duels_won", "cannot exceed attempts")
    if hold_success is not None and hold_attempted is not None:
        _require(float(hold_success) <= float(hold_attempted), errors, f"{path}.successful_hold_ups", "cannot exceed attempts")
    xg = metrics.get("xg")
    penalty_xg = metrics.get("penalty_xg")
    npxg = metrics.get("non_penalty_xg")
    if xg is not None and penalty_xg is not None:
        derived = float(xg) - float(penalty_xg)
        _require(derived >= 0, errors, f"{path}.non_penalty_xg", "npxG cannot be negative")
        if npxg is not None:
            _require(abs(float(npxg) - derived) <= 1e-6, errors, f"{path}.non_penalty_xg", "must equal xg - penalty_xg")


def validate_fixture(payload: Mapping[str, Any], manifest: Mapping[str, Any] | None = None) -> None:
    """Validate the raw, deterministic synthetic fixture and its provenance."""

    errors: list[str] = []
    _require(payload.get("data_kind") == "synthetic", errors, "data_kind", "must be synthetic")
    _require(payload.get("is_synthetic") is True, errors, "is_synthetic", "must be true")
    _require(payload.get("source_name") == "radar9_fixture_generator", errors, "source_name", "unexpected fixture source")
    _require(payload.get("license_basis") == "synthetic_internal_fixture", errors, "license_basis", "must identify synthetic fixture licensing")

    competition_ids = _unique_ids(payload.get("competitions"), "competition_id", "competitions", errors)
    season_ids = _unique_ids(payload.get("seasons"), "season_id", "seasons", errors)
    team_ids = _unique_ids(payload.get("teams"), "team_id", "teams", errors)
    player_ids = _unique_ids(payload.get("players"), "player_id", "players", errors)
    source_rows = payload.get("player_seasons")
    _require(isinstance(source_rows, list) and source_rows, errors, "player_seasons", "must be a non-empty array")
    spell_keys: set[tuple[str, str, str]] = set()
    for index, row in enumerate(source_rows if isinstance(source_rows, list) else []):
        path = f"player_seasons[{index}]"
        if not isinstance(row, Mapping):
            errors.append(f"{path}: must be an object")
            continue
        _require(row.get("player_id") in player_ids, errors, f"{path}.player_id", "unknown player FK")
        _require(row.get("team_id") in team_ids, errors, f"{path}.team_id", "unknown team FK")
        _require(row.get("competition_id") in competition_ids, errors, f"{path}.competition_id", "unknown competition FK")
        _require(row.get("season_id") in season_ids, errors, f"{path}.season_id", "unknown season FK")
        key = (str(row.get("player_id")), str(row.get("season_id")), str(row.get("spell_id")))
        _require(key not in spell_keys, errors, path, "duplicate player-season-spell")
        spell_keys.add(key)
        _require(row.get("data_kind") == "synthetic", errors, f"{path}.data_kind", "must be synthetic")
        _require(row.get("is_synthetic") is True, errors, f"{path}.is_synthetic", "must be true")
        minutes = row.get("minutes")
        appearances = row.get("appearances")
        starts = row.get("starts")
        _require(_number(minutes) and float(minutes) >= 0, errors, f"{path}.minutes", "must be non-negative")
        _require(_number(appearances) and float(appearances) >= 0, errors, f"{path}.appearances", "must be non-negative")
        _require(_number(starts) and float(starts) >= 0, errors, f"{path}.starts", "must be non-negative")
        if _number(appearances) and _number(starts):
            _require(float(starts) <= float(appearances), errors, f"{path}.starts", "cannot exceed appearances")
        _validate_non_negative_metrics(row.get("metrics"), f"{path}.metrics", errors)

    if manifest is not None:
        _require(manifest.get("data_kind") == "synthetic", errors, "manifest.data_kind", "must be synthetic")
        _require(manifest.get("is_synthetic") is True, errors, "manifest.is_synthetic", "must be true")
        _require(manifest.get("source_snapshot_id"), errors, "manifest.source_snapshot_id", "is required")
    if errors:
        raise DataValidationError(errors)


def _validate_metric_values(metric_values: Any, path: str, errors: list[str]) -> None:
    _require(isinstance(metric_values, Mapping), errors, path, "must be an object")
    if not isinstance(metric_values, Mapping):
        return
    for name in CANONICAL_METRICS:
        metric = metric_values.get(name)
        metric_path = f"{path}.{name}"
        _require(isinstance(metric, Mapping), errors, metric_path, "must be materialized as an object")
        if not isinstance(metric, Mapping):
            continue
        raw = metric.get("raw_value")
        status = metric.get("coverage_status")
        _require(status in {"available", "missing_source", "not_applicable", "rejected_quality"}, errors, f"{metric_path}.coverage_status", "invalid coverage status")
        if raw is not None:
            _require(_number(raw) and float(raw) >= 0, errors, f"{metric_path}.raw_value", "must be non-negative or null")
        if status == "missing_source":
            _require(raw is None, errors, metric_path, "missing source must remain null, never zero")
            for field in ("per90_value", "adjusted_value", "percentile"):
                _require(metric.get(field) is None, errors, f"{metric_path}.{field}", "missing source must not be synthesized")
        for field in ("per90_value", "adjusted_value"):
            value = metric.get(field)
            if value is not None:
                _require(_number(value) and float(value) >= 0, errors, f"{metric_path}.{field}", "must be non-negative or null")
        percentile = metric.get("percentile")
        if percentile is not None:
            _require(_number(percentile) and 0 <= float(percentile) <= 100, errors, f"{metric_path}.percentile", "must be between 0 and 100")
        _require(isinstance(metric.get("unit"), str) and bool(metric.get("unit")), errors, f"{metric_path}.unit", "is required")
        if percentile is not None:
            _require(metric.get("reference_group_id") is not None, errors, f"{metric_path}.reference_group_id", "is required when percentile exists")


def validate_published_dataset(
    dataset: Mapping[str, Any],
    manifest: Mapping[str, Any] | None = None,
    quality_report: Mapping[str, Any] | None = None,
) -> None:
    """Validate the canonical JSON snapshot consumed by the backend."""

    errors: list[str] = []
    metadata = dataset.get("metadata")
    _require(isinstance(metadata, Mapping), errors, "metadata", "must be an object")
    if isinstance(metadata, Mapping):
        for field in ("dataset_version", "schema_version", "ranking_version", "generated_at", "data_kind", "data_origin", "default_min_minutes"):
            _require(field in metadata, errors, f"metadata.{field}", "is required")
        _require(metadata.get("data_kind") == "synthetic", errors, "metadata.data_kind", "must be synthetic")
        _require(metadata.get("is_synthetic") is True, errors, "metadata.is_synthetic", "must be true")
        _require(metadata.get("data_origin") == "synthetic_fixture", errors, "metadata.data_origin", "must identify the fixture")
        _require(_number(metadata.get("default_min_minutes")) and float(metadata["default_min_minutes"]) >= 0, errors, "metadata.default_min_minutes", "must be non-negative")

    competition_ids = _unique_ids(dataset.get("competitions"), "competition_id", "competitions", errors)
    season_ids = _unique_ids(dataset.get("seasons"), "season_id", "seasons", errors)
    team_ids = _unique_ids(dataset.get("teams"), "team_id", "teams", errors)
    player_ids = _unique_ids(dataset.get("players"), "player_id", "players", errors)
    source_rows = dataset.get("sources")
    source_ids = _unique_ids(source_rows, "source_snapshot_id", "sources", errors)
    _require(bool(source_ids), errors, "sources", "at least one provenance snapshot is required")
    for index, source in enumerate(source_rows if isinstance(source_rows, list) else []):
        path = f"sources[{index}]"
        if not isinstance(source, Mapping):
            errors.append(f"{path}: must be an object")
            continue
        _require(source.get("data_kind") == "synthetic", errors, f"{path}.data_kind", "must be synthetic")
        _require(source.get("license_basis") == "synthetic_internal_fixture", errors, f"{path}.license_basis", "must identify synthetic provenance")
        _require(source.get("content_hash") == (manifest or {}).get("content_hash", source.get("content_hash")), errors, f"{path}.content_hash", "must match the raw manifest")

    rows = dataset.get("player_seasons")
    player_season_ids = _unique_ids(rows, "player_season_id", "player_seasons", errors)
    _require(bool(player_season_ids), errors, "player_seasons", "must be non-empty")
    missing_metric_count = 0
    for index, row in enumerate(rows if isinstance(rows, list) else []):
        path = f"player_seasons[{index}]"
        if not isinstance(row, Mapping):
            errors.append(f"{path}: must be an object")
            continue
        _require(row.get("player_id") in player_ids, errors, f"{path}.player_id", "unknown player FK")
        _require(row.get("competition_id") in competition_ids, errors, f"{path}.competition_id", "unknown competition FK")
        _require(row.get("season_id") in season_ids, errors, f"{path}.season_id", "unknown season FK")
        _require(row.get("source_snapshot_id") in source_ids, errors, f"{path}.source_snapshot_id", "unknown provenance FK")
        team_id = row.get("team_id")
        if team_id is not None:
            _require(team_id in team_ids, errors, f"{path}.team_id", "unknown team FK")
        if row.get("aggregation_scope") == "season_total":
            _require(team_id is None, errors, f"{path}.team_id", "season_total must use null team_id")
            _require(isinstance(row.get("team_ids"), list), errors, f"{path}.team_ids", "season_total must retain team spell IDs")
            for team in row.get("team_ids", []):
                _require(team in team_ids, errors, f"{path}.team_ids", "unknown team FK")
        _require(row.get("data_kind") == "synthetic", errors, f"{path}.data_kind", "must be synthetic")
        _require(row.get("is_synthetic") is True, errors, f"{path}.is_synthetic", "must be true")
        _require(row.get("data_origin") == "synthetic_fixture", errors, f"{path}.data_origin", "must identify the fixture")
        _validate_non_negative_metrics(row.get("raw_metrics"), f"{path}.raw_metrics", errors)
        _validate_metric_values(row.get("metric_values"), f"{path}.metric_values", errors)
        if isinstance(row.get("metric_values"), Mapping):
            missing_metric_count += sum(
                1 for metric in row["metric_values"].values()
                if isinstance(metric, Mapping) and metric.get("coverage_status") == "missing_source"
            )
    _require(missing_metric_count > 0, errors, "player_seasons.metric_values", "fixture must preserve at least one intentional missing value")

    rankings = dataset.get("rankings")
    _require(isinstance(rankings, list), errors, "rankings", "must be an array")
    for index, ranking in enumerate(rankings if isinstance(rankings, list) else []):
        path = f"rankings[{index}]"
        if not isinstance(ranking, Mapping):
            errors.append(f"{path}: must be an object")
            continue
        _require(ranking.get("player_season_id") in player_season_ids, errors, f"{path}.player_season_id", "unknown player-season FK")
        _require(ranking.get("data_kind") == "synthetic" and ranking.get("is_synthetic") is True, errors, path, "ranking must be synthetic")
        _require(isinstance(ranking.get("dimension_scores"), Mapping), errors, f"{path}.dimension_scores", "is required")
        for field in _SCORE_FIELDS:
            value = ranking.get(field)
            if value is not None:
                _require(_number(value) and 0 <= float(value) <= 100, errors, f"{path}.{field}", "must be between 0 and 100 or null")
        confidence = ranking.get("sample_confidence")
        _require(_number(confidence) and 0 <= float(confidence) <= 1, errors, f"{path}.sample_confidence", "must be between 0 and 1")

    coverage = dataset.get("coverage")
    _require(isinstance(coverage, list), errors, "coverage", "must be an array")
    for index, report in enumerate(coverage if isinstance(coverage, list) else []):
        path = f"coverage[{index}]"
        if not isinstance(report, Mapping):
            errors.append(f"{path}: must be an object")
            continue
        ratio = report.get("coverage_ratio")
        _require(_number(ratio) and 0 <= float(ratio) <= 1, errors, f"{path}.coverage_ratio", "must be between 0 and 1")

    if manifest is not None:
        _require(manifest.get("data_kind") == "synthetic", errors, "manifest.data_kind", "must be synthetic")
        _require(manifest.get("is_synthetic") is True, errors, "manifest.is_synthetic", "must be true")
    if quality_report is not None:
        _require(quality_report.get("status") == "passed", errors, "quality_report.status", "must be passed")
        for invariant, value in (quality_report.get("invariants") or {}).items():
            _require(value is True, errors, f"quality_report.invariants.{invariant}", "must be true")
    if errors:
        raise DataValidationError(errors)


def validate_published_files(
    raw_path: Path,
    manifest_path: Path,
    dataset_path: Path,
    quality_report_path: Path | None = None,
) -> None:
    """Load and validate the versioned raw, manifest, dataset and quality report."""

    import json

    raw_bytes = raw_path.read_bytes()
    raw = json.loads(raw_bytes)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors: list[str] = []
    expected_hash = hashlib.sha256(raw_bytes).hexdigest()
    _require(manifest.get("content_hash") == expected_hash, errors, "manifest.content_hash", "does not match raw fixture bytes")
    try:
        validate_fixture(raw, manifest)
    except DataValidationError as exc:
        errors.extend(exc.errors)
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    quality = json.loads(quality_report_path.read_text(encoding="utf-8")) if quality_report_path else None
    try:
        validate_published_dataset(dataset, manifest, quality)
    except DataValidationError as exc:
        errors.extend(exc.errors)
    if errors:
        raise DataValidationError(errors)
