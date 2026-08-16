# Segurança

## Escopo atual

O fluxo local do Radar do 9 usa fixtures sintéticas e não exige segredos. Dados reais, conectores comerciais e scraping autenticado não estão habilitados por padrão.

## Como reportar uma vulnerabilidade

Não publique detalhes de uma vulnerabilidade em issue, pull request ou discussão pública.

Se o repositório tiver GitHub Security Advisories habilitado, use o fluxo privado de **Report a vulnerability** nessa área. Se essa opção não estiver disponível, peça um canal privado a um administrador do repositório por um canal já existente no GitHub; não invente nem procure um endereço de e-mail neste documento e não divulgue detalhes publicamente.

Inclua, quando possível:

- descrição e impacto;
- passos mínimos de reprodução;
- versão/commit ou ambiente afetado;
- evidência sem dados sensíveis;
- mitigação conhecida.

Não inclua tokens, credenciais, dados pessoais, URLs assinadas ou cópias de dados protegidos.

## Regras de segurança para contribuições

- Faça validação de entrada e mantenha limites de paginação/consulta.
- Não exponha stack traces, caminhos locais, segredos ou credenciais nas respostas/logs.
- Preserve CORS restrito por configuração e dependências auditáveis.
- Não adicione fonte real, scraper ou credencial sem aprovação de licença/termos e decisão registrada.
- Execute a auditoria de dependências aplicável antes de solicitar revisão.

Issues públicas podem relatar bugs não sensíveis, mas nunca devem conter uma vulnerabilidade ou instruções de exploração.
