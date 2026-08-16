# Contribuindo

Obrigado por contribuir com o Radar do 9. O projeto está em MVP local e usa somente fixtures sintéticas até que uma fonte real seja aprovada.

## Antes de abrir um PR

1. Leia [`README.md`](README.md), [`docs/PRD.md`](docs/PRD.md), [`docs/quality-plan.md`](docs/quality-plan.md) e o contrato relevante.
2. Mantenha o escopo pequeno e declare arquivos, comportamento, riscos e ACs afetados.
3. Execute os testes aplicáveis e registre comandos, resultado e ambiente:

   ```sh
   make test-unit
   make test-contract
   make test-integration
   make test-e2e-fixture
   make lint
   make build
   ```

4. Para mudanças de interface, inclua evidência de teclado, viewport de 360 px, axe e estados afetados.
5. Para mudanças de API, dados, unidades, nullability ou semântica, atualize contratos, OpenAPI, consumidores e testes.

## Regras obrigatórias

- **Contratos e ADRs:** mudança incompatível exige decisão registrada em [`docs/decisions.md`](docs/decisions.md), atualização do contrato correspondente e evidência de compatibilidade. Não altere semântica apenas no frontend.
- **Aceite independente:** mudanças que afetam ACs, dados, modelo, API ou jornadas devem trazer matriz `AC-*`, comandos e limitações para revisão independente. O autor não aprova a própria correção.
- **Proveniência fail-closed:** `data_kind` ausente, divergente ou misto nunca recebe fallback para real. Preserve marcadores, fonte, versão, período, limitações e missingness.
- **Dados sintéticos:** não remova banners ou rótulos de fixture. Não introduza dados reais sem aprovação explícita de fonte, licença/base legal, cobertura e mapeamento de definições.
- **Segredos:** nunca versione chaves, tokens, credenciais, URLs assinadas ou dados sensíveis. Use configuração local fora do repositório e faça secret scan antes do PR.
- **Aquisição de dados:** não faça scraping autenticado, contorne limites, viole termos de uso ou copie conteúdo sem autorização.
- **Sem falsa precisão:** `null` não é zero; proxy não é preço; confiança da amostra não é probabilidade de contratação; não use linguagem causal.
- **Documentação:** preserve os documentos fonte de verdade. Se uma implementação divergir de PRD, contrato ou plano de qualidade, registre a lacuna e a decisão em vez de normalizá-la silenciosamente.

## Checklist do PR

- [ ] Escopo e arquivos alterados estão descritos.
- [ ] ACs e riscos afetados estão identificados.
- [ ] Testes aplicáveis passaram e os comandos estão registrados.
- [ ] Contratos/OpenAPI/ADR foram atualizados quando necessário.
- [ ] Proveniência, missingness e origem sintética continuam fail-closed.
- [ ] Nenhum segredo, dado real não aprovado ou scraping não autorizado foi incluído.
- [ ] Documentação e limitações foram atualizadas.
- [ ] Revisão independente foi solicitada quando aplicável.

Para vulnerabilidades, siga [`SECURITY.md`](SECURITY.md), não abra uma issue pública.
