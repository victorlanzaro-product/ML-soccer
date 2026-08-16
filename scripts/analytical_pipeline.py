#!/usr/bin/env python3
"""Materialize the approved synthetic fixture as Parquet and DuckDB.

This is deliberately separate from the published JSON pipeline.  It only reads
the versioned synthetic fixture, writes an analytical sidecar under
``data/processed/analytical`` by default, and never changes the active JSON
publication under ``data/processed/current``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PIPELINE_VERSION = "analytical-v1"
METRICS = (
    "assists",
    "aerial_duels_attempted",
    "aerial_duels_won",
    "hold_ups_attempted",
    "key_passes",
    "offensive_recoveries",
    "penalty_xg",
    "penalty_goals",
    "possessions_lost",
    "pressures",
    "shots",
    "shots_in_box",
    "shots_on_target",
    "successful_hold_ups",
    "touches_in_box",
    "xa",
    "xg",
    "goals",
)
POSITION_CODES = {"CF", "SS", "LW", "RW", "AM", "OTHER", "UNKNOWN"}
TABLES = (
    "sources",
    "competitions",
    "seasons",
    "teams",
    "players",
    "player_seasons",
    "metrics",
)


class AnalyticalPipelineError(ValueError):
    """Raised when the source or an analytical artifact is not safe to publish."""


def stable_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _require_dependencies() -> tuple[Any, Any, Any]:
    try:
        import duckdb
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:  # pragma: no cover - exercised in unprovisioned envs
        raise AnalyticalPipelineError(
            "Parquet/DuckDB pipeline requires duckdb and pyarrow; install backend requirements"
        ) from exc
    return duckdb, pa, pq


def _as_rows(payload: Any, key: str) -> list[dict[str, Any]]:
    rows = payload.get(key)
    if not isinstance(rows, list) or not rows:
        raise AnalyticalPipelineError(f"fixture.{key} must be a non-empty array")
    if not all(isinstance(row, dict) for row in rows):
        raise AnalyticalPipelineError(f"fixture.{key} must contain objects")
    return rows


def _unique(rows: Iterable[dict[str, Any]], key: str, label: str) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for row in rows:
        value = row.get(key)
        if not isinstance(value, str) or not value:
            raise AnalyticalPipelineError(f"{label}.{key} must be a non-empty string")
        if value in result:
            raise AnalyticalPipelineError(f"duplicate {label}.{key}: {value}")
        result[value] = row
    return result


def validate_source(raw_bytes: bytes, payload: dict[str, Any], manifest: dict[str, Any]) -> str:
    """Validate identity, position, season, missingness, and provenance locally."""

    errors: list[str] = []
    if (
        payload.get("data_kind") != "synthetic"
        or payload.get("data_origin") != "synthetic_fixture"
        or payload.get("is_synthetic") is not True
    ):
        errors.append("fixture must be explicitly synthetic")
    if payload.get("source_name") != "radar9_fixture_generator":
        errors.append("fixture source_name is not approved")
    if payload.get("license_basis") != "synthetic_internal_fixture":
        errors.append("fixture license_basis must be synthetic_internal_fixture")
    if manifest.get("data_kind") != "synthetic" or manifest.get("is_synthetic") is not True:
        errors.append("manifest must be explicitly synthetic")
    if manifest.get("license_basis") != "synthetic_internal_fixture":
        errors.append("manifest license_basis must be synthetic_internal_fixture")
    source_hash = sha256_bytes(raw_bytes)
    if manifest.get("content_hash") != source_hash:
        errors.append("fixture hash does not match manifest")
    if manifest.get("hash_algorithm") != "sha256":
        errors.append("manifest hash_algorithm must be sha256")
    if payload.get("schema_version") != manifest.get("schema_version"):
        errors.append("fixture and manifest schema versions differ")

    competitions = _unique(_as_rows(payload, "competitions"), "competition_id", "competitions")
    seasons = _unique(_as_rows(payload, "seasons"), "season_id", "seasons")
    teams = _unique(_as_rows(payload, "teams"), "team_id", "teams")
    players = _unique(_as_rows(payload, "players"), "player_id", "players")
    spell_ids: set[str] = set()
    for index, row in enumerate(_as_rows(payload, "player_seasons")):
        path = f"player_seasons[{index}]"
        spell_id = row.get("player_season_id")
        if not isinstance(spell_id, str) or not spell_id or spell_id in spell_ids:
            errors.append(f"{path}.player_season_id must be unique")
        spell_ids.add(str(spell_id))
        for field, values in (
            ("player_id", players),
            ("team_id", teams),
            ("competition_id", competitions),
            ("season_id", seasons),
        ):
            if row.get(field) not in values:
                errors.append(f"{path}.{field} is not a valid foreign key")
        season = seasons.get(row.get("season_id"))
        if season and season.get("competition_id") != row.get("competition_id"):
            errors.append(f"{path}: season and competition do not agree")
        if (
            row.get("data_kind") != "synthetic"
            or row.get("data_origin") != "synthetic_fixture"
            or row.get("is_synthetic") is not True
        ):
            errors.append(f"{path}: row must be explicitly synthetic")
        if row.get("position_code") not in POSITION_CODES:
            errors.append(f"{path}.position_code is not canonical")
        if not isinstance(row.get("position_evidence"), dict):
            errors.append(f"{path}.position_evidence must be present")
        minutes = row.get("minutes")
        appearances = row.get("appearances")
        starts = row.get("starts")
        if not isinstance(minutes, (int, float)) or minutes < 0:
            errors.append(f"{path}.minutes must be non-negative")
        if isinstance(appearances, (int, float)) and isinstance(starts, (int, float)) and starts > appearances:
            errors.append(f"{path}.starts cannot exceed appearances")
        metrics = row.get("metrics")
        if not isinstance(metrics, dict):
            errors.append(f"{path}.metrics must be an object")
            continue
        for metric_name, value in metrics.items():
            if metric_name not in METRICS:
                errors.append(f"{path}.metrics.{metric_name} is not canonical")
            if value is not None and (not isinstance(value, (int, float)) or value < 0):
                errors.append(f"{path}.metrics.{metric_name} must be non-negative or null")
        goals, penalties = metrics.get("goals"), metrics.get("penalty_goals")
        shots, on_target = metrics.get("shots"), metrics.get("shots_on_target")
        aerial_won, aerial_attempted = metrics.get("aerial_duels_won"), metrics.get("aerial_duels_attempted")
        hold_success, hold_attempted = metrics.get("successful_hold_ups"), metrics.get("hold_ups_attempted")
        if goals is not None and penalties is not None and penalties > goals:
            errors.append(f"{path}: penalty_goals cannot exceed goals")
        if shots is not None and on_target is not None and on_target > shots:
            errors.append(f"{path}: shots_on_target cannot exceed shots")
        if aerial_won is not None and aerial_attempted is not None and aerial_won > aerial_attempted:
            errors.append(f"{path}: aerial_duels_won cannot exceed attempts")
        if hold_success is not None and hold_attempted is not None and hold_success > hold_attempted:
            errors.append(f"{path}: successful_hold_ups cannot exceed attempts")
    if errors:
        raise AnalyticalPipelineError("; ".join(errors))
    return source_hash


def _json_field(value: Any) -> str:
    return stable_json(value if value is not None else {})


def _normalized_tables(payload: dict[str, Any], manifest: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    source_common = {
        "source_snapshot_id": manifest["source_snapshot_id"],
        "source_content_hash": manifest["content_hash"],
        "schema_version": manifest["schema_version"],
        "data_kind": "synthetic",
        "data_origin": "synthetic_fixture",
        "is_synthetic": True,
    }
    sources = [{key: manifest.get(key) for key in (
        "source_snapshot_id", "source_name", "source_url", "retrieved_at", "coverage_start",
        "coverage_end", "license_basis", "data_kind", "data_origin", "content_hash", "schema_version", "notes",
    )} | {"is_synthetic": True}]
    competitions = [
        {key: row.get(key) for key in ("competition_id", "name", "country_code", "tier")}
        | {"provider_ids_json": _json_field(row.get("provider_ids"))} | source_common
        for row in sorted(payload["competitions"], key=lambda item: item["competition_id"])
    ]
    seasons = [
        {key: row.get(key) for key in ("season_id", "competition_id", "label", "start_date", "end_date", "is_complete")}
        | source_common
        for row in sorted(payload["seasons"], key=lambda item: item["season_id"])
    ]
    teams = [
        {key: row.get(key) for key in ("team_id", "name", "country_code")}
        | {"provider_ids_json": _json_field(row.get("provider_ids"))} | source_common
        for row in sorted(payload["teams"], key=lambda item: item["team_id"])
    ]
    players = [
        {key: row.get(key) for key in ("player_id", "display_name", "birth_date", "preferred_foot")}
        | {"nationality_codes_json": _json_field(row.get("nationality_codes")), "provider_ids_json": _json_field(row.get("provider_ids"))}
        | source_common
        for row in sorted(payload["players"], key=lambda item: item["player_id"])
    ]
    player_seasons: list[dict[str, Any]] = []
    metrics: list[dict[str, Any]] = []
    for row in sorted(payload["player_seasons"], key=lambda item: item["player_season_id"]):
        player_seasons.append(
            {key: row.get(key) for key in (
                "player_season_id", "spell_id", "player_id", "team_id", "competition_id", "season_id",
                "aggregation_scope", "position_code", "role_profile", "appearances", "starts", "minutes",
                "available_at", "data_kind", "is_synthetic",
            )}
            | {"position_evidence_json": _json_field(row.get("position_evidence"))}
            | source_common
        )
        for metric_name in METRICS:
            value = row["metrics"].get(metric_name)
            metrics.append(
                {
                    "player_season_id": row["player_season_id"],
                    "metric_name": metric_name,
                    "raw_value": value,
                    "coverage_status": "available" if value is not None else "missing_source",
                    **source_common,
                }
            )
    return {
        "sources": sources,
        "competitions": competitions,
        "seasons": seasons,
        "teams": teams,
        "players": players,
        "player_seasons": player_seasons,
        "metrics": sorted(metrics, key=lambda item: (item["player_season_id"], item["metric_name"])),
    }


def _schemas(pa: Any) -> dict[str, Any]:
    common = [
        pa.field("source_snapshot_id", pa.string(), nullable=False),
        pa.field("source_content_hash", pa.string(), nullable=False),
        pa.field("schema_version", pa.string(), nullable=False),
        pa.field("data_kind", pa.string(), nullable=False),
        pa.field("data_origin", pa.string(), nullable=False),
        pa.field("is_synthetic", pa.bool_(), nullable=False),
    ]
    return {
        "sources": pa.schema([
            pa.field("source_snapshot_id", pa.string(), nullable=False), pa.field("source_name", pa.string(), nullable=False),
            pa.field("source_url", pa.string()), pa.field("retrieved_at", pa.string(), nullable=False),
            pa.field("coverage_start", pa.string()), pa.field("coverage_end", pa.string()),
            pa.field("license_basis", pa.string(), nullable=False), pa.field("data_kind", pa.string(), nullable=False),
            pa.field("content_hash", pa.string(), nullable=False), pa.field("schema_version", pa.string(), nullable=False),
            pa.field("notes", pa.string()), pa.field("data_origin", pa.string(), nullable=False), pa.field("is_synthetic", pa.bool_(), nullable=False),
        ]),
        "competitions": pa.schema([pa.field("competition_id", pa.string(), nullable=False), pa.field("name", pa.string(), nullable=False), pa.field("country_code", pa.string(), nullable=False), pa.field("tier", pa.int64(), nullable=False), pa.field("provider_ids_json", pa.string(), nullable=False), *common]),
        "seasons": pa.schema([pa.field("season_id", pa.string(), nullable=False), pa.field("competition_id", pa.string(), nullable=False), pa.field("label", pa.string(), nullable=False), pa.field("start_date", pa.string(), nullable=False), pa.field("end_date", pa.string(), nullable=False), pa.field("is_complete", pa.bool_(), nullable=False), *common]),
        "teams": pa.schema([pa.field("team_id", pa.string(), nullable=False), pa.field("name", pa.string(), nullable=False), pa.field("country_code", pa.string(), nullable=False), pa.field("provider_ids_json", pa.string(), nullable=False), *common]),
        "players": pa.schema([pa.field("player_id", pa.string(), nullable=False), pa.field("display_name", pa.string(), nullable=False), pa.field("birth_date", pa.string()), pa.field("preferred_foot", pa.string()), pa.field("nationality_codes_json", pa.string(), nullable=False), pa.field("provider_ids_json", pa.string(), nullable=False), *common]),
        "player_seasons": pa.schema([pa.field("player_season_id", pa.string(), nullable=False), pa.field("spell_id", pa.string(), nullable=False), pa.field("player_id", pa.string(), nullable=False), pa.field("team_id", pa.string(), nullable=False), pa.field("competition_id", pa.string(), nullable=False), pa.field("season_id", pa.string(), nullable=False), pa.field("aggregation_scope", pa.string(), nullable=False), pa.field("position_code", pa.string(), nullable=False), pa.field("role_profile", pa.string()), pa.field("appearances", pa.int64(), nullable=False), pa.field("starts", pa.int64(), nullable=False), pa.field("minutes", pa.float64(), nullable=False), pa.field("available_at", pa.string(), nullable=False), pa.field("position_evidence_json", pa.string(), nullable=False), pa.field("data_kind", pa.string(), nullable=False), pa.field("data_origin", pa.string(), nullable=False), pa.field("is_synthetic", pa.bool_(), nullable=False), *common[:3]]),
        "metrics": pa.schema([pa.field("player_season_id", pa.string(), nullable=False), pa.field("metric_name", pa.string(), nullable=False), pa.field("raw_value", pa.float64()), pa.field("coverage_status", pa.string(), nullable=False), *common]),
    }


def _write_parquet(path: Path, rows: list[dict[str, Any]], schema: Any, pq: Any, pa: Any) -> None:
    table = pa.Table.from_pylist(rows, schema=schema)
    pq.write_table(
        table,
        path,
        compression="zstd",
        compression_level=3,
        use_dictionary=False,
        write_statistics=True,
        version="2.6",
        data_page_version="1.0",
    )


def _build_duckdb(db_path: Path, parquet_dir: Path, duckdb: Any) -> None:
    fd, temp_name = tempfile.mkstemp(prefix=f".{db_path.name}.", suffix=".tmp", dir=db_path.parent)
    os.close(fd)
    temp_path = Path(temp_name)
    # DuckDB creates the database file itself; an existing empty mkstemp file
    # is interpreted as a corrupt database rather than a fresh target.
    temp_path.unlink()
    try:
        connection = duckdb.connect(str(temp_path))
        try:
            for table in TABLES:
                connection.execute(
                    f'CREATE TABLE "{table}" AS SELECT * FROM read_parquet(?)',
                    [str(parquet_dir / f"{table}.parquet")],
                )
            connection.execute(
                """CREATE VIEW v_player_seasons AS
                SELECT ps.*, p.display_name, p.birth_date, t.name AS team_name,
                       c.name AS competition_name, c.country_code,
                       s.label AS season_label, s.start_date, s.end_date
                FROM player_seasons ps
                JOIN players p USING (player_id)
                JOIN teams t USING (team_id)
                JOIN competitions c USING (competition_id)
                JOIN seasons s USING (season_id)
                ORDER BY ps.player_season_id"""
            )
            connection.execute(
                """CREATE VIEW v_player_season_metrics AS
                SELECT ps.player_season_id, ps.player_id, ps.team_id, ps.competition_id,
                       ps.season_id, ps.position_code, ps.data_kind, ps.is_synthetic,
                       m.metric_name, m.raw_value, m.coverage_status,
                       m.source_snapshot_id, m.source_content_hash
                FROM player_seasons ps JOIN metrics m USING (player_season_id)
                ORDER BY ps.player_season_id, m.metric_name"""
            )
            connection.execute(
                """CREATE VIEW v_metric_coverage AS
                SELECT ps.competition_id, ps.season_id, m.metric_name,
                       COUNT(*) AS player_season_count,
                       COUNT(m.raw_value) AS available_count,
                       SUM(CASE WHEN m.coverage_status = 'missing_source' THEN 1 ELSE 0 END) AS missing_count
                FROM player_seasons ps JOIN metrics m USING (player_season_id)
                GROUP BY ps.competition_id, ps.season_id, m.metric_name
                ORDER BY ps.competition_id, ps.season_id, m.metric_name"""
            )
            connection.execute("CHECKPOINT")
        finally:
            connection.close()
        os.replace(temp_path, db_path)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def _duckdb_logical_checksum(db_path: Path, duckdb: Any) -> str:
    """Hash schemas and ordered rows, excluding DuckDB's non-stable file metadata."""

    connection = duckdb.connect(str(db_path), read_only=True)
    try:
        snapshot: dict[str, Any] = {}
        for relation in (*TABLES, "v_player_seasons", "v_player_season_metrics", "v_metric_coverage"):
            result = connection.execute(f'SELECT * FROM "{relation}"')
            snapshot[relation] = {
                "columns": [column[0] for column in result.description],
                "rows": [list(row) for row in result.fetchall()],
            }
        return sha256_bytes(stable_json(snapshot).encode("utf-8"))
    finally:
        connection.close()


def materialize(raw_path: Path, manifest_path: Path, output_dir: Path) -> dict[str, Any]:
    """Build deterministic Parquet files and a DuckDB sidecar."""

    duckdb, pa, pq = _require_dependencies()
    raw_bytes = raw_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    source_hash = validate_source(raw_bytes, payload, manifest)
    tables = _normalized_tables(payload, manifest)
    output_dir.mkdir(parents=True, exist_ok=True)
    parquet_dir = output_dir / "parquet"
    parquet_dir.mkdir(parents=True, exist_ok=True)
    schemas = _schemas(pa)
    table_metadata: list[dict[str, Any]] = []
    for table in TABLES:
        path = parquet_dir / f"{table}.parquet"
        _write_parquet(path, tables[table], schemas[table], pq, pa)
        table_metadata.append({"name": table, "path": str(path.relative_to(output_dir)), "rows": len(tables[table]), "sha256": sha256_bytes(path.read_bytes())})
    db_path = output_dir / "radar9.duckdb"
    _build_duckdb(db_path, parquet_dir, duckdb)
    catalog = {
        "pipeline_version": PIPELINE_VERSION,
        "schema_version": manifest["schema_version"],
        "source_snapshot_id": manifest["source_snapshot_id"],
        "source_content_hash": source_hash,
        "data_kind": "synthetic",
        "data_origin": "synthetic_fixture",
        "is_synthetic": True,
        "license_basis": "synthetic_internal_fixture",
        "views": ["v_player_seasons", "v_player_season_metrics", "v_metric_coverage"],
        "tables": table_metadata,
        "duckdb": {"path": db_path.name, "logical_checksum": _duckdb_logical_checksum(db_path, duckdb)},
    }
    (output_dir / "catalog.json").write_text(stable_json(catalog) + "\n", encoding="utf-8")
    return catalog


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=ROOT / "data/raw/synthetic_fixtures.json")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/raw/manifest.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/processed/analytical")
    args = parser.parse_args()
    try:
        catalog = materialize(args.raw, args.manifest, args.output_dir)
    except (AnalyticalPipelineError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"analytical pipeline failed: {exc}", file=sys.stderr)
        return 1
    print(stable_json({"output_dir": str(args.output_dir), "catalog": catalog}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
