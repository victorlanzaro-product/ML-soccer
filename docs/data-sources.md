# Fontes de dados e política de aquisição

Status da pesquisa: **2026-08-15**. Este documento registra evidência pública, não constitui parecer jurídico nem uma afirmação de cobertura contratada.

## Decisão operacional do MVP

Até existir uma fonte aprovada por escrito, o produto deve executar somente com fixtures sintéticas identificadas em toda a interface como `SYNTHETIC`. Nenhum conector comercial fica habilitado por padrão e nenhuma credencial entra no repositório.

Para uma fonte ser promovida de candidata para aprovada, é obrigatório guardar em `data/registry/<source_id>.yaml`: responsável, contrato/licença e versão, competições e temporadas efetivamente consultadas, campos disponíveis, direitos de armazenamento/derivação/exibição, retenção, atribuição, custo, limite de chamadas e data da verificação. A cobertura deve ser comprovada por resposta do endpoint/catalogue da conta contratada, não por marketing genérico.

## Matriz de fontes candidatas

| Fonte | Evidência pública verificada | Métricas/cobertura potencial | Licença e custo | Estado / decisão |
|---|---|---|---|---|
| Hudl Wyscout Data | A página oficial descreve packs de banco, mais de 150 métricas e eventos; a FAQ diz que profundidade varia por competição e pacote e que o conteúdo é obtido mediante acordos de direitos ([produto](https://www.wyscout-apps.hudl.com/products/wyscout/data-api), [FAQ](https://www.hudl.com/products/wyscout/faq)). | Potencialmente adequada a desempenho, posição e eventos. A página geral declara 1000+ competições, mas **não prova** as três ligas/temporadas/campos deste projeto. | Comercial, orçamento sob consulta; uso condicionado à oferta/contrato ([termos](https://static.hudl.com/craft/legal/Wyscout-Platform-Individual-Terms-and-Conditions_2023-08-21.pdf?mtime=20230821115836)). | **Candidata preferencial; bloqueada** até demonstração, field list, cobertura por temporada, preço e direitos de persistir/exibir derivados. |
| Stats Perform / Opta | A DIMAYOR anunciou a Stats Perform como fornecedora oficial e mencionou Opta para Liga, Torneio e Copa colombianos ([DIMAYOR](https://dimayor.com.co/2021/07/12/dimayor-designa-a-stats-perform-como-socio-oficial-de-datos-estadisticos/)). O widget oficial de 2023 identifica Opta como fornecedor ([widget](https://dimayor.com.co/widget_n/Prod/2023/aperturaF.html)). | Evidência forte apenas para Colômbia naquele acordo/período; Argentina, Uruguai, temporadas recentes e field list permanecem não verificados. | Comercial. O MLA público prevê ordem de trabalho e possíveis licenças adicionais de titulares ([MLA 2025](https://www.statsperform.com/legal/mla-december-2025/)). | **Candidata; bloqueada** até proposta cobrindo as três ligas, temporadas e uso no produto. Não inferir que o acordo colombiano de 2021 segue vigente em 2026. |
| API-Football | A matriz oficial lista Argentina, Colômbia e Uruguai, alerta que cobertura detalhada varia por temporada/jogo e pode ser verificada pelo endpoint de ligas ([cobertura](https://www.api-football.com/coverage)). | Jogos, escalações e estatísticas de jogadores são potenciais. O catálogo público não comprova, sozinho, histórico completo nem xG/xA/toques na área/pressões. Não fornece valor de mercado como capacidade comprovada. | Há plano gratuito limitado e planos pagos públicos ([preços](https://www.api-football.com/pricing)). Os termos proíbem revenda, dizem que o serviço não concede licença de publicação e atribuem ao usuário a obtenção dos direitos necessários ([termos](https://www.api-football.com/terms)). | **Somente protótipo interno após revisão jurídica**. Não usar em produto publicado sem autorização de direitos; executar probe de cobertura antes de comprar. |
| Sportmonks Football API v3 | Documentação oficial oferece endpoints estruturados e informa que dados ausentes podem decorrer de plano ou falta real; xG é add-on ([FAQ](https://docs.sportmonks.com/v3/faq-1), [leagues](https://docs.sportmonks.com/v3/endpoints-and-entities/endpoints/leagues)). | Jogadores, eventos e estatísticas; xG opcional. Não há evidência pública suficiente, nesta pesquisa, de que as três primeiras divisões e três temporadas tenham todas as métricas requeridas. | Comercial por número de ligas/recursos; FAQ pública preços indicativos e trial. Termos/direitos de redistribuição devem ser confirmados no contrato. | **Candidata técnica; bloqueada** até probe autenticado, field audit e revisão contratual. |
| StatsBomb Open Data | Repositório oficial fornece JSON de competições, jogos, eventos e escalações para competições selecionadas e exige atribuição ([repositório](https://github.com/statsbomb/open-data), [catálogo vivo](https://github.com/statsbomb/open-data/blob/master/data/competitions.json)). | Event data de boa granularidade, útil para desenvolver adaptador e testes. No catálogo consultado, Argentina aparece apenas em temporadas históricas; não se verificou Colômbia/Uruguai recentes. | Gratuito para os usos descritos no repositório, com atribuição e licença própria. | **Aprovável apenas como dataset auxiliar**, após registrar a versão da licença; **não atende** a cobertura alvo do MVP real. Nunca extrapolar a cobertura do catálogo. |
| Sites oficiais AFA, DIMAYOR e AUF | AFA mostra fixture/posições/goleadores ([AFA](https://www.afa.com.ar/12121/pages/estadisticas-primera-division)); DIMAYOR mantém seção de estatísticas e descreve comparação de atletas ([DIMAYOR](https://dimayor.com.co/estadisticas/), [descrição](https://dimayor.com.co/2021/03/15/las-estadisticas-del-fpc-al-alcance-de-todos/)); AUF publica conteúdo institucional, mas o resultado localizado de jogadores era da seleção, não da liga. | Úteis para reconciliação manual de competições, clubes e resultados. Não foi comprovado feed documentado, licença de reutilização, cobertura histórica ou conjunto analítico completo. | Direitos/automação não verificados. | **Referência/QA manual apenas**. Não raspar. Solicitar feed/licença diretamente às entidades se necessário. |
| Transfermarkt | O site contém avaliações de mercado, porém seus termos reservam direitos de banco de dados e proíbem bots, spiders e screen scraping ([termos](https://www.transfermarkt.com/intern/anb)). | Valor percebido, não preço de transferência nem custo garantido. | Sem licença de ingestão identificada. | **Proibido automatizar**. Somente considerar mediante licença escrita/API autorizada; não copiar valores manualmente em escala. |
| openfootball/south-america | Projeto declara dados CC0 e inclui resultados de Argentina/Colômbia ([repositório](https://github.com/openfootball/south-america)). | Placar/fixtures; não oferece as métricas de jogador exigidas e não foi confirmada cobertura uruguaia equivalente. | CC0 declarado no repositório. Proveniência de fatos esportivos deve ser auditada. | **Auxiliar opcional para testes de calendário**, não fonte de scouting. Fixar commit e registrar lacunas. |

## Procedimento de seleção e prova de cobertura

1. Enviar a cada fornecedor uma matriz fechada: Argentina Primera/Liga Profesional, Colombia Primera A/Liga BetPlay e Uruguay Primera División; três temporadas completas imediatamente anteriores à temporada corrente; todos os campos canônicos do contrato de dados.
2. Exigir amostra/API sandbox e resposta contratual sobre persistência, features derivadas, treinamento, exibição ao usuário, retenção após término e atribuição.
3. Rodar um probe que grave apenas metadados: IDs de competição/temporada, contagem de jogos, primeiro/último jogo, percentual de jogos com escalação, minutos, posição e cada métrica. A aprovação exige reconciliação de partidas com a entidade oficial e relatório de missingness.
4. Classificar cada campo como `observed`, `provider_derived`, `radar_derived`, `proxy` ou `unavailable`. Nunca substituir silenciosamente um campo.
5. Aprovação conjunta de produto, engenharia e responsável jurídico/contratual. Só então habilitar a fonte por variável de ambiente.

### Gate mínimo por liga-temporada

- pelo menos 98% dos jogos esperados identificados e 95% com escalações/minutos consistentes;
- identidade única de jogador e data de nascimento ou idade com data de referência;
- gols e pênaltis separados, finalizações e ao menos uma evidência de função/posição;
- definição documentada de cada métrica e timestamp de atualização;
- direitos explícitos para o modo de uso pretendido.

Não atingir o gate não autoriza imputar jogos ou eventos. A liga-temporada fica ausente, com justificativa objetiva na interface.

## Ingestão, identidade e linhagem

Camadas imutáveis: `raw/<source>/<snapshot_id>` (resposta original e checksum), `staged` (tipagem/unidades), `canonical` (IDs internos e semântica), `features/<feature_set_version>` e `scores/<model_version>`. Cada saída carrega `source_id`, `source_record_id`, `retrieved_at`, `source_updated_at`, `snapshot_id`, `schema_version`, `transform_version` e `quality_flags`.

Identidade nunca é resolvida só por nome. A chave externa é `(source_id, entity_type, source_entity_id)`. Ligações entre fontes exigem evidência ponderada de nome normalizado, data de nascimento, nacionalidade, clube e janela temporal; match automático apenas acima de limiar calibrado, faixa intermediária vai para revisão, conflito de data de nascimento bloqueia merge. Toda decisão fica em tabela versionada `identity_links` com método, confiança e revisor.

Temporadas usam IDs canônicos, datas inicial/final e formato (ano civil, Apertura/Clausura/fases). A unidade analítica é `player × competition × season`, agregando spells dentro da mesma competição; spells em competições distintas permanecem separados. Minutos são derivados de escalações/substituições quando possível e reconciliados com o total do fornecedor. Duplicatas, minutos negativos, gols maiores que finalizações, chutes no alvo maiores que chutes e percentuais fora de `[0,1]` bloqueiam publicação.

## Fixture sintética obrigatória

O conjunto versionado deve ser determinístico (`seed=9`), pequeno e marcado em cada linha com `data_mode=SYNTHETIC`, `source_id=radar_fixture`, `is_synthetic=true`; nomes devem ser obviamente fictícios, sem escudos/fotos reais. Incluir as três ligas, três temporadas completas, pelo menos 12 centroavantes por coorte e casos de borda:

- jogador com 899 e outro com 900 minutos;
- ponta com muitos gols que deve ser excluído e atacante ambíguo que exige revisão;
- transferência entre clubes e entre ligas sem duplicação;
- pênaltis, npxG e métricas ausentes por perfil de cobertura;
- denominador zero em conversão/duelos;
- outlier de poucos minutos para testar shrinkage;
- ausência de valor monetário usando `accessibility_proxy`, nunca `market_value`;
- empate de score com desempate determinístico.

Fixtures servem para comportamento e contratos, não para validar qualidade preditiva ou afirmar cobertura real.

## Riscos e pendências

- **Crítico:** nenhuma licença real aprovada; todas as três ligas permanecem sem cobertura confirmada no projeto.
- **Crítico:** xG/xA, pressões, toques na área e valores podem estar em packs distintos ou indisponíveis; o produto precisa aceitar perfis de feature diferentes.
- **Alto:** nomes e calendários Apertura/Clausura podem gerar duplicação de temporada.
- **Alto:** valores de mercado são estimativas de reconhecimento, não custo de aquisição; salários, cláusulas e duração contratual podem faltar.
- **Alto:** mudanças retrospectivas do fornecedor exigem snapshots e reprocessamento explícito.
- **Médio:** posição declarada pode confundir ponta e centroavante; ver método de elegibilidade em `ml-methodology.md`.
