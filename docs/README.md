# Documentação

Este índice orienta a leitura; os documentos vinculados são as fontes de verdade de suas respectivas áreas.

## Estado e aceite

- [`status.md`](status.md) — fonte de verdade operacional, fases, evidências e ressalvas.
- [`independent-review.md`](independent-review.md) — parecer e reteste independente do Gate 2.
- [`quality-plan.md`](quality-plan.md) — gates, severidades, ACs e evidências mínimas.
- [`test-plan.md`](test-plan.md) — protocolo executável e matriz operacional do Gate 2.

Estado atual: Gate 2 aprovado com ressalvas S3, válido para a vertical local com dados sintéticos. Dados reais, baseline/validação temporal, instalação limpa final e revisões ampliadas permanecem fases posteriores conforme `status.md`.

## Produto e interface

- [`PRD.md`](PRD.md) — visão, usuários, escopo, jornadas, política de ausência e critérios de aceite.
- [`ui-spec.md`](ui-spec.md) — especificação compartilhada e testável de ranking, perfil, comparação, filtros, estados e acessibilidade.

## Contratos e arquitetura

- [`api-contract.md`](api-contract.md) — endpoints HTTP, query params, envelopes, erros e comparação.
- [`data-contract.md`](data-contract.md) — entidades canônicas, unidades, nullability, scores e proveniência.
- [`openapi.json`](openapi.json) — artefato OpenAPI versionado.
- [`architecture.md`](architecture.md) — componentes, fluxo de dados e dependências.
- [`decisions.md`](decisions.md) — decisões arquiteturais e de produto.

## Dados e metodologia

- [`data-sources.md`](data-sources.md) — política de fontes, licença e fixtures sintéticas.
- [`ml-methodology.md`](ml-methodology.md) — métricas, score, confiança, baseline e validação temporal.

## Operação

- [`runbook.md`](runbook.md) — pré-requisitos, instalação, comandos locais e troubleshooting.

Ao alterar uma área, consulte primeiro o documento fonte correspondente e preserve sua rastreabilidade. Alterações de contrato ou semântica exigem decisão registrada e testes de produtor/consumidor.
