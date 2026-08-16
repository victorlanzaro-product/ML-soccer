"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { getPlayerSeason } from "../lib/api";
import {
  accessibilityText,
  DIMENSION_LABELS,
  formatNumber,
  formatPercent,
  formatScore,
  limitationText,
  METRIC_LABELS,
  normalizeMetrics,
  ROLE_LABELS,
} from "../lib/format";
import type { ApiEnvelope, DimensionKey, ProfileData } from "../lib/types";
import { profileProvenance } from "../lib/provenance";
import { DataKindBanner } from "./synthetic-banner";
import { DimensionRadar } from "./dimension-radar";
import { ScoreBar } from "./score-bar";
import { ErrorState, LoadingState } from "./states";

const DIMENSIONS: DimensionKey[] = [
  "finishing",
  "box_presence",
  "creation",
  "physical_play",
  "off_ball",
];

const COMPONENT_LABELS: Record<string, string> = {
  performance: "Desempenho ajustado",
  performance_score: "Desempenho ajustado",
  age_potential: "Idade e potencial",
  age_potential_score: "Idade e potencial",
  consistency: "Consistência",
  consistency_score: "Consistência",
  confidence: "Confiança da amostra",
  sample_confidence: "Confiança da amostra",
  cost_relative: "Custo ou proxy relativo",
  cost_relative_score: "Custo ou proxy relativo",
};

function provenanceRows(
  provenance: ProfileData["provenance"],
): Array<[string, string]> {
  if (!provenance) return [];
  if (Array.isArray(provenance)) {
    return provenance.flatMap((item, index) =>
      Object.entries(item).map<[string, string]>(([key, value]) => [
        `${index + 1}. ${key}`,
        typeof value === "object" ? JSON.stringify(value) : String(value ?? "Indisponível"),
      ]),
    );
  }
  return Object.entries(provenance).map<[string, string]>(([key, value]) => [
    key,
    typeof value === "object" ? JSON.stringify(value) : String(value ?? "Indisponível"),
  ]);
}

export function ProfileView({ playerSeasonId }: { playerSeasonId: string }) {
  const [profile, setProfile] = useState<ApiEnvelope<ProfileData> | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setError(null);
    getPlayerSeason(playerSeasonId, controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) setProfile(result);
      })
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) setError(reason);
      });
    return () => controller.abort();
  }, [playerSeasonId, reloadKey]);

  if (error) return <ErrorState error={error} onRetry={() => setReloadKey((value) => value + 1)} />;
  if (!profile) return <LoadingState label="Carregando o perfil" />;

  const { data, meta } = profile;
  const provenance = profileProvenance(profile);
  const ranking = data.ranking;
  const metrics = normalizeMetrics(data.metrics);
  const factors = ranking.explanation_factors ?? data.explanation_factors ?? data.top_factors ?? [];
  const accessibility = ranking.accessibility ?? data.accessibility ?? null;
  const limitations = [...(data.limitations ?? []), ...(meta.limitations ?? [])];
  const age = data.age_at_season_end ?? data.age;

  return (
    <>
      <Link className="back-link" href="/">← Voltar ao ranking</Link>
      <DataKindBanner dataKind={provenance.dataKind} provenanceStatus={provenance.status} />

      <header className="profile-header">
        <div>
          <p className="eyebrow">Perfil individual · {data.season.label}</p>
          <h1>{data.player.display_name}</h1>
          <p className="profile-context">
            {data.team?.name ?? "Clube indisponível"} · {data.league.name}
          </p>
          <div className="tag-row">
            <span className="tag">{ROLE_LABELS[data.role_profile ?? ""] ?? data.role_profile ?? "Perfil indisponível"}</span>
            <span className="tag">{data.position_code ?? "Posição indisponível"}</span>
            <span className="tag">{age == null ? "Idade indisponível" : `${age} anos`}</span>
          </div>
        </div>
        <dl className="headline-scores">
          <div>
            <dt>Oportunidade</dt>
            <dd>{formatScore(ranking.opportunity_score)}</dd>
          </div>
          <div>
            <dt>Desempenho</dt>
            <dd>{formatScore(ranking.performance_score)}</dd>
          </div>
          <div>
            <dt>Confiança</dt>
            <dd>{formatPercent(ranking.sample_confidence)}</dd>
          </div>
        </dl>
      </header>

      <section className="sample-strip" aria-label="Amostra do jogador">
        <div><span>Minutos</span><strong>{formatNumber(data.minutes, 0)}</strong></div>
        <div><span>Jogos</span><strong>{formatNumber(data.appearances, 0)}</strong></div>
        <div><span>Titularidades</span><strong>{formatNumber(data.starts, 0)}</strong></div>
        <div><span>Acessibilidade</span><strong>{accessibilityText(accessibility)}</strong></div>
      </section>

      <div className="profile-grid">
        <section className="panel" aria-labelledby="dimensions-title">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Desempenho</p>
              <h2 id="dimensions-title">Cinco dimensões</h2>
            </div>
            <span className="muted">Escala 0–100</span>
          </div>
          <div className="dimension-layout">
            <DimensionRadar scores={ranking.dimension_scores} />
            <div className="score-list">
              {DIMENSIONS.map((dimension) => (
                <ScoreBar
                  key={dimension}
                  label={DIMENSION_LABELS[dimension]}
                  value={ranking.dimension_scores[dimension]}
                  weight={ranking.dimension_weights?.[dimension]}
                />
              ))}
            </div>
          </div>
        </section>

        <section className="panel" aria-labelledby="opportunity-title">
          <p className="eyebrow">Explicabilidade</p>
          <h2 id="opportunity-title">Decomposição da oportunidade</h2>
          <div className="score-list component-list">
            {Object.entries(ranking.opportunity_components ?? {}).length ? (
              Object.entries(ranking.opportunity_components ?? {}).map(([key, value]) => (
                <ScoreBar key={key} label={COMPONENT_LABELS[key] ?? key} value={value} />
              ))
            ) : (
              <p className="muted">Componentes não detalhados pela API.</p>
            )}
          </div>
          <h3>Por que aparece no ranking</h3>
          {factors.length ? (
            <ul className="factor-list">
              {factors.map((factor, index) => (
                <li key={`${factor.code}-${index}`} data-direction={factor.direction}>
                  <strong>{factor.message ?? factor.code}</strong>
                  <span>
                    {factor.contribution == null
                      ? "Contribuição indisponível"
                      : `${factor.contribution > 0 ? "+" : ""}${factor.contribution.toFixed(1)} pontos`}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted">A API não publicou fatores explicativos.</p>
          )}
        </section>
      </div>

      <section className="panel" aria-labelledby="metrics-title">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">Detalhamento</p>
            <h2 id="metrics-title">Métricas e percentis</h2>
          </div>
          <p className="muted">Ausência nunca é exibida como zero.</p>
        </div>
        <div className="table-wrap" tabIndex={0} aria-label="Tabela de métricas do jogador">
          <table>
            <thead><tr><th scope="col">Métrica</th><th scope="col">Total</th><th scope="col">Por 90</th><th scope="col">Ajustado</th><th scope="col">Percentil</th><th scope="col">Cobertura</th><th scope="col">Grupo de referência</th></tr></thead>
            <tbody>
              {metrics.map((metric) => (
                <tr key={metric.metric_name}>
                  <th scope="row">{METRIC_LABELS[metric.metric_name] ?? metric.metric_name}</th>
                  <td>{formatNumber(metric.raw_value, 2)}</td>
                  <td>{formatNumber(metric.per90_value, 2)}</td>
                  <td>{formatNumber(metric.adjusted_value, 2)}</td>
                  <td>{metric.percentile == null ? "Indisponível" : `P${formatNumber(metric.percentile, 0)}`}</td>
                  <td><span className={`coverage-status ${metric.coverage_status}`}>{metric.coverage_status}</span></td>
                  <td>{metric.reference_group_id ?? "Indisponível"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <div className="profile-grid provenance-grid">
        <section className="panel" aria-labelledby="provenance-title">
          <p className="eyebrow">Auditoria</p>
          <h2 id="provenance-title">Origem e versões</h2>
          <dl className="detail-list">
            <div><dt>Ranking</dt><dd>{meta.ranking_version ?? ranking.ranking_version ?? "Não informado"}</dd></div>
            <div><dt>Configuração</dt><dd>{ranking.score_config_version}</dd></div>
            <div><dt>Perfil de features</dt><dd>{ranking.feature_profile_id}</dd></div>
            {provenanceRows(data.provenance).map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value}</dd></div>)}
          </dl>
        </section>
        <section className="panel warning-panel" aria-labelledby="limitations-title">
          <p className="eyebrow">Leitura responsável</p>
          <h2 id="limitations-title">Confiança e limitações</h2>
          <p>Confiança da amostra: <strong>{formatPercent(ranking.sample_confidence)}</strong>.</p>
          {limitations.length ? (
            <ul className="warning-list">{limitations.map((item, index) => <li key={index}>{limitationText(item)}</li>)}</ul>
          ) : <p className="muted">Nenhuma limitação detalhada pela API.</p>}
          {data.quality_flags?.length ? <><h3>Sinais de qualidade</h3><ul>{data.quality_flags.map((flag) => <li key={flag}>{flag}</li>)}</ul></> : null}
        </section>
      </div>
    </>
  );
}
