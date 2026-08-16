import type {
  ApiEnvelope,
  ComparisonPlayer,
  FilterOptions,
  MetadataData,
  ProfileData,
  RankingItem,
} from "./types";

const DEFAULT_API_URL = "http://localhost:8000/api/v1";

export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL ?? DEFAULT_API_URL
).replace(/\/$/, "");

type ErrorBody = {
  error?: {
    code?: string;
    message?: string;
    details?: Array<{ field?: string; reason?: string }>;
    request_id?: string;
  };
};

export class RadarApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId?: string;
  readonly details: Array<{ field?: string; reason?: string }>;

  constructor(
    message: string,
    options: {
      status?: number;
      code?: string;
      requestId?: string;
      details?: Array<{ field?: string; reason?: string }>;
    } = {},
  ) {
    super(message);
    this.name = "RadarApiError";
    this.status = options.status ?? 0;
    this.code = options.code ?? "NETWORK_ERROR";
    this.requestId = options.requestId;
    this.details = options.details ?? [];
  }
}

async function request<T>(
  path: string,
  init: RequestInit = {},
): Promise<ApiEnvelope<T>> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      cache: "no-store",
      headers: {
        Accept: "application/json",
        ...(init.body ? { "Content-Type": "application/json" } : {}),
        ...init.headers,
      },
    });
  } catch {
    throw new RadarApiError(
      "Não foi possível conectar à API. Confirme se o backend está em execução.",
    );
  }

  const payload = (await response.json().catch(() => null)) as
    | ApiEnvelope<T>
    | ErrorBody
    | null;

  if (!response.ok) {
    const apiError = payload && "error" in payload ? payload.error : undefined;
    throw new RadarApiError(
      apiError?.message ?? `A API respondeu com HTTP ${response.status}.`,
      {
        status: response.status,
        code: apiError?.code ?? "HTTP_ERROR",
        requestId: apiError?.request_id,
        details: apiError?.details,
      },
    );
  }

  if (!payload || !("data" in payload) || !("meta" in payload)) {
    throw new RadarApiError("A API retornou uma resposta fora do contrato.", {
      status: response.status,
      code: "INVALID_RESPONSE",
    });
  }

  return payload;
}

export function getFilters(signal?: AbortSignal) {
  return request<FilterOptions>("/filters", { signal });
}

export function getMetadata(signal?: AbortSignal) {
  return request<MetadataData>("/metadata", { signal });
}

export function getRankings(query: string, signal?: AbortSignal) {
  const suffix = query ? `?${query}` : "";
  return request<RankingItem[]>(`/rankings/strikers${suffix}`, { signal });
}

export function getPlayerSeason(playerSeasonId: string, signal?: AbortSignal) {
  return request<ProfileData>(
    `/player-seasons/${encodeURIComponent(playerSeasonId)}`,
    { signal },
  );
}

export function comparePlayers(
  playerSeasonIds: string[],
  metricNames: string[],
  signal?: AbortSignal,
) {
  return request<ComparisonPlayer[]>("/comparisons", {
    method: "POST",
    signal,
    body: JSON.stringify({
      player_season_ids: playerSeasonIds,
      metric_names: metricNames,
    }),
  });
}
