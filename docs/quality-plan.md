# Plano de Qualidade e Integração — Radar do 9

## 1. Propósito e autoridade

Este plano define evidências mínimas, testes e gates para aceitar o MVP. Ele não valida a qualidade futebolística de um jogador nem transforma o ranking em recomendação determinística. A revisão independente pode bloquear uma fase quando uma evidência obrigatória estiver ausente, ainda que a implementação pareça funcionar visualmente.

Princípios:

- Toda afirmação exibida deve ser rastreável a fonte, versão de dados e transformação.
- Dados sintéticos são aceitáveis no desenvolvimento, mas devem estar marcados em arquivo, API e interface.
- Ausência de dado não é zero; imputação exige indicador, justificativa e teste.
- Testes verificam invariantes e comportamento, não apenas snapshots.
- A validação final parte de ambiente limpo e segue somente o runbook.
- Exceções precisam de responsável, prazo, risco residual e decisão registrada.

## 2. Níveis de severidade

| Nível | Definição | Efeito no gate | Exemplos |
|---|---|---|---|
| S0 — crítico | Pode apresentar dado falso/ilegal, vazar segredo ou invalidar integralmente o resultado | Bloqueia entrega | sintético como real; credencial versionada; leakage temporal; fonte sem direito de uso |
| S1 — alto | Viola requisito central ou produz ranking materialmente incorreto | Bloqueia fase | posição incorreta; contrato incompatível; cálculo por 90 errado; filtros incorretos |
| S2 — médio | Degrada interpretação, acessibilidade ou robustez sem invalidar todo o produto | Exige correção ou exceção formal | estado vazio ruim; explicação incompleta; contraste inadequado |
| S3 — baixo | Melhoria localizada sem impacto relevante na decisão | Pode virar pendência | texto, organização ou otimização pequena |

## 3. Matriz rastreável de aceite

Identificadores `AC-*` devem aparecer no nome ou metadado dos testes relevantes.

| ID | Requisito | Evidência esperada | Teste mínimo | Bloqueia |
|---|---|---|---|---|
| AC-01 | Execução local reproduzível | `docs/runbook.md`, lockfiles, versões e log de execução limpa | bootstrap + testes em ambiente limpo | Final |
| AC-02 | Cobertura Argentina, Colômbia e Uruguai, ou ausência explicada | manifesto por liga/temporada com fonte, cobertura e motivo de lacuna | validação de cobertura + inspeção da UI | Produto |
| AC-03 | Centroavantes legítimos | regra de elegibilidade versionada, posição original e posição canônica | casos fronteira de ponta/meia/segundo atacante | Dados |
| AC-04 | Três últimas temporadas completas preferencialmente | calendário de corte e manifesto de temporadas | rejeitar temporada incompleta não sinalizada | Dados |
| AC-05 | Mínimo inicial de 900 minutos configurável | configuração e valor efetivo retornado pela API | limites 899/900/901 e alteração de configuração | Vertical |
| AC-06 | Métricas por 90 corretas | fórmula e unidades no contrato | casos conhecidos, zero minuto e arredondamento | Dados |
| AC-07 | Gols com e sem pênalti separados | campos e proveniência | `non_penalty_goals = goals - penalty_goals`, sem negativos | Dados |
| AC-08 | Percentis por posição, temporada e liga | partição registrada e amostra do grupo | grupos pequenos, empates e extremos | Modelo |
| AC-09 | Idade, liga, minutos e amostra considerados | decomposição do score e metodologia | sensibilidade e monotonicidade esperada | Modelo |
| AC-10 | Índice interpretável e pesos configuráveis 35/25/15/15/10 | arquivo de configuração, versão e decomposição por dimensão | soma de pesos, recomposição do total, alteração controlada | Modelo |
| AC-11 | Shrinkage/confiança para poucos minutos | fórmula, hiperparâmetro e gráfico/teste de sensibilidade | mesma taxa com 900 vs. 3000 min não gera confiança igual | Modelo |
| AC-12 | Ajuste entre ligas explicita incerteza | método, intervalo/confiança e ablação | comparação ajustado/não ajustado; liga sem amostra suficiente | Modelo |
| AC-13 | Validação temporal sem leakage | datas de corte, splits e inventário de features | assertar `max(train_time) < min(test_time)` e disponibilidade temporal | Modelo |
| AC-14 | Baseline e candidato reproduzíveis | métricas, seeds, versões, artefatos e decisão | rerun dentro de tolerância documentada | Modelo |
| AC-15 | Acessibilidade/custo identificado como dado ou proxy | nome, fórmula, moeda/data/fonte e aviso de proxy | missing, moeda divergente e ausência de valor | Produto |
| AC-16 | Ranking, filtros, comparação e perfil | especificação e evidência E2E | liga, temporada, idade, minutos, perfil; comparação se no escopo do gate | Produto |
| AC-17 | Explicação de oportunidade | decomposição, confiança e limitações por jogador | recompor score e testar missingness | Produto |
| AC-18 | Fonte, cobertura, atualização, confiança e limitações visíveis | UI + resposta de API + manifesto | E2E e contrato | Produto |
| AC-19 | Contratos OpenAPI e esquema canônico coerentes | spec gerada e fixtures válidas | contract test produtor/consumidor | Vertical |
| AC-20 | Dados ausentes nunca inventados | política de missingness e campos nullable | mutações com `null`, ausência de coluna e sentinelas | Dados |
| AC-21 | Sintético nunca apresentado como real | `data_origin`, `is_synthetic` e banner persistente | teste negativo em API e E2E | Todas |
| AC-22 | Segurança básica e nenhum segredo | inventário de configuração | secret scan, dependências e entradas inválidas | Final |
| AC-23 | Responsividade e acessibilidade | relatório de viewport/teclado/axe | 360px, desktop, teclado e axe sem violações críticas | Final |
| AC-24 | Desempenho básico | orçamento registrado e relatório | p95 de API e render do ranking com fixture de volume | Final |
| AC-25 | Revisão independente concluída | `docs/independent-review.md` com achados e evidências | todos S0/S1 encerrados | Final |

## 4. Estratégia de testes

### 4.1 Dados e linhagem

- Testar esquema, tipos, chaves, unicidade de jogador-temporada-liga-clube e limites físicos.
- Reconciliar contagens por estágio: bruto, normalizado, elegível e publicado.
- Verificar `minutes >= 0`, estatísticas de contagem não negativas e taxas coerentes com minutos.
- Detectar duplicidade por identidade e colisões de nomes; identidade não pode depender apenas do nome.
- Manter manifestos imutáveis com fonte, licença/termos, data de extração, cobertura, hash e flag sintética.
- Fazer testes de mutação com colunas ausentes, tipo incorreto, sentinelas (`-`, `N/A`, `0`) e registros duplicados.

### 4.2 Unitários

- Fórmulas por 90, gols sem pênalti, conversão, percentis, shrinkage e cada dimensão do índice.
- Elegibilidade por posição e minutos, parsing de temporada e cálculo de idade na data de referência.
- Ordenação determinística e regras de desempate.
- Serialização de nulos e sinalização de proxy/sintético.

### 4.3 Contrato

- Validar fixtures e respostas contra o esquema canônico e OpenAPI.
- Executar teste produtor/consumidor para ranking, perfil, metadados e erros.
- Falhar em breaking changes não versionadas: remoção, renomeação, tipo/nullability, unidade ou semântica.
- Comparar a OpenAPI gerada em runtime com a versão comprometida.

### 4.4 Integração

- Fixture → ingestão → features → artefato de ranking → API → frontend.
- Filtros combinados e paginação preservam contagem, ordenação e universo elegível.
- Perfil recompõe exatamente o score publicado, dentro da tolerância definida.
- Dados ausentes atravessam a pilha como indisponíveis e geram explicação, não zero implícito.

### 4.5 E2E e interface

Jornadas mínimas:

1. Abrir ranking e identificar claramente que a fixture é sintética.
2. Filtrar por cada liga, temporada, faixa de idade, minutos e perfil.
3. Abrir um atleta, verificar origem, período, confiança, limitações e decomposição.
4. Comparar atletas quando a funcionalidade entrar no gate do produto.
5. Simular API indisponível, lista vazia, campo ausente e carregamento lento.
6. Navegar somente por teclado, conferir foco, nomes acessíveis e leitura de gráficos/tabelas.

### 4.6 Modelo e estatística

- Teste temporal que falha se qualquer feature usa informação posterior à data de corte.
- Comparação contra baseline simples no mesmo split e universo; relatar intervalo/variância, não só média.
- Backtest por liga, temporada, idade e faixa de minutos para revelar desempenho desigual.
- Ablation dos componentes e análise de sensibilidade dos pesos.
- Repetibilidade com seeds fixas e tolerâncias numéricas registradas.
- Testes de invariantes: mais minutos não reduz confiança; missing não melhora score por acidente; mudança de escala/unidade é detectada.

### 4.7 Segurança, privacidade e supply chain

- Secret scan, dependências vulneráveis, CORS restritivo na configuração publicada e validação de parâmetros.
- Limites para paginação e consultas; respostas de erro sem stack trace ou caminhos locais.
- Somente dados profissionais necessários, com fonte e base legal/termos documentados.
- Nenhum scraping autenticado ou contrário a termos entra no pipeline aprovado.

### 4.8 Performance básica

Orçamentos iniciais, a confirmar após a vertical:

- API de ranking: p95 ≤ 500 ms local com fixture de 10 mil linhas, após warm-up.
- API de perfil: p95 ≤ 300 ms local.
- Interação principal do ranking: sem bloqueio perceptível e sem regressão maior que 20% entre releases.
- Bundle e métricas web devem ser registrados; não usar um limite sem ambiente/hardware documentados como promessa de produção.

## 5. Testes adversariais obrigatórios

### Dados sintéticos apresentados como reais

- Inserir fixture sintética e exigir `is_synthetic=true`, `data_origin=synthetic_fixture` e banner visível.
- O pipeline deve rejeitar publicação como real quando manifesto, arquivo e configuração divergem.
- Procurar nomes/valores sentinela conhecidos da fixture no artefato de release.
- Um único registro sintético contamina o dataset publicado: a UI deve sinalizar dataset misto ou o build deve falhar.

### Leakage temporal

- Registrar `available_at` para fonte/feature, não inferir disponibilidade apenas pela temporada.
- Bloquear feature cujo `available_at` exceda a data de predição.
- Recalcular features por snapshot; comparar com cálculo global para detectar agregações que olham o futuro.
- Auditar joins, normalizações, imputações, percentis e seleção de hiperparâmetros dentro de cada fold temporal.

### Posição incorreta

- Preservar posição original, fonte e regra que gerou a posição canônica.
- Criar casos ambíguos e exigir estado `unknown/ambiguous`, nunca coerção silenciosa.
- Amostrar manualmente líderes e cauda do ranking; medir taxa de discordância por liga.
- Impedir que a própria performance usada no score seja o único rótulo de posição.

### Amostra pequena

- Testar fronteiras do mínimo, transferências entre clubes, soma de minutos e aparições sem minutos.
- Comparar estimativas cruas e ajustadas em múltiplas exposições.
- Exigir confiança menor e aviso explícito quando a amostra está próxima do mínimo.

### Missingness

- Perfil de nulos por fonte/liga/temporada/métrica antes e depois de cada transformação.
- Testar `null`, coluna ausente, zero legítimo e sentinela textual separadamente.
- Proibir imputação silenciosa; toda imputação deve ter flag por registro e análise de sensibilidade.
- Verificar se ausência correlaciona com liga, posição ou desempenho e pode enviesar o ranking.

### Inconsistência de contratos

- Golden fixtures validadas simultaneamente pelo produtor e consumidor.
- Testes de mutação para remoção/renomeação, tipo, nullability, unidade e enum.
- Falhar CI se OpenAPI runtime divergir do artefato versionado ou se frontend consumir campo não declarado.

## 6. Gates por fase

Os comandos abaixo são a interface de qualidade requerida. A implementação pode usar outras ferramentas internamente, mas deve expor estes alvos estáveis no `Makefile`; antes disso, o gate permanece não executável e não aprovado.

### Gate 1 — Descoberta

Comando: `make docs-check`

Artefatos: PRD, arquitetura, contratos iniciais, metodologia, decisões, status, runbook, pesquisa de fontes, este plano e revisão independente inicial.

Passa quando: requisitos possuem IDs, fonte candidata tem situação legal/cobertura/custo, contratos definem unidades/nullability/proveniência, riscos S0/S1 têm mitigação e dono.

### Gate 2 — Vertical funcional

Comandos: `make bootstrap`, `make test-unit`, `make test-contract`, `make test-integration`, `make test-e2e-fixture`.

Artefatos: fixture marcada, esquema canônico, OpenAPI, ranking e perfil conectados, relatórios de teste.

Passa quando: AC-05, AC-06, AC-07, AC-16 (ranking/perfil), AC-19 e AC-21 estão verdes; zero S0/S1 aberto.

### Gate 3 — Dados e modelo

Comandos: `make data-validate`, `make model-reproduce`, `make test-model`, `make audit-model`.

Artefatos: manifestos, relatórios de qualidade/missingness, baseline, candidato, splits temporais, versões de dados/features, decomposição e auditoria.

Passa quando: AC-03–04, AC-08–14 e AC-20 têm evidência; leakage adversarial falha corretamente; escolha frente ao baseline é justificada; zero S0/S1 aberto.

### Gate 4 — Produto

Comandos: `make test-contract`, `make test-integration`, `make test-e2e`, `make test-a11y`.

Artefatos: relatório de cobertura real, capturas/trace E2E, relatório axe, estados de erro/vazio e explicabilidade.

Passa quando: AC-02, AC-15–18, AC-21 e AC-23 estão verdes; lacunas são visíveis; zero S0/S1 aberto.

### Gate 5 — Validação final

Comandos: `make clean-room-verify`, `make security-check`, `make perf-check`, `make verify`.

Artefatos: log datado de execução limpa, SBOM/dependências, secret scan, performance, matriz final e parecer independente.

Passa quando: todos os `AC-*` aplicáveis têm evidência; todos os comandos retornam zero; zero S0/S1; exceções S2 aceitas e registradas.

## 7. Relato e evidência

Cada execução deve registrar: commit ou hash do conteúdo, versão do dataset, ambiente, comando, duração, resultado e caminho do relatório. Cobertura de linhas não substitui cobertura de requisitos. Flaky tests são falhas até haver causa, dono e prazo.

Formato mínimo de achado:

| Campo | Conteúdo |
|---|---|
| ID/severidade | `REV-###`, S0–S3 |
| Requisito | `AC-*` relacionado |
| Evidência | arquivo, teste, resposta ou reprodução |
| Impacto | decisão ou usuário afetado |
| Reprodução | passos mínimos |
| Correção esperada | resultado observável, sem prescrever solução desnecessariamente |
| Estado/dono | aberto, corrigido, aceito; responsável |
| Reteste | comando, data e resultado |

## 8. Independência e sign-off

O revisor não aprova sua própria correção sem evidência automatizada e revisão cruzada quando a mudança for metodológica. O autor demonstra; o revisor reproduz. Aprovação é por requisito, não por reputação do autor. Mudanças em fórmula, universo, fonte, unidade ou semântica reabrem os testes relacionados mesmo após aprovação anterior.
