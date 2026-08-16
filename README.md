# Radar do 9

MVP local de apoio ao scouting de centroavantes nas primeiras divisões de Argentina, Colômbia e Uruguai. O produto organiza evidências para análise humana; seus índices são hipóteses explicáveis, não recomendações determinísticas, previsão causal ou promessa de contratação.

## Estado atual

**Gate 2 aprovado com ressalvas operacionais S3.** A vertical ranking → perfil → comparação está reproduzida com fixtures sintéticas, incluindo filtros, ordenação, paginação, estados de missing, proveniência fail-closed, teclado, viewport de 360 px, axe e jornadas full-stack contra a API local.

As ressalvas são importantes:

- somente dados sintéticos estão habilitados; nenhuma fonte real foi aprovada para ingestão;
- o resultado não é evidência esportiva sobre atletas reais e não deve ser usado para contratação;
- baseline, validação temporal e integração de dados reais pertencem aos Gates 3–4;
- instalação limpa final, segurança/performance ampliadas e auditoria independente final pertencem às fases posteriores;
- a evidência registrada não possui commit SHA nesta cópia local.

O status operacional detalhado e a matriz de evidências estão em [`docs/status.md`](docs/status.md) e [`docs/independent-review.md`](docs/independent-review.md).

## O que funciona

- API FastAPI com health/readiness, filtros, ranking, perfil, comparação e OpenAPI.
- Frontend Next.js com ranking, filtros por liga/temporada/idade/minutos/perfil, ordenação, paginação, perfil e comparação de 2–4 jogadores.
- Exibição de confiança, acessibilidade/proxy, limitações, cobertura e origem sintética.
- Missingness preservado como indisponível, sem conversão silenciosa para zero.
- Testes de contrato, integração, E2E controlado e E2E full-stack opt-in contra backend ativo.

## Stack e arquitetura

- Frontend: Next.js, React e TypeScript em `frontend/`.
- Backend: FastAPI/Python em `backend/`.
- Pipeline e validação: scripts Python em `scripts/`, com fixtures versionadas em `data/`.
- API: JSON sobre `/api/v1`, com OpenAPI em [`docs/openapi.json`](docs/openapi.json).
- O JSON publicado é a fonte ativa da API; Parquet/DuckDB existem como sidecar analítico determinístico.

O desenho de componentes, dependências e gates está em [`docs/architecture.md`](docs/architecture.md).

## Quickstart local

Pré-requisitos: Python 3.12+, Node.js 20.9+, npm 10+ e `make`.

```sh
make install
make data-validate
```

Para iniciar a API e o frontend, use dois terminais:

```sh
make backend-dev
make frontend-dev
```

Abra `http://localhost:3000`. A API fica em `http://localhost:8000`; readiness: `http://localhost:8000/api/v1/health/ready`.

O fluxo de instalação, configuração, dados sintéticos e troubleshooting está em [`docs/runbook.md`](docs/runbook.md).

## Comandos verificados

Os comandos abaixo fazem parte da evidência registrada do Gate 2:

```sh
make test-unit
make test-contract
make test-integration
make test-e2e-fixture
make lint
make build
```

Verificações frontend/dependências:

```sh
cd frontend && npm test
cd frontend && npm run typecheck
cd frontend && npm audit
```

O E2E full-stack é opt-in e exige o backend já iniciado:

```sh
cd frontend
RUN_FULL_STACK_E2E=1 CI=1 npx playwright test e2e/full-stack.spec.ts --workers=1
```

O teste controlado/mocado não substitui a evidência full-stack real. Resultados, ambiente e ressalvas estão em [`docs/status.md`](docs/status.md) e no reteste em [`docs/independent-review.md`](docs/independent-review.md).

## Dados e limites

Fixtures são explicitamente `data_kind=synthetic` e devem manter banner e linhagem em toda tela. Dados ausentes são `null`/indisponíveis; proxies de acessibilidade não são preços ou valores de mercado. Comparações preservam grupos de referência e avisam quando scores não são comparáveis.

Não há scraping autorizado, credenciais ou dados pessoais sensíveis no fluxo local. Dados reais só podem entrar após aprovação de fonte, licença/base legal, cobertura, mapeamento de definições e checagens de qualidade.

## Mapa da documentação

- [`docs/README.md`](docs/README.md) — índice e orientação de leitura.
- [`docs/PRD.md`](docs/PRD.md) — visão, escopo, jornadas e critérios de aceite.
- [`docs/ui-spec.md`](docs/ui-spec.md) — comportamento compartilhado da interface.
- [`docs/api-contract.md`](docs/api-contract.md) — endpoints, filtros, erros e envelopes.
- [`docs/data-contract.md`](docs/data-contract.md) — entidades, unidades, nullability e linhagem.
- [`docs/architecture.md`](docs/architecture.md) — arquitetura e dependências.
- [`docs/quality-plan.md`](docs/quality-plan.md) — gates, severidades e evidências mínimas.
- [`docs/test-plan.md`](docs/test-plan.md) — protocolo operacional do Gate 2.
- [`docs/status.md`](docs/status.md) — fonte de verdade operacional.
- [`docs/independent-review.md`](docs/independent-review.md) — parecer e reteste independente.
- [`docs/decisions.md`](docs/decisions.md) — decisões arquiteturais e de produto.
- [`docs/data-sources.md`](docs/data-sources.md) — política de fontes e licenças.
- [`docs/ml-methodology.md`](docs/ml-methodology.md) — metodologia, score, baseline e validação.
- [`docs/runbook.md`](docs/runbook.md) — execução local e troubleshooting.

Contribuições devem seguir [`CONTRIBUTING.md`](CONTRIBUTING.md). Relatos de vulnerabilidade estão em [`SECURITY.md`](SECURITY.md).

## Licenças

- Código e documentação de software: [MIT](LICENSE).
- Fixtures explicitamente sintéticas em `data/`: [CC BY 4.0](LICENSE-DATA.md).

As licenças não cobrem dados de terceiros, marcas, imagens, estatísticas reais ou futuras fontes externas.
