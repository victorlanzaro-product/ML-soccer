"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { getFilters, getMetadata, getRankings } from "../lib/api";
import type {
  ApiEnvelope,
  FilterOptions,
  MetadataData,
  RankingItem,
} from "../lib/types";
import { rankingProvenance } from "../lib/provenance";
import { DataKindBanner } from "./synthetic-banner";
import { FiltersForm } from "./filters-form";
import { MetadataPanel } from "./metadata-panel";
import { RankingTable } from "./ranking-table";
import { EmptyState, ErrorState, LoadingState } from "./states";

const RANKING_PARAMS = [
  "league_id",
  "season_id",
  "min_age",
  "max_age",
  "min_minutes",
  "role_profile",
  "min_confidence",
  "sort",
  "order",
  "page",
  "page_size",
] as const;

function rankingQuery(searchParams: URLSearchParams): string {
  const query = new URLSearchParams();
  for (const key of RANKING_PARAMS) {
    for (const value of searchParams.getAll(key)) query.append(key, value);
  }
  return query.toString();
}

export function RankingClient() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const query = useMemo(
    () => rankingQuery(new URLSearchParams(searchParams.toString())),
    [searchParams],
  );
  const [filters, setFilters] = useState<FilterOptions | null>(null);
  const [metadata, setMetadata] = useState<MetadataData | null>(null);
  const [ranking, setRanking] = useState<ApiEnvelope<RankingItem[]> | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [filterError, setFilterError] = useState<unknown>(null);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<string[]>([]);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    Promise.allSettled([
      getFilters(controller.signal),
      getMetadata(controller.signal),
    ]).then(([filterResult, metadataResult]) => {
      if (controller.signal.aborted) return;
      if (filterResult.status === "fulfilled") {
        setFilters(filterResult.value.data);
        setFilterError(null);
      } else {
        setFilterError(filterResult.reason);
      }
      if (metadataResult.status === "fulfilled") {
        setMetadata(metadataResult.value.data);
      }
    });
    return () => controller.abort();
  }, [reloadKey]);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    getRankings(query, controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) {
          setRanking(result);
          setSelected((current) =>
            current.filter((id) => result.data.some((item) => item.player_season_id === id)),
          );
        }
      })
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) setError(reason);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [query, reloadKey]);

  const retry = useCallback(() => setReloadKey((value) => value + 1), []);

  function applyFilters(next: URLSearchParams) {
    router.push(next.toString() ? `/?${next.toString()}` : "/");
  }

  function toggleSelected(id: string) {
    setSelected((current) =>
      current.includes(id)
        ? current.filter((item) => item !== id)
        : current.length < 4
          ? [...current, id]
          : current,
    );
  }

  function goToPage(page: number) {
    const next = new URLSearchParams(searchParams.toString());
    next.set("page", String(page));
    router.push(`/?${next.toString()}`);
  }

  const pagination = ranking?.meta.pagination;
  const currentPage = pagination?.page ?? Number(searchParams.get("page") ?? 1);
  const totalPages = pagination
    ? Math.max(1, Math.ceil(pagination.total / pagination.page_size))
    : 1;
  const provenance = ranking
    ? rankingProvenance(ranking, metadata)
    : { dataKind: undefined, status: "unknown" as const };

  return (
    <>
      <section className="hero">
        <div>
          <p className="eyebrow">Scouting explicável · América do Sul</p>
          <h1>Centroavantes além do nome mais óbvio.</h1>
          <p className="hero-copy">
            Filtre evidências de desempenho, custo relativo e confiança. Cada
            posição no ranking pode ser aberta e auditada.
          </p>
        </div>
        <div className="hero-note">
          <strong>Hipótese inicial</strong>
          <span>900 minutos mínimos; pesos e ajustes são versionados pela API.</span>
        </div>
      </section>

      <DataKindBanner dataKind={provenance.dataKind} provenanceStatus={provenance.status} />

      {filterError && !filters ? (
        <div className="inline-warning" role="status">
          Os filtros disponíveis não puderam ser carregados. O ranking ainda pode
          ser consultado com os parâmetros atuais.
        </div>
      ) : null}

      <FiltersForm
        key={`${filters ? "ready" : "pending"}-${searchParams.toString()}`}
        options={filters}
        params={new URLSearchParams(searchParams.toString())}
        onSubmit={applyFilters}
      />

      <section className="section-heading">
        <div>
          <p className="eyebrow">Ranking</p>
          <h2>Oportunidades encontradas</h2>
          <p className="muted">
            {pagination
              ? `${pagination.total} registros elegíveis · página ${pagination.page} de ${totalPages}`
              : "Aguardando contagem da API"}
          </p>
        </div>
        {selected.length > 0 && (
          <div className="selection-bar" role="status">
            <span>{selected.length}/4 selecionados</span>
            {selected.length >= 2 ? (
              <Link className="button primary" href={`/compare?ids=${encodeURIComponent(selected.join(","))}`}>
                Comparar jogadores
              </Link>
            ) : (
              <span className="muted">Selecione mais um</span>
            )}
          </div>
        )}
      </section>

      {loading ? (
        <LoadingState label="Consultando o ranking" />
      ) : error ? (
        <ErrorState error={error} onRetry={retry} />
      ) : ranking && ranking.data.length === 0 ? (
        <EmptyState />
      ) : ranking ? (
        <>
          <RankingTable
            items={ranking.data}
            selected={selected}
            onToggle={toggleSelected}
            showSyntheticTag={provenance.status === "valid" && provenance.dataKind === "synthetic"}
          />
          {pagination && (
            <nav className="pagination" aria-label="Paginação do ranking">
              <button
                className="button secondary"
                type="button"
                disabled={currentPage <= 1}
                onClick={() => goToPage(currentPage - 1)}
              >
                Página anterior
              </button>
              <span aria-live="polite">Página {currentPage} de {totalPages}</span>
              <button
                className="button secondary"
                type="button"
                disabled={currentPage >= totalPages}
                onClick={() => goToPage(currentPage + 1)}
              >
                Próxima página
              </button>
            </nav>
          )}
          <MetadataPanel meta={ranking.meta} metadata={metadata} />
        </>
      ) : null}
    </>
  );
}
