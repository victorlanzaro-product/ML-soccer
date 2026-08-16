"""Public request and response schemas for the versioned HTTP API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ApiModel(BaseModel):
    """Declare public fields while preserving approved additive fields."""

    model_config = ConfigDict(extra="allow")


class CoverageReport(ApiModel):
    dataset_version: str
    competition_id: str
    season_id: str
    metric_name: str
    eligible_player_count: int
    available_player_count: int
    coverage_ratio: float
    last_observation_at: str | None = None
    quality_status: str
    limitations: list[str] = Field(default_factory=list)


class Pagination(ApiModel):
    page: int
    page_size: int
    total: int
    pages: int | None = None


class ComparisonMeta(ApiModel):
    scores_comparable: bool
    warnings: list[str] = Field(default_factory=list)


class ApiMeta(ApiModel):
    request_id: str
    ranking_version: str
    data_kind: Literal["synthetic"]
    generated_at: str
    coverage: list[CoverageReport] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    pagination: Pagination | None = None
    comparison: ComparisonMeta | None = None


class ApiErrorDetail(ApiModel):
    field: str | None = None
    reason: str


class ApiError(ApiModel):
    code: str
    message: str
    details: list[ApiErrorDetail] = Field(default_factory=list)
    request_id: str


class ErrorResponse(BaseModel):
    error: ApiError


class LiveResponse(ApiModel):
    status: Literal["ok"]
    service: str
    version: str


class ReadyResponse(ApiModel):
    status: Literal["ready"]
    dataset_version: str
    ranking_version: str
    data_kind: Literal["synthetic"]


class LeagueRef(ApiModel):
    competition_id: str | None = None
    name: str | None = None
    country_code: str | None = None


class SeasonRef(ApiModel):
    season_id: str | None = None
    label: str | None = None


class TeamRef(ApiModel):
    team_id: str | None = None
    name: str | None = None


class PlayerRef(ApiModel):
    player_id: str | None = None
    display_name: str | None = None


class MetricValue(ApiModel):
    metric_name: str | None = None
    raw_value: float | None = None
    per90_value: float | None = None
    adjusted_value: float | None = None
    percentile: float | None = None
    unit: str | None = None
    coverage_status: str | None = None
    reference_group_id: str | None = None


class RankingRecord(ApiModel):
    player_season_id: str
    ranking_version: str | None = None
    feature_profile_id: str | None = None
    score_config_version: str | None = None
    reference_group_id: str | None = None
    dimension_scores: dict[str, float | None] = Field(default_factory=dict)
    dimension_weights: dict[str, float] = Field(default_factory=dict)
    performance_score: float | None = None
    age_potential_score: float | None = None
    consistency_score: float | None = None
    sample_confidence: float | None = None
    confidence_score: float | None = None
    cost_relative_score: float | None = None
    opportunity_score: float | None = None
    explanation_factors: list[dict[str, object]] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class RankingItem(ApiModel):
    player_season_id: str
    player: PlayerRef | None = None
    team: TeamRef | None = None
    league: LeagueRef | None = None
    season: SeasonRef | None = None
    age: float | None = None
    minutes: float | None = None
    role_profile: str | None = None
    opportunity_score: float | None = None
    performance_score: float | None = None
    sample_confidence: float | None = None
    cost_relative_score: float | None = None
    feature_profile_id: str | None = None
    score_config_version: str | None = None
    accessibility: dict[str, object] | None = None
    top_factors: list[dict[str, object]] = Field(default_factory=list)
    data_kind: Literal["synthetic"]
    quality_flags: list[str] = Field(default_factory=list)
    rank: int | None = None


class ProfileData(ApiModel):
    player_season_id: str
    player: PlayerRef | None = None
    team: TeamRef | None = None
    league: LeagueRef | None = None
    season: SeasonRef | None = None
    metrics: dict[str, MetricValue | None] = Field(default_factory=dict)
    ranking: RankingRecord | None = None
    data_kind: Literal["synthetic"]
    provenance: dict[str, object] | None = None
    coverage: list[CoverageReport] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class MetadataData(ApiModel):
    dataset_version: str
    ranking_version: str
    generated_at: str
    data_kind: Literal["synthetic"]
    data_origin: str
    is_synthetic: bool
    limitations: list[str] = Field(default_factory=list)
    metric_definitions: dict[str, object] = Field(default_factory=dict)
    dimension_weights: dict[str, float] = Field(default_factory=dict)
    sources: list[dict[str, object]] = Field(default_factory=list)
    coverage: list[CoverageReport] = Field(default_factory=list)


class FilterRange(ApiModel):
    min: float | None = None
    max: float | None = None


class MinutesRange(FilterRange):
    default_min: float


class FiltersData(ApiModel):
    leagues: list[LeagueRef] = Field(default_factory=list)
    seasons: list[SeasonRef] = Field(default_factory=list)
    age_range: FilterRange
    minutes_range: MinutesRange
    role_profiles: list[str] = Field(default_factory=list)


class ComparisonItem(ApiModel):
    player_season_id: str
    player: PlayerRef | None = None
    team: TeamRef | None = None
    league: LeagueRef | None = None
    season: SeasonRef | None = None
    metrics: dict[str, MetricValue | None] = Field(default_factory=dict)
    ranking: RankingRecord | None = None
    data_kind: Literal["synthetic"]


class SourceSnapshot(ApiModel):
    source_snapshot_id: str
    source_name: str
    source_url: str | None = None
    retrieved_at: str
    coverage_start: str | None = None
    coverage_end: str | None = None
    license_basis: str
    data_kind: Literal["synthetic"]
    content_hash: str
    schema_version: str
    notes: str | None = None


class MetadataResponse(ApiModel):
    data: MetadataData
    meta: ApiMeta


class FiltersResponse(ApiModel):
    data: FiltersData
    meta: ApiMeta


class RankingsResponse(ApiModel):
    data: list[RankingItem]
    meta: ApiMeta


class ProfileResponse(ApiModel):
    data: ProfileData
    meta: ApiMeta


class ComparisonResponse(ApiModel):
    data: list[ComparisonItem]
    meta: ApiMeta


class SourcesResponse(ApiModel):
    data: list[SourceSnapshot]
    meta: ApiMeta


class CoverageResponse(ApiModel):
    data: list[CoverageReport]
    meta: ApiMeta


class ComparisonRequest(BaseModel):
    player_season_ids: list[str] = Field(min_length=2, max_length=4)
    metric_names: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("player_season_ids")
    @classmethod
    def ids_must_be_distinct(cls, values: list[str]) -> list[str]:
        if len(set(values)) != len(values):
            raise ValueError("player_season_ids must be distinct")
        return values

    @field_validator("metric_names")
    @classmethod
    def metric_names_must_be_distinct(cls, values: list[str]) -> list[str]:
        if len(set(values)) != len(values):
            raise ValueError("metric_names must be distinct")
        return values
