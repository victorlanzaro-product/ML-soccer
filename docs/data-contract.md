# Contrato de dados canônico

Versão: `0.1.0` (inicial)  
Convenções: nomes `snake_case`; timestamps ISO 8601 UTC; UUID como string; scores `0..100`; confiança `0..1`. Campos marcados `nullable` preservam ausência — `null` nunca equivale a zero.

## 1. Princípios

- Unidade principal: uma pessoa em uma equipe, competição e temporada (`PlayerSeason`). Transferências geram registros por equipe; agregados multi-clube devem ser explicitamente `team_id = null` e `aggregation_scope = season_total`.
- Cada registro deriva de um `source_snapshot_id` e de uma transformação versionada.
- Dados sintéticos usam `data_kind = synthetic`; dados de produção usam `real` somente após aprovação de base legal/licença.
- Métricas de contagem guardam valor bruto quando disponível; por-90 é derivado e não substitui o bruto.
- Toda definição específica do fornecedor fica no mapeamento do adaptador e no manifesto.

## 2. Entidades de referência

### `Competition`

| Campo | Tipo | Nulo | Regra |
|---|---|---:|---|
| `competition_id` | string | não | ID interno estável |
| `name` | string | não | nome exibível |
| `country_code` | string | não | ISO 3166-1 alpha-2: AR, CO, UY |
| `tier` | integer | não | MVP aceita `1` |
| `provider_ids` | object | não | `{provider: external_id}`, pode ser `{}` em fixture |

### `Season`

| Campo | Tipo | Nulo | Regra |
|---|---|---:|---|
| `season_id` | string | não | ID interno, não inferir apenas do nome |
| `competition_id` | string | não | FK Competition |
| `label` | string | não | rótulo original/canônico |
| `start_date` | date | não | inclusive |
| `end_date` | date | não | inclusive |
| `is_complete` | boolean | não | verdadeiro apenas após regra documentada |

### `Team`

| Campo | Tipo | Nulo | Regra |
|---|---|---:|---|
| `team_id` | string | não | ID interno estável |
| `name` | string | não | nome na temporada/snapshot |
| `country_code` | string | não | ISO 3166-1 alpha-2 |
| `provider_ids` | object | não | IDs externos, possivelmente vazio |

### `Player`

| Campo | Tipo | Nulo | Regra |
|---|---|---:|---|
| `player_id` | string | não | ID interno estável |
| `display_name` | string | não | nome exibível |
| `birth_date` | date | sim | preferível a idade fixa |
| `nationality_codes` | array[string] | sim | ISO 3166-1 alpha-2 |
| `preferred_foot` | enum | sim | `left`, `right`, `both`, `unknown` |
| `provider_ids` | object | não | IDs usados na resolução |

## 3. `PlayerSeason`

| Campo | Tipo | Nulo | Regra |
|---|---|---:|---|
| `player_season_id` | string | não | PK determinística |
| `player_id` | string | não | FK Player |
| `team_id` | string | sim | nulo só para agregado explicitamente rotulado |
| `competition_id` | string | não | FK Competition |
| `season_id` | string | não | FK Season |
| `aggregation_scope` | enum | não | `team_spell`, `season_total` |
| `position_code` | enum | não | `CF`, `SS`, `LW`, `RW`, `AM`, `OTHER`, `UNKNOWN` |
| `role_profile` | enum | sim | `box_finisher`, `target_forward`, `link_forward`, `pressing_forward`, `mobile_forward`, `unclassified` |
| `position_evidence` | object | sim | fonte, rótulo original, minutos/mapa quando disponível |
| `eligible_striker` | boolean | não | regra versionada de elegibilidade |
| `eligibility_reason` | string | não | explicação curta e auditável |
| `appearances` | integer | sim | >= 0 |
| `starts` | integer | sim | >= 0 e <= appearances quando ambos conhecidos |
| `minutes` | number | não | >= 0 |
| `age_at_season_end` | number | sim | derivado de birth_date/end_date |
| `source_snapshot_id` | string | não | FK SourceSnapshot |
| `data_kind` | enum | não | `real`, `synthetic` |
| `quality_flags` | array[string] | não | códigos documentados; `[]` se nenhum |
| `created_at` | datetime | não | UTC |

Elegibilidade inicial: `position_code = CF`, ou regra de minutos/função equivalente documentada. Casos inferidos carregam `position_evidence` e podem ter confiança reduzida. O filtro padrão exige `eligible_striker = true` e `minutes >= 900`.

## 4. `PerformanceMetrics`

Chave: `player_season_id`. Todos os valores abaixo são `number nullable`, não negativos salvo indicação. Métricas brutas representam o escopo do `PlayerSeason`.

| Família | Campos brutos |
|---|---|
| Resultado | `goals`, `penalty_goals`, `non_penalty_goals`, `assists` |
| Expectativa | `xg`, `penalty_xg`, `non_penalty_xg`, `xa` |
| Finalização | `shots`, `shots_on_target`, `shots_in_box` |
| Área | `touches_in_box` |
| Criação | `key_passes` |
| Físico | `aerial_duels_won`, `aerial_duels_attempted` |
| Posse | `possessions_lost`, `successful_hold_ups`, `hold_ups_attempted` |
| Sem bola | `pressures`, `offensive_recoveries` |

Regras derivadas:

- `non_penalty_goals = goals - penalty_goals` somente se ambos existem e a definição é compatível; caso contrário `null`.
- `non_penalty_xg = xg - penalty_xg` sob a mesma regra.
- `metric_per90 = metric / minutes * 90` apenas para métricas de volume e `minutes > 0`.
- `shot_conversion = goals / shots` e `non_penalty_shot_conversion` opcional; `null` se denominador ausente/zero.
- taxas como `aerial_duel_win_rate` usam tentativas como denominador e não recebem outra divisão por 90.

Cada métrica materializada deve ter `MetricValue` associado ou metadados equivalentes:

| Campo | Tipo | Nulo | Regra |
|---|---|---:|---|
| `metric_name` | string | não | nome canônico |
| `raw_value` | number | sim | valor de origem/contagem |
| `per90_value` | number | sim | quando aplicável |
| `adjusted_value` | number | sim | após shrinkage/ajuste |
| `percentile` | number | sim | `0..100` no grupo definido |
| `unit` | string | não | `count`, `per90`, `ratio`, etc. |
| `reference_group_id` | string | sim | obrigatório para percentile |
| `coverage_status` | enum | não | `available`, `missing_source`, `not_applicable`, `rejected_quality` |

## 5. Valor e acessibilidade

### `ValuationObservation`

| Campo | Tipo | Nulo | Regra |
|---|---|---:|---|
| `valuation_id` | string | não | PK |
| `player_id` | string | não | FK Player |
| `observed_at` | date | não | data da observação |
| `value` | number | sim | >= 0; nulo se somente categoria ordinal |
| `currency` | string | sim | ISO 4217, obrigatório se value presente |
| `valuation_type` | enum | não | `market_value`, `estimated_cost`, `accessibility_proxy` |
| `proxy_label` | string | sim | obrigatório para proxy |
| `proxy_value` | number/string | sim | escala documentada |
| `source_snapshot_id` | string | não | proveniência |
| `confidence` | number | não | `0..1` |

Não comparar moedas sem taxa e data versionadas. Um proxy não pode ser rotulado como preço, custo ou valor de mercado.

## 6. Features, scores e execução

### `RankingRecord`

| Campo | Tipo | Nulo | Regra |
|---|---|---:|---|
| `player_season_id` | string | não | FK/unidade rankeada |
| `ranking_version` | string | não | versão imutável |
| `feature_profile_id` | string | não | perfil comum (`CORE_v1`, extensão aprovada etc.) |
| `score_config_version` | string | não | versão imutável de pesos/regras |
| `reference_group_id` | string | não | liga + temporada + função/regra |
| `dimension_scores` | object | não | cinco chaves canônicas `0..100`, valor pode ser null |
| `dimension_weights` | object | não | pesos efetivamente usados |
| `performance_score` | number | sim | `0..100` |
| `age_potential_score` | number | sim | `0..100` |
| `consistency_score` | number | sim | `0..100` |
| `sample_confidence` | number | não | `0..1` |
| `cost_relative_score` | number | sim | `0..100` |
| `opportunity_score` | number | sim | `0..100`; nulo se inputs mínimos faltam |
| `rank` | integer | sim | dentro da consulta/grupo publicado |
| `explanation_factors` | array[object] | não | componentes, direção, contribuição, texto controlado |
| `limitations` | array[string] | não | códigos/mensagens |

`dimension_scores` usa: `finishing`, `box_presence`, `creation`, `physical_play`, `off_ball`. Renormalização por cobertura só é permitida se configurada e deve expor pesos efetivos e aviso; caso contrário score fica `null`.

### `ModelRun`

Campos obrigatórios: `run_id`, `run_type` (`baseline`/`candidate`), `dataset_version`, `feature_version`, `feature_profile_id`, `score_config_version`, `model_version`, `config_hash`, `code_commit`, `random_seed`, `train_seasons`, `validation_seasons`, `test_seasons`, `started_at`, `completed_at`, `status`, `evaluation_metrics`, `artifact_uri`, `quality_report_uri`.

Nenhum conjunto posterior pode informar feature/treino de um conjunto anterior. Toda exceção exige decisão registrada.

## 7. Proveniência e cobertura

### `SourceSnapshot`

| Campo | Tipo | Nulo | Regra |
|---|---|---:|---|
| `source_snapshot_id` | string | não | PK imutável |
| `source_name` | string | não | fornecedor ou `radar9_fixture_generator` |
| `source_url` | string | sim | página/endpoint de referência permitido |
| `retrieved_at` | datetime | não | UTC |
| `coverage_start` | date | sim | período efetivo |
| `coverage_end` | date | sim | período efetivo |
| `license_basis` | string | não | licença, contrato, permissão ou `synthetic_internal_fixture` |
| `data_kind` | enum | não | `real`, `synthetic` |
| `content_hash` | string | não | checksum do snapshot/manifesto |
| `schema_version` | string | não | versão deste contrato |
| `notes` | string | sim | limitações específicas |

### `CoverageReport`

Campos: `dataset_version`, `competition_id`, `season_id`, `metric_name`, `eligible_player_count`, `available_player_count`, `coverage_ratio`, `last_observation_at`, `quality_status`, `limitations`. Cobertura é calculada e exibida por contexto; não usar apenas um percentual global.

## 8. Regras de qualidade mínimas

- Chaves únicas e FKs válidas; IDs estáveis e determinísticos quando deriváveis.
- `minutes >= 0`; sem por-90 para zero minuto; `starts <= appearances` quando conhecidos.
- `penalty_goals <= goals`; `shots_on_target <= shots`; ganhos <= tentados.
- Percentis somente com grupo, método e tamanho registrados; grupo insuficiente gera flag/confiança menor.
- Duplicatas de jogador-equipe-competição-temporada-escopo são bloqueadas.
- Cobertura e `nulls` reconciliados com snapshot; rejeições vão a relatório, não somem silenciosamente.
- Fixtures usam nomes claramente fictícios e não podem ser confundidas com pessoas reais.

## 9. Compatibilidade e evolução

Mudança aditiva incrementa minor; remoção, renome ou semântica incompatível incrementa major. Produtor e consumidores devem validar `schema_version`. Contrato JSON/Parquet executável deve espelhar este documento; divergência é falha de CI.
