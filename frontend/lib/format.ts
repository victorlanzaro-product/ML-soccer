import type { Limitation, MetricValue } from "./types";

export const ROLE_LABELS: Record<string, string> = {
  box_finisher: "Finalizador de área",
  target_forward: "Referência física",
  link_forward: "Atacante associativo",
  pressing_forward: "Atacante de pressão",
  mobile_forward: "Atacante móvel",
  unclassified: "Não classificado",
};

export const DIMENSION_LABELS: Record<string, string> = {
  finishing: "Finalização",
  box_presence: "Presença na área",
  creation: "Criação",
  physical_play: "Jogo físico",
  off_ball: "Jogo sem bola",
};

export const METRIC_LABELS: Record<string, string> = {
  goals: "Gols",
  penalty_goals: "Gols de pênalti",
  non_penalty_goals: "Gols sem pênalti",
  assists: "Assistências",
  xg: "xG",
  non_penalty_xg: "xG sem pênalti",
  xa: "xA",
  shots: "Finalizações",
  shots_on_target: "Finalizações no alvo",
  shot_conversion: "Conversão de finalizações",
  shots_in_box: "Finalizações na área",
  touches_in_box: "Toques na área",
  key_passes: "Passes para finalização",
  aerial_duels_won: "Duelos aéreos ganhos",
  aerial_duel_win_rate: "Taxa de duelos aéreos ganhos",
  possessions_lost: "Perdas de posse",
  pressures: "Pressões",
  offensive_recoveries: "Recuperações ofensivas",
};

export const COMPARISON_METRICS = [
  "non_penalty_goals",
  "non_penalty_xg",
  "shots",
  "shots_on_target",
  "touches_in_box",
  "key_passes",
  "aerial_duels_won",
  "pressures",
  "offensive_recoveries",
];

export function formatScore(value: number | null | undefined): string {
  return value == null ? "Indisponível" : value.toFixed(1);
}

export function formatNumber(
  value: number | null | undefined,
  maximumFractionDigits = 1,
): string {
  return value == null
    ? "Indisponível"
    : new Intl.NumberFormat("pt-BR", { maximumFractionDigits }).format(value);
}

export function formatPercent(value: number | null | undefined): string {
  return value == null
    ? "Indisponível"
    : new Intl.NumberFormat("pt-BR", {
        style: "percent",
        maximumFractionDigits: 0,
      }).format(value);
}

export function formatDate(value: string | undefined): string {
  if (!value) return "Não informada";
  const date = new Date(value);
  return Number.isNaN(date.valueOf())
    ? value
    : new Intl.DateTimeFormat("pt-BR", {
        dateStyle: "medium",
        timeStyle: "short",
      }).format(date);
}

export function limitationText(item: string | Limitation): string {
  if (typeof item === "string") return item;
  return item.message ?? item.code ?? "Limitação não detalhada";
}

export function normalizeMetrics(
  metrics: MetricValue[] | Record<string, Omit<MetricValue, "metric_name">>,
): MetricValue[] {
  if (Array.isArray(metrics)) return metrics;
  return Object.entries(metrics ?? {}).map(([metric_name, value]) => ({
    metric_name,
    ...value,
  }));
}

export function accessibilityText(
  accessibility: { label: string; value: string | number | null } | null,
): string {
  if (!accessibility) return "Indisponível";
  const value = accessibility.value == null ? "sem valor" : accessibility.value;
  return `${accessibility.label}: ${value}`;
}
