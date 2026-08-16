# Metodologia analítica do Radar do 9

Versão inicial: `methodology-v0.1`. Todos os pesos e limiares abaixo são hipóteses configuráveis, não verdades esportivas. O ranking apoia revisão humana e nunca é apresentado como recomendação certa.

## 1. Unidade de análise, elegibilidade e tempo

A camada canônica preserva cada `team_spell` (`player_id × team_id × competition_id × season_id × spell_id`) para manter clube, intervalo e linhagem de origem. A unidade de scoring e publicação é a linha derivada `season_total`, identificada por `player_id × competition_id × season_id`: spells do jogador no mesmo campeonato e temporada são somados antes de calcular taxas, shrinkage, percentis e scores; campeonatos distintos permanecem separados. Assim, uma transferência entre clubes não duplica o jogador no ranking, mas continua auditável na camada canônica. A data de corte acompanha o snapshot. Para o MVP, a amostra publicada usa as três últimas temporadas **completas e cobertas**; temporada parcial não pode ser misturada sem rótulo próprio.

Um **centroavante legítimo** satisfaz uma das rotas, nesta ordem:

1. com posições por minuto: ao menos 50% dos minutos de linha como `CF/ST` central e ao menos 450 minutos nessa função;
2. sem posições por minuto: posição primária do fornecedor em whitelist `centre_forward|striker|number_9`, com `position_confidence=medium`;
3. divergência entre fontes ou rótulo genérico `forward`: revisão humana baseada em escalações/mapa de função; até lá `position_status=ambiguous` e fora do ranking.

Pontas (`LW/RW`), segundos atacantes e meias ofensivos são excluídos quando não passam uma rota. A posição usada, fonte, minutos por função, regra e confiança são exibidos. O filtro padrão exige `minutes >= 900` na temporada; o limiar é configurável, nunca inferior a 450 no ranking público inicial. Jogadores abaixo podem aparecer em exploração com alerta e confiança reduzida.

Idade é calculada em anos na data final da temporada (ou data de corte declarada), nunca a partir de uma idade textual sem referência.

## 2. Semântica e transformações

Para contagem `x` e minutos `m > 0`:

```text
x_per90 = 90 * x / m
non_penalty_goals = goals - penalty_goals
shot_conversion = goals / shots              (null quando shots = 0)
shots_on_target_rate = shots_on_target/shots  (null quando shots = 0)
aerial_win_rate = aerial_won/aerial_contests  (null quando contests = 0)
```

`npxG` é a soma do xG de chutes não pênalti. Se só houver xG agregado e não houver xG de pênaltis/eventos, `npxG` é **indisponível**; não se assume `0,76` ou qualquer constante. Métricas de posse precisam manter a definição do fornecedor: perdas, retenção, pressão e recuperação ofensiva não são intercambiáveis entre provedores sem estudo de equivalência.

Não se imputa performance ausente com zero. Cada valor guarda disponibilidade e proveniência. Campos demográficos podem ter imputação somente no modelo preditivo, com indicador `was_missing`; o produto mostra o original como ausente.

## 3. Perfis de features e fallbacks

Há dois scores, nunca misturados no mesmo ranking:

- `CORE_v1`: interseção disponível nas três ligas: npg/90, chutes/90, chutes no alvo/90, assistências/90, passes para finalização/90 quando comprovados, duelos aéreos ganhos/90 e ao menos uma métrica sem bola. O conjunto exato é congelado após o audit de cobertura.
- `EXTENDED_<provider>_v1`: acrescenta npxG/90, xA/90, toques/finalizações na área, conversão ajustada, retenção/perdas, pressões e recuperações ofensivas.

Fallbacks são declarativos: `npxG → npg + shot_quality observada`, `xA → passes_para_finalização`, `toques_na_área → finalizações_na_área`, `pressões → recuperações_ofensivas`. A seta significa criar outro `feature_profile_id`, não preencher a coluna original nem afirmar equivalência. Uma dimensão sem nenhuma métrica válida torna o perfil inelegível. Comparação entre jogadores exige o mesmo perfil; o ranking multinacional usa apenas um perfil comum.

## 4. Shrinkage e percentis

As taxas são estabilizadas antes da comparação. Para taxa por 90 observada `r_i`, média de coorte `μ_c`, minutos `m_i` e força do prior `k_f` em minutos:

```text
w_i = m_i / (m_i + k_f)
r_shrunk_i = w_i*r_i + (1-w_i)*μ_c
```

A coorte é `liga × temporada × grupo_de_função`. `k_f` é estimado apenas no treino por máxima verossimilhança/hierarquia Gamma-Poisson quando houver contagens; fallback conservador `k_f=900`, limitado a `[450, 1800]`, e versionado por feature. Para proporções com `s` sucessos em `n` tentativas, usa-se Beta-Binomial:

```text
p_shrunk = (s + α_c) / (n + α_c + β_c)
```

`α_c, β_c` vêm do treino; denominador zero retorna a média do prior com confiança mínima, não zero observado. Métricas aproximadamente contínuas (xG/xA) usam o shrinkage por minutos e intervalos por bootstrap de partidas.

O percentil é a CDF empírica mid-rank de `r_shrunk` dentro da coorte, em `[0,100]`; métricas em que menor é melhor (perdas/90) usam `100-p`. Empates recebem o mesmo mid-rank. A implementação também preserva o z-score robusto baseado em mediana/MAD para ajuste entre ligas e intervalos. Coortes com menos de 20 atletas elegíveis são agrupadas hierarquicamente com temporadas adjacentes (somente passadas no treinamento) e recebem flag `small_cohort`; não se produz um percentil aparentemente preciso sem essa indicação.

## 5. Dimensões de desempenho

Dentro de cada dimensão, a média ponderada considera apenas as features declaradas pelo perfil; os pesos internos ficam no artefato de configuração e somam 1. As dimensões iniciais são:

| Dimensão | Peso | Features preferenciais | Fallback explícito |
|---|---:|---|---|
| Finalização | 35% | npxG/90, npxG por chute, npxG over/underperformance estabilizada, chutes no alvo/90 | npg/90, chutes/90, taxa no alvo |
| Presença na área | 25% | toques e finalizações na área/90 | finalizações/90; perfil diferente |
| Criação | 15% | xA/90, passes para finalização/90, assistências/90 | passes para finalização e assistências estabilizadas |
| Jogo físico | 15% | duelos aéreos ganhos/90 e taxa ganha, retenção sob disputa | duelos ganhos/90 e taxa |
| Jogo sem bola | 10% | pressões/90, recuperações ofensivas/90 | somente recuperações ofensivas; perfil diferente |

```text
performance = .35*finishing + .25*box_presence + .15*creation
              + .15*physical + .10*off_ball
```

Os pesos são apresentados na interface como “hipótese inicial” e guardados em `score_config_version`. Alteração cria nova versão; não reescreve resultados históricos. Nenhuma dimensão é redistribuída silenciosamente quando falta: usa-se outro perfil ou não se calcula.

## 6. Ajuste de liga e incerteza

Percentis locais respondem “destaque dentro da liga”; não demonstram que ligas têm a mesma força. O score multinacional opcional estima efeitos de liga somente com temporadas anteriores usando jogadores-ponte que mudaram de campeonato. Modelo inicial:

```text
future_performance_z = β0 + β_league_origin + β_age(age) + β_minutes*log1p(minutes)
                       + β_role + u_player + ε
β_league ~ Normal(0, τ²)  (partial pooling)
```

O fator de liga é a posterior/predição regularizada `β_league`, com intervalo de 90%. São exigidos ao menos 30 movimentos-ponte efetivos por liga e diagnóstico de sensibilidade. Abaixo disso, fator central `0`, intervalo largo e rótulo `insufficient_bridge_evidence`; nunca se usa opinião de especialista como número oculto. O ajuste é associativo, sujeito a seleção de transferências, e não causal.

Para cada score, intervalos são obtidos por bootstrap estratificado de partidas (mínimo 1.000 reamostragens no artefato de produção), refazendo taxas, shrinkage e percentis. O produto exibe estimativa central, faixa e drivers de incerteza: minutos, missingness, posição ambígua, coorte pequena e fator de liga.

## 7. Confiança, consistência, idade e acessibilidade

Os fatores primitivos de confiança ficam em `[0,1]`; somente o componente que entra no score, `confidence_score`, é convertido para `[0,100]`. Os demais componentes do índice (`consistency`, `age_potential` e acessibilidade relativa) também são expressos em `[0,100]` quando disponíveis:

```text
sample_conf = 1 - exp(-minutes / k_sample)       # k_sample inicial = 900
coverage_conf = weighted_observed_required_fields
position_conf ∈ {1.0 high, 0.7 medium, 0 ambiguous}
quality_conf = 1 - weighted_quality_penalties
confidence_score = 100 * sample_conf * coverage_conf * position_conf * quality_conf
```

`consistency` usa a dispersão de performance por partida/rolling blocks, com shrinkage; quando só há agregado sazonal, usa estabilidade entre temporadas passadas e é `null` para estreantes, não 50 arbitrário. `age_potential` é um percentil de idade invertido dentro da função, com spline aprendida no treino para a relação idade→performance futura; sem dados suficientes, usa apenas percentil rotulado como heurística.

Acessibilidade tem dois modos mutuamente exclusivos:

- `MONETARY`: valor/custo licenciado e datado. Modela `log(value)` com idade, liga, contrato, minutos e histórico **sem usar performance da mesma janela que define a oportunidade**; o residual padronizado entre valor esperado e observado representa reconhecimento relativo. Valor de mercado não é preço ou salário.
- `PROXY`: sem moeda. Combinação configurada de nível do clube, titularidade, meses restantes de contrato e reconhecimento/minutos, somente quando esses campos têm fonte aprovada. A saída se chama `accessibility_proxy`, não `market_value`, `cost` ou “barato”. Se nem isso existir, fica ausente e o índice não é publicado como completo.

## 8. Índice de oportunidade e explicação

Hipótese inicial configurável:

```text
opportunity = .55*performance_adjusted + .15*age_potential
              + .10*consistency + .10*confidence_score + .10*relative_accessibility
```

Todos os componentes precisam estar disponíveis no mesmo modo/perfil. Um score sem acessibilidade pode ser mostrado como `performance_ranking`, nunca renomeado oportunidade. O desempate determinístico é: maior confiança, mais minutos, menor `player_id` lexical.

A explicação inclui: três maiores contribuições positivas, duas limitações, comparação com mediana da coorte, peso/configuração, fonte/data de corte, modo monetário ou proxy, intervalo e texto “sinal para investigação humana”. Não se faz alegação causal nem previsão certa.

## 9. Baseline, modelo candidato e validação temporal

O alvo preditivo é `performance_adjusted` na próxima temporada completa, para atleta que alcance 450 minutos nela; a seleção de quem permanece é reportada como viés. Baselines:

1. média da coorte futura estimada apenas no treino;
2. persistência: performance estabilizada da temporada atual ajustada por idade.

O primeiro candidato é Elastic Net/Ridge com features estabilizadas, idade spline, minutos, liga e missingness; modelos de árvore só avançam se trouxerem ganho robusto e explicação SHAP estável. O índice de oportunidade continua sendo a fórmula auditável; a previsão candidata pode informar `expected_performance`, com versão separada.

Split sem vazamento, usando a data de término da temporada:

- treino: temporadas terminadas antes de `T-1`;
- validação/seleção: `T-1`;
- teste final intocado: `T`, a temporada completa mais recente;
- tuning somente por walk-forward interno; jogador pode reaparecer, mas nenhuma linha/estatística futura entra nas features, priors, normalização, fatores de liga ou identidade temporal.

Com apenas três temporadas, há um único teste e alta incerteza; se legalmente disponível, temporadas anteriores adicionais são usadas apenas para treinamento. Métricas: MAE e RMSE do score futuro, Spearman de ranking, Precision@10/20 para quartil superior futuro e calibração/cobertura dos intervalos. Reportar bootstrap de 95% por jogador e resultados por liga, idade, faixa de minutos e missingness.

O candidato “supera” baseline somente se melhorar MAE e Spearman no teste com intervalo bootstrap da diferença que não atravesse zero, sem degradação material predefinida (>5%) em qualquer liga. Caso contrário, fica o baseline; modelo mais complexo só é aceito por benefício operacional documentado (p.ex. calibração claramente melhor), nunca por uma métrica escolhida depois.

## 10. Versionamento e reprodutibilidade

Cada execução registra:

```text
run_id, code_commit, snapshot_ids[], data_contract_version,
feature_set_version, score_config_version, model_version,
random_seed, train/validation/test_cutoffs, dependency_lock_hash,
metrics_by_split_and_slice, created_at
```

Artefatos incluem configuração resolvida, priors, fatores de liga e intervalos, transformer, coeficientes, métricas, relatório de missingness e checksums. Seeds são fixos; ordenação é determinística. O pipeline deve reproduzir os mesmos scores a partir de snapshots imutáveis em tolerância numérica `1e-8`.

## 11. Gates e testes mínimos

- testes unitários de `/90`, npxG, inversão, Beta-Binomial, shrinkage monotônico e desempate;
- propriedade: aumentar minutos mantendo taxa aproxima o valor observado e nunca reduz `sample_conf`;
- nenhuma coluna pós-corte aparece no treino; fit de scaler/prior/fator apenas no treino;
- percentis em `[0,100]`, pesos somam 1, coorte/perfil idênticos em uma comparação;
- missing não vira zero e dimensão ausente bloqueia o score;
- golden test com fixture sintética e snapshot esperado;
- auditoria independente de posição, leakage, escolha do alvo, liga e acessibilidade antes de dados reais.

## 12. Limitações obrigatórias no produto

O score depende da cobertura e definição do fornecedor; ligas não são diretamente equivalentes; transferências são amostra selecionada; xG não é gol esperado individual futuro; valor de mercado não é preço realizável; ausência futura de minutos gera viés de sobrevivência; lesões, função tática, qualidade de companheiros, contrato e observação em vídeo podem estar ausentes. Rankings baixos/altos não são decisões de contratação. Todas essas limitações acompanham o ranking e o perfil, não ficam apenas neste documento.
