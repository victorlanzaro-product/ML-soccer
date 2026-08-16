# Registro de decisões arquiteturais e de produto

Decisões são imutáveis após aceitas; mudanças recebem novo registro que substitui o anterior.

## ADR-001 — Monorepo e stack inicial

- **Status:** aceita
- **Data:** 2026-08-15
- **Decisão:** Next.js/TypeScript no frontend; FastAPI/Python no backend; Python com Polars ou Pandas e scikit-learn em dados/ML; Parquet + DuckDB para armazenamento analítico inicial. PostgreSQL somente quando houver necessidade transacional/multiusuário comprovada.
- **Motivo:** vertical local simples, contratos explícitos, ecossistema adequado a análise tabular e baixo custo operacional.
- **Consequência:** duas toolchains e necessidade de lockfiles; OpenAPI é a ponte de tipos.

## ADR-002 — Fixtures antes de fontes reais

- **Status:** aceita
- **Data:** 2026-08-15
- **Decisão:** a primeira vertical usa somente fixtures sintéticas, com nomes fictícios e `data_kind=synthetic`. Integração real depende de aprovação de fonte, licença/base de uso, cobertura e método de obtenção.
- **Motivo:** desacoplar produto/engenharia de aquisição incerta e impedir dados não autorizados.
- **Consequência:** resultados iniciais não representam atletas reais e precisam de banner visível.

## ADR-003 — Unidade de ranking e identidade

- **Status:** aceita
- **Data:** 2026-08-15
- **Decisão:** ranking opera sobre `player_season_id` (jogador-equipe-competição-temporada/escopo); pessoa é `player_id`. Transferências preservam spells e podem ter agregado `season_total` explícito.
- **Motivo:** minutos, clube e métricas mudam no tempo; uma linha por pessoa seria ambígua.
- **Consequência:** perfil por pessoa requer temporada e possivelmente clube; endpoint canônico usa player-season.

## ADR-004 — Ausência é nula, não zero

- **Status:** aceita
- **Data:** 2026-08-15
- **Decisão:** dado ausente permanece `null` com `coverage_status` e limitação. Score só renormaliza pesos se configuração versionada permitir e sempre expõe pesos efetivos.
- **Motivo:** zero é desempenho observado; confundir ausência distorce ranking.
- **Consequência:** API/UI devem tratar estados parciais e o pipeline pode deixar score indisponível.

## ADR-005 — Scores, pesos e incerteza

- **Status:** aceita
- **Data:** 2026-08-15
- **Decisão:** cinco dimensões com pesos iniciais 35/25/15/15/10 são hipótese configurável. Opportunity combina desempenho, idade/potencial, consistência, confiança e custo/proxy, expondo decomposição. Escala de scores `0..100`; confiança `0..1`.
- **Motivo:** interpretabilidade e experimentação controlada.
- **Consequência:** cada ranking carrega versões/config hash e não pode ser descrito como causal.

## ADR-006 — Grupo de referência e mínimo de minutos

- **Status:** aceita com calibração pendente
- **Data:** 2026-08-15
- **Decisão:** percentis iniciais usam liga + temporada + função/posição comparável; filtro padrão de elegibilidade usa 900 minutos, configurável. Shrinkage trata amostras pequenas, inclusive quando o usuário reduz o filtro.
- **Motivo:** comparabilidade funcional e redução de ruído.
- **Consequência:** grupos pequenos diminuem confiança; regra final de função e hiperparâmetros dependem de validação.

## ADR-007 — Separação entre performance e acessibilidade

- **Status:** aceita
- **Data:** 2026-08-15
- **Decisão:** desempenho não inclui custo; opportunity combina o desempenho com valor/custo/proxy. Todo proxy é rotulado como tal e inclui confiança, data e fonte.
- **Motivo:** evitar que ausência ou estimativa de preço contamine interpretação esportiva.
- **Consequência:** opportunity pode ficar nulo ou ter baixa confiança sem indicador defensável.

## ADR-008 — Versionamento e publicação atômica

- **Status:** aceita
- **Data:** 2026-08-15
- **Decisão:** toda resposta de ranking/perfil expõe `ranking_version`, composta por versões de dataset, features, modelo e configuração. A versão só é ativada após checks e manifesto concluídos.
- **Motivo:** reprodutibilidade e prevenção de leituras parcialmente atualizadas.
- **Consequência:** pipeline precisa de staging e ponteiro de versão ativa.

## ADR-009 — Avaliação temporal obrigatória

- **Status:** aceita
- **Data:** 2026-08-15
- **Decisão:** baseline e candidato treinam em temporadas anteriores e avaliam em posterior, registrando split e evitando features futuras. Modelo candidato só substitui baseline após justificativa quantitativa e qualitativa.
- **Motivo:** reduzir vazamento e testar generalização temporal.
- **Consequência:** cobertura curta pode inviabilizar afirmações fortes; isso será uma limitação explícita.

## ADR-010 — API versionada como fronteira

- **Status:** aceita
- **Data:** 2026-08-15
- **Decisão:** API `/api/v1` e OpenAPI são a fronteira entre web e serviços. A UI não recalcula scores.
- **Motivo:** uma única implementação das regras e compatibilidade testável.
- **Consequência:** breaking changes exigem nova versão ou migração coordenada.

## ADR-011 — JSON é o substrato publicado da vertical atual

- **Status:** aceita para a Fase 1; migração analítica pendente
- **Data:** 2026-08-15
- **Decisão:** a vertical auditada publica e serve `data/processed/current/dataset.json`,
  gerado a partir das fixtures JSON. Parquet + DuckDB continua sendo o alvo analítico da
  ADR-001, mas não deve ser anunciado como capacidade ativa enquanto não houver loader,
  views, validação e teste ponta a ponta conectados à API.
- **Evidência:** `backend/app/repository.py` implementa a leitura ativa do snapshot JSON;
  `scripts/analytical_pipeline.py` e as dependências DuckDB/PyArrow materializam um sidecar
  Parquet/DuckDB determinístico, ainda não consumido pela API; `Makefile` publica e valida o
  dataset JSON usado pelo runtime.
- **Motivo:** registrar o estado real evita divergência entre arquitetura aspiracional,
  runtime e operação local, sem alterar o contrato canônico.
- **Consequência:** o trecho `fixture -> Parquet/DuckDB` possui prova executável isolada, mas a
  integração `Parquet/DuckDB -> API -> web` permanece pendência arquitetural; qualquer ativação
  deve gerar novo impacto em Dados, Backend, contratos executáveis e QA.

## ADR-012 — Fluxo Produto → Arquitetura → Dados/ML → Backend → Frontend → QA

- **Status:** aceita
- **Data:** 2026-08-15
- **Decisão:** Produto/SDD define PRD, UI spec e critérios de aceite; Arquitetura registra
  fronteiras, contratos, dependências e ADRs; Dados/ML produz fixtures, qualidade,
  features, modelo e proveniência; Backend publica projeções, erros e OpenAPI; Frontend
  consome somente a API e materializa estados; QA valida o conjunto e decide o gate.
- **Motivo:** manter ownership e ordem de dependências explícitos, evitando que UI ou
  serviços criem semânticas fora dos contratos.
- **Consequência:** cada handoff deve citar artefatos e testes; uma etapa não pode fechar
  lacuna da etapa anterior por inferência silenciosa. Mudanças que cruzem fronteiras
  exigem impacto explícito nos consumidores.

## ADR-013 — Ausência de Git/worktrees é risco operacional para rastreabilidade

- **Status:** aceita como risco aberto
- **Data:** 2026-08-15
- **Decisão:** esta cópia não tem repositório Git nem worktrees verificáveis. Nenhum release,
  parecer de reprodutibilidade ou handoff deve inventar commit/hash; até SCM e isolamento
  serem restaurados, a identificação de revisão é “não disponível”.
- **Evidência:** `git rev-parse --show-toplevel` e `git worktree list` falham na raiz
  auditada.
- **Motivo:** sem revisão identificável não há rollback confiável, isolamento entre
  agentes, comparação de mudanças ou prova do conjunto exato que gerou um artefato.
- **Consequência:** o risco deve aparecer no runbook/aceite operacional; não altera API,
  contrato de dados ou código nesta rodada.

## ADR-014 — Semântica mínima que a UI pode assumir

- **Status:** aceita com lacunas de produtor
- **Data:** 2026-08-15
- **Decisão:** a UI pode assumir `data_kind`, `ranking_version`, `sample_confidence`,
  `coverage`, `limitations` e, por métrica, `null`, `coverage_status`, `unit` e
  `reference_group_id` somente quando presentes no envelope/API. `data_origin` e
  `is_synthetic` são marcadores auxiliares e não substituem `data_kind`. Proxy de
  acessibilidade deve ser distinguido de preço/valor e sua confiança não substitui a
  confiança da amostra. Missing nunca é zero. Entre grupos diferentes, percentis mantêm
  o grupo de referência original; scores só são comparáveis com o mesmo
  `feature_profile_id`, sem alegar ajuste de força de liga.
- **Evidência:** `docs/api-contract.md`, `docs/data-contract.md`, respostas auditadas de
  metadata/profile/comparison e `docs/ui-spec.md` §4/§7. A resposta runtime auditada ainda
  pode deixar `accessibility` nulo mesmo com `cost_relative_score` no artefato.
- **Motivo:** impedir que o consumidor preencha campos ausentes, converta proxy em preço,
  confunda confiança ou apresente comparação cross-group como equivalência.
- **Consequência:** a UI spec deve manter estados de indisponibilidade e avisos. O produtor
  precisa alinhar OpenAPI, envelope de erro, acessibilidade e cobertura contextual antes
  de transformar essas lacunas em garantias de interface.

## Questões que exigem evidência antes de decisão

- Fonte(s) real(is), licença/base de uso, custo, cobertura e permissão de redistribuição.
- Regra operacional de centroavante quando a fonte não oferece minutos por posição.
- Método e evidência para ajuste entre ligas.
- Definição do alvo do modelo candidato e métrica de sucesso esportivamente válida.
- Política de conversão monetária e proxy de acessibilidade defensável.
- Necessidade de PostgreSQL, autenticação e deploy após validar uso local.
