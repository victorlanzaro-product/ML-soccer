from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app


def synthetic_dataset() -> dict:
    metric = lambda name, value, percentile: {
        "metric_name": name,
        "raw_value": value,
        "per90_value": value,
        "adjusted_value": value,
        "percentile": percentile,
        "unit": "per90",
        "reference_group_id": "ar-2025-CF",
        "coverage_status": "available",
    }
    dataset = {
        "metadata": {
            "dataset_version": "fixture-v1",
            "ranking_version": "ranking-v1",
            "generated_at": "2026-08-15T12:00:00Z",
            "data_kind": "synthetic",
            "data_origin": "synthetic_fixture",
            "is_synthetic": True,
            "limitations": ["Synthetic fixture; not real scouting evidence"],
            "metric_definitions": {},
            "dimension_weights": {
                "finishing": 0.35,
                "box_presence": 0.25,
                "creation": 0.15,
                "physical_play": 0.15,
                "off_ball": 0.10,
            },
        },
        "competitions": [
            {
                "competition_id": "ar-primera",
                "name": "Argentina Primera División",
                "country_code": "AR",
                "tier": 1,
                "provider_ids": {},
            },
            {
                "competition_id": "co-primera",
                "name": "Colombia Primera A",
                "country_code": "CO",
                "tier": 1,
                "provider_ids": {},
            },
        ],
        "seasons": [
            {
                "season_id": "ar-2025",
                "competition_id": "ar-primera",
                "label": "2025",
                "start_date": "2025-01-01",
                "end_date": "2025-12-31",
                "is_complete": True,
            },
            {
                "season_id": "co-2025",
                "competition_id": "co-primera",
                "label": "2025",
                "start_date": "2025-01-01",
                "end_date": "2025-12-31",
                "is_complete": True,
            },
        ],
        "teams": [
            {"team_id": "t1", "name": "Clube Sintético A", "country_code": "AR", "provider_ids": {}},
            {"team_id": "t2", "name": "Clube Sintético B", "country_code": "AR", "provider_ids": {}},
        ],
        "players": [
            {"player_id": "p1", "display_name": "Jogador Sintético 001", "birth_date": "2002-01-01", "nationality_codes": ["AR"], "preferred_foot": "right", "provider_ids": {}},
            {"player_id": "p2", "display_name": "Jogador Sintético 002", "birth_date": None, "nationality_codes": None, "preferred_foot": "unknown", "provider_ids": {}},
            {"player_id": "p3", "display_name": "Jogador Sintético 003", "birth_date": "2000-01-01", "nationality_codes": ["AR"], "preferred_foot": "left", "provider_ids": {}},
        ],
        "player_seasons": [
            {"player_season_id": "ps1", "player_id": "p1", "team_id": "t1", "competition_id": "ar-primera", "season_id": "ar-2025", "aggregation_scope": "season_total", "position_code": "CF", "role_profile": "box_finisher", "position_evidence": {"source": "fixture"}, "eligible_striker": True, "eligibility_reason": "Synthetic CF", "appearances": 25, "starts": 20, "minutes": 1800, "age_at_season_end": 23, "source_snapshot_id": "src1", "data_kind": "synthetic", "quality_flags": [], "created_at": "2026-08-15T12:00:00Z"},
            {"player_season_id": "ps2", "player_id": "p2", "team_id": "t2", "competition_id": "ar-primera", "season_id": "ar-2025", "aggregation_scope": "team_spell", "position_code": "CF", "role_profile": "target_forward", "position_evidence": {"source": "fixture"}, "eligible_striker": True, "eligibility_reason": "Synthetic CF", "appearances": 12, "starts": 7, "minutes": 800, "age_at_season_end": None, "source_snapshot_id": "src1", "data_kind": "synthetic", "quality_flags": ["small_sample"], "created_at": "2026-08-15T12:00:00Z"},
            {"player_season_id": "ps3", "player_id": "p3", "team_id": "t2", "competition_id": "ar-primera", "season_id": "ar-2025", "aggregation_scope": "season_total", "position_code": "RW", "role_profile": "mobile_forward", "position_evidence": {"source": "fixture"}, "eligible_striker": False, "eligibility_reason": "Synthetic winger", "appearances": 30, "starts": 22, "minutes": 1900, "age_at_season_end": 25, "source_snapshot_id": "src1", "data_kind": "synthetic", "quality_flags": [], "created_at": "2026-08-15T12:00:00Z"},
            {"player_season_id": "ps2b", "player_id": "p2", "team_id": "t1", "competition_id": "ar-primera", "season_id": "ar-2025", "aggregation_scope": "team_spell", "position_code": "CF", "role_profile": "target_forward", "position_evidence": {"source": "fixture"}, "eligible_striker": True, "eligibility_reason": "Synthetic CF", "appearances": 4, "starts": 2, "minutes": 200, "age_at_season_end": None, "source_snapshot_id": "src1", "data_kind": "synthetic", "quality_flags": ["small_sample"], "created_at": "2026-08-15T12:00:00Z"},
        ],
        "metrics": [
            {"player_season_id": "ps1", "values": {"non_penalty_goals": metric("non_penalty_goals", 0.55, 91), "xg": None}},
            {"player_season_id": "ps2", "values": {"non_penalty_goals": metric("non_penalty_goals", 0.35, 65), "xg": None}},
        ],
        "rankings": [
            {"player_season_id": "ps1", "ranking_version": "ranking-v1", "feature_profile_id": "CORE_v1", "score_config_version": "score-v0.1", "reference_group_id": "ar-2025-CF", "dimension_scores": {"finishing": 85, "box_presence": 80, "creation": 60, "physical_play": 70, "off_ball": 65}, "dimension_weights": {"finishing": 0.35, "box_presence": 0.25, "creation": 0.15, "physical_play": 0.15, "off_ball": 0.10}, "performance_score": 78, "age_potential_score": 75, "consistency_score": 70, "sample_confidence": 0.86, "cost_relative_score": 74, "opportunity_score": 81.2, "explanation_factors": [{"code": "finishing", "direction": "positive", "contribution": 12.4}], "limitations": ["Synthetic fixture"], "accessibility": {"type": "accessibility_proxy", "label": "Faixa sintética", "value": "medium", "confidence": 0.4}},
            {"player_season_id": "ps2", "ranking_version": "ranking-v1", "feature_profile_id": "CORE_v1", "score_config_version": "score-v0.1", "reference_group_id": "ar-2025-CF", "dimension_scores": {}, "dimension_weights": {}, "performance_score": 61, "age_potential_score": None, "consistency_score": None, "sample_confidence": 0.55, "cost_relative_score": None, "opportunity_score": None, "explanation_factors": [], "limitations": ["Small sample"], "accessibility": None},
            {"player_season_id": "ps3", "ranking_version": "ranking-v1", "feature_profile_id": "CORE_v1", "score_config_version": "score-v0.1", "reference_group_id": "ar-2025-RW", "dimension_scores": {}, "dimension_weights": {}, "performance_score": 82, "age_potential_score": 60, "consistency_score": 80, "sample_confidence": 0.9, "cost_relative_score": 60, "opportunity_score": 79, "explanation_factors": [], "limitations": [], "accessibility": None},
        ],
        "sources": [{"source_snapshot_id": "src1", "source_name": "radar9_fixture_generator", "source_url": None, "retrieved_at": "2026-08-15T12:00:00Z", "coverage_start": "2025-01-01", "coverage_end": "2025-12-31", "license_basis": "synthetic_internal_fixture", "data_kind": "synthetic", "content_hash": "fixture-hash", "schema_version": "0.1.0", "notes": "No real players"}],
        "coverage": [{"dataset_version": "fixture-v1", "competition_id": "ar-primera", "season_id": "ar-2025", "metric_name": "non_penalty_goals", "eligible_player_count": 2, "available_player_count": 2, "coverage_ratio": 1.0, "last_observation_at": "2025-12-31", "quality_status": "fixture", "limitations": ["Synthetic"]}],
    }
    for row in dataset["player_seasons"]:
        row.update({"data_origin": "synthetic_fixture", "is_synthetic": True})
    for row in dataset["rankings"]:
        row.update(
            {
                "data_kind": "synthetic",
                "data_origin": "synthetic_fixture",
                "is_synthetic": True,
                "source_snapshot_id": "src1",
            }
        )
    for row in dataset["sources"]:
        row.update({"data_origin": "synthetic_fixture", "is_synthetic": True})
    return dataset


@pytest.fixture()
def dataset_path(tmp_path: Path) -> Path:
    path = tmp_path / "dataset.json"
    path.write_text(json.dumps(synthetic_dataset()), encoding="utf-8")
    return path


@pytest.fixture()
def client(dataset_path: Path) -> TestClient:
    app = create_app(Settings(data_path=dataset_path, cors_origins=("http://localhost:3000",)))
    return TestClient(app)
