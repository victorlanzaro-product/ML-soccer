# Status do projeto — Radar do 9

Atualizado em: 2026-08-15  
Fonte de verdade operacional: este arquivo. Estados permitidos: `Pendente`, `Em andamento`, `Concluído`, `Bloqueado`.

## Visão por fase

| Fase | Entrega | Estado | Responsável | Dependências | Evidência de validação | Bloqueios |
|---|---|---|---|---|---|---|
| 1 | PRD e critérios de aceite | Concluído | Especificação/Produto | Nenhuma | `docs/PRD.md` revisado contra escopo | Nenhum |
| 1 | Arquitetura e mapa de dependências | Concluído | Arquitetura | PRD | `docs/architecture.md` e ADRs | Nenhum |
| 1 | Contrato canônico de dados | Concluído | Arquitetura de dados | PRD | Entidades, nullability, linhagem, validação executável e 14 testes de dados | Nenhum |
| 1 | Contrato de API | Concluído | Arquitetura/API | Contrato de dados | `docs/api-contract.md`, OpenAPI versionada e 21 testes contratuais | Nenhum |
| 1 | Metodologia de ML | Concluído | Machine Learning | PRD + dados | `docs/ml-methodology.md`; fórmulas, baseline e gates documentados | Calibração depende de cobertura real; escala de confiança requer alinhamento editorial |
| 1 | Pesquisa e aprovação de fontes | Em andamento | Pesquisa de Dados | Requisitos de cobertura | Relatório de fontes/licenças (a fornecer) | Nenhuma fonte real aprovada ainda |
| 1 | Revisão metodológica independente | Em andamento | Revisão Independente | PRD + metodologia | Relatório/achados (a fornecer) | Aguarda metodologia consolidada |
| 2 | Esquema executável e fixtures sintéticas | Concluído | Engenharia de Dados | Contrato de dados | Publicação determinística; marcadores fail-closed; 14 testes de dados | Nenhum |
| 2 | DuckDB/views e pipeline mínimo | Concluído | Engenharia de Dados | Fixture | Sidecar determinístico com 7 tabelas Parquet, 3 views DuckDB e teste de catálogo | API permanece sobre JSON por decisão arquitetural |
| 2 | API health/filtros/ranking/perfil | Concluído | Backend | Fixture + contrato API | 32 testes backend; OpenAPI runtime/versionada idênticas; erros e respostas explícitos | Nenhum no Gate 2 |
| 2 | Ranking e perfil no Next.js | Concluído | Frontend/UX | Contrato API + API | Lint, typecheck, build e 7 E2E controlados; axe desktop/mobile | Nenhum no Gate 2 |
| 2 | Integração ponta a ponta | Concluído | Qualidade/Integração | API + web + fixture | 2 E2E full-stack reais: ranking→comparação e ranking→perfil | Nenhum no Gate 2 |
| 3 | Features e score interpretável | Em andamento | Machine Learning | Dataset canônico + metodologia | 9 testes ML de invariantes, recomposição, determinismo, missingness e vazamento temporal | Validação esportiva depende de dados reais aprovados |
| 3 | Baseline e candidato | Pendente | Machine Learning | Dados multitemporada | Run manifest + métricas | Cobertura real ainda desconhecida |
| 3 | Validação temporal | Pendente | ML + Revisão Independente | Baseline/candidato | Relatório reproduzível | Requer temporadas suficientes |
| 4 | Integração de dados reais | Bloqueado | Dados | Fonte/licença aprovada | Manifesto, QA, cobertura | Fonte real não aprovada |
| 4 | Filtros, comparação, gráficos e explicações | Em andamento | Frontend + Backend | Vertical + modelo | Filtros, ordenação, paginação, perfil e comparação cobertos no Gate 2 | Evidência esportiva real pendente |
| 4 | Responsividade e acessibilidade | Em andamento | Frontend + QA | UI integrada | Axe critical/serious, teclado e viewport 360 px verdes nas jornadas do Gate 2 | Auditoria ampliada permanece para release |
| 5 | Instalação limpa pelo runbook | Pendente | Qualidade/DevOps | Todas as fases | Log resumido de execução | Nenhum |
| 5 | Revisão de segurança e desempenho | Pendente | Qualidade | Build integrado | Relatórios e thresholds | Nenhum |
| 5 | Revisão independente final | Pendente | Revisão Independente | Todos os critérios | Checklist assinado com achados | Nenhum |

## Pendências prioritárias

1. Restaurar Git/SCM e worktrees para associar evidências a uma revisão reproduzível.
2. Registrar fontes candidatas, licenças, cobertura e decisão de uso; não ingerir dados reais antes disso.
3. Avançar o Gate 3 com baseline, candidato e validação temporal, mantendo afirmações apenas sintéticas até haver dados aprovados.
4. Decidir se e quando o sidecar Parquet/DuckDB substituirá o JSON como armazenamento ativo da API.
5. Executar instalação limpa, segurança e desempenho antes de qualquer release.

## Última execução registrada

Data: 2026-08-15 (America/Sao_Paulo)

- Ambiente: Python 3.14.5, Node.js 24.15.0, npm 11.12.1.
- `make test-unit`: 55 testes passaram; `make test-contract`: validação + 21; `make test-integration`: 5.
- Dados/ML: 23 testes passaram; publicação da fixture foi determinística e o sidecar analítico possui 7 tabelas e 3 views.
- `make lint` e `make build`: passaram; rotas `/`, `/compare` e `/players/[playerSeasonId]` geradas.
- Frontend controlado: 7 E2E passaram; full-stack real: 2 jornadas passaram contra a API ativa.
- `npm audit`: zero vulnerabilidades.
- Revisão independente: AC-05/06/07/16/19/21 comprovados; zero S0/S1/S2; Gate 2 aprovado com ressalvas S3.
- Ressalvas: dados exclusivamente sintéticos; sem Git/commit SHA; avisos Starlette, pytest cache e Playwright color.

## Regras de atualização

- Uma tarefa só vira `Concluído` com arquivo/comportamento verificável e evidência registrada.
- Bloqueio identifica causa externa/concreta e condição de desbloqueio.
- Alteração de contrato exige ADR e comunicação aos consumidores.
- Achados críticos de revisão reabrem a entrega correspondente.
- Responsáveis atualizam este quadro ao entregar e registram comandos/testes relevantes, sem logs extensos.
