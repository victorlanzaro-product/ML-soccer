"use client";

import Link from "next/link";
import type { FormEvent } from "react";
import { ROLE_LABELS } from "../lib/format";
import type { FilterOptions } from "../lib/types";

export function FiltersForm({
  options,
  params,
  onSubmit,
  disabled,
}: {
  options: FilterOptions | null;
  params: URLSearchParams;
  onSubmit: (params: URLSearchParams) => void;
  disabled?: boolean;
}) {
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const next = new URLSearchParams();
    for (const [key, value] of data.entries()) {
      if (typeof value === "string" && value.trim()) next.set(key, value);
    }
    next.set("page", "1");
    onSubmit(next);
  }

  const league = params.get("league_id") ?? "";
  const seasons = options?.seasons.filter(
    (season) => !league || season.league_id === league,
  );

  return (
    <form className="filter-panel" onSubmit={submit} aria-label="Filtros do ranking">
      <div className="filter-grid">
        <label>
          Liga
          <select name="league_id" defaultValue={league} disabled={disabled}>
            <option value="">Todas as ligas</option>
            {options?.leagues.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Temporada
          <select
            name="season_id"
            defaultValue={params.get("season_id") ?? ""}
            disabled={disabled}
          >
            <option value="">Todas as temporadas</option>
            {seasons?.map((item) => (
              <option key={item.id} value={item.id}>
                {item.label}{item.is_complete ? "" : " (incompleta)"}
              </option>
            ))}
          </select>
        </label>
        <label>
          Idade mínima
          <input
            name="min_age"
            type="number"
            min="0"
            max="60"
            inputMode="numeric"
            defaultValue={params.get("min_age") ?? ""}
            placeholder={String(options?.age_range.min ?? 17)}
            disabled={disabled}
          />
        </label>
        <label>
          Idade máxima
          <input
            name="max_age"
            type="number"
            min="0"
            max="60"
            inputMode="numeric"
            defaultValue={params.get("max_age") ?? ""}
            placeholder={String(options?.age_range.max ?? 40)}
            disabled={disabled}
          />
        </label>
        <label>
          Minutos mínimos
          <input
            name="min_minutes"
            type="number"
            min="0"
            step="90"
            inputMode="numeric"
            defaultValue={
              params.get("min_minutes") ?? options?.minutes_range.default_min ?? 900
            }
            disabled={disabled}
          />
        </label>
        <label>
          Perfil
          <select
            name="role_profile"
            defaultValue={params.get("role_profile") ?? ""}
            disabled={disabled}
          >
            <option value="">Todos os perfis</option>
            {options?.role_profiles.map((role) => (
              <option key={role} value={role}>
                {ROLE_LABELS[role] ?? role}
              </option>
            ))}
          </select>
        </label>
        <label>
          Confiança mínima
          <select
            name="min_confidence"
            defaultValue={params.get("min_confidence") ?? ""}
            disabled={disabled}
          >
            <option value="">Qualquer confiança</option>
            <option value="0.5">50%</option>
            <option value="0.7">70%</option>
            <option value="0.85">85%</option>
          </select>
        </label>
        <label>
          Ordenar por
          <select
            name="sort"
            defaultValue={params.get("sort") ?? "opportunity_score"}
            disabled={disabled}
          >
            <option value="opportunity_score">Oportunidade</option>
            <option value="performance_score">Desempenho</option>
            <option value="age">Idade</option>
            <option value="minutes">Minutos</option>
            <option value="cost_relative_score">Custo relativo</option>
          </select>
        </label>
      </div>
      <input type="hidden" name="order" value="desc" />
      <input type="hidden" name="page_size" value="25" />
      <div className="filter-actions">
        <button className="button primary" type="submit" disabled={disabled}>
          Aplicar filtros
        </button>
        <Link className="button ghost" href="/">
          Limpar
        </Link>
      </div>
    </form>
  );
}

