from __future__ import annotations

import hashlib
import json
from pathlib import Path

import duckdb
import pytest

from scripts.analytical_pipeline import AnalyticalPipelineError, materialize


ROOT = Path(__file__).resolve().parents[2]
RAW_PATH = ROOT / "data/raw/synthetic_fixtures.json"
MANIFEST_PATH = ROOT / "data/raw/manifest.json"


def _query(db_path: Path, sql: str) -> list[tuple]:
    connection = duckdb.connect(str(db_path), read_only=True)
    try:
        return connection.execute(sql).fetchall()
    finally:
        connection.close()


def _hashes(output_dir: Path) -> dict[str, str]:
    return {
        str(path.relative_to(output_dir)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(output_dir.rglob("*"))
        if path.is_file() and path.name != "radar9.duckdb"
    }


def test_fixture_to_parquet_duckdb_preserves_identity_position_season_and_provenance(tmp_path: Path) -> None:
    catalog = materialize(RAW_PATH, MANIFEST_PATH, tmp_path)
    assert catalog["data_kind"] == "synthetic"
    assert catalog["data_origin"] == "synthetic_fixture"
    assert catalog["is_synthetic"] is True
    assert catalog["license_basis"] == "synthetic_internal_fixture"
    assert {item["name"] for item in catalog["tables"]} == {
        "sources", "competitions", "seasons", "teams", "players", "player_seasons", "metrics"
    }

    db_path = tmp_path / "radar9.duckdb"
    assert _query(db_path, "SELECT COUNT(*) FROM v_player_seasons")[0][0] == 46
    assert _query(db_path, "SELECT COUNT(DISTINCT player_id) FROM v_player_seasons")[0][0] == 15
    assert _query(db_path, "SELECT COUNT(*) FROM player_seasons WHERE data_kind <> 'synthetic' OR NOT is_synthetic")[0][0] == 0
    assert _query(db_path, "SELECT COUNT(*) FROM player_seasons WHERE data_origin <> 'synthetic_fixture'")[0][0] == 0
    assert _query(db_path, "SELECT COUNT(*) FROM v_player_seasons WHERE player_id IS NULL OR team_id IS NULL OR competition_id IS NULL OR season_id IS NULL")[0][0] == 0
    assert _query(db_path, "SELECT COUNT(*) FROM v_player_seasons WHERE position_code = 'LW'")[0][0] == 9
    assert _query(db_path, "SELECT COUNT(DISTINCT season_id) FROM v_player_seasons")[0][0] == 9
    assert _query(db_path, "SELECT COUNT(*) FROM v_player_seasons WHERE EXTRACT(YEAR FROM CAST(available_at AS TIMESTAMP)) < CAST(RIGHT(season_id, 4) AS INTEGER)")[0][0] == 0
    assert _query(db_path, "SELECT COUNT(*) FROM metrics WHERE metric_name = 'xg' AND coverage_status = 'missing_source'")[0][0] == 5
    assert _query(db_path, "SELECT COUNT(*) FROM v_player_season_metrics WHERE season_id = 'uy-primera-2023' AND metric_name = 'xg' AND raw_value IS NULL")[0][0] == 5
    assert _query(db_path, "SELECT COUNT(*) FROM v_metric_coverage WHERE missing_count > 0")[0][0] > 0


def test_analytical_missing_metrics_remain_null_and_never_zero(tmp_path: Path) -> None:
    materialize(RAW_PATH, MANIFEST_PATH, tmp_path)
    db_path = tmp_path / "radar9.duckdb"
    missing = _query(
        db_path,
        """SELECT raw_value FROM metrics
           WHERE coverage_status = 'missing_source'""",
    )
    assert missing
    assert all(value is None for (value,) in missing)
    assert _query(
        db_path,
        """SELECT COUNT(*) FROM metrics
           WHERE coverage_status = 'missing_source' AND raw_value = 0""",
    )[0][0] == 0


def test_pipeline_is_idempotent_and_does_not_replace_active_json(tmp_path: Path) -> None:
    active = ROOT / "data/processed/current/dataset.json"
    active_hash = hashlib.sha256(active.read_bytes()).hexdigest()
    first = materialize(RAW_PATH, MANIFEST_PATH, tmp_path)
    first_hashes = _hashes(tmp_path)
    second = materialize(RAW_PATH, MANIFEST_PATH, tmp_path)
    assert first == second
    assert first_hashes == _hashes(tmp_path)
    assert first["duckdb"]["logical_checksum"] == second["duckdb"]["logical_checksum"]
    assert _query(tmp_path / "radar9.duckdb", "SELECT COUNT(*) FROM v_player_season_metrics")[0][0] == 828
    assert hashlib.sha256(active.read_bytes()).hexdigest() == active_hash


def test_non_synthetic_mutation_is_rejected(tmp_path: Path) -> None:
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    raw["player_seasons"][0]["data_kind"] = "real"
    mutated = tmp_path / "mutated.json"
    mutated.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(AnalyticalPipelineError, match="synthetic"):
        materialize(mutated, MANIFEST_PATH, tmp_path / "out")
