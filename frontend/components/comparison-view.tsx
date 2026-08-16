"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { comparePlayers } from "../lib/api";
import {
  COMPARISON_METRICS,
  formatNumber,
  formatPercent,
  formatScore,
  limitationText,
  METRIC_LABELS,
  normalizeMetrics,
} from "../lib/format";
import type { ApiEnvelope, ComparisonPlayer, MetricValue } from "../lib/types";
import { comparisonProvenance } from "../lib/provenance";
import { DataKindBanner } from "./synthetic-banner";
import { ErrorState, LoadingState } from "./states";

function metricMap(player: ComparisonPlayer): Map<string, MetricValue> {
  return new Map(normalizeMetrics(player.metrics).map((metric) => [metric.metric_name, metric]));
}

export function ComparisonView() {
  const searchParams = useSearchParams();
  const ids = useMemo(
    () =>
      Array.from(
        new Set(
          (searchParams.get("ids") ?? "")
            .split(",")
            .map((item) => item.trim())
            .filter(Boolean),
        ),
      ).slice(0, 4),
    [searchParams],
  );
  const [result, setResult] = useState<ApiEnvelope<ComparisonPlayer[]> | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    if (ids.length < 2) return;
    const controller = new AbortController();
    setError(null);
    setResult(null);
    comparePlayers(ids, COMPARISON_METRICS, controller.signal)
      .then((response) => {
        if (!controller.signal.aborted) setResult(response);
      })
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) setError(reason);
      });
    return () => controller.abort();
  }, [ids, reloadKey]);

  if (ids.length < 2) {
    return (
      <section className="state-panel empty">
        <p className="eyebrow">Comparação</p>
        <h1>Selecione de dois a quatro jogadores.</h1>
        <p>Use as caixas de seleção no ranking para formar um grupo comparável.</p>
        <Link className="button primary" href="/">Escolher no ranking</Link>
      </section>
    );
  }
  if (error) return <ErrorState error={error} onRetry={() => setReloadKey((value) => value + 1)} />;
  if (!result) return <LoadingState label="Comparando os jogadores" />;

  const warnings = result.meta.comparison?.warnings ?? [];
  const comparable = result.meta.comparison?.scores_comparable;
  const provenance = comparisonProvenance(result);

  return (
    <>
      <Link className="back-link" href="/">← Voltar ao ranking</Link>
      <DataKindBanner dataKind={provenance.dataKind} provenanceStatus={provenance.status} />
      <header className="section-heading comparison-heading">
        <div>
          <p className="eyebrow">Leitura lado a lado</p>
          <h1>Comparação de centroavantes</h1>
          <p className="muted">
            Percentis mantêm o grupo de referência original; não são recalculados
            apenas entre os selecionados.
          </p>
        </div>
        <Link className="button secondary" href="/">Alterar seleção</Link>
      </header>

      {comparable === false && (
        <div className="inline-warning" role="alert">
          Os scores não são diretamente comparáveis porque os perfis de features diferem.
          As métricas e seus grupos de referência continuam visíveis.
        </div>
      )}

      <section className="compare-cards" aria-label="Resumo dos jogadores">
        {result.data.map((player) => (
          <article className="compare-card" key={player.player_season_id}>
            <p className="eyebrow">{player.league?.name ?? "Liga indisponível"} · {player.season?.label ?? "Temporada indisponível"}</p>
            <h2><Link href={`/players/${encodeURIComponent(player.player_season_id)}`}>{player.player.display_name}</Link></h2>
            <p>{player.team?.name ?? "Clube indisponível"}</p>
            <dl>
              <div><dt>Oportunidade</dt><dd>{formatScore(player.ranking?.opportunity_score)}</dd></div>
              <div><dt>Desempenho</dt><dd>{formatScore(player.ranking?.performance_score)}</dd></div>
              <div><dt>Confiança</dt><dd>{formatPercent(player.ranking?.sample_confidence)}</dd></div>
            </dl>
          </article>
        ))}
      </section>

      <section className="panel" aria-labelledby="comparison-metrics-title">
        <div className="panel-heading">
          <div><p className="eyebrow">Métricas</p><h2 id="comparison-metrics-title">Valores ajustados e percentis</h2></div>
          <span className="muted">Indisponível ≠ zero</span>
        </div>
        <div className="table-wrap" tabIndex={0} aria-label="Tabela de métricas comparadas">
          <table className="comparison-table">
            <thead>
              <tr>
                <th scope="col">Métrica</th>
                {result.data.map((player) => <th scope="col" key={player.player_season_id}>{player.player.display_name}</th>)}
              </tr>
            </thead>
            <tbody>
              {COMPARISON_METRICS.map((metricName) => (
                <tr key={metricName}>
                  <th scope="row">{METRIC_LABELS[metricName] ?? metricName}</th>
                  {result.data.map((player) => {
                    const metric = metricMap(player).get(metricName);
                    const value = metric?.adjusted_value ?? metric?.per90_value;
                    return (
                      <td key={player.player_season_id}>
                        <strong>{formatNumber(value, 2)}</strong>
                        <span className="cell-secondary">
                          {metric?.percentile == null ? "Percentil indisponível" : `P${formatNumber(metric.percentile, 0)}`}
                        </span>
                        <span
                          className="mini-bar"
                          role={metric?.percentile == null ? "img" : "meter"}
                          aria-label={`Percentil de ${METRIC_LABELS[metricName] ?? metricName} de ${player.player.display_name}${metric?.percentile == null ? ": indisponível" : ""}`}
                          aria-valuemin={metric?.percentile == null ? undefined : 0}
                          aria-valuemax={metric?.percentile == null ? undefined : 100}
                          aria-valuenow={metric?.percentile == null ? undefined : metric.percentile}
                          aria-valuetext={metric?.percentile == null ? undefined : `${metric.percentile} de 100`}
                        >
                          <span style={{ width: `${Math.max(0, Math.min(100, metric?.percentile ?? 0))}%` }} />
                        </span>
                        <span className="cell-secondary">Grupo: {metric?.reference_group_id ?? "indisponível"}</span>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel warning-panel" aria-labelledby="comparison-warnings-title">
        <p className="eyebrow">Comparabilidade</p>
        <h2 id="comparison-warnings-title">Avisos e cobertura</h2>
        {warnings.length ? (
          <ul className="warning-list">{warnings.map((warning, index) => <li key={index}>{limitationText(warning)}</li>)}</ul>
        ) : (
          <p className="muted">A API não publicou avisos adicionais para esta seleção.</p>
        )}
      </section>
    </>
  );
}
