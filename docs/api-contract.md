# Contrato da API HTTP

Versão inicial: `/api/v1`  
Formato: JSON UTF-8; datas ISO 8601; OpenAPI gerado pelo FastAPI. O contrato de dados em [data-contract.md](./data-contract.md) é normativo para semântica, `nulls` e unidades.

## 1. Envelope e convenções

Respostas de coleção:

```json
{
  "data": [],
  "meta": {
    "request_id": "uuid",
    "ranking_version": "string",
    "data_kind": "synthetic",
    "generated_at": "2026-08-15T12:00:00Z",
    "pagination": {"page": 1, "page_size": 25, "total": 0},
    "coverage": [],
    "limitations": []
  }
}
```

Resposta unitária usa o mesmo envelope com `data` objeto. Campos indisponíveis são `null` e recebem cobertura/limitação; não são omitidos para fingir suporte.

Erro:

```json
{
  "error": {
    "code": "INVALID_FILTER",
    "message": "Mensagem segura e acionável",
    "details": [{"field": "min_minutes", "reason": "must_be_non_negative"}],
    "request_id": "uuid"
  }
}
```

## 2. Endpoints de saúde

### `GET /api/v1/health/live`

200: `{"status":"ok","service":"radar9-api","version":"..."}`. Não depende de DuckDB/dataset.

### `GET /api/v1/health/ready`

200 quando schema e versão ativa estão consultáveis; 503 caso contrário.

```json
{"status":"ready","dataset_version":"...","ranking_version":"...","data_kind":"synthetic"}
```

## 3. Metadados e filtros

### `GET /api/v1/metadata`

Retorna versões, última atualização, fontes, cobertura, limitações globais, definições de métricas e pesos configurados.

### `GET /api/v1/filters`

Retorna somente opções disponíveis na versão ativa:

```json
{
  "data": {
    "leagues": [{"id":"ar-primera","name":"Argentina Primera División","country_code":"AR"}],
    "seasons": [{"id":"ar-2025","label":"2025","league_id":"ar-primera","is_complete":true}],
    "age_range": {"min": 17, "max": 40},
    "minutes_range": {"min": 0, "max": 4000, "default_min": 900},
    "role_profiles": ["box_finisher", "target_forward", "link_forward", "pressing_forward", "mobile_forward", "unclassified"]
  },
  "meta": {"ranking_version":"...","data_kind":"synthetic","limitations":[]}
}
```

## 4. Ranking

### `GET /api/v1/rankings/strikers`

Query params:

| Parâmetro | Tipo/default | Regra |
|---|---|---|
| `league_id` | string repetível | IDs de `/filters`; OR entre valores |
| `season_id` | string repetível | deve pertencer à liga se ambos enviados |
| `min_age`, `max_age` | number opcional | `0..60`, min <= max; atletas sem idade não passam filtro de idade |
| `min_minutes` | number, `900` | `>= 0` |
| `role_profile` | enum repetível | perfis canônicos |
| `min_confidence` | number opcional | `0..1` |
| `sort` | enum, `opportunity_score` | `opportunity_score`, `performance_score`, `age`, `minutes`, `cost_relative_score` |
| `order` | enum, `desc` | `asc`, `desc` |
| `page` | integer, `1` | >= 1 |
| `page_size` | integer, `25` | 1..100 |

Sempre restringe `eligible_striker=true`. Para `opportunity_score`, o desempate é `sample_confidence` descendente, `minutes` descendente e `player_id` ascendente. Para os demais campos, o desempate final é `player_season_id` ascendente. Scores nulos ficam por último em ambas as direções, salvo futura opção explícita.

Item mínimo:

```json
{
  "player_season_id": "ps_001",
  "player": {"player_id":"p_001","display_name":"Jogador Sintético 001"},
  "team": {"team_id":"t_001","name":"Clube Sintético A"},
  "league": {"competition_id":"ar-primera","name":"Argentina Primera División","country_code":"AR"},
  "season": {"season_id":"ar-2025","label":"2025"},
  "age": 23,
  "minutes": 1800,
  "role_profile": "box_finisher",
  "opportunity_score": 81.2,
  "performance_score": 77.4,
  "sample_confidence": 0.86,
  "feature_profile_id": "CORE_v1",
  "score_config_version": "score-v0.1",
  "accessibility": {"type":"accessibility_proxy","label":"Faixa sintética","value":"medium","confidence":0.4},
  "top_factors": [{"code":"finishing","direction":"positive","contribution":12.4}],
  "data_kind": "synthetic",
  "quality_flags": []
}
```

## 5. Perfil

### `GET /api/v1/players/{player_id}`

Query obrigatória `season_id`; query opcional `team_id` para desambiguar transferência. Sem `team_id`, a API usa `season_total` se publicado; se houver múltiplos registros sem agregado, retorna 409 `AMBIGUOUS_PLAYER_SEASON` com opções.

Retorna:

- identidade, clube(s), liga, temporada, posição/função e evidência;
- jogos, titularidades, minutos e idade;
- métricas como objetos `{raw_value, per90_value, adjusted_value, percentile, unit, coverage_status, reference_group_id}`;
- scores das cinco dimensões, pesos efetivos, desempenho e oportunidade;
- componentes de idade, consistência, confiança e custo/proxy;
- fatores de explicação (código, direção, contribuição e mensagem controlada);
- proveniência, cobertura e limitações.

### `GET /api/v1/player-seasons/{player_season_id}`

Forma canônica e não ambígua do perfil. Mesmo payload de perfil; recomendada para links originados no ranking.

## 6. Comparação

### `POST /api/v1/comparisons`

Request:

```json
{"player_season_ids":["ps_001","ps_002"],"metric_names":["non_penalty_goals","xg","shots"]}
```

Regras: 2 a 4 IDs distintos; no máximo 20 métricas válidas. Retorna perfis resumidos, valores/percentis, grupos de referência, cobertura e avisos de comparabilidade. Percentis não são recalculados apenas entre selecionados. Métricas brutas compatíveis podem ser vistas entre perfis; comparação de scores exige o mesmo `feature_profile_id`, caso contrário os scores são marcados como não comparáveis.

## 7. Proveniência e cobertura

### `GET /api/v1/sources`

Retorna snapshots utilizados pela versão ativa: nome, URL permitido, período, recuperação, base de licença, tipo real/sintético, hash e notas. Não expõe credenciais ou caminho interno sensível.

### `GET /api/v1/coverage`

Filtros opcionais `league_id`, `season_id`, `metric_name`. Retorna `CoverageReport` do contrato canônico.

## 8. Códigos e comportamento

| HTTP | Código típico | Uso |
|---:|---|---|
| 200 | — | sucesso |
| 404 | `PLAYER_NOT_FOUND`, `VERSION_NOT_FOUND` | recurso inexistente |
| 409 | `AMBIGUOUS_PLAYER_SEASON`, `VERSION_NOT_READY` | estado/conflito |
| 422 | `INVALID_FILTER`, `INVALID_COMPARISON` | validação |
| 500 | `INTERNAL_ERROR` | erro não previsto, mensagem segura |
| 503 | `DATASET_UNAVAILABLE` | readiness/dados indisponíveis |

## 9. Compatibilidade e validação

- Alterações incompatíveis exigem `/api/v2`; adições opcionais permanecem em v1.
- OpenAPI é artefato de CI e deve passar diff de breaking changes.
- Testes de contrato devem cobrir exemplos, nullability, enumerações, filtros combinados, paginação estável, 404/409/422/503 e banner `data_kind`.
- O cliente não deve calcular score nem inferir `data_kind`, confiança ou proveniência.
