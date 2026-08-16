import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import _none_last_sort, create_app
from backend.app.repository import DatasetRepository, DatasetUnavailable


def _mutate_provenance(dataset: dict, mutation: str) -> None:
    if mutation == "missing_metadata_origin":
        dataset["metadata"].pop("data_origin")
    elif mutation == "inconsistent_metadata_flag":
        dataset["metadata"]["is_synthetic"] = False
    elif mutation == "missing_player_season_origin":
        dataset["player_seasons"][0].pop("data_origin")
    elif mutation == "missing_source_origin":
        dataset["sources"][0].pop("data_origin")
    elif mutation == "missing_ranking_origin":
        dataset["rankings"][0].pop("data_origin")
    elif mutation == "missing_source_snapshot_id":
        dataset["sources"][0].pop("source_snapshot_id")
    elif mutation == "missing_ranking_snapshot_id":
        dataset["rankings"][0].pop("source_snapshot_id")
    elif mutation == "unknown_player_season_snapshot":
        dataset["player_seasons"][0]["source_snapshot_id"] = "unknown-source"
    elif mutation == "unknown_ranking_snapshot":
        dataset["rankings"][0]["source_snapshot_id"] = "unknown-source"
    elif mutation == "mixed_player_season_kind":
        dataset["player_seasons"][1]["data_kind"] = "real"
    else:  # pragma: no cover - protects the test fixture itself
        raise AssertionError(f"unknown provenance mutation: {mutation}")


@pytest.mark.parametrize(
    "mutation",
    [
        "missing_metadata_origin",
        "inconsistent_metadata_flag",
        "missing_player_season_origin",
        "missing_source_origin",
        "missing_ranking_origin",
        "missing_source_snapshot_id",
        "missing_ranking_snapshot_id",
        "unknown_player_season_snapshot",
        "unknown_ranking_snapshot",
        "mixed_player_season_kind",
    ],
)
def test_loader_rejects_missing_inconsistent_or_mixed_provenance(
    dataset_path: Path, mutation: str
) -> None:
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    _mutate_provenance(dataset, mutation)
    dataset_path.write_text(json.dumps(dataset), encoding="utf-8")

    with pytest.raises(DatasetUnavailable):
        DatasetRepository(dataset_path).snapshot()


@pytest.mark.parametrize(
    "mutation",
    ["missing_source_origin", "missing_ranking_origin", "unknown_ranking_snapshot"],
)
def test_api_fails_closed_on_invalid_provenance(
    dataset_path: Path, mutation: str
) -> None:
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    _mutate_provenance(dataset, mutation)
    dataset_path.write_text(json.dumps(dataset), encoding="utf-8")
    client = TestClient(create_app(Settings(data_path=dataset_path, cors_origins=())))

    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 503
    assert ready.json()["error"]["code"] == "DATASET_UNAVAILABLE"
    assert client.get("/api/v1/metadata").status_code == 503


def test_live_does_not_require_dataset(tmp_path: Path) -> None:
    client = TestClient(create_app(Settings(tmp_path / "missing.json", ())))
    assert client.get("/api/v1/health/live").json()["status"] == "ok"
    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 503
    assert ready.json()["error"]["code"] == "DATASET_UNAVAILABLE"
    unavailable = client.get("/api/v1/metadata")
    assert unavailable.status_code == 503
    assert unavailable.json()["error"]["code"] == "DATASET_UNAVAILABLE"


def test_ready_and_metadata_are_explicitly_synthetic(client: TestClient) -> None:
    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 200
    assert ready.json() == {
        "status": "ready",
        "dataset_version": "fixture-v1",
        "ranking_version": "ranking-v1",
        "data_kind": "synthetic",
    }
    body = client.get("/api/v1/metadata").json()
    assert body["data"]["data_kind"] == "synthetic"
    assert body["meta"]["data_kind"] == "synthetic"
    assert body["meta"]["request_id"]


def test_filters_report_available_values_and_900_default(client: TestClient) -> None:
    response = client.get("/api/v1/filters")
    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["minutes_range"]["default_min"] == 900
    assert payload["age_range"] == {"min": 23, "max": 25}
    assert payload["leagues"][0]["id"] == "ar-primera"
    assert payload["seasons"][0]["league_id"] == "ar-primera"
    assert "box_finisher" in payload["role_profiles"]


def test_ranking_defaults_to_eligible_cf_and_900_minutes(client: TestClient) -> None:
    response = client.get("/api/v1/rankings/strikers")
    assert response.status_code == 200
    body = response.json()
    assert [row["player_season_id"] for row in body["data"]] == ["ps1"]
    assert body["data"][0]["data_kind"] == "synthetic"
    assert body["data"][0]["rank"] == 1
    assert body["meta"]["pagination"]["total"] == 1


def test_ranking_filters_paginates_and_leaves_null_last(client: TestClient) -> None:
    response = client.get(
        "/api/v1/rankings/strikers",
        params={"min_minutes": 0, "sort": "opportunity_score", "order": "desc", "page_size": 1},
    )
    body = response.json()
    assert body["data"][0]["player_season_id"] == "ps1"
    assert body["meta"]["pagination"] == {"page": 1, "page_size": 1, "total": 2, "pages": 2}
    second = client.get(
        "/api/v1/rankings/strikers",
        params={"min_minutes": 0, "sort": "opportunity_score", "page": 2, "page_size": 1},
    ).json()
    assert second["data"][0]["player_season_id"] == "ps2"
    assert second["data"][0]["opportunity_score"] is None


def test_invalid_filters_use_stable_error_contract(client: TestClient) -> None:
    invalid_range = client.get(
        "/api/v1/rankings/strikers", params={"min_age": 30, "max_age": 20}
    )
    assert invalid_range.status_code == 422
    assert invalid_range.json()["error"]["code"] == "INVALID_FILTER"
    mismatch = client.get(
        "/api/v1/rankings/strikers",
        params={"league_id": "co-primera", "season_id": "ar-2025"},
    )
    assert mismatch.status_code == 422
    invalid_enum = client.get(
        "/api/v1/rankings/strikers", params={"role_profile": "winger"}
    )
    assert invalid_enum.status_code == 422


def test_profile_returns_metrics_map_provenance_and_nulls(client: TestClient) -> None:
    response = client.get("/api/v1/player-seasons/ps1")
    assert response.status_code == 200
    profile = response.json()["data"]
    assert profile["metrics"]["non_penalty_goals"]["percentile"] == 91
    assert profile["metrics"]["xg"] is None
    assert profile["provenance"]["source_snapshot_id"] == "src1"
    assert profile["data_kind"] == "synthetic"


def test_player_route_handles_total_ambiguity_and_not_found(client: TestClient) -> None:
    assert client.get("/api/v1/players/p1", params={"season_id": "ar-2025"}).status_code == 200
    ambiguous = client.get("/api/v1/players/p2", params={"season_id": "ar-2025"})
    assert ambiguous.status_code == 409
    assert ambiguous.json()["error"]["code"] == "AMBIGUOUS_PLAYER_SEASON"
    explicit = client.get(
        "/api/v1/players/p2", params={"season_id": "ar-2025", "team_id": "t2"}
    )
    assert explicit.status_code == 200
    missing = client.get("/api/v1/player-seasons/not-there")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "PLAYER_NOT_FOUND"


def test_comparison_validates_and_returns_metric_lookup(client: TestClient) -> None:
    response = client.post(
        "/api/v1/comparisons",
        json={"player_season_ids": ["ps1", "ps2"], "metric_names": ["non_penalty_goals", "xg"]},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["data"][0]["metrics"]["xg"] is None
    assert body["meta"]["comparison"]["scores_comparable"] is True
    invalid = client.post(
        "/api/v1/comparisons",
        json={"player_season_ids": ["ps1", "ps1"], "metric_names": []},
    )
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "INVALID_COMPARISON"
    unknown = client.post(
        "/api/v1/comparisons",
        json={"player_season_ids": ["ps1", "ps2"], "metric_names": ["invented"]},
    )
    assert unknown.status_code == 422
    assert unknown.json()["error"]["code"] == "INVALID_COMPARISON"


def test_sources_and_coverage_filters(client: TestClient) -> None:
    sources = client.get("/api/v1/sources").json()
    assert sources["data"][0]["data_kind"] == "synthetic"
    coverage = client.get(
        "/api/v1/coverage", params={"league_id": "ar-primera", "metric_name": "non_penalty_goals"}
    ).json()
    assert len(coverage["data"]) == 1
    empty = client.get("/api/v1/coverage", params={"league_id": "co-primera"}).json()
    assert empty["data"] == []


def test_openapi_contains_all_contract_routes(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    expected = {
        "/api/v1/health/live",
        "/api/v1/health/ready",
        "/api/v1/metadata",
        "/api/v1/filters",
        "/api/v1/rankings/strikers",
        "/api/v1/players/{player_id}",
        "/api/v1/player-seasons/{player_season_id}",
        "/api/v1/comparisons",
        "/api/v1/sources",
        "/api/v1/coverage",
    }
    assert expected <= set(paths)


def test_sort_tie_breaks_are_ascending_in_both_directions() -> None:
    rows = [
        {"player_season_id": "ps-b", "minutes": 1000, "player": {"player_id": "p-b"}},
        {"player_season_id": "ps-a", "minutes": 1000, "player": {"player_id": "p-a"}},
    ]
    _none_last_sort(rows, "minutes", "desc")
    assert [row["player_season_id"] for row in rows] == ["ps-a", "ps-b"]
    _none_last_sort(rows, "minutes", "asc")
    assert [row["player_season_id"] for row in rows] == ["ps-a", "ps-b"]

    opportunity_rows = [
        {"player_season_id": "ps-1", "opportunity_score": 80, "sample_confidence": 0.8, "minutes": 1000, "player": {"player_id": "p-b"}},
        {"player_season_id": "ps-2", "opportunity_score": 80, "sample_confidence": 0.8, "minutes": 1000, "player": {"player_id": "p-a"}},
    ]
    _none_last_sort(opportunity_rows, "opportunity_score", "desc")
    assert [row["player"]["player_id"] for row in opportunity_rows] == ["p-a", "p-b"]
