"""FastAPI application for the Radar do 9 MVP."""

from __future__ import annotations

import math
from copy import deepcopy
from typing import Annotated, Any, Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import Settings
from .repository import DatasetRepository, DatasetUnavailable
from .schemas import (
    ComparisonRequest,
    ComparisonResponse,
    CoverageResponse,
    ErrorResponse,
    FiltersResponse,
    LiveResponse,
    MetadataResponse,
    ProfileResponse,
    RankingsResponse,
    ReadyResponse,
    SourcesResponse,
)

SortField = Literal[
    "opportunity_score", "performance_score", "age", "minutes", "cost_relative_score"
]
SortOrder = Literal["asc", "desc"]
RoleProfile = Literal[
    "box_finisher",
    "target_forward",
    "link_forward",
    "pressing_forward",
    "mobile_forward",
    "unclassified",
]

_ERROR_RESPONSES = {
    404: {"model": ErrorResponse, "description": "Resource not found"},
    409: {"model": ErrorResponse, "description": "Request conflicts with active data"},
    422: {"model": ErrorResponse, "description": "Request validation failed"},
    500: {"model": ErrorResponse, "description": "Unexpected internal error"},
    503: {"model": ErrorResponse, "description": "Dataset is unavailable"},
}


def _error_responses(*statuses: int) -> dict[int, dict[str, Any]]:
    return {status: _ERROR_RESPONSES[status] for status in statuses}


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", str(uuid4()))


def _error(
    request: Request,
    status: int,
    code: str,
    message: str,
    details: list[dict[str, Any]] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details or [],
                "request_id": _request_id(request),
            }
        },
    )


def _meta(
    request: Request,
    data: dict[str, Any],
    *,
    coverage: list[dict[str, Any]] | None = None,
    limitations: list[str] | None = None,
) -> dict[str, Any]:
    metadata = data["metadata"]
    return {
        "request_id": _request_id(request),
        "ranking_version": metadata["ranking_version"],
        "data_kind": metadata["data_kind"],
        "generated_at": metadata["generated_at"],
        "coverage": deepcopy(coverage if coverage is not None else data.get("coverage", [])),
        "limitations": list(limitations if limitations is not None else metadata.get("limitations", [])),
    }


def _collection(
    request: Request,
    data: dict[str, Any],
    rows: list[dict[str, Any]],
    **meta_extra: Any,
) -> dict[str, Any]:
    meta = _meta(request, data)
    meta.update(meta_extra)
    return {"data": rows, "meta": meta}


def _require_data(request: Request) -> dict[str, Any]:
    try:
        return request.app.state.repository.snapshot()
    except DatasetUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


def _ranking_item(
    data: dict[str, Any],
    indexes: dict[str, dict[str, dict[str, Any]]],
    ranking: dict[str, Any],
) -> dict[str, Any] | None:
    ps_id = str(ranking.get("player_season_id"))
    ps = indexes["player_seasons"].get(ps_id)
    if ps is None:
        return None
    player = indexes["players"].get(str(ps.get("player_id")))
    competition = indexes["competitions"].get(str(ps.get("competition_id")))
    season = indexes["seasons"].get(str(ps.get("season_id")))
    team = indexes["teams"].get(str(ps.get("team_id")))
    return {
        "player_season_id": ps_id,
        "player": deepcopy(player),
        "team": deepcopy(team),
        "league": deepcopy(competition),
        "season": deepcopy(season),
        "age": ps.get("age_at_season_end"),
        "minutes": ps.get("minutes"),
        "role_profile": ps.get("role_profile"),
        "opportunity_score": ranking.get("opportunity_score"),
        "performance_score": ranking.get("performance_score"),
        "sample_confidence": ranking.get("sample_confidence"),
        "cost_relative_score": ranking.get("cost_relative_score"),
        "feature_profile_id": ranking.get("feature_profile_id"),
        "score_config_version": ranking.get("score_config_version"),
        "accessibility": deepcopy(ranking.get("accessibility")),
        "top_factors": deepcopy(ranking.get("explanation_factors", []))[:3],
        "data_kind": ranking["data_kind"],
        "quality_flags": list(ps.get("quality_flags", [])),
    }


def _none_last_sort(rows: list[dict[str, Any]], field: str, order: str) -> None:
    populated = [row for row in rows if row.get(field) is not None]
    missing = [row for row in rows if row.get(field) is None]
    if field == "opportunity_score":
        # Stable passes preserve the contract's mixed tie-break directions.
        populated.sort(
            key=lambda row: str((row.get("player") or {}).get("player_id", ""))
        )
        populated.sort(key=lambda row: float(row.get("minutes") or 0), reverse=True)
        populated.sort(
            key=lambda row: float(row.get("sample_confidence") or 0), reverse=True
        )
        populated.sort(
            key=lambda row: float(row["opportunity_score"]), reverse=order == "desc"
        )
    else:
        populated.sort(key=lambda row: str(row.get("player_season_id")))
        populated.sort(key=lambda row: row[field], reverse=order == "desc")
    rows[:] = populated + missing


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    default_min_minutes = settings.default_min_minutes
    api = FastAPI(
        title="Radar do 9 API",
        version="0.1.0",
        description="API de apoio ao scouting; resultados são sinais para investigação humana.",
    )
    api.state.repository = DatasetRepository(settings.data_path)
    api.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-Request-ID"],
    )

    @api.middleware("http")
    async def request_context(request: Request, call_next: Any) -> Any:
        supplied = request.headers.get("X-Request-ID")
        request.state.request_id = supplied[:128] if supplied else str(uuid4())
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    @api.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            {
                "field": ".".join(str(part) for part in item.get("loc", [])[1:]),
                "reason": item.get("type", "invalid"),
            }
            for item in exc.errors()
        ]
        code = (
            "INVALID_COMPARISON"
            if request.url.path.endswith("/comparisons")
            else "INVALID_FILTER"
        )
        return _error(request, 422, code, "Request validation failed", details)

    @api.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        if exc.status_code == 503:
            return _error(request, 503, "DATASET_UNAVAILABLE", "Dataset is unavailable")
        if exc.status_code == 404:
            return _error(request, 404, "PLAYER_NOT_FOUND", "Player was not found")
        return _error(request, exc.status_code, "REQUEST_ERROR", str(exc.detail))

    @api.get("/api/v1/health/live", response_model=LiveResponse, tags=["health"])
    def live() -> dict[str, str]:
        return {"status": "ok", "service": "radar9-api", "version": api.version}

    @api.get(
        "/api/v1/health/ready",
        response_model=ReadyResponse,
        responses=_error_responses(503),
        tags=["health"],
    )
    def ready(request: Request) -> Any:
        is_ready, _ = request.app.state.repository.readiness()
        if not is_ready:
            return _error(request, 503, "DATASET_UNAVAILABLE", "Dataset is unavailable")
        data = request.app.state.repository.snapshot()
        metadata = data["metadata"]
        return {
            "status": "ready",
            "dataset_version": metadata["dataset_version"],
            "ranking_version": metadata["ranking_version"],
            "data_kind": metadata["data_kind"],
        }

    @api.get(
        "/api/v1/metadata",
        response_model=MetadataResponse,
        responses=_error_responses(500, 503),
        tags=["metadata"],
    )
    def metadata(request: Request) -> dict[str, Any]:
        data = _require_data(request)
        value = deepcopy(data["metadata"])
        value["sources"] = deepcopy(data.get("sources", []))
        value["coverage"] = deepcopy(data.get("coverage", []))
        return {"data": value, "meta": _meta(request, data)}

    @api.get(
        "/api/v1/filters",
        response_model=FiltersResponse,
        responses=_error_responses(500, 503),
        tags=["metadata"],
    )
    def filters(request: Request) -> dict[str, Any]:
        data = _require_data(request)
        player_seasons = data.get("player_seasons", [])
        ages = [row.get("age_at_season_end") for row in player_seasons]
        ages = [age for age in ages if isinstance(age, (int, float))]
        minutes = [row.get("minutes") for row in player_seasons]
        minutes = [value for value in minutes if isinstance(value, (int, float))]
        payload = {
            "leagues": [
                {
                    "id": row.get("competition_id"),
                    "name": row.get("name"),
                    "country_code": row.get("country_code"),
                }
                for row in data.get("competitions", [])
            ],
            "seasons": [
                {
                    "id": row.get("season_id"),
                    "label": row.get("label"),
                    "league_id": row.get("competition_id"),
                    "is_complete": row.get("is_complete"),
                }
                for row in data.get("seasons", [])
            ],
            "age_range": {"min": min(ages) if ages else None, "max": max(ages) if ages else None},
            "minutes_range": {
                "min": min(minutes) if minutes else None,
                "max": max(minutes) if minutes else None,
                "default_min": data.get("metadata", {}).get("default_min_minutes", default_min_minutes),
            },
            "role_profiles": sorted(
                {
                    row["role_profile"]
                    for row in player_seasons
                    if row.get("role_profile") is not None
                }
            ),
        }
        return {"data": payload, "meta": _meta(request, data)}

    @api.get(
        "/api/v1/rankings/strikers",
        response_model=RankingsResponse,
        responses=_error_responses(422, 500, 503),
        tags=["rankings"],
    )
    def rankings(
        request: Request,
        league_id: Annotated[list[str] | None, Query()] = None,
        season_id: Annotated[list[str] | None, Query()] = None,
        min_age: Annotated[float | None, Query(ge=0, le=60)] = None,
        max_age: Annotated[float | None, Query(ge=0, le=60)] = None,
        min_minutes: Annotated[float, Query(ge=0)] = default_min_minutes,
        role_profile: Annotated[list[RoleProfile] | None, Query()] = None,
        min_confidence: Annotated[float | None, Query(ge=0, le=1)] = None,
        sort: SortField = "opportunity_score",
        order: SortOrder = "desc",
        page: Annotated[int, Query(ge=1)] = 1,
        page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    ) -> Any:
        if min_age is not None and max_age is not None and min_age > max_age:
            return _error(
                request,
                422,
                "INVALID_FILTER",
                "Request validation failed",
                [{"field": "min_age", "reason": "must_not_exceed_max_age"}],
            )
        data = _require_data(request)
        if league_id and season_id:
            season_leagues = {
                str(row.get("season_id")): str(row.get("competition_id"))
                for row in data.get("seasons", [])
            }
            mismatches = [
                selected
                for selected in season_id
                if season_leagues.get(selected) not in league_id
            ]
            if mismatches:
                return _error(
                    request,
                    422,
                    "INVALID_FILTER",
                    "Selected season does not belong to the selected league",
                    [{"field": "season_id", "reason": "league_mismatch"}],
                )
        repo: DatasetRepository = request.app.state.repository
        idx = repo.indexes(data)
        rows: list[dict[str, Any]] = []
        for ranking in data.get("rankings", []):
            ps = idx["player_seasons"].get(str(ranking.get("player_season_id")))
            if not ps or ps.get("eligible_striker") is not True:
                continue
            if float(ps.get("minutes") or 0) < min_minutes:
                continue
            if league_id and ps.get("competition_id") not in league_id:
                continue
            if season_id and ps.get("season_id") not in season_id:
                continue
            age = ps.get("age_at_season_end")
            if min_age is not None and (age is None or float(age) < min_age):
                continue
            if max_age is not None and (age is None or float(age) > max_age):
                continue
            if role_profile and ps.get("role_profile") not in role_profile:
                continue
            confidence = ranking.get("sample_confidence")
            if min_confidence is not None and (
                confidence is None or float(confidence) < min_confidence
            ):
                continue
            item = _ranking_item(data, idx, ranking)
            if item is not None:
                rows.append(item)
        _none_last_sort(rows, sort, order)
        total = len(rows)
        start = (page - 1) * page_size
        selected = rows[start : start + page_size]
        for offset, row in enumerate(selected, start=start + 1):
            row["rank"] = offset
        pages = math.ceil(total / page_size) if total else 0
        return _collection(
            request,
            data,
            selected,
            pagination={"page": page, "page_size": page_size, "total": total, "pages": pages},
        )

    @api.get(
        "/api/v1/player-seasons/{player_season_id}",
        response_model=ProfileResponse,
        responses=_error_responses(404, 422, 500, 503),
        tags=["players"],
    )
    def player_season(request: Request, player_season_id: str) -> Any:
        data = _require_data(request)
        profile = request.app.state.repository.build_profile(data, player_season_id)
        if profile is None:
            return _error(request, 404, "PLAYER_NOT_FOUND", "Player season was not found")
        return {"data": profile, "meta": _meta(request, data, coverage=profile["coverage"], limitations=profile["limitations"])}

    @api.get(
        "/api/v1/players/{player_id}",
        response_model=ProfileResponse,
        responses=_error_responses(404, 409, 422, 500, 503),
        tags=["players"],
    )
    def player(
        request: Request,
        player_id: str,
        season_id: Annotated[str, Query(min_length=1)],
        team_id: str | None = None,
    ) -> Any:
        data = _require_data(request)
        candidates = [
            row
            for row in data.get("player_seasons", [])
            if row.get("player_id") == player_id
            and row.get("season_id") == season_id
            and (team_id is None or row.get("team_id") == team_id)
        ]
        if not candidates:
            return _error(request, 404, "PLAYER_NOT_FOUND", "Player was not found")
        if team_id is None and len(candidates) > 1:
            totals = [row for row in candidates if row.get("aggregation_scope") == "season_total"]
            if len(totals) == 1:
                candidates = totals
            else:
                return _error(
                    request,
                    409,
                    "AMBIGUOUS_PLAYER_SEASON",
                    "Multiple team spells match this player and season",
                    [
                        {
                            "player_season_id": row.get("player_season_id"),
                            "team_id": row.get("team_id"),
                        }
                        for row in candidates
                    ],
                )
        profile = request.app.state.repository.build_profile(
            data, str(candidates[0]["player_season_id"])
        )
        return {"data": profile, "meta": _meta(request, data, coverage=profile["coverage"], limitations=profile["limitations"])}

    @api.post(
        "/api/v1/comparisons",
        response_model=ComparisonResponse,
        responses=_error_responses(404, 422, 500, 503),
        tags=["players"],
    )
    def comparisons(request: Request, comparison: ComparisonRequest) -> Any:
        data = _require_data(request)
        metric_rows = request.app.state.repository.indexes(data)["metrics"].values()
        available_metrics = {
            metric_name
            for row in metric_rows
            for metric_name in (row.get("values") or {}).keys()
        }
        unknown_metrics = sorted(set(comparison.metric_names) - available_metrics)
        if unknown_metrics:
            return _error(
                request,
                422,
                "INVALID_COMPARISON",
                "Comparison contains unknown metric names",
                [
                    {"field": "metric_names", "reason": f"unknown_metric:{name}"}
                    for name in unknown_metrics
                ],
            )
        profiles = []
        for player_season_id in comparison.player_season_ids:
            profile = request.app.state.repository.build_profile(data, player_season_id)
            if profile is None:
                return _error(
                    request,
                    404,
                    "PLAYER_NOT_FOUND",
                    f"Player season {player_season_id} was not found",
                )
            metrics = profile.get("metrics", {})
            if comparison.metric_names:
                metrics = {name: deepcopy(metrics.get(name)) for name in comparison.metric_names}
            profiles.append(
                {
                    "player_season_id": player_season_id,
                    "player": profile.get("player"),
                    "team": profile.get("team"),
                    "league": profile.get("league"),
                    "season": profile.get("season"),
                    "metrics": metrics,
                    "ranking": profile.get("ranking"),
                    "data_kind": profile["data_kind"],
                }
            )
        profile_ids = {
            (profile.get("ranking") or {}).get("feature_profile_id") for profile in profiles
        }
        warnings = []
        scores_comparable = len(profile_ids) == 1 and None not in profile_ids
        if not scores_comparable:
            warnings.append("Scores use different or unavailable feature profiles")
        return _collection(
            request,
            data,
            profiles,
            comparison={"scores_comparable": scores_comparable, "warnings": warnings},
        )

    @api.get(
        "/api/v1/sources",
        response_model=SourcesResponse,
        responses=_error_responses(500, 503),
        tags=["metadata"],
    )
    def sources(request: Request) -> dict[str, Any]:
        data = _require_data(request)
        rows = deepcopy(data.get("sources", []))
        return _collection(request, data, rows)

    @api.get(
        "/api/v1/coverage",
        response_model=CoverageResponse,
        responses=_error_responses(422, 500, 503),
        tags=["metadata"],
    )
    def coverage(
        request: Request,
        league_id: str | None = None,
        season_id: str | None = None,
        metric_name: str | None = None,
    ) -> dict[str, Any]:
        data = _require_data(request)
        rows = [
            deepcopy(row)
            for row in data.get("coverage", [])
            if (league_id is None or row.get("competition_id") == league_id)
            and (season_id is None or row.get("season_id") == season_id)
            and (metric_name is None or row.get("metric_name") == metric_name)
        ]
        return _collection(request, data, rows)

    return api


app = create_app()
