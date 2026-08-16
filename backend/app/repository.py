"""Read-only repository over a versioned canonical JSON snapshot."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from threading import RLock
from typing import Any, Iterable


class DatasetUnavailable(RuntimeError):
    """The published dataset cannot be served safely."""


class DatasetRepository:
    """Loads a snapshot lazily and reloads it when its mtime changes.

    The JSON top-level keys are metadata, competitions, seasons, teams, players,
    player_seasons, metrics, rankings, sources and coverage. Collection values are
    arrays. This mirrors the entities in docs/data-contract.md without inventing
    defaults for missing performance data.
    """

    _COLLECTIONS = (
        "competitions",
        "seasons",
        "teams",
        "players",
        "player_seasons",
        "metrics",
        "rankings",
        "sources",
        "coverage",
    )
    _PROVENANCE_FIELDS = ("data_kind", "data_origin", "is_synthetic")
    _REQUIRED_RECORD_PROVENANCE = {
        "player_seasons": _PROVENANCE_FIELDS,
        "rankings": _PROVENANCE_FIELDS,
        "sources": _PROVENANCE_FIELDS,
    }

    def __init__(self, path: Path):
        self.path = path
        self._lock = RLock()
        self._mtime_ns: int | None = None
        self._data: dict[str, Any] | None = None
        self._error: str | None = None

    def _load_if_needed(self) -> None:
        with self._lock:
            try:
                stat = self.path.stat()
            except OSError:
                self._data = None
                self._mtime_ns = None
                self._error = "dataset file is not available"
                return
            if self._data is not None and self._mtime_ns == stat.st_mtime_ns:
                return
            try:
                parsed = json.loads(self.path.read_text(encoding="utf-8"))
                self._validate(parsed)
            except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError):
                self._data = None
                self._mtime_ns = stat.st_mtime_ns
                self._error = "dataset file is invalid"
                return
            self._data = parsed
            self._mtime_ns = stat.st_mtime_ns
            self._error = None

    @classmethod
    def _validate(cls, data: Any) -> None:
        if not isinstance(data, dict):
            raise ValueError("dataset root must be an object")
        metadata = data.get("metadata")
        if not isinstance(metadata, dict):
            raise ValueError("metadata is required")
        for key in ("dataset_version", "ranking_version", "generated_at"):
            if not metadata.get(key):
                raise ValueError(f"metadata.{key} is required")
        cls._validate_provenance(data)
        for name in cls._COLLECTIONS:
            if not isinstance(data.get(name, []), list):
                raise ValueError(f"{name} must be an array")

    @classmethod
    def _validate_provenance(cls, data: dict[str, Any]) -> None:
        metadata = data["metadata"]
        missing = [field for field in cls._PROVENANCE_FIELDS if field not in metadata]
        if missing:
            raise ValueError(f"metadata provenance is incomplete: {', '.join(missing)}")
        data_kind = metadata["data_kind"]
        data_origin = metadata["data_origin"]
        is_synthetic = metadata["is_synthetic"]
        if data_kind not in {"synthetic", "real"}:
            raise ValueError("metadata.data_kind is invalid")
        if not isinstance(data_origin, str) or not data_origin.strip():
            raise ValueError("metadata.data_origin is required")
        if not isinstance(is_synthetic, bool):
            raise ValueError("metadata.is_synthetic must be boolean")
        if (data_kind == "synthetic") != is_synthetic:
            raise ValueError("metadata provenance fields are inconsistent")
        # The authorized MVP path is synthetic-only. Reject ambiguity and real data.
        if data_kind != "synthetic":
            raise ValueError("only explicitly synthetic datasets are accepted")

        sources = data.get("sources", [])
        source_ids: set[str] = set()
        for index, source in enumerate(sources):
            source_snapshot_id = source.get("source_snapshot_id")
            if not isinstance(source_snapshot_id, str) or not source_snapshot_id:
                raise ValueError(f"sources[{index}].source_snapshot_id is required")
            if source_snapshot_id in source_ids:
                raise ValueError(f"duplicate sources[{index}].source_snapshot_id")
            source_ids.add(source_snapshot_id)

        for collection, required_fields in cls._REQUIRED_RECORD_PROVENANCE.items():
            for index, row in enumerate(data.get(collection, [])):
                if not isinstance(row, dict):
                    raise ValueError(f"{collection}[{index}] must be an object")
                missing = [field for field in required_fields if field not in row]
                if missing:
                    raise ValueError(
                        f"{collection}[{index}] provenance is incomplete: {', '.join(missing)}"
                    )
                if collection in {"player_seasons", "rankings"}:
                    source_snapshot_id = row.get("source_snapshot_id")
                    if not isinstance(source_snapshot_id, str) or not source_snapshot_id:
                        raise ValueError(
                            f"{collection}[{index}].source_snapshot_id is required"
                        )
                    if source_snapshot_id not in source_ids:
                        raise ValueError(
                            f"{collection}[{index}].source_snapshot_id is unknown"
                        )

        # Any provenance marker anywhere in the publication must agree with the
        # validated metadata. This catches mixed or divergent records without
        # rewriting legacy optional fields that are absent from the fixture.
        for collection in cls._COLLECTIONS:
            for index, row in enumerate(data.get(collection, [])):
                if not isinstance(row, dict):
                    raise ValueError(f"{collection}[{index}] must be an object")
                for field in cls._PROVENANCE_FIELDS:
                    if field not in row:
                        continue
                    value = row[field]
                    if value is None:
                        raise ValueError(f"{collection}[{index}].{field} is missing")
                    if value != metadata[field]:
                        raise ValueError(
                            f"{collection}[{index}].{field} diverges from metadata"
                        )

    def snapshot(self) -> dict[str, Any]:
        self._load_if_needed()
        if self._data is None:
            raise DatasetUnavailable(self._error or "dataset is unavailable")
        return self._data

    def readiness(self) -> tuple[bool, str | None]:
        self._load_if_needed()
        return self._data is not None, self._error

    @staticmethod
    def _index(rows: Iterable[dict[str, Any]], key: str) -> dict[str, dict[str, Any]]:
        return {str(row[key]): row for row in rows if row.get(key) is not None}

    def indexes(self, data: dict[str, Any]) -> dict[str, dict[str, dict[str, Any]]]:
        metric_rows = data.get("metrics", [])
        # The canonical publication materializes metrics beside each
        # player-season. Keep compatibility with the earlier top-level shape.
        if not metric_rows:
            metric_rows = [
                {
                    "player_season_id": row.get("player_season_id"),
                    "values": row.get("metric_values", {}),
                }
                for row in data.get("player_seasons", [])
            ]
        return {
            "competitions": self._index(data.get("competitions", []), "competition_id"),
            "seasons": self._index(data.get("seasons", []), "season_id"),
            "teams": self._index(data.get("teams", []), "team_id"),
            "players": self._index(data.get("players", []), "player_id"),
            "player_seasons": self._index(
                data.get("player_seasons", []), "player_season_id"
            ),
            "metrics": self._index(metric_rows, "player_season_id"),
            "rankings": self._index(data.get("rankings", []), "player_season_id"),
        }

    def build_profile(
        self, data: dict[str, Any], player_season_id: str
    ) -> dict[str, Any] | None:
        idx = self.indexes(data)
        ps = idx["player_seasons"].get(player_season_id)
        if ps is None:
            return None
        result = deepcopy(ps)
        player = idx["players"].get(str(ps.get("player_id")))
        team = idx["teams"].get(str(ps.get("team_id")))
        competition = idx["competitions"].get(str(ps.get("competition_id")))
        season = idx["seasons"].get(str(ps.get("season_id")))
        ranking = idx["rankings"].get(player_season_id)
        metric_row = idx["metrics"].get(player_season_id)
        result.update(
            {
                "player": deepcopy(player) if player else None,
                "team": deepcopy(team) if team else None,
                "league": deepcopy(competition) if competition else None,
                "season": deepcopy(season) if season else None,
                "metrics": deepcopy((metric_row or {}).get("values", metric_row or {})),
                "ranking": deepcopy(ranking),
                "provenance": self._provenance(data, ps.get("source_snapshot_id")),
                "coverage": self._coverage_for(
                    data, ps.get("competition_id"), ps.get("season_id")
                ),
                "limitations": list((ranking or {}).get("limitations", [])),
            }
        )
        return result

    @staticmethod
    def _provenance(data: dict[str, Any], snapshot_id: Any) -> dict[str, Any] | None:
        for source in data.get("sources", []):
            if source.get("source_snapshot_id") == snapshot_id:
                return deepcopy(source)
        return None

    @staticmethod
    def _coverage_for(
        data: dict[str, Any], competition_id: Any, season_id: Any
    ) -> list[dict[str, Any]]:
        return [
            deepcopy(row)
            for row in data.get("coverage", [])
            if row.get("competition_id") == competition_id
            and row.get("season_id") == season_id
        ]
