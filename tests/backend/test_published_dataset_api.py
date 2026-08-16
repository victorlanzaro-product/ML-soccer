from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app

import pytest


ROOT = Path(__file__).resolve().parents[2]


def test_published_profile_exposes_materialized_metrics_and_missing_npxg() -> None:
    client = TestClient(
        create_app(Settings(ROOT / "data/processed/current/dataset.json", ()))
    )
    response = client.get(
        "/api/v1/player-seasons/total-syn-uy-atacante-01-uy-primera-2023"
    )
    assert response.status_code == 200
    metrics = response.json()["data"]["metrics"]
    assert metrics["non_penalty_xg"]["raw_value"] is None
    assert metrics["non_penalty_xg"]["coverage_status"] == "missing_source"


def test_published_comparison_accepts_materialized_metric_names() -> None:
    client = TestClient(
        create_app(Settings(ROOT / "data/processed/current/dataset.json", ()))
    )
    response = client.post(
        "/api/v1/comparisons",
        json={
            "player_season_ids": [
                "total-syn-ar-atacante-02-ar-primera-2023",
                "total-syn-co-atacante-02-co-primera-2023",
            ],
            "metric_names": ["non_penalty_xg"],
        },
    )
    assert response.status_code == 200


@pytest.mark.parametrize(
    ("minimum", "expected_total"),
    [(899, 33), (900, 33), (901, 30)],
)
def test_published_ranking_http_minute_boundaries(minimum: int, expected_total: int) -> None:
    client = TestClient(
        create_app(Settings(ROOT / "data/processed/current/dataset.json", ()))
    )
    response = client.get(
        "/api/v1/rankings/strikers",
        params={"min_minutes": minimum, "page_size": 100},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["pagination"]["total"] == expected_total
    assert all(row["minutes"] >= minimum for row in body["data"])
    if minimum <= 900:
        assert any(row["minutes"] == 900 for row in body["data"])
    else:
        assert all(row["minutes"] != 900 for row in body["data"])
