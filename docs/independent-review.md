# Revisão Independente — Radar do 9

## Estado do parecer

**Parecer do reteste independente Gate 2 (2026-08-15 23:35:20 -03): APROVADO COM RESSALVAS.** Os seis ACs do escopo Gate 2 têm evidência reproduzida, não há achado S0/S1 aberto e as ressalvas operacionais S3 estão registradas ao final deste documento. O parecer inicial de descoberta permanece como histórico do ciclo anterior.

Revisor: agente independente de Qualidade e Integração  
Escopo inicial: premissas de produto, dados, metodologia, segurança e reprodutibilidade  
Independência: o revisor não é proprietário de código, dados, modelo ou UX; seus arquivos de responsabilidade são apenas este relatório e `docs/quality-plan.md`.

## 1. Teses que precisam ser provadas

1. “Centroavante” possui definição operacional replicável entre três ecossistemas de dados, inclusive casos ambíguos.
2. As fontes têm direito de uso compatível, cobertura comparável e estabilidade suficiente para reprodução.
3. Métricas desejadas existem com definições equivalentes; nomes iguais não garantem eventos iguais.
4. Um ranking dentro de cada liga pode apoiar “subvalorização” entre ligas sem criar falsa comparabilidade.
5. O proxy de acessibilidade mede algo distinto do próprio desempenho; caso contrário, o índice é circular.
6. O ajuste de liga é estimável com apenas três temporadas e explicita sua incerteza.
7. Shrinkage, percentis e filtro de 900 minutos não eliminam viés de seleção ou sobrevivência.
8. Um score ponderado é estável o bastante para ordenar jogadores e honesto o bastante para mostrar empates/incerteza.
9. Validação temporal mede um alvo observável e disponível depois da predição, não uma narrativa retroativa.
10. O produto torna impossível confundir demonstração sintética, proxy e dado real observado.

## 2. Registro inicial de riscos

| ID | Sev. | Risco / falha possível | Como detectar | Mitigação / evidência exigida | Estado |
|---|---|---|---|---|---|
| R-01 | S0 | Fonte sem licença/termos compatíveis ou scraping indevido | revisão de fonte, termos, método e amostra | aprovação explícita por fonte; ingestão reproduzível e respeitosa | Aberto |
| R-02 | S0 | Fixture/sintético exibido como dado real | flags divergentes, nomes sentinela, E2E sem banner | proveniência em arquivo/API/UI e bloqueio de publicação | Aberto |
| R-03 | S0 | Leakage por agregação, preço posterior, normalização ou seleção | auditoria de `available_at`, folds e joins | snapshots temporais; assertivas de corte; pipeline fit apenas no treino | Aberto |
| R-04 | S1 | Pontas/meias classificados como centroavantes | amostra manual estratificada e casos fronteira | taxonomia, posição original, regra versionada e ambiguidade explícita | Aberto |
| R-05 | S1 | Definições estatísticas incompatíveis entre fontes/ligas | dicionários, distribuição e reconciliação amostral | contratos por fornecedor e recusa de mistura sem mapeamento validado | Aberto |
| R-06 | S1 | Missing tratado como zero, favorecendo/prejudicando ligas | perfil de nulos e testes de mutação | nullable explícito, flags de imputação e análise de sensibilidade | Aberto |
| R-07 | S1 | Amostra mínima/shrinkage cria falsa confiança | curva score/confiança por minutos | limiar configurável, prior documentado, intervalo/nível de confiança | Aberto |
| R-08 | S1 | Transferências ou calendários duplicam minutos/jogadores | reconciliação por jogador-temporada-liga-clube | identidade estável, regras de agregação e constraints | Aberto |
| R-09 | S1 | “Subvalorizado” sem valor/custo real vira promessa enganosa | inspecionar rótulos, fórmula e correlação proxy-score | chamar de proxy, decompor e limitar conclusão na UI | Aberto |
| R-10 | S1 | Ajuste entre ligas não identificável ou circular | ablação, intervalos e revisão de features | versão sem ajuste como referência; incerteza e fallback explícitos | Aberto |
| R-11 | S1 | Baseline e candidato comparados em universos/splits distintos | hashes, IDs e folds | mesmo conjunto, target, janela e métrica; teste pareado quando cabível | Aberto |
| R-12 | S1 | Score muda materialmente com pequenos pesos/erros | análise de sensibilidade e bootstrap de ranks | mostrar faixa/estabilidade; evitar falsa precisão | Aberto |
| R-13 | S1 | OpenAPI, backend e frontend discordam | contract tests e diff runtime | contrato versionado, geração/validação em CI | Aberto |
| R-14 | S1 | Filtro/paginação altera universo ou ordem incorretamente | propriedades e E2E combinado | ordenação determinística, total e query efetiva retornados | Aberto |
| R-15 | S2 | Confiança vira “probabilidade de sucesso” sem calibração | revisão de copy e payload | nome e definição explícitos; não usar `%` se não for probabilidade | Aberto |
| R-16 | S2 | Gráficos inacessíveis ou ranking inviável em mobile | axe, teclado, leitores e viewport | tabela/descrição alternativa, foco, contraste e responsividade | Aberto |
| R-17 | S1 | Execução depende de segredo ou passo manual oculto | clean-room seguindo runbook | fixtures locais, `.env.example`, lockfiles e comandos completos | Aberto |
| R-18 | S1 | Segredo, stack trace ou consulta ilimitada expostos | secret scan, fuzz de entrada e erros | config segura, limites, validação e sanitização | Aberto |
| R-19 | S2 | Três “últimas temporadas completas” interpretadas errado | calendário por país e data de corte | manifesto e regra por competição, sem depender do ano civil | Aberto |
| R-20 | S1 | Valor de mercado posterior ao período vaza o alvo | comparar datas de observação e predição | snapshots de valor; indisponível quando não observável no corte | Aberto |

## 3. Perguntas adversariais por domínio

### Produto

- Qual decisão humana o ranking melhora e qual decisão ele explicitamente não autoriza?
- “Oportunidade” significa baixa avaliação de mercado, custo de aquisição, salário, reconhecimento ou combinação? Há unidade e data?
- Como o usuário distingue dado observado, estimado, imputado e proxy em cada tela?
- Empates e diferenças dentro da incerteza são mostrados como equivalentes ou como ordem precisa?
- Quais ligas/temporadas/métricas ficam ausentes e como isso altera a comparabilidade?

### Dados

- A mesma identidade sobrevive a acentos, homônimos, transferências e IDs diferentes por fornecedor?
- Temporada representa calendário da competição ou ano? Partidas de playoffs contam?
- Minutos e eventos vêm do mesmo universo de partidas?
- O denominador por 90 e a definição de titularidade são comparáveis?
- A posição é fonte declarada, escalação observada ou inferência? Quem trata a ambiguidade?
- A licença permite armazenamento, transformação e exibição ao usuário?

### Metodologia

- Qual é o alvo do modelo candidato? Se não há alvo validável, por que chamá-lo de modelo treinado?
- O baseline simples é definido antes dos resultados do candidato?
- Percentis são recalculados apenas com informação disponível no corte?
- Como jogadores de clubes fortes deixam de ser premiados apenas por contexto do time?
- Pesos 35/25/15/15/10 produzem dupla contagem entre métricas correlacionadas?
- A penalização por idade é empiricamente validada ou apenas preferência de produto?
- O ajuste por liga usa transferências/competições comuns sem vazamento e com amostra suficiente?
- Como o desempenho é avaliado quando a fonte de valor de mercado também reage ao mesmo desempenho?

### Engenharia e segurança

- O artefato do ranking registra código, dados, configuração e timestamp de corte?
- O sistema falha fechado quando esquema/proveniência divergem?
- Parâmetros de filtro têm limites e enums? Ordenação aceita apenas campos permitidos?
- É possível reproduzir tudo offline com fixture sem credenciais?
- Logs e erros omitem segredos, URLs assinadas e caminhos sensíveis?

## 4. Checklist de revisão cruzada

### Antes de revisar

- [ ] Congelar hash do código, dados, configuração e contratos.
- [ ] Receber declaração do autor: arquivos, testes, riscos e decisões.
- [ ] Mapear a entrega aos `AC-*` de `docs/quality-plan.md`.
- [ ] Confirmar que o revisor não implementou a área avaliada.

### Especificação e contratos

- [ ] Requisitos centrais são testáveis e sem termos indefinidos.
- [ ] Campos têm tipo, unidade, nullability, granularidade e proveniência.
- [ ] Erros, paginação, ordenação e filtros estão especificados.
- [ ] Alterações semânticas aparecem em decisões e versão.

### Dados

- [ ] Fonte, termos, cobertura, atualização e hash estão no manifesto.
- [ ] Sintético/real/misto é inequívoco em todas as camadas.
- [ ] Identidade, posição, temporada e transferências têm casos de teste.
- [ ] Missingness é perfilada por liga/temporada e não vira zero silencioso.
- [ ] Invariantes e reconciliação de contagem passam.

### Modelo

- [ ] Target, data de predição e `available_at` de features são explícitos.
- [ ] Split temporal precede fit, imputação, scaling, percentis e tuning.
- [ ] Baseline usa o mesmo universo e métrica.
- [ ] Resultados têm variância, cortes por subgrupo e ablação.
- [ ] Score, pesos, shrinkage, confiança e ajuste de liga são reproduzíveis.
- [ ] Explicação por atleta recompõe o valor publicado.
- [ ] Limitações e ausência de causalidade aparecem no produto.

### Aplicação

- [ ] Ranking, perfil, filtros e comparação respeitam o contrato.
- [ ] Estados loading/error/empty/missing/synthetic são testados.
- [ ] Origem, período, atualização, cobertura, confiança e limitações são visíveis.
- [ ] Teclado, foco, nomes acessíveis, contraste e mobile foram verificados.
- [ ] API valida entrada, limita carga e não revela internals.

### Reprodutibilidade e fechamento

- [ ] Ambiente limpo executa apenas instruções do runbook.
- [ ] Lockfiles, seeds, versões e tolerâncias estão registrados.
- [ ] Todos os comandos do gate retornam zero e geram evidência persistida.
- [ ] S0/S1 estão encerrados; exceções S2 têm aceite, dono e prazo.
- [ ] Reteste foi feito pelo revisor, não apenas relatado pelo autor.

## 5. Protocolo de independência

- Separar descoberta de achados da negociação de solução.
- Não reduzir severidade apenas porque a correção é custosa ou o prazo é curto.
- Não aceitar screenshot como evidência única quando o comportamento é automatizável.
- Selecionar também amostras aleatórias e de cauda, não apenas exemplos escolhidos pelo autor.
- Registrar falsos positivos e limitações do próprio teste.
- Se o revisor precisar corrigir código, outra pessoa deve revisar essa correção e o parecer deve declarar a exceção.
- Reabrir aprovação quando mudarem fonte, universo, fórmula, pesos, posição, unidade, contrato ou data de corte.

## 6. Critério do parecer final

O parecer final terá uma das formas:

- **Aprovado:** todos os requisitos aplicáveis possuem evidência reproduzida e não há S0/S1 aberto.
- **Aprovado com ressalvas:** não há S0/S1; S2 aceitos estão descritos com impacto, dono e prazo.
- **Reprovado:** existe S0/S1, evidência obrigatória ausente ou o runbook não reproduz o produto.

O relatório final deve anexar a matriz `AC-*` preenchida, comandos e resultados, versões, achados, retestes, riscos residuais e limites de cobertura. Até lá, nenhum resultado inicial constitui aprovação implícita.

## 7. Reteste independente Gate 2 — 2026-08-15

**Ambiente:** America/Sao_Paulo; Python 3.14.5; Node v24.15.0; npm 11.12.1; somente dados sintéticos. **Git/commit SHA: não disponível nesta cópia; esta limitação impede associar o parecer a uma revisão SCM específica.** Não houve edição manual de código, contrato, dado ou outro documento; o runner Playwright atualizou apenas seu metadata gerado `frontend/test-results/.last-run.json`.

### Comandos e resultados reproduzidos

| Comando | Resultado independente |
|---|---|
| `make test-unit` | 55 passed; Starlette deprecation e avisos de cache sem permissão de escrita |
| `make test-contract` | validação de dados + 21 passed |
| `make test-integration` | 5 passed |
| `.venv/bin/python -m pytest -q tests/ml tests/data` | 23 passed |
| `make data-validate` | passou; publicação sintética validada |
| `make lint` | passou; lint e typecheck concluídos |
| `npm run build` em cópia temporária sem artefatos do projeto | passou; build Next/Turbopack concluído |
| `npm audit --json` | 0 vulnerabilidades |
| `npm test` | 7 passed; 2 full-stack opt-in skipped |
| `RUN_FULL_STACK_E2E=1 PLAYWRIGHT_BASE_URL=http://localhost:3000 npx playwright test e2e/full-stack.spec.ts --workers=1` | 2 passed: ranking→comparação e ranking→perfil contra API real |

`make build` no diretório original foi impedido apenas por `EPERM` ao escrever `.next/trace`; o mesmo build foi reproduzido com sucesso em cópia temporária. `make data-fixture` não foi executado no diretório do projeto para não sobrescrever artefatos; a construção determinística foi verificada em memória duas vezes (`deterministic=True`, 45 player-seasons, 33 rankings).

### Matriz de aceite

| AC | Status | Evidência independente | Lacuna / severidade |
|---|---|---|---|
| **AC-05** | **Comprovado** | Teste HTTP parametrizado cobre 899/900/901 com totais 33/33/30; configuração default 900 e filtros full-stack reproduzidos. | Nenhuma lacuna funcional observada. |
| **AC-06** | **Comprovado** | Testes ML/dados cobrem fórmula, arredondamento e zero minuto; cadeia API→perfil verificada com `per90_api=0.4004449388` e esperado `0.40044494`. | Nenhuma lacuna funcional observada. |
| **AC-07** | **Comprovado** | Teste de recomposição confirma `non_penalty_goals = goals - penalty_goals`; API→perfil retornou 3.0 e 3.0, com não-negatividade. | Nenhuma lacuna funcional observada. |
| **AC-16** | **Comprovado** | E2E fixture cobre ranking, perfil, filtros, ordenação, paginação, teclado, mobile, axe e comparação; full-stack real cobre ranking→comparação e ranking→perfil. | Nenhuma lacuna funcional observada. |
| **AC-19** | **Comprovado** | Runtime OpenAPI idêntico a `docs/openapi.json`; 21 contract tests verificam envelopes, respostas, erros e schemas explícitos. | Nenhuma lacuna funcional observada. |
| **AC-21** | **Comprovado** | Loader/API rejeitam marcador ausente, divergente, misto e snapshot desconhecido; E2E negativo cobre proveniência ausente/divergente e banner fail-closed. | Nenhuma lacuna funcional observada. |

### Achados do reteste

- **S0:** nenhum.
- **S1:** nenhum.
- **S2:** nenhum achado aberto do escopo Gate 2.
- **S3:** avisos Starlette deprecado, cache pytest sem escrita no sandbox, `NO_COLOR`/Playwright e ausência de Git/commit SHA para rastreabilidade operacional.

### Decisão

**Gate 2: APROVADO COM RESSALVAS.** A decisão é válida para a fixture sintética e o ambiente local reproduzido. As ressalvas S3 não alteram a semântica dos ACs, mas a limitação de SCM deve ser resolvida antes de uma release que exija rastreabilidade de revisão.
