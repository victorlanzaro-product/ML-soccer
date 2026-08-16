# Arquitetura do Radar do 9

Status: contrato inicial da Fase 1. Consulte [decisions.md](./decisions.md) para decisões e [status.md](./status.md) para execução.

## 1. Objetivos arquiteturais

- Entregar uma vertical local reproduzível antes de integrar fontes reais.
- Separar aquisição, normalização, scoring e apresentação sem duplicar regras.
- Tornar cada ranking rastreável a dados, configuração e versão de modelo.
- Preservar `null` e incerteza; não converter ausência em desempenho zero.

## 2. Monorepo alvo

```text
apps/
  web/                 # Next.js + TypeScript
  api/                 # FastAPI + Python
packages/
  contracts/           # tipos/esquemas gerados ou compartilhados
pipeline/
  ingestion/           # adaptadores de fonte
  normalization/       # esquema canônico e qualidade
  features/            # por-90, shrinkage, percentis
  modeling/            # baseline, treino, validação e artefatos
data/
  fixtures/            # somente dados sintéticos versionáveis
  processed/           # Parquet local, ignorado quando derivado
  warehouse/           # DuckDB local, ignorado quando derivado
artifacts/              # modelos/manifestos reproduzíveis
configs/                # ligas, pesos e thresholds
docs/
tests/
Makefile
docker-compose.yml      # opcional; não é requisito para fluxo local básico
```

Os nomes são alvo inicial; mudança deve ser registrada antes de quebrar comandos/contratos.

### 2.1 Estado implementado na vertical auditada

O alvo acima ainda não é o layout executado. A vertical encontrada nesta auditoria é um
monorepo plano, com `backend/`, `frontend/`, `ml/`, `scripts/`, `data/raw/`,
`data/processed/current/`, `tests/` e `docs/`. Não há `apps/`, `packages/contracts/`,
`configs/` ou `artifacts/` ativos no caminho padrão.

O caminho publicado efetivo é:

```text
data/raw/{synthetic_fixtures.json,manifest.json}
  -> scripts/run_pipeline.py + ml/pipeline.py
  -> data/processed/current/{dataset.json,quality_report.json,model_report.json}
  -> backend/app/repository.py (leitura de JSON versionado)
  -> FastAPI /api/v1
  -> frontend/lib/api.ts + frontend/app + frontend/components
```

Essa diferença é deliberada para a Fase 1, mas precisa permanecer explícita: a ADR-001
define Parquet + DuckDB como armazenamento analítico inicial, enquanto o runtime auditado
usa JSON vertical e não declara DuckDB/Parquet como dependência do backend. Até existir
um produtor, loader, validação e teste ponta a ponta dessa camada, Parquet/DuckDB é alvo
arquitetural, não uma capacidade disponível da API.

## 3. Componentes

| Componente | Responsabilidade | Não faz |
|---|---|---|
| Pipeline de ingestão | Ler adaptadores aprovados e gravar camada bruta/manifesto | Inventar valores ou definir score |
| Normalização/qualidade | Resolver identidade, temporada, posição, unidades, `nulls`, validações | Ocultar registros rejeitados |
| Features/ML | Calcular por-90, shrinkage, percentis, dimensões, baseline/modelo e confiança | Servir HTTP ou reescrever dados-fonte |
| DuckDB/Parquet | Persistência analítica local e consultas reproduzíveis | Ser sistema transacional multiusuário |
| FastAPI | Validar filtros, consultar projeções, aplicar paginação e servir proveniência | Reimplementar fórmulas de treino |
| Next.js | Ranking, filtros, perfil, comparação, estados e avisos | Inferir campos ausentes no cliente |
| PostgreSQL (posterior/opcional) | Preferências, usuários ou operação multiusuário | Substituir Parquet como linhagem analítica no MVP |

## 4. Fluxo de dados

1. Adaptador grava dados brutos imutáveis ou fixture e um `SourceSnapshot`.
2. Normalização mapeia campos ao contrato canônico, deduplica identidades e emite relatório de qualidade.
3. Features geram métricas por 90, shrinkage e percentis no grupo de liga + temporada + função.
4. Pipeline calcula dimensões e oportunidade, escrevendo `RankingRecord` e `ModelRun`.
5. DuckDB cria views sobre Parquet; a API lê apenas versões concluídas.
6. API devolve dados e metadados no mesmo envelope; web não presume cobertura.

Publicação deve ser atômica: uma versão somente fica consultável após dados, manifesto e checks concluídos. Falha mantém a versão anterior.

### 4.1 Fluxo de entrega e dependências

O fluxo de decisão e entrega é sequencial, com handoff explícito entre fronteiras:

```text
Produto/SDD (PRD, UI spec, ACs)
  -> Arquitetura (fronteiras, contratos, ADRs, dependências)
  -> Dados/ML (fixture, qualidade, features, modelo e proveniência)
  -> Backend (projeções, erros, OpenAPI e integração do artefato)
  -> Frontend (jornadas, estados e consumo somente da API)
  -> QA (contract-check, integração, E2E/a11y e aceite)
```

Produto define o comportamento; Arquitetura registra impacto e impede contrato silencioso;
Dados/ML entregam artefatos versionados; Backend é o produtor HTTP; Frontend é consumidor;
QA fecha o gate somente com evidência reproduzível. Uma etapa posterior não deve inventar
semântica ausente na etapa anterior.

## 5. Fronteiras e contratos

- Modelo canônico e nullability: [data-contract.md](./data-contract.md).
- HTTP/OpenAPI: [api-contract.md](./api-contract.md).
- Metodologia: [ml-methodology.md](./ml-methodology.md).
- `player_season_id` é a chave da unidade de ranking; `player_id` identifica a pessoa.
- Datas/horários usam ISO 8601 UTC; temporadas usam identificador opaco + datas explícitas.
- Scores e percentis usam escala `0..100`; confiança usa `0..1`.
- Dinheiro sempre inclui moeda ISO 4217, data de referência e tipo (`market_value`, `estimated_cost` ou `accessibility_proxy`).

## 6. API e integração

Base `/api/v1`; FastAPI gera OpenAPI. O frontend deve gerar/validar tipos a partir do schema, ou manter teste de compatibilidade equivalente. Endpoints mínimos: health, metadados/filtros, ranking, perfil e comparação. Paginação por cursor ou offset deve ser estável com desempate por ID.

Erros seguem `ApiError`; entradas inválidas retornam 422, recurso inexistente 404, versão indisponível 409/503 conforme causa. Nunca retornar HTTP 200 com erro semântico oculto.

Na auditoria, `docs/openapi.json` coincidiu com o schema gerado em runtime, mas as
respostas anônimas e o schema de validação não descrevem integralmente o envelope
`ApiError` efetivamente retornado (`error.code`, `message`, `details`, `request_id`).
Isso é uma lacuna produtor/consumidor a corrigir coordenadamente; não autoriza a UI a
inferir campos ou tratar qualquer resposta 200 como contrato completo.

Para a UI, `data_kind` é a única indicação normativa de natureza sintética/real no
contrato HTTP. `data_origin` e `is_synthetic` aparecem no artefato sintético, mas não
substituem `data_kind` nem podem receber fallback implícito. `sample_confidence` (confiança
da amostra) é distinto de `accessibility.confidence` (confiança do proxy/valor). O
runtime auditado carrega `cost_relative_score`, mas não materializa consistentemente o
objeto `accessibility` em ranking/perfil; portanto o consumidor deve renderizar proxy como
indisponível até haver mapeamento produtor explícito.

Métricas devem preservar `null`, `coverage_status`, unidade e `reference_group_id`.
Percentis continuam pertencendo ao grupo original; em comparações entre ligas/temporadas,
scores só são comparáveis quando o `feature_profile_id` coincide, e isso não implica
ajuste de força de liga. A fixture auditada tem missingness real (por exemplo, métricas
de xG/XA em alguns recortes) e as limitações sintéticas devem acompanhar a resposta.

## 7. Configuração e versionamento

- `configs/scoring.yaml`: pesos das cinco dimensões, componentes de oportunidade, thresholds e versão.
- `configs/leagues.yaml`: ligas, temporadas e convenções.
- `.env.example`: somente nomes e defaults não secretos.
- `dataset_version`: hash/ID do snapshot normalizado.
- `feature_version`: versão de código/configuração de features.
- `model_version`: artefato/baseline usado.
- `ranking_version`: composição imutável das três versões mais config.

O seed do pipeline é fixado quando houver aleatoriedade. Dependências Python e Node devem ter lockfiles.

## 8. Estratégia de testes

- **Dados:** schema, ranges, unicidade, integridade referencial, reconciliação, regras por-90 e `nulls`.
- **ML:** determinismo, invariantes, baseline, split temporal, ausência de leakage e snapshots de explicação.
- **API:** unitários, OpenAPI, filtros, ordenação, paginação, erros e contratos.
- **Web:** componentes, acessibilidade e estados; E2E do ranking ao perfil/comparação.
- **Integração:** pipeline fixture → Parquet/DuckDB → API → web.

## 9. Observabilidade, segurança e desempenho

- Logs estruturados com `request_id`, `ranking_version` e duração, sem payload sensível.
- Endpoint `/health/live` não consulta dependências; `/health/ready` valida dataset/view ativa.
- Entradas limitadas e validadas; queries parametrizadas; CORS configurável; sem secrets no bundle/log.
- Paginação e projeção evitam carregar todas as métricas; índices/materializações são medidos antes de adicionados.
- Cache pode usar `ranking_version` na chave; nunca servir versão inconsistente.

## 10. Ambientes e execução

O MVP requer somente máquina local com versões documentadas de Python e Node. Fixture sintética deve permitir `make bootstrap`, `make data-fixture`, `make test` e `make dev`. Docker Compose é opcional. Dados reais, deploy e credenciais ficam fora do caminho padrão até aprovação.

## 11. Mapa de dependências de implementação

| Entrega | Depende de | Libera |
|---|---|---|
| Contratos de dados/API | PRD | fixtures, pipeline, API, UI |
| Fixture canônica | contrato de dados | vertical, testes |
| Loader + DuckDB | fixture | endpoints |
| Features/scoring inicial | fixture + metodologia | ranking explicável |
| API ranking/perfil | loader + contrato API | UI integrada |
| UI ranking/perfil | contrato API + API | E2E |
| Dados reais | fonte/licença aprovada + adaptador + QA | cobertura real |
| Modelo candidato | dataset versionado + split temporal | auditoria e integração |
| Release local | testes + runbook + revisão independente | aceite final |

### 11.1 Mapa as-built de dependências

| Fonte/artefato | Produtor | Consumidor | Evidência de integração |
|---|---|---|---|
| `data/raw/synthetic_fixtures.json` + `manifest.json` | `scripts/run_pipeline.py`, `ml/pipeline.py` | `data/processed/current/dataset.json` | `make data-validate` |
| `dataset.json` + quality/model reports | `backend/app/repository.py` | FastAPI | `tests/backend/*` |
| FastAPI + `/openapi.json` | `backend/app/main.py`, `scripts/export_openapi.py` | `frontend/lib/api.ts`, UI | `test_openapi_artifact.py`; schemas ainda pouco específicos |
| API v1 | Backend | páginas/componentes Next.js | E2E e typecheck; integração real ainda exige evidência separada |
| Makefile | comandos locais | Dados/ML, Backend, Frontend e QA | alvos declarados; existência do alvo não prova o gate |

O mapa não deve ser interpretado como Parquet/DuckDB ativo: o repositório de produção da
vertical atual é JSON.

## 12. Riscos técnicos abertos

- Fonte real e licença ainda não aprovadas; cobertura de métricas é desconhecida.
- Formato de competição (Apertura/Clausura, ano civil) exige datas, não inferência pelo rótulo.
- Ajuste entre ligas não pode ser calibrado de modo confiável sem dados sobrepostos/suficientes.
- Resolução de identidade e função precisa de regras auditáveis e exceções manuais versionadas.
- O repositório auditado não possui Git nem worktrees (`git rev-parse` e `git worktree list`
  falham). Isso impede associar artefatos a commit, isolar alterações entre agentes,
  reverter com segurança e provar a revisão exata; é risco operacional de release, não
  uma semântica a ser escondida na documentação.
- Parquet/DuckDB permanece divergente do caminho JSON executado; a integração analítica e
  seu teste ponta a ponta são pendências antes de declarar a ADR-001 realizada.
- `data_kind`/proveniência, acessibilidade/proxy e comparabilidade têm campos documentados
  além do que o OpenAPI descreve com precisão. A UI spec deve registrar essas lacunas e
  bloquear inferência de real, preço, cobertura completa ou equivalência entre grupos.
