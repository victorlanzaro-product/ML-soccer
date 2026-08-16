export type DataKind = "synthetic" | "real";

export type ApiMeta = {
  request_id?: string;
  ranking_version?: string;
  data_kind?: DataKind;
  generated_at?: string;
  pagination?: {
    page: number;
    page_size: number;
    total: number;
  };
  coverage?: CoverageItem[];
  limitations?: Array<string | Limitation>;
  comparison?: {
    scores_comparable: boolean;
    warnings: Array<string | Limitation>;
  };
  [key: string]: unknown;
};

export type ApiEnvelope<T> = {
  data: T;
  meta: ApiMeta;
};

export type Limitation = {
  code?: string;
  message?: string;
  [key: string]: unknown;
};

export type CoverageItem = {
  competition_id?: string;
  season_id?: string;
  metric_name?: string;
  coverage_ratio?: number | null;
  eligible_player_count?: number;
  available_player_count?: number;
  quality_status?: string;
  limitations?: Array<string | Limitation>;
  [key: string]: unknown;
};

export type LeagueOption = {
  id: string;
  name: string;
  country_code: string;
};

export type SeasonOption = {
  id: string;
  label: string;
  league_id: string;
  is_complete: boolean;
};

export type FilterOptions = {
  leagues: LeagueOption[];
  seasons: SeasonOption[];
  age_range: { min: number; max: number };
  minutes_range: { min: number; max: number; default_min: number };
  role_profiles: string[];
};

export type Accessibility = {
  type: "market_value" | "estimated_cost" | "accessibility_proxy" | string;
  label: string;
  value: string | number | null;
  confidence: number | null;
  currency?: string | null;
  observed_at?: string | null;
};

export type ExplanationFactor = {
  code: string;
  direction: "positive" | "negative" | "neutral" | string;
  contribution: number | null;
  message?: string | null;
};

export type RankingItem = {
  player_season_id: string;
  player: { player_id: string; display_name: string };
  team: { team_id: string | null; name: string } | null;
  league: { competition_id: string; name: string; country_code: string };
  season: { season_id: string; label: string };
  age: number | null;
  minutes: number;
  role_profile: string | null;
  opportunity_score: number | null;
  performance_score: number | null;
  sample_confidence: number;
  feature_profile_id: string;
  score_config_version: string;
  accessibility: Accessibility | null;
  top_factors: ExplanationFactor[];
  data_kind: DataKind;
  quality_flags: string[];
};

export type MetricValue = {
  metric_name: string;
  raw_value: number | null;
  per90_value: number | null;
  adjusted_value: number | null;
  percentile: number | null;
  unit: string;
  coverage_status: "available" | "missing_source" | "not_applicable" | "rejected_quality" | string;
  reference_group_id: string | null;
};

export type DimensionKey =
  | "finishing"
  | "box_presence"
  | "creation"
  | "physical_play"
  | "off_ball";

export type ProfileData = {
  player_season_id: string;
  player: { player_id: string; display_name: string; [key: string]: unknown };
  team: { team_id?: string | null; name: string; [key: string]: unknown } | null;
  league: { competition_id: string; name: string; country_code?: string; [key: string]: unknown };
  season: { season_id: string; label: string; [key: string]: unknown };
  age?: number | null;
  age_at_season_end?: number | null;
  minutes: number;
  appearances?: number | null;
  starts?: number | null;
  role_profile?: string | null;
  position_code?: string;
  position_evidence?: Record<string, unknown> | null;
  ranking: {
    performance_score: number | null;
    opportunity_score: number | null;
    sample_confidence: number;
    feature_profile_id: string;
    score_config_version: string;
    ranking_version?: string;
    dimension_scores: Partial<Record<DimensionKey, number | null>>;
    dimension_weights?: Partial<Record<DimensionKey, number | null>>;
    opportunity_components?: Record<string, number | null>;
    explanation_factors?: ExplanationFactor[];
    accessibility?: Accessibility | null;
    [key: string]: unknown;
  };
  metrics: MetricValue[] | Record<string, Omit<MetricValue, "metric_name">>;
  explanation_factors?: ExplanationFactor[];
  top_factors?: ExplanationFactor[];
  accessibility?: Accessibility | null;
  provenance?: Record<string, unknown> | Array<Record<string, unknown>>;
  limitations?: Array<string | Limitation>;
  coverage?: CoverageItem[];
  data_kind: DataKind;
  quality_flags?: string[];
};

export type ComparisonPlayer = {
  player_season_id: string;
  player: { player_id?: string; display_name: string };
  team?: { name: string } | null;
  league?: { name: string };
  season?: { label: string };
  ranking?: {
    feature_profile_id?: string;
    opportunity_score?: number | null;
    performance_score?: number | null;
    sample_confidence?: number | null;
    [key: string]: unknown;
  };
  metrics: MetricValue[] | Record<string, Omit<MetricValue, "metric_name">>;
  data_kind?: DataKind;
};

export type MetadataData = {
  dataset_version?: string;
  ranking_version?: string;
  generated_at?: string;
  updated_at?: string;
  data_kind?: DataKind;
  sources?: Array<Record<string, unknown>>;
  coverage?: CoverageItem[];
  limitations?: Array<string | Limitation>;
  [key: string]: unknown;
};
