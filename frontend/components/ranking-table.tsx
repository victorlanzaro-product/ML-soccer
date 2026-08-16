"use client";

import Link from "next/link";
import { accessibilityText, formatNumber, formatPercent, formatScore, ROLE_LABELS } from "../lib/format";
import type { RankingItem } from "../lib/types";

export function RankingTable({
  items,
  selected,
  onToggle,
  showSyntheticTag,
}: {
  items: RankingItem[];
  selected: string[];
  onToggle: (id: string) => void;
  showSyntheticTag: boolean;
}) {
  return (
    <div className="table-wrap" tabIndex={0} aria-label="Tabela de ranking">
      <table>
        <caption className="sr-only">
          Ranking de centroavantes elegíveis ordenado conforme os filtros
        </caption>
        <thead>
          <tr>
            <th scope="col">Comparar</th>
            <th scope="col">Centroavante</th>
            <th scope="col">Contexto</th>
            <th scope="col">Amostra</th>
            <th scope="col">Desempenho</th>
            <th scope="col">Oportunidade</th>
            <th scope="col">Confiança</th>
            <th scope="col">Acessibilidade</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => {
            const checked = selected.includes(item.player_season_id);
            return (
              <tr key={item.player_season_id}>
                <td>
                  <label className="check-label">
                    <input
                      type="checkbox"
                      checked={checked}
                      disabled={!checked && selected.length >= 4}
                      onChange={() => onToggle(item.player_season_id)}
                    />
                    <span className="sr-only">
                      Selecionar {item.player.display_name} para comparação
                    </span>
                  </label>
                </td>
                <th scope="row">
                  <Link className="player-link" href={`/players/${encodeURIComponent(item.player_season_id)}`}>
                    {item.player.display_name}
                  </Link>
                  <span className="cell-secondary">
                    {item.age == null ? "Idade indisponível" : `${item.age} anos`} · {ROLE_LABELS[item.role_profile ?? ""] ?? item.role_profile ?? "Perfil indisponível"}
                  </span>
                  {showSyntheticTag && item.data_kind === "synthetic" && <span className="tag synthetic">Sintético</span>}
                </th>
                <td>
                  {item.team?.name ?? "Clube indisponível"}
                  <span className="cell-secondary">{item.league.name} · {item.season.label}</span>
                </td>
                <td>{formatNumber(item.minutes, 0)} min</td>
                <td className="number-cell">{formatScore(item.performance_score)}</td>
                <td className="number-cell strong">{formatScore(item.opportunity_score)}</td>
                <td>
                  {formatPercent(item.sample_confidence)}
                  <span className="cell-secondary">confiança da amostra</span>
                </td>
                <td>
                  {accessibilityText(item.accessibility)}
                  {item.accessibility?.confidence != null && (
                    <span className="cell-secondary">
                      confiança {formatPercent(item.accessibility.confidence)}
                    </span>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
