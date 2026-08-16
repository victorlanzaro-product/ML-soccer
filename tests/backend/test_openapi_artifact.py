from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app


def test_versioned_openapi_matches_fastapi_runtime() -> None:
    artifact_path = Path(__file__).resolve().parents[2] / "docs" / "openapi.json"
    artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
    app = create_app(Settings(artifact_path, ()))
    response = TestClient(app).get("/openapi.json")
    assert response.status_code == 200
    runtime = response.json()
    assert runtime == artifact


def test_openapi_declares_response_envelopes_and_error_schemas() -> None:
    artifact_path = Path(__file__).resolve().parents[2] / "docs" / "openapi.json"
    artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
    paths = artifact["paths"]
    expected_responses = {
        "/api/v1/health/live": ("get", ("200",)),
        "/api/v1/health/ready": ("get", ("200", "503")),
        "/api/v1/metadata": ("get", ("200", "503")),
        "/api/v1/filters": ("get", ("200", "503")),
        "/api/v1/rankings/strikers": ("get", ("200", "422", "503")),
        "/api/v1/players/{player_id}": ("get", ("200", "404", "409", "422", "503")),
        "/api/v1/player-seasons/{player_season_id}": ("get", ("200", "404", "503")),
        "/api/v1/comparisons": ("post", ("200", "404", "422", "503")),
        "/api/v1/sources": ("get", ("200", "503")),
        "/api/v1/coverage": ("get", ("200", "503")),
    }

    for path, (method, statuses) in expected_responses.items():
        operation = paths[path][method]
        for status in statuses:
            response = operation["responses"][status]
            schema = response["content"]["application/json"]["schema"]
            assert "$ref" in schema, (path, method, status)
            if status != "200":
                assert schema["$ref"].endswith("/ErrorResponse")

    components = artifact["components"]["schemas"]
    assert {"ApiMeta", "ErrorResponse", "CoverageReport"} <= set(components)
    assert {"data", "meta"} <= set(components["RankingsResponse"]["properties"])
