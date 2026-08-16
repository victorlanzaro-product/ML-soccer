# Radar do 9 — Product Requirements Document

Status: **Fase 1 / contrato inicial**  
Última atualização: 2026-08-15  
Responsável: Produto e Arquitetura

## 1. Visão e problema

O Radar do 9 é uma ferramenta de apoio à decisão para scouts identificarem centroavantes potencialmente subvalorizados nas primeiras divisões de Argentina, Colômbia e Uruguai. A pergunta central é:

> Quais centroavantes apresentam desempenho esportivo superior ao custo, valor de mercado ou nível de reconhecimento atual?

O produto produz evidências comparáveis e explicáveis; não oferece certeza de contratação, previsão causal ou recomendação automática. Toda oportunidade deve expor os fatores favoráveis, a confiança da amostra, a cobertura e as limitações dos dados.

## 2. Usuários e trabalhos principais

- **Scout/analista:** criar uma shortlist, filtrar jogadores e entender rapidamente por que um atleta aparece bem classificado.
- **Gestor esportivo:** comparar alternativas e avaliar risco, idade, consistência e acessibilidade.
- **Analista de dados:** auditar a origem, cobertura, transformação, versão e método do ranking.

## 3. Escopo do MVP

### Incluído

- Primeiras divisões de Argentina, Colômbia e Uruguai.
- Preferencialmente as três últimas temporadas completas disponíveis por liga; o produto deve declarar cobertura efetiva e explicar lacunas.
- Centroavantes legítimos, identificados por posição canônica e evidência de minutos/função quando disponível; pontas e meias ofensivos não entram silenciosamente.
- Amostra mínima padrão de 900 minutos por jogador-temporada, configurável por filtro.
- Métricas por 90 minutos, percentis por liga, temporada e posição/função.
- Gols totais e sem pênaltis separados.
- Índice de desempenho interpretável e índice de oportunidade com decomposição.
- Valor de mercado/custo quando licenciado; na ausência, proxy de acessibilidade explicitamente rotulado.
- Ranking com filtros, página de perfil e comparação entre jogadores.
- Estados de carregamento, erro, ausência de resultado e indisponibilidade de métrica.
- Fonte, período, atualização, tipo de dado (real/sintético), confiança e limitações visíveis.

### Fora do escopo inicial

- Automação de contratação, recomendação determinística ou promessa de retorno financeiro.
- Projeções causais, dados pessoais sensíveis, vídeo proprietário e scouting ao vivo.
- Scraping contrário a termos de uso, autenticação, direitos autorais ou limites de acesso.
- Publicação/deploy externo, compra de dados ou serviços pagos sem autorização.

## 4. Experiência mínima

### Ranking

O usuário vê centroavantes ordenados por `opportunity_score`, com nome, idade, clube, liga, temporada, minutos, desempenho, oportunidade, confiança, indicador de acessibilidade e sinalização de dado sintético. Pode filtrar por liga, temporada, idade mínima/máxima, minutos mínimos e perfil/função; pode ordenar e paginar. Alterar um filtro atualiza resultados e a cobertura exibida.

### Perfil

O perfil exibe identidade, contexto de clube/liga/temporada, amostra, métricas disponíveis, percentis, cinco dimensões, decomposição do índice de oportunidade, razões textuais baseadas nos componentes, proveniência, confiança e limitações. Métricas ausentes aparecem como indisponíveis, nunca como zero.

### Comparação

O usuário seleciona de dois a quatro jogadores da mesma ou de diferentes ligas/temporadas. A interface mostra métricas comparáveis, contexto do grupo de referência e avisos quando cobertura/definição diferem.

## 5. Metodologia de produto

Dimensões e pesos iniciais, configuráveis e rotulados como hipótese:

| Dimensão | Peso inicial |
|---|---:|
| Finalização | 35% |
| Presença na área | 25% |
| Criação | 15% |
| Jogo físico | 15% |
| Jogo sem bola | 10% |

Regras obrigatórias:

- métricas de volume normalizadas por 90 minutos;
- métricas por 90 apenas com minutos positivos;
- shrinkage ou técnica equivalente para amostras pequenas;
- comparação entre funções semelhantes;
- ajuste entre ligas acompanhado de incerteza, nunca apresentado como equivalência exata;
- avaliação temporal: temporadas anteriores no treino, posterior no teste;
- baseline simples documentado e comparação reproduzível;
- registro de versão dos dados, features, configuração e resultado;
- índice de oportunidade combinando desempenho ajustado, idade/potencial, consistência, confiança e custo/valor relativo;
- explicação baseada nos componentes do cálculo, sem linguagem causal.

Definições matemáticas e avaliação pertencem a [ml-methodology.md](./ml-methodology.md). Contratos de campos pertencem a [data-contract.md](./data-contract.md).

## 6. Dados desejados e política de ausência

Conforme disponibilidade legal e contratual: gols, gols sem pênalti, xG, xG sem pênalti, assistências, xA, finalizações, finalizações no alvo, conversão, toques e finalizações na área, passes para finalização, duelos aéreos ganhos/tentados, retenção/perdas, pressões, recuperações ofensivas, jogos, titularidades, minutos, idade/data de nascimento, clube, liga, temporada e custo/valor/proxy.

Campos não fornecidos ficam `null` e geram cobertura parcial; não podem ser derivados sem regra registrada nem preenchidos com valores inventados. Fixtures sintéticas devem usar `data_kind = synthetic`, fonte explícita e banner visível em toda tela que as exiba.

## 7. Requisitos não funcionais

- Execução local reproduzível em ambiente documentado, sem segredos para fixtures.
- API com OpenAPI e respostas de erro estáveis.
- Linhagem desde fonte/fixture até score e artefato do modelo.
- Testes unitários, de contrato e integração; fluxo ranking → perfil coberto de ponta a ponta.
- Acessibilidade: navegação por teclado, foco visível, labels, sem dependência exclusiva de cor e contraste WCAG 2.2 AA como meta.
- Segurança básica: validação de entrada, CORS restrito por configuração, sem segredos no repositório e dependências auditáveis.
- Desempenho local-alvo: p95 inferior a 500 ms para ranking e perfil sobre fixture de até 10 mil registros, medido após aquecimento; UI com resposta percebida e paginação.

## 8. Critérios de aceite do MVP

- [ ] Sobe do zero pelos comandos do [runbook.md](./runbook.md).
- [ ] Exibe centroavantes das três ligas com dados aprovados ou explica objetivamente cada ausência de cobertura.
- [ ] Filtra por liga, temporada, idade, minutos e perfil.
- [ ] Ranking é determinístico para a mesma versão de dados/configuração e expõe `ranking_version`.
- [ ] Perfil individual mostra métricas, dimensões, decomposição, confiança, fonte, período e limitações.
- [ ] Comparação lida explicitamente com métricas ausentes ou grupos de referência distintos.
- [ ] Dados sintéticos são inequívocos na API, interface e documentação.
- [ ] Dados reais possuem licença/base de uso registrada antes de ingestão.
- [ ] Testes automatizados relevantes passam em uma instalação limpa.
- [ ] Validação temporal e baseline estão documentados e reproduzíveis.
- [ ] Não há segredo nem passo manual oculto.
- [ ] Revisão independente registra achados e não deixa problema crítico aberto.

## 9. Riscos de produto

- Cobertura desigual entre ligas pode tornar comparações enganosas.
- Definições de eventos podem variar por fornecedor.
- Valor de mercado é estimativa e pode estar ausente/desatualizado.
- Identidade, posição e transferências podem duplicar ou atribuir clube incorreto.
- Poucos minutos e calendário/formatos diferentes elevam incerteza.
- Um ranking pode induzir falsa precisão; UI deve priorizar intervalos, confiança e decomposição.

## 10. Dependências e gates

```text
Fontes aprovadas ─┬─> ingestão/normalização ─> dataset canônico ─┐
Contratos ────────┤                                             ├─> ranking/perfil ─> UI/E2E
Fixtures ─────────┴─────────────────────────────────────────────┘
Dataset canônico ─> features ─> baseline/modelo ─> artefato ────┘
                                      └─> auditoria temporal/metodológica
```

- **Gate Fase 2:** ranking e perfil funcionam ponta a ponta com fixtures sintéticas.
- **Gate Fase 3:** modelo/baseline reproduzíveis, validação temporal e auditoria independente.
- **Gate Fase 4:** dados reais somente após aprovação de fonte/licença e checagens de qualidade.
- **Gate Fase 5:** instalação limpa, suíte completa, acessibilidade, desempenho, segurança e runbook verificados.
