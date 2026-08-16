# Especificação de UI — Radar do 9

Status: contrato compartilhado do MVP · versão 0.1 · 2026-08-15

Esta especificação traduz [PRD.md](./PRD.md), [api-contract.md](./api-contract.md), [data-contract.md](./data-contract.md) e [quality-plan.md](./quality-plan.md) em comportamento observável. A API é a autoridade: a UI não calcula score, percentil, confiança ou proveniência, nem converte `null` em zero.

## 1. Jornadas obrigatórias

### J1 — ranking → perfil

1. Ao abrir `/`, exibir ranking, filtros, contagem/paginação e o tipo de dado da resposta.
2. Aplicar liga, temporada, idade mínima/máxima, minutos mínimos, perfil e, quando disponível, confiança mínima. A URL deve preservar os parâmetros efetivos; aplicar filtro reinicia a página em 1.
3. Para cada resultado, exibir nome, clube, liga, temporada, idade, minutos, desempenho, oportunidade, confiança da amostra, acessibilidade e sinalização sintética.
4. Abrir o link do `player_season_id`. O perfil deve manter o banner de origem e exibir contexto, amostra, cinco dimensões, decomposição/fatores, métricas, cobertura, proveniência, versão, atualização, confiança e limitações.
5. Se uma resposta falhar, mostrar erro acionável e `Tentar novamente`; não substituir o resultado por dados fictícios ou valores padrão.

Critério: a seleção no ranking e o perfil devem corresponder ao mesmo `player_season_id`, versão e tipo de dado. Evidência mínima: request/response e estado visual para cada filtro, mais captura/trace do perfil (quality-plan §4.5; test-plan §Jornadas full-stack).

### J2 — ranking → comparação

1. Cada linha tem checkbox com nome acessível. Permitir 2–4 jogadores distintos; com 1, informar “selecione mais um”; após 4, impedir nova seleção sem desmarcar.
2. “Comparar jogadores” envia somente os IDs selecionados a `POST /api/v1/comparisons`, com métricas válidas.
3. Exibir contexto de cada jogador, scores somente como recebidos, métricas com unidade/valor ajustado ou por 90, percentil e `reference_group_id`.
4. Preservar os grupos de referência; nunca recalcular percentis apenas entre selecionados. Exibir `scores_comparable=false` e todos os avisos quando os `feature_profile_id` diferirem; métricas compatíveis continuam visíveis.
5. Exibir cobertura, missingness e limitações do grupo. Em `/compare` com menos de 2 IDs, mostrar estado vazio com retorno ao ranking; em 422/409/503, mostrar erro acionável e retry.

Critério: a comparação não promete equivalência entre ligas/temporadas; diferenças de grupo, cobertura ou definição devem ser textuais e associadas ao contexto afetado (api-contract §6; PRD §4).

## 2. Filtros e comportamento

| Controle | Parâmetro/semântica | Aceite observável |
|---|---|---|
| Liga | `league_id`, OR para múltiplos IDs | somente opções de `/filters`; contagem e universo mudam coerentemente |
| Temporada | `season_id`, compatível com liga | temporada incompleta deve estar sinalizada; não ocultar a lacuna |
| Idade | `min_age`, `max_age`, `0..60` | min ≤ max; atleta sem idade não passa filtro de idade |
| Minutos | `min_minutes`, default 900, `>=0` | casos 899/900/901 respeitam configuração efetiva (AC-05) |
| Perfil/função | `role_profile` canônico, repetível | não reclassificar silenciosamente ponta/meia; indisponível permanece explícito |
| Confiança | `min_confidence`, `0..1` | filtra `sample_confidence`; não usar confiança do proxy como substituta |
| Ordenação | `sort` + `order` | mostrar ordenação determinística; nulos por último; paginação preserva filtros |

Filtros combinados devem manter contagem, ordenação, universo elegível e estado visual coerentes. A UI não deve inventar opções que não vieram da API. `min_minutes` é filtro configurável, não licença para apresentar atleta inelegível.

## 3. Estados compartilhados

| Estado | Comportamento mínimo testável |
|---|---|
| `loading` | região `role=status`, anúncio curto e foco não perdido; não apresentar contagem como definitiva. Em carregamento lento, manter a tela operável ou indicar claramente controles indisponíveis. |
| `error` | `role=alert`, mensagem segura/acionável, código/request ID quando fornecido e botão de retry; não esconder erro atrás de “nenhum resultado”. |
| `empty` | título explícito, filtros que produziram o vazio e ação para ampliar/limpar; zero resultados não significa score zero. Inclui comparação com menos de 2 IDs. |
| `missing` | `null`, campo ausente ou `coverage_status` não disponível aparece como “Indisponível”, com cobertura/limitação quando fornecida; nunca como 0, barra preenchida ou percentil implícito. Zero legítimo deve ser distinguível. |
| `synthetic` | quando `data_kind=synthetic`, banner persistente em ranking, perfil e comparação, com fonte/fixture e aviso de não uso para atletas reais. Marcador ausente/divergente não pode receber fallback “real”; dataset misto deve ser bloqueado ou sinalizado inequivocamente. |
| `partial` | filtros/metadados podem falhar separadamente, mas a UI deve dizer o que não foi carregado e não declarar cobertura completa. |

Para gráficos, valores ausentes podem ocupar geometria neutra apenas como técnica de desenho, desde que o texto, legenda e árvore de acessibilidade digam “Indisponível” e nunca sugiram nota zero.

## 4. Confiança, acessibilidade, fontes e limites

- `sample_confidence` é confiança da amostra (`0..1`), exibida como percentual e acompanhada de minutos/amostra. Não é probabilidade de contratação nem confiança do valor.
- `accessibility.type`/`valuation_type` distingue `market_value`, `estimated_cost` e `accessibility_proxy`. Proxy deve mostrar rótulo, escala/valor, observação, fonte e sua própria `confidence`; nunca ser rotulado como preço, custo ou valor de mercado. Moedas só são comparadas com taxa/data versionadas.
- O perfil deve mostrar `ranking_version`, `dataset_version` quando disponível, configuração/perfil de features, fonte(s), período efetivo, data de atualização/geração, cobertura por liga/temporada/métrica e limitações. Cobertura global isolada não basta.
- Cada métrica deve preservar `raw_value`, `per90_value`, `adjusted_value`, `unit`, `percentile`, `coverage_status` e `reference_group_id`. Percentil sem grupo é indisponível; por-90 sem minutos positivos é indisponível.
- Limitações da resposta de ranking/perfil/comparação devem ser somadas sem apagar duplicatas relevantes; mensagens controladas são preferíveis a códigos sem explicação. A UI não usa linguagem causal ou promessa de contratação.

## 5. Teclado, responsividade e axe

- Ordem de tabulação segue leitura: skip link → navegação → filtros → seleção/links → paginação → metadados. Todos os controles são nativos ou têm nome, estado e foco visível.
- Checkbox de comparação, links de jogador, aplicar/limpar/retry e paginação funcionam sem mouse. Mudanças de filtro, loading, erro e seleção são anunciadas sem depender apenas de cor.
- Em viewport de 360 px, não há sobreposição nem controle inacessível; filtros, seleção e cards empilham. Tabelas densas podem rolar horizontalmente dentro de região identificável, sem rolagem horizontal da página inteira.
- Rodar axe em desktop e 360 px; qualquer violação `critical` ou `serious` reprova a jornada. Verificar também foco, nomes de tabela/medidor, contraste e `prefers-reduced-motion`.

## 6. Matriz de aceite e evidência

| AC | O que esta UI deve provar | Evidência mínima |
|---|---|---|
| AC-05 | filtro e valor efetivo de 900 minutos, fronteiras 899/900/901 | request/response e ranking antes/depois |
| AC-16 | ranking, filtros, perfil e comparação de 2–4; filtros combinados, ordenação e paginação | E2E J1/J2 com API identificada como real-local, fixture-controlada ou mockada |
| AC-18 | fonte, cobertura contextual, atualização, confiança, proxy e limitações visíveis | perfil + ranking + comparação com campos presentes e missing |
| AC-21 | sintético nunca parece real e banner persiste em toda tela | teste positivo e negativo de marcador; banner em J1/J2 |
| AC-23 | 360 px, desktop, teclado, foco, contraste e axe | relatório/capturas; axe sem `critical`/`serious` |

## 7. Auditoria e incompatibilidades registradas

1. O contrato/API/UI usam `data_kind`, enquanto AC-21 e quality-plan §5 exigem também `data_origin` e `is_synthetic`. Até haver decisão de equivalência formal, o teste deve aceitar apenas um mapeamento documentado e rejeitar ausência/divergência; a UI não deve inferir origem.
2. `data-contract.md` descreve `valuation_type`, `proxy_label` e `proxy_value`; `frontend/lib/types.ts` consome `type`, `label` e `value`. Falta mapeamento explícito de contrato; não exibir proxy como preço.
3. `MetadataPanel` atualmente resume cobertura como número de “recortes” e fontes como nomes; AC-18 exige período, atualização, cobertura contextual e limitações. A especificação torna esses campos obrigatórios para aceite, sem alterar o componente nesta tarefa.
4. `ComparisonView` mostra avisos de `meta.comparison`, mas os tipos/resposta resumida não modelam cobertura/limitações por jogador. A jornada deve tratar esses campos como contrato necessário e manter aviso quando ausentes.
5. A E2E existente cobre ranking sintético e ranking→perfil e verifica apenas axe `critical` (`frontend/e2e/radar.spec.ts`). A nova jornada deve acrescentar filtros→comparação, teclado, 360 px e bloqueio `critical`/`serious`; mock não substitui integração real (docs/test-plan.md §Escopo).

Referências de implementação: `frontend/components/ranking-client.tsx`, `filters-form.tsx`, `ranking-table.tsx`, `profile-view.tsx`, `comparison-view.tsx`, `states.tsx`, `synthetic-banner.tsx` e `lib/format.ts`.
