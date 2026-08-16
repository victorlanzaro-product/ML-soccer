# Plano de teste independente — Gate 2

## Escopo e regra de decisão

Este documento operacionaliza o Gate 2 do [Plano de Qualidade e Integração](quality-plan.md), limitado aos requisitos AC-05, AC-06, AC-07, AC-16, AC-19 e AC-21. Nesta primeira fase não são revisados arquivos em movimento, não há alteração de código e `docs/independent-review.md` permanece intocado até a chegada dos handoffs.

O Gate 2 só passa quando todos os seis AC tiverem evidência reproduzível, os cinco comandos abaixo retornarem zero e não houver achado S0/S1 aberto. Um S2 exige correção ou exceção formal com responsável, prazo, risco residual e decisão registrada; S3 pode permanecer como pendência explícita. Ausência de evidência obrigatória não é aprovação: o requisito fica não demonstrado e o gate permanece bloqueado.

Não há Git hash disponível nesta cópia/execução. O relatório deve registrar literalmente essa lacuna, junto com ambiente, versão da fixture e data/hora; não se deve inventar um identificador de revisão.

## Comandos do Gate 2

Executar em ambiente limpo, nesta ordem, registrando comando completo, início/fim, código de saída e caminho dos artefatos:

```bash
make bootstrap
make test-unit
make test-contract
make test-integration
make test-e2e-fixture
```

`make openapi` pode ser usado como comando de apoio para gerar/comparar o contrato, mas não substitui `make test-contract`. O `test-e2e-fixture` é uma jornada com fixture/API controlada. E2E mockado ou controlado prova o comportamento do cliente sob aquele controle; não prova integração real entre pipeline, API e frontend. Para o gate, a evidência de integração real deve vir de `make test-integration` e de uma execução E2E contra a API local efetivamente iniciada, com logs/trace que mostrem a origem da resposta.

## Matriz operacional de aceite

| AC | O que deve ser provado | Comandos e reteste mínimo | Evidência esperada | Severidade e decisão |
|---|---|---|---|---|
| **AC-05** | Mínimo inicial de 900 minutos, configurável, aplicado no universo publicado e na API/UI. | `make test-unit`; `make test-integration`; regressão completa do Gate 2 após mudança de configuração. | Configuração e valor efetivo retornado; casos 899/900/901 minutos; resposta da API e ranking mostrando inclusão/exclusão coerente; log com a versão da fixture. | Falha que inclui inelegível ou exclui elegível: **S1**, bloqueia. Evidência incompleta sem impacto demonstrado: no mínimo gate não demonstrado, formalizar S2 se aplicável. |
| **AC-06** | Métricas por 90 usam fórmula, unidade, denominador e arredondamento corretos, inclusive zero minuto. | `make test-unit`; `make test-contract`; `make test-integration`. | Casos conhecidos recalculados manualmente; unidade declarada no contrato; zero minuto tratado sem divisão inválida; tolerância/arredondamento documentados; valor idêntico na cadeia fixture → API → perfil. | Taxa materialmente errada ou unidade incompatível: **S1**, bloqueia. Explicação/precisão incompleta sem alterar o resultado: **S2**, com exceção formal. |
| **AC-07** | Gols totais e sem pênalti são campos separados, rastreáveis e não produzem valores negativos. | `make test-unit`; `make test-contract`; `make test-integration`; `make test-e2e-fixture` para exposição no perfil. | Fixture e resposta contendo gols totais, gols de pênalti e gols sem pênalti; assert `non_penalty_goals = goals - penalty_goals`; casos de zero e igualdade; proveniência visível. | Campo ausente, cálculo incorreto ou negativo: **S1**, bloqueia. Proveniência apenas incompleta: **S2** se o cálculo continuar válido. |
| **AC-16** | Ranking, filtros e perfil funcionam verticalmente; comparação só é exigida se estiver no escopo declarado do gate. | `make test-integration`; `make test-e2e-fixture`; repetir os cinco comandos para a regressão do Gate 2. | Trace/capturas da jornada: abrir ranking; filtrar liga, temporada, idade, minutos e perfil; combinar filtros; abrir atleta; confirmar ordenação, universo, paginação/contagem e decomposição do perfil. Para cada filtro, registrar request, response e estado visual. | Filtro incorreto, ranking/perfil incompatível ou contrato que quebra a jornada: **S1**, bloqueia. Estado vazio/carregamento pouco interpretável sem dado falso: **S2**. |
| **AC-19** | OpenAPI e esquema canônico são coerentes entre produtor, consumidor e runtime, sem breaking change não versionada. | `make test-contract`; `make openapi` como apoio; `make test-integration`. | Spec gerada comparada ao artefato versionado; fixtures válidas para ranking, perfil, metadados e erros; tipos, unidades e nullability conferidos; teste produtor/consumidor; ausência de remoção/renomeação/tipo incompatível sem versão. | Incompatibilidade de contrato, nullability/unidade rompida ou frontend consumindo campo não declarado: **S1**, bloqueia. Divergência documental não material: **S2** até correção/decisão. |
| **AC-21** | Fixture/dado sintético nunca é apresentado como real; a sinalização atravessa arquivo, API e interface. | `make test-unit`; `make test-contract`; `make test-integration`; `make test-e2e-fixture`. | Manifesto/arquivo com `is_synthetic=true` e `data_origin=synthetic_fixture` (ou equivalentes do contrato); resposta da API preserva os marcadores; banner persistente visível; teste negativo para marcador ausente/divergente; build rejeita publicação como real ou sinaliza dataset misto. | Sintético apresentado como real, marcador removido ou banner enganoso: **S0**, bloqueia imediatamente. Sinalização incompleta sem falsa apresentação: **S1/S2** conforme impacto, nunca aprova sem evidência. |

## Jornadas full-stack obrigatórias

Cada jornada deve identificar se usou API local real ou API mockada/controlada. A segunda opção é útil para desenvolvimento, mas não conta como prova de integração real.

1. **Inicialização e proveniência:** preparar fixture marcada, iniciar API e frontend conforme o runbook, aguardar readiness, abrir o ranking e confirmar que a origem sintética aparece no response e na interface.
2. **Elegibilidade de minutos:** consultar casos 899/900/901, confirmar que o limiar configurado é o mesmo no pipeline, API, filtros e resultado publicado.
3. **Filtros combinados:** aplicar cada liga, temporada, faixa de idade, mínimo de minutos e perfil, depois combinações; verificar contagem, universo elegível, ordenação e ausência de resultados inventados.
4. **Perfil e métricas:** abrir um atleta elegível, recompor métricas por 90 e gols sem pênalti, e comparar a decomposição exibida com a resposta da API e o artefato publicado.
5. **Contrato ponta a ponta:** validar uma resposta de ranking, uma de perfil, metadados e um erro; confirmar que os campos consumidos pela UI estão no OpenAPI e mantêm tipos/nullability.
6. **Dado sintético adversarial:** alterar/remover o marcador de origem na entrada ou resposta; confirmar rejeição, dataset misto explicitamente sinalizado ou falha segura. Nunca aceitar fallback silencioso para “real”.
7. **Falhas de dependência:** simular API indisponível, lista vazia, campo ausente e carregamento lento; registrar estado observado e assegurar que a UI não converte ausência em zero nem oculta a natureza da fixture.

## Pacote mínimo de evidência

Para cada AC, o handoff deve trazer uma linha/marcação `AC-*` e:

- comando exato, data/hora, ambiente/versões e código de saída;
- fixture, dataset/ranking version e manifesto/hash do conteúdo disponível;
- log de API e frontend, request/response ou trace, e capturas dos estados relevantes;
- resultado automatizado com nome do teste, não apenas “passou”;
- indicação explícita `real-local`, `fixture-controlled` ou `mocked` para a integração;
- limitações, dono e próximo reteste;
- Git hash; nesta fase, registrar **“não disponível”**.

## Lacunas de evidência nesta fase

Nenhuma execução dos cinco comandos, relatório automatizado, trace full-stack, captura de UI ou handoff por AC foi entregue até a criação deste plano. Portanto, AC-05/06/07/16/19/21 estão **não demonstrados**, não verdes.

Há ainda estas lacunas objetivas:

- não há prova de integração real; E2E mockado/fixture-controlado não é suficiente;
- não há pacote que demonstre os limites 899/900/901, fórmulas por 90 ou separação de pênaltis;
- não há evidência ponta a ponta de filtros, perfil, contagem/ordenação e recomposição do score;
- não há comparação registrada entre OpenAPI runtime/versionada e produtor/consumidor;
- não há teste negativo demonstrando que dado sintético não pode ser publicado/apresentado como real;
- o `Makefile` expõe os alvos do gate, mas a existência do alvo não prova sua cobertura; o runbook também contém descrição de alvos planejados, devendo essa inconsistência ser resolvida por execução e evidência, não por suposição;
- não há Git hash disponível;
- `docs/independent-review.md` não foi revisado nesta fase e nenhum parecer final foi emitido.

## Protocolo de reteste independente

1. O autor entrega reprodução mínima, AC afetado, artefatos, impacto, dono e correção esperada. O revisor registra o achado com ID `REV-###`, severidade S0–S3 e estado aberto.
2. O autor demonstra a correção com o comando do AC e atualiza o pacote de evidência. Evidência visual isolada não encerra achado de contrato, dados ou integração.
3. O revisor parte de ambiente limpo, usa a mesma versão de fixture/configuração disponível, executa o reteste mínimo abaixo e confere os artefatos independentemente.
4. Para mudança compartilhada entre API, dados, contrato ou UI, o revisor repete os cinco comandos completos do Gate 2. Para AC-21, sempre repete também o teste negativo de marcador divergente.
5. O achado só fecha com resultado reproduzível, evidência rastreável e confirmação de que não surgiu S0/S1 colateral. S2 só pode ser aceito com exceção formal; S3 fica listado como pendência.

| AC | Reteste direcionado |
|---|---|
| AC-05 | `make test-unit` + `make test-integration`; conferir 899/900/901 e valor efetivo da configuração. |
| AC-06 | `make test-unit` + `make test-contract` + `make test-integration`; recalcular casos conhecidos e zero minuto. |
| AC-07 | `make test-unit` + `make test-contract` + `make test-integration` + perfil E2E; conferir fórmula e não-negatividade. |
| AC-16 | `make test-integration` + `make test-e2e-fixture`; repetir jornada de filtros, ranking e perfil contra API local real quando o achado for de integração. |
| AC-19 | `make test-contract` + `make test-integration`; comparar OpenAPI gerada/runtime, fixtures e consumidor. |
| AC-21 | `make test-contract` + `make test-integration` + `make test-e2e-fixture`; executar caminho positivo e negativo de sintético/misto/real. |

O parecer independente final aguarda os handoffs e será registrado posteriormente em `docs/independent-review.md`.
