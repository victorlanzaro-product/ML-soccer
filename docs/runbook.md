# Runbook local — Radar do 9

Status: o fluxo local de instalação, testes, lint e build está executável. Os alvos avançados de dados, contrato, E2E e auditoria continuam sendo contrato operacional enquanto não existirem no `Makefile`.

## 1. Pré-requisitos alvo

- Git
- Python 3.12 ou superior
- Node.js 20.9 ou superior e npm 10 ou superior (Node.js 22 LTS recomendado)
- `make`
- DuckDB é instalado como dependência Python; PostgreSQL e Docker não são necessários para fixtures.

As dependências da aplicação estão fixadas em `requirements*.txt`, `package.json` e `package-lock.json`. Não usar credenciais para o fluxo sintético.

## 2. Instalação limpa

```bash
git clone <repository-url> radar-do-9
cd radar-do-9
make install
python scripts/run_pipeline.py
make test
make lint
make build
```

O pipeline atual gera JSON determinístico e claramente sintético em `data/processed/current`. `make bootstrap` e `make data-fixture` permanecem alvos planejados até serem adicionados ao `Makefile`.

## 3. Desenvolvimento

```bash
make dev
```

Alvos esperados:

- web: `http://localhost:3000`
- API: `http://localhost:8000`
- OpenAPI: `http://localhost:8000/docs`
- readiness: `http://localhost:8000/api/v1/health/ready`

Se execução separada for necessária:

```bash
make dev-api
make dev-web
```

O frontend deve obter a URL da API de configuração pública documentada. CORS local deve aceitar apenas a origem configurada.

Use exatamente `http://localhost:3000` no navegador no fluxo padrão. A origem `http://127.0.0.1:3000` não é aceita por padrão; para usá-la, inclua-a explicitamente em `RADAR9_CORS_ORIGINS` antes de iniciar a API.

## 4. Dados sintéticos e pipeline

```bash
make data-fixture
make data-validate
make features
make ranking
```

Saídas esperadas (nomes finais podem ser parametrizados sem mudar a semântica):

- `data/processed/<dataset_version>/*.parquet`
- `data/warehouse/radar9.duckdb`
- `artifacts/<ranking_version>/manifest.json`
- relatório de qualidade com contagens, rejeições, cobertura e hashes.

Verificações obrigatórias: três ligas representadas na fixture, nomes fictícios, `data_kind=synthetic`, chaves/FKs válidas, minutos e relações de métricas válidas, nulls intencionais e execução determinística.

## 5. Testes e qualidade

```bash
make lint
make typecheck
make test-data
make test-ml
make test-api
make test-web
make test-e2e
make test
```

`make test` deve executar a suíte necessária ao CI. O E2E mínimo abre ranking, aplica filtro, acessa perfil e confirma banner sintético, decomposição e proveniência.

Contrato/OpenAPI:

```bash
make openapi
make contract-check
```

`contract-check` falha se schema executável divergir de `docs/data-contract.md`, se houver breaking change não versionada ou se tipos do cliente estiverem desatualizados.

## 6. Baseline, treino e validação temporal

```bash
make baseline
make train
make evaluate-temporal
make reproduce RUN_ID=<run_id>
```

Cada execução deve registrar dataset/features/model/config/code revision/seed/splits/métricas e caminhos dos artefatos. `reproduce` não pode depender de estado não documentado. Em fixture sem significado esportivo, métricas servem apenas para testar o pipeline e são rotuladas como sintéticas.

## 7. Dados reais (desabilitados por padrão)

Condições antes de habilitar um adaptador:

1. decisão documentada de fonte e base de licença/uso;
2. credenciais fora do repositório e `.env.example` apenas com nomes;
3. cobertura e definições mapeadas ao contrato;
4. limites, cache e método de aquisição compatíveis com termos;
5. execução de staging, QA e revisão antes de ativar versão.

Comando-alvo, somente após aprovação:

```bash
make ingest SOURCE=<approved_source> SNAPSHOT_DATE=<yyyy-mm-dd>
make data-validate DATASET_VERSION=<version>
```

Nunca usar scraping autenticado/não autorizado, contornar limites ou misturar dado real a fixture sem `data_kind` e linhagem.

## 8. Diagnóstico

- API live falha: verificar processo/porta; não depende de dataset.
- API ready retorna 503: executar `make data-fixture` e conferir manifesto/versão ativa.
- Ranking vazio: revisar `min_minutes` (padrão 900), filtros, elegibilidade e cobertura.
- Score nulo: verificar métricas mínimas, política de renormalização e limitações; não preencher com zero.
- UI sem API: conferir URL pública e CORS, preservando origens restritas.
- Resultado mudou: comparar `ranking_version`, hashes, config e seed antes de investigar fórmula.

## 9. Validação final do zero

Em checkout limpo, um revisor independente executa:

```bash
make bootstrap
make data-fixture
make test
make build
make smoke
```

Depois registra em `docs/status.md`: ambiente, commit, versões, duração, testes, resultado, evidências e limitações. O aceite requer ausência de achados críticos, execução local documentada e confirmação visual de fonte, cobertura, confiança, limitações e natureza sintética/real.

## 10. Limpeza segura

O projeto deverá oferecer `make clean-derived`, limitado a artefatos reproduzíveis e ignorados pelo Git. O alvo não deve remover fixtures versionadas, fontes, documentos, credenciais externas nem diretórios fora do repositório. Antes de implementá-lo, listar explicitamente os caminhos removidos.
