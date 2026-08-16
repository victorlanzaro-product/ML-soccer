"""Canonical deterministic data pipeline for the synthetic MVP dataset."""

from __future__ import annotations

import hashlib
import json
import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from .modeling import evaluate_temporal


ROOT = Path(__file__).resolve().parents[1]
VOLUME_METRICS = (
    "goals", "penalty_goals", "non_penalty_goals", "assists", "xg", "penalty_xg",
    "non_penalty_xg", "xa", "shots", "shots_on_target", "shots_in_box", "touches_in_box",
    "key_passes", "aerial_duels_won", "aerial_duels_attempted", "possessions_lost",
    "successful_hold_ups", "hold_ups_attempted", "pressures", "offensive_recoveries",
)
RATIO_METRICS = ("shot_conversion", "aerial_duel_win_rate", "hold_up_success_rate")
ALL_METRICS = VOLUME_METRICS + RATIO_METRICS
DIMENSION_FEATURES = {
    "finishing": ("non_penalty_goals", "shots_on_target"),
    "box_presence": ("touches_in_box", "shots_in_box"),
    "creation": ("assists", "key_passes"),
    "physical_play": ("aerial_duels_won", "aerial_duel_win_rate"),
    "off_ball": ("pressures", "offensive_recoveries"),
}
DIMENSION_WEIGHTS = {
    "finishing": 0.35,
    "box_presence": 0.25,
    "creation": 0.15,
    "physical_play": 0.15,
    "off_ball": 0.10,
}
LOWER_IS_BETTER = {"possessions_lost"}
GENERATED_AT = "2026-08-15T12:00:00Z"


@dataclass(frozen=True)
class PipelineConfig:
    min_minutes: int = 900
    shrinkage_minutes: float = 900.0
    random_seed: int = 9
    feature_profile_id: str = "CORE_v1"
    score_config_version: str = "score-v0.1"
    ranking_version: str = "ranking-synthetic-v1"

    def __post_init__(self) -> None:
        if self.min_minutes < 0:
            raise ValueError("min_minutes must be non-negative")
        if self.shrinkage_minutes <= 0:
            raise ValueError("shrinkage_minutes must be positive")


def stable_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def per90(value: float | None, minutes: float) -> float | None:
    if value is None or minutes <= 0:
        return None
    return value * 90.0 / minutes


def shrink_rate(observed: float, minutes: float, prior_mean: float, prior_minutes: float) -> float:
    if minutes < 0 or prior_minutes <= 0:
        raise ValueError("minutes must be non-negative and prior_minutes must be positive")
    weight = minutes / (minutes + prior_minutes)
    return weight * observed + (1.0 - weight) * prior_mean


def midrank_percentiles(values: dict[str, float], *, lower_is_better: bool = False) -> dict[str, float]:
    result: dict[str, float] = {}
    n = len(values)
    for key, value in values.items():
        lower = sum(other < value for other in values.values())
        equal = sum(other == value for other in values.values())
        percentile = 100.0 * (lower + 0.5 * equal) / n
        result[key] = 100.0 - percentile if lower_is_better else percentile
    return result


def _age_at(birth_date: str | None, season_end: str) -> float | None:
    if birth_date is None:
        return None
    born, end = date.fromisoformat(birth_date), date.fromisoformat(season_end)
    return round((end - born).days / 365.2425, 2)


def _sum_nullable(values: list[float | None]) -> float | None:
    return None if not values or any(value is None for value in values) else round(sum(float(value) for value in values), 6)


def validate_fixture(payload: dict[str, Any]) -> None:
    if (
        payload.get("data_kind") != "synthetic"
        or payload.get("data_origin") != "synthetic_fixture"
        or payload.get("is_synthetic") is not True
    ):
        raise ValueError("fixture must be explicitly synthetic")
    player_ids = {row["player_id"] for row in payload["players"]}
    team_ids = {row["team_id"] for row in payload["teams"]}
    season_ids = {row["season_id"] for row in payload["seasons"]}
    keys: set[tuple[str, str, str]] = set()
    for row in payload["player_seasons"]:
        if row["player_id"] not in player_ids or row["team_id"] not in team_ids or row["season_id"] not in season_ids:
            raise ValueError("invalid fixture foreign key")
        key = (row["player_id"], row["season_id"], row["spell_id"])
        if key in keys:
            raise ValueError(f"duplicate spell {key}")
        keys.add(key)
        if (
            row["data_kind"] != "synthetic"
            or row["data_origin"] != "synthetic_fixture"
            or row["is_synthetic"] is not True
        ):
            raise ValueError("every source row must be synthetic")
        if row["minutes"] < 0 or row["starts"] > row["appearances"]:
            raise ValueError("invalid minutes/appearances")
        metrics = row["metrics"]
        for value in metrics.values():
            if value is not None and value < 0:
                raise ValueError("negative metric")
        if metrics["penalty_goals"] > metrics["goals"] or metrics["shots_on_target"] > metrics["shots"]:
            raise ValueError("incoherent finishing counts")
        if metrics["aerial_duels_won"] > metrics["aerial_duels_attempted"]:
            raise ValueError("incoherent aerial counts")
        if datetime.fromisoformat(row["available_at"].replace("Z", "+00:00")).year < int(row["season_id"][-4:]):
            raise ValueError("invalid availability timestamp")


def aggregate_season_totals(payload: dict[str, Any], source_snapshot_id: str) -> list[dict[str, Any]]:
    players = {row["player_id"]: row for row in payload["players"]}
    seasons = {row["season_id"]: row for row in payload["seasons"]}
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for spell in payload["player_seasons"]:
        grouped[(spell["player_id"], spell["competition_id"], spell["season_id"])].append(spell)
    totals: list[dict[str, Any]] = []
    for (player_id, competition_id, season_id), spells in sorted(grouped.items()):
        metrics = {name: _sum_nullable([spell["metrics"].get(name) for spell in spells]) for name in spells[0]["metrics"]}
        goals, penalties = metrics.get("goals"), metrics.get("penalty_goals")
        metrics["non_penalty_goals"] = None if goals is None or penalties is None else goals - penalties
        xg, penalty_xg = metrics.get("xg"), metrics.get("penalty_xg")
        metrics["non_penalty_xg"] = None if xg is None or penalty_xg is None else round(xg - penalty_xg, 6)
        shots = metrics.get("shots")
        metrics["shot_conversion"] = None if shots in (None, 0) or goals is None else goals / shots
        aerial_attempted = metrics.get("aerial_duels_attempted")
        aerial_won = metrics.get("aerial_duels_won")
        metrics["aerial_duel_win_rate"] = None if aerial_attempted in (None, 0) or aerial_won is None else aerial_won / aerial_attempted
        hold_attempted = metrics.get("hold_ups_attempted")
        hold_success = metrics.get("successful_hold_ups")
        metrics["hold_up_success_rate"] = None if hold_attempted in (None, 0) or hold_success is None else hold_success / hold_attempted
        minutes = round(sum(float(spell["minutes"]) for spell in spells), 6)
        position = spells[0]["position_code"]
        eligible = position == "CF" and float(spells[0]["position_evidence"]["central_forward_minutes_ratio"]) >= 0.5
        totals.append(
            {
                "player_season_id": f"total-{player_id}-{season_id}",
                "player_id": player_id,
                "team_id": None,
                "team_ids": sorted({spell["team_id"] for spell in spells}),
                "competition_id": competition_id,
                "season_id": season_id,
                "season_label": seasons[season_id]["label"],
                "season_end": seasons[season_id]["end_date"],
                "aggregation_scope": "season_total",
                "position_code": position,
                "role_profile": spells[0]["role_profile"],
                "position_evidence": spells[0]["position_evidence"],
                "eligible_striker": eligible,
                "eligibility_reason": "position_cf_and_central_minutes" if eligible else "excluded_non_central_forward",
                "appearances": sum(int(spell["appearances"]) for spell in spells),
                "starts": sum(int(spell["starts"]) for spell in spells),
                "minutes": minutes,
                "age_at_season_end": _age_at(players[player_id]["birth_date"], seasons[season_id]["end_date"]),
                "source_snapshot_id": source_snapshot_id,
                "data_kind": "synthetic",
                "is_synthetic": True,
                "data_origin": "synthetic_fixture",
                "available_at": max(spell["available_at"] for spell in spells),
                "quality_flags": [],
                "raw_metrics": metrics,
            }
        )
    return totals


def score_rows(rows: list[dict[str, Any]], config: PipelineConfig) -> None:
    cohorts: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        row["reference_group_id"] = f'{row["competition_id"]}:{row["season_id"]}:CF'
        if row["eligible_striker"] and row["minutes"] >= config.min_minutes:
            cohorts[row["reference_group_id"]].append(row)

    for cohort_id, cohort in sorted(cohorts.items()):
        for row in cohort:
            row["metric_values"] = {}
        for metric_name in ALL_METRICS:
            observed: dict[str, float] = {}
            for row in cohort:
                raw_value = row["raw_metrics"].get(metric_name)
                value = raw_value if metric_name in RATIO_METRICS else per90(raw_value, row["minutes"])
                if value is not None:
                    observed[row["player_season_id"]] = float(value)
            prior = sum(observed.values()) / len(observed) if observed else None
            adjusted = {
                row_id: shrink_rate(value, next(r["minutes"] for r in cohort if r["player_season_id"] == row_id), float(prior), config.shrinkage_minutes)
                for row_id, value in observed.items()
            } if prior is not None else {}
            percentiles = midrank_percentiles(adjusted, lower_is_better=metric_name in LOWER_IS_BETTER) if adjusted else {}
            for row in cohort:
                row_id = row["player_season_id"]
                raw_value = row["raw_metrics"].get(metric_name)
                per90_value = None if metric_name in RATIO_METRICS else per90(raw_value, row["minutes"])
                row["metric_values"][metric_name] = {
                    "raw_value": raw_value,
                    "per90_value": None if per90_value is None else round(float(per90_value), 8),
                    "adjusted_value": None if row_id not in adjusted else round(adjusted[row_id], 8),
                    "percentile": None if row_id not in percentiles else round(percentiles[row_id], 8),
                    "unit": "ratio" if metric_name in RATIO_METRICS else "count",
                    "reference_group_id": cohort_id if row_id in percentiles else None,
                    "coverage_status": "available" if raw_value is not None else "missing_source",
                }

        ages = {row["player_season_id"]: float(row["age_at_season_end"]) for row in cohort if row["age_at_season_end"] is not None}
        # Smaller age is better; midrank helper performs the inversion.
        age_scores = midrank_percentiles(ages, lower_is_better=True)
        for row in cohort:
            dimensions: dict[str, float | None] = {}
            for dimension, feature_names in DIMENSION_FEATURES.items():
                values = [row["metric_values"][name]["percentile"] for name in feature_names]
                dimensions[dimension] = None if any(value is None for value in values) else round(sum(values) / len(values), 8)
            row["dimension_scores"] = dimensions
            row["dimension_weights"] = DIMENSION_WEIGHTS.copy()
            row["performance_score"] = (
                None
                if any(value is None for value in dimensions.values())
                else round(sum(float(dimensions[name]) * weight for name, weight in DIMENSION_WEIGHTS.items()), 8)
            )
            row["age_potential_score"] = round(age_scores[row["player_season_id"]], 8) if row["player_season_id"] in age_scores else None
            core_observed = [row["raw_metrics"].get(name) is not None for names in DIMENSION_FEATURES.values() for name in names]
            coverage_conf = sum(core_observed) / len(core_observed)
            exposure_conf = 1.0 - math.exp(-float(row["minutes"]) / config.shrinkage_minutes)
            position_conf = 1.0 if row["eligible_striker"] else 0.0
            row["sample_confidence"] = round(exposure_conf * coverage_conf * position_conf, 8)
            row["confidence_score"] = round(100.0 * row["sample_confidence"], 8)
            row["cost_relative_score"] = float(next(
                spell["accessibility_proxy"] for spell in _SOURCE_SPELLS
                if spell["player_id"] == row["player_id"] and spell["season_id"] == row["season_id"]
            ))
            row["feature_profile_id"] = config.feature_profile_id
            row["score_config_version"] = config.score_config_version
            if len(cohort) < 20:
                row["quality_flags"].append("small_cohort")

    # Explicit empty scoring shape for ineligible/below-threshold records.
    for row in rows:
        if "metric_values" not in row:
            row["metric_values"] = {
                name: {
                    "raw_value": row["raw_metrics"].get(name), "per90_value": per90(row["raw_metrics"].get(name), row["minutes"]) if name not in RATIO_METRICS else None,
                    "adjusted_value": None, "percentile": None, "unit": "ratio" if name in RATIO_METRICS else "count",
                    "reference_group_id": None, "coverage_status": "available" if row["raw_metrics"].get(name) is not None else "missing_source",
                }
                for name in ALL_METRICS
            }
            row.update({
                "dimension_scores": {name: None for name in DIMENSION_WEIGHTS}, "dimension_weights": DIMENSION_WEIGHTS.copy(),
                "performance_score": None, "age_potential_score": None, "sample_confidence": 0.0,
                "confidence_score": 0.0, "cost_relative_score": None, "feature_profile_id": config.feature_profile_id,
                "score_config_version": config.score_config_version,
            })
            row["quality_flags"].append("below_min_minutes" if row["eligible_striker"] else "ineligible_position")

    history: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in sorted(rows, key=lambda item: (item["player_id"], item["season_label"])):
        previous = [item for item in history[row["player_id"]] if item["performance_score"] is not None]
        if row["performance_score"] is not None and previous:
            diffs = [abs(float(row["performance_score"]) - float(item["performance_score"])) for item in previous]
            row["consistency_score"] = round(max(0.0, 100.0 - sum(diffs) / len(diffs) * 2.0), 8)
        else:
            row["consistency_score"] = None
        if all(row.get(name) is not None for name in ("performance_score", "age_potential_score", "consistency_score", "cost_relative_score")):
            row["opportunity_score"] = round(
                0.55 * row["performance_score"] + 0.15 * row["age_potential_score"]
                + 0.10 * row["consistency_score"] + 0.10 * row["confidence_score"]
                + 0.10 * row["cost_relative_score"], 8
            )
        else:
            row["opportunity_score"] = None
        history[row["player_id"]].append(row)

    for cohort in cohorts.values():
        ranked = sorted(
            (row for row in cohort if row["opportunity_score"] is not None),
            key=lambda row: (-row["opportunity_score"], -row["sample_confidence"], -row["minutes"], row["player_id"]),
        )
        rank_by_id = {row["player_season_id"]: index for index, row in enumerate(ranked, 1)}
        for row in cohort:
            row["rank"] = rank_by_id.get(row["player_season_id"])
            contributions = [
                ("performance", 0.55 * row["performance_score"]) if row["performance_score"] is not None else None,
                ("age_potential", 0.15 * row["age_potential_score"]) if row["age_potential_score"] is not None else None,
                ("consistency", 0.10 * row["consistency_score"]) if row["consistency_score"] is not None else None,
                ("sample_confidence", 0.10 * row["confidence_score"]),
                ("accessibility_proxy", 0.10 * row["cost_relative_score"]),
            ]
            row["explanation_factors"] = [
                {"code": code, "direction": "positive", "contribution": round(value, 8), "message": f"Contribuição sintética de {code}; requer análise humana."}
                for code, value in sorted((item for item in contributions if item is not None), key=lambda item: (-item[1], item[0]))[:3]
            ]
            row["limitations"] = [
                "synthetic_fixture_not_real_scouting_evidence",
                "small_reference_cohort",
                "accessibility_is_proxy_not_market_value",
                "league_strength_not_adjusted_insufficient_bridge_evidence",
            ]


def _coverage(rows: list[dict[str, Any]], seasons: list[dict[str, Any]], config: PipelineConfig) -> list[dict[str, Any]]:
    reports = []
    for season in sorted(seasons, key=lambda item: item["season_id"]):
        cohort = [row for row in rows if row["season_id"] == season["season_id"] and row["eligible_striker"] and row["minutes"] >= config.min_minutes]
        for metric in ALL_METRICS:
            available = sum(row["raw_metrics"].get(metric) is not None for row in cohort)
            reports.append({
                "dataset_version": "synthetic-v1", "competition_id": season["competition_id"], "season_id": season["season_id"],
                "metric_name": metric, "eligible_player_count": len(cohort), "available_player_count": available,
                "coverage_ratio": round(available / len(cohort), 8) if cohort else 0.0,
                "last_observation_at": season["end_date"], "quality_status": "synthetic_only",
                "limitations": ["synthetic fixture; does not establish real provider coverage"],
            })
    return reports


def _ranking_record(row: dict[str, Any], config: PipelineConfig) -> dict[str, Any]:
    return {
        key: row[key]
        for key in (
            "player_season_id", "player_id", "competition_id", "season_id", "reference_group_id",
            "feature_profile_id", "score_config_version", "dimension_scores", "dimension_weights",
            "performance_score", "age_potential_score", "consistency_score", "sample_confidence",
            "confidence_score", "cost_relative_score", "opportunity_score", "rank", "explanation_factors", "limitations",
        )
    } | {
        "ranking_version": config.ranking_version,
        "data_kind": "synthetic",
        "data_origin": "synthetic_fixture",
        "is_synthetic": True,
        "source_snapshot_id": row["source_snapshot_id"],
    }


_SOURCE_SPELLS: list[dict[str, Any]] = []


def build_dataset(raw_path: Path, manifest_path: Path, config: PipelineConfig) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    payload = json.loads(raw_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    validate_fixture(payload)
    if (
        manifest.get("data_kind") != "synthetic"
        or manifest.get("data_origin") != "synthetic_fixture"
        or manifest.get("is_synthetic") is not True
    ):
        raise ValueError("manifest must be explicitly synthetic")
    raw_hash = hashlib.sha256(raw_path.read_bytes()).hexdigest()
    if raw_hash != manifest["content_hash"]:
        raise ValueError("raw fixture hash does not match manifest")
    global _SOURCE_SPELLS
    _SOURCE_SPELLS = payload["player_seasons"]
    rows = aggregate_season_totals(payload, manifest["source_snapshot_id"])
    score_rows(rows, config)
    model_report = evaluate_temporal(rows)
    config_payload = {
        "min_minutes": config.min_minutes, "shrinkage_minutes": config.shrinkage_minutes,
        "random_seed": config.random_seed, "feature_profile_id": config.feature_profile_id,
        "score_config_version": config.score_config_version, "dimension_weights": DIMENSION_WEIGHTS,
    }
    config_hash = hashlib.sha256(stable_json(config_payload).encode()).hexdigest()
    model_runs = [
        {
            "run_id": "baseline-synthetic-v1", "run_type": "baseline", "dataset_version": "synthetic-v1",
            "feature_version": "features-v1", "feature_profile_id": config.feature_profile_id,
            "score_config_version": config.score_config_version, "model_version": "persistence-baseline-v1",
            "config_hash": config_hash, "code_commit": "workspace-uncommitted", "random_seed": config.random_seed,
            "train_seasons": ["2023"], "validation_seasons": [], "test_seasons": ["2025"],
            "started_at": GENERATED_AT, "completed_at": GENERATED_AT, "status": "completed",
            "evaluation_metrics": model_report["baseline_metrics"], "artifact_uri": "data/processed/current/model_report.json",
            "quality_report_uri": "data/processed/current/quality_report.json",
        },
        {
            "run_id": "candidate-synthetic-v1", "run_type": "candidate", "dataset_version": "synthetic-v1",
            "feature_version": "features-v1", "feature_profile_id": config.feature_profile_id,
            "score_config_version": config.score_config_version, "model_version": "ridge-v1",
            "config_hash": config_hash, "code_commit": "workspace-uncommitted", "random_seed": config.random_seed,
            "train_seasons": ["2023"], "validation_seasons": [], "test_seasons": ["2025"],
            "started_at": GENERATED_AT, "completed_at": GENERATED_AT, "status": "completed",
            "evaluation_metrics": model_report["candidate_metrics"], "artifact_uri": "data/processed/current/model_report.json",
            "quality_report_uri": "data/processed/current/quality_report.json",
        },
    ]
    rankings = [_ranking_record(row, config) for row in rows if row["eligible_striker"] and row["minutes"] >= config.min_minutes]
    coverage = _coverage(rows, payload["seasons"], config)
    source = {key: manifest[key] for key in (
        "source_snapshot_id", "source_name", "source_url", "retrieved_at", "coverage_start", "coverage_end",
        "license_basis", "data_kind", "data_origin", "content_hash", "schema_version", "notes",
    )} | {"is_synthetic": True}
    dataset: dict[str, Any] = {
        "metadata": {
            "dataset_version": "synthetic-v1", "schema_version": "0.1.0", "ranking_version": config.ranking_version,
            "feature_version": "features-v1", "feature_profile_id": config.feature_profile_id,
            "score_config_version": config.score_config_version, "generated_at": GENERATED_AT,
            "data_kind": "synthetic", "is_synthetic": True, "data_origin": "synthetic_fixture",
            "default_min_minutes": config.min_minutes, "shrinkage_minutes": config.shrinkage_minutes,
            "dimension_weights": DIMENSION_WEIGHTS, "opportunity_weights": {
                "performance": 0.55, "age_potential": 0.15, "consistency": 0.10,
                "confidence_score": 0.10, "accessibility_proxy": 0.10,
            },
            "selected_predictive_model": model_report["selected_model"],
            "limitations": [
                "SYNTHETIC: no record represents a real player, club, league performance, value, or recommendation",
                "accessibility is an ordinal synthetic proxy, never market value or acquisition cost",
                "small cohorts are for product behavior only; percentiles are not sporting evidence",
                "league strength adjustment is disabled because bridge evidence is insufficient",
            ],
            "config_hash": config_hash,
        },
        "competitions": payload["competitions"], "seasons": payload["seasons"], "teams": payload["teams"],
        "players": payload["players"], "player_seasons": rows, "rankings": rankings,
        "sources": [source], "coverage": coverage, "model_runs": model_runs,
    }
    semantic_hash = hashlib.sha256(stable_json(dataset).encode()).hexdigest()
    dataset["metadata"]["content_hash"] = semantic_hash
    dataset["metadata"]["hash_scope"] = "canonical dataset before metadata.content_hash is inserted"
    quality_report = {
        "dataset_version": "synthetic-v1", "generated_at": GENERATED_AT, "status": "passed",
        "counts": {
            "competitions": len(payload["competitions"]), "seasons": len(payload["seasons"]),
            "players": len(payload["players"]), "team_spells": len(payload["player_seasons"]),
            "season_totals": len(rows), "published_rankings": len(rankings),
        },
        "invariants": {
            "all_rows_synthetic": all(row["is_synthetic"] for row in rows),
            "scores_in_range": all(
                value is None or 0 <= value <= 100
                for row in rows for value in (row["performance_score"], row["opportunity_score"])
            ),
            "confidence_in_range": all(0 <= row["sample_confidence"] <= 1 for row in rows),
            "null_xg_preserved": any(row["raw_metrics"]["xg"] is None for row in rows),
            "no_duplicate_season_total": len(rows) == len({row["player_season_id"] for row in rows}),
        },
        "limitations": model_report["limitations"],
    }
    return dataset, model_report | {"model_runs": model_runs}, quality_report
