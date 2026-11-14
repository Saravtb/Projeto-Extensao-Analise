# Relatório de análise de segurança — `sample_target`

**Arquivos analisados:** 3

| Severidade | Quantidade |
|---|---|
| CRITICAL | 2 |
| HIGH | 1 |
| MEDIUM | 6 |
| LOW | 13 |
| INFO | 3 |

## [CRITICAL] DC002 — Nenhuma autenticação configurada explicitamente para o n8n

- **Arquivo:** `docker-compose.yaml` (services.n8n.environment)
- **Descrição:** O serviço 'n8n' expõe a porta ['80:5678'] sem nenhuma variável de autenticação (N8N_BASIC_AUTH_ACTIVE, gerenciamento de usuários, etc.) definida no docker-compose. Se o setup inicial de usuário não tiver sido concluído (ou se user management estiver desabilitado), o editor de workflows, as credenciais salvas e os webhooks ficam acessíveis a qualquer pessoa que alcance essa porta na rede.
- **Recomendação:** Habilite o gerenciamento de usuários do n8n (owner account) ou N8N_BASIC_AUTH_ACTIVE=true, e nunca exponha a porta do editor diretamente à internet — use um proxy com autenticação adicional ou restrição por IP/VPN.

## [CRITICAL] DC004 — Gateway de WhatsApp (WAHA) sem chave de API configurada

- **Arquivo:** `docker-compose.yaml` (services.waha.environment)
- **Descrição:** O serviço 'waha' expõe a API HTTP do WAHA na porta ['3000:3000'] sem definir WHATSAPP_API_KEY/WAHA_API_KEY. Sem essa chave, qualquer pessoa que alcance essa porta pode ler/enviar mensagens da conta de WhatsApp da empresa, iniciar novas sessões ou encerrar a sessão existente (sequestro do canal usado no passo 1 do fluxo — 'Solicitação via WhatsApp').
- **Recomendação:** Defina WHATSAPP_API_KEY/WAHA_API_KEY com um valor forte vindo de um arquivo .env (fora do controle de versão) e exija esse header em toda chamada à API do WAHA.

## [HIGH] DC001 — Cookie de sessão do n8n configurado como não seguro (N8N_SECURE_COOKIE=false)

- **Arquivo:** `docker-compose.yaml` (services.n8n.environment.N8N_SECURE_COOKIE)
- **Descrição:** O serviço 'n8n' desativa a flag Secure do cookie de sessão do n8n. Isso é necessário quando o n8n roda atrás de HTTP puro, mas significa que o cookie de sessão pode ser interceptado em uma rede não confiável (ex.: Wi-Fi público) já que o navegador o envia mesmo sem HTTPS.
- **Recomendação:** Coloque o n8n atrás de um proxy reverso com TLS (nginx/traefik/caddy) e defina N8N_SECURE_COOKIE=true (ou remova a variável, que é o padrão seguro).

## [MEDIUM] PY002 — Entrada do usuário usada em URL de requisição sem validação de formato

- **Arquivo:** `api.py` (linha 7)
- **Descrição:** Na linha 7, uma variável originada de `input()` (cep) é usada para montar a URL/parâmetros da requisição, sem que haja validação de formato (ex.: CEP precisa ser 8 dígitos) antes disso.
- **Recomendação:** Valide o formato da entrada (regex ^\d{8}$ para CEP) antes de usá-la para montar qualquer URL.

## [MEDIUM] DC003 — Serviços expostos diretamente sem proxy reverso/TLS na stack

- **Arquivo:** `docker-compose.yaml` (services.*.ports)
- **Descrição:** Os serviços n8n, waha publicam portas diretamente no host e nenhum serviço na stack (nginx/traefik/caddy/haproxy) parece terminar TLS. Isso indica que o tráfego (incluindo webhooks do formulário de entrega e da API do WhatsApp) trafega em HTTP puro se exposto à internet.
- **Recomendação:** Coloque um proxy reverso com certificado TLS (Let's Encrypt) na frente desses serviços, ou publique-os apenas em uma rede interna/VPN.

## [MEDIUM] N8N003 — CEP do formulário usado em requisição HTTP sem validação de formato

- **Arquivo:** `ordem-de-entrega-br-entregas.json` (nodes[Distancia de rodagem].parameters.jsCode)
- **Descrição:** O node 'Distancia de rodagem' monta a URL de consulta ao ViaCEP/Nominatim concatenando diretamente o valor de 'CEP de Origem'/'CEP de Destino' vindo do formulário público, sem validar que é uma string numérica de 8 dígitos. Entradas fora do formato esperado podem causar erros não tratados no fluxo ou, no limite, ser usadas para sondar comportamento inesperado da API de terceiros.
- **Recomendação:** Valide o CEP com uma regex (^\d{8}$) logo após o recebimento do formulário e rejeite/normalize valores fora do padrão antes de usá-los para montar qualquer URL.

## [MEDIUM] N8N001 — Formulário/webhook de entrada público sem proteção contra abuso

- **Arquivo:** `ordem-de-entrega-br-entregas.json` (nodes[On form submission1])
- **Descrição:** O node 'On form submission1' (n8n-nodes-base.formTrigger) no workflow 'Ordem de Entrega — BR Entregas' recebe submissões de qualquer pessoa na internet (é o ponto 'Solicitação' do fluxo) sem CAPTCHA, autenticação ou limite de taxa configurado. Isso permite spam de ordens de entrega falsas, consumo do limite de requisições dos serviços externos (ViaCEP/Nominatim/OSRM) e possível DoS no pipeline de precificação.
- **Recomendação:** Adicione um CAPTCHA no formulário público, restrinja por IP/rate limit no proxy reverso, ou exija um token de convite para clientes cadastrados.

## [MEDIUM] N8N010 — Formulário coleta dados pessoais sem aviso de privacidade

- **Arquivo:** `ordem-de-entrega-br-entregas.json` (nodes[On form submission1])
- **Descrição:** O formulário 'On form submission1' do workflow 'Ordem de Entrega — BR Entregas' pede 7 campos pessoais (de quem solicita e de quem recebe) e sua descrição não informa finalidade, prazo de guarda nem contato do responsável, como a LGPD exige.
- **Evidência:** `Campos: Nome do solicitante, CEP de Origem, Endereço completo de Origem, CEP de Destino, Endereço completo de Destino, Referencia, Nome do destinatario`
- **Recomendação:** Inclua no formulário um texto curto de privacidade (finalidade, prazo de guarda, contato) e registre a base legal, por exemplo execução de contrato.

## [MEDIUM] N8N002 — Campos de formulário interpolados em HTML de e-mail sem escaping

- **Arquivo:** `ordem-de-entrega-br-entregas.json` (nodes[Send an Email1].parameters.html)
- **Descrição:** O node 'Send an Email1' monta o corpo HTML do e-mail concatenando diretamente campos preenchidos pelo cliente (nome, endereço, referência, etc.) via expressões `{{ }}`, sem nenhum escaping de HTML. Um solicitante malicioso pode injetar tags/atributos (ex.: `<img src=x onerror=...>` ou links falsos) que serão renderizados no cliente de e-mail de quem recebe a notificação da ordem de entrega.
- **Recomendação:** Sanitize/escape os campos de texto livre do formulário antes de inseri-los no HTML (ex.: um node de código que faça o encode de <, >, &, aspas) ou envie o e-mail em texto simples.

## [LOW] PY001 — Chamada de rede sem timeout definido

- **Arquivo:** `api.py` (linha 17)
- **Descrição:** A chamada `requests.get(...)` na linha 17 não define `timeout=`. Se a API externa (ViaCEP/Nominatim/OSRM) não responder, o processo pode ficar bloqueado indefinidamente — um vetor simples de negação de serviço quando esse código roda por trás de uma API/serviço, e não apenas via CLI.
- **Recomendação:** Adicione timeout=(3, 10) (connect, read) ou similar em toda chamada requests.*.

## [LOW] PY003 — Chamada de rede sem tratamento de exceção

- **Arquivo:** `api.py` (linha 17)
- **Descrição:** A chamada `requests.get(...)` na linha 17 não está protegida por try/except. Uma falha de rede/DNS ou uma resposta não-JSON derruba o processo com um stack trace, o que é especialmente ruim se este código for chamado a partir de um serviço/API voltado ao usuário.
- **Recomendação:** Envolva as chamadas de rede em try/except tratando erros de conexão e de parsing de JSON, retornando uma mensagem de erro apropriada.

## [LOW] PY001 — Chamada de rede sem timeout definido

- **Arquivo:** `api.py` (linha 47)
- **Descrição:** A chamada `requests.get(...)` na linha 47 não define `timeout=`. Se a API externa (ViaCEP/Nominatim/OSRM) não responder, o processo pode ficar bloqueado indefinidamente — um vetor simples de negação de serviço quando esse código roda por trás de uma API/serviço, e não apenas via CLI.
- **Recomendação:** Adicione timeout=(3, 10) (connect, read) ou similar em toda chamada requests.*.

## [LOW] PY003 — Chamada de rede sem tratamento de exceção

- **Arquivo:** `api.py` (linha 47)
- **Descrição:** A chamada `requests.get(...)` na linha 47 não está protegida por try/except. Uma falha de rede/DNS ou uma resposta não-JSON derruba o processo com um stack trace, o que é especialmente ruim se este código for chamado a partir de um serviço/API voltado ao usuário.
- **Recomendação:** Envolva as chamadas de rede em try/except tratando erros de conexão e de parsing de JSON, retornando uma mensagem de erro apropriada.

## [LOW] PY001 — Chamada de rede sem timeout definido

- **Arquivo:** `api.py` (linha 7)
- **Descrição:** A chamada `requests.get(...)` na linha 7 não define `timeout=`. Se a API externa (ViaCEP/Nominatim/OSRM) não responder, o processo pode ficar bloqueado indefinidamente — um vetor simples de negação de serviço quando esse código roda por trás de uma API/serviço, e não apenas via CLI.
- **Recomendação:** Adicione timeout=(3, 10) (connect, read) ou similar em toda chamada requests.*.

## [LOW] PY003 — Chamada de rede sem tratamento de exceção

- **Arquivo:** `api.py` (linha 7)
- **Descrição:** A chamada `requests.get(...)` na linha 7 não está protegida por try/except. Uma falha de rede/DNS ou uma resposta não-JSON derruba o processo com um stack trace, o que é especialmente ruim se este código for chamado a partir de um serviço/API voltado ao usuário.
- **Recomendação:** Envolva as chamadas de rede em try/except tratando erros de conexão e de parsing de JSON, retornando uma mensagem de erro apropriada.

## [LOW] DC006 — Imagens Docker sem versão fixa

- **Arquivo:** `docker-compose.yaml` (services.*.image)
- **Descrição:** Os serviços a seguir usam imagens sem tag de versão (ou com `latest`), então cada `docker compose pull` pode trazer uma versão diferente: n8n: n8nio/n8n; waha: devlikeapro/waha.
- **Evidência:** `n8n: n8nio/n8n; waha: devlikeapro/waha`
- **Recomendação:** Fixe a versão de cada imagem (ex.: n8nio/n8n:1.x) e atualize de forma planejada.

## [LOW] DC007 — Sessão do WhatsApp guardada em disco e motor não oficial

- **Arquivo:** `docker-compose.yaml` (services.waha)
- **Descrição:** O serviço 'waha' usa volume de sessão (waha_sessions:/app/.sessions) e motor NOWEB (conexão não oficial). Quem copiar o volume assume a sessão do WhatsApp sem precisar de senha, e o uso não oficial pode levar ao bloqueio do número.
- **Evidência:** `waha_sessions:/app/.sessions, WHATSAPP_DEFAULT_ENGINE=NOWEB`
- **Recomendação:** Restrinja o acesso ao servidor, faça backup criptografado do volume e avalie a API oficial (WhatsApp Business Cloud) se o número for crítico.

## [LOW] N8N011 — Planilha pode interpretar texto do formulário como fórmula

- **Arquivo:** `ordem-de-entrega-br-entregas.json` (nodes[Append row in sheet])
- **Descrição:** O node 'Append row in sheet' grava dados do formulário no Google Sheets sem definir o formato de célula como RAW. Com USER_ENTERED, um texto iniciado por = vira fórmula (injeção de fórmula).
- **Evidência:** `options.cellFormat não definido`
- **Recomendação:** Defina Options > Cell Format = RAW no node, ou prefixe com apóstrofo os valores que começam com = + - @.

## [LOW] N8N004 — Chamada HTTP em Code node sem timeout configurado

- **Arquivo:** `ordem-de-entrega-br-entregas.json` (nodes[Distancia de rodagem].parameters.jsCode)
- **Descrição:** O node 'Distancia de rodagem' faz chamadas a APIs externas (ViaCEP, Nominatim, OSRM) via `this.helpers.httpRequest` sem definir `timeout`. Se uma dessas APIs de terceiros travar, a execução do workflow (e a fila de execuções do n8n) pode ficar presa indefinidamente, afetando a disponibilidade de todo o pipeline de novas ordens de entrega.
- **Recomendação:** Defina um `timeout` (ex.: 10000 ms) em cada chamada httpRequest e trate o erro resultante com uma mensagem clara para o solicitante.

## [LOW] N8N006 — Endereço de e-mail real hardcoded no workflow versionado

- **Arquivo:** `ordem-de-entrega-br-entregas.json` (nodes[Send an Email1].parameters.fromEmail)
- **Descrição:** O campo 'fromEmail' do node 'Send an Email1' contém um endereço de e-mail fixo ('c***@exemplo.com.br') salvo dentro do arquivo de workflow, que normalmente é compartilhado/versionado em repositórios de projeto. Isso vaza informação de contato e facilita phishing direcionado.
- **Recomendação:** Parametrize o e-mail via variável de ambiente do n8n ou credencial, em vez de deixá-lo em texto plano no export do workflow.

## [LOW] N8N006 — Endereço de e-mail real hardcoded no workflow versionado

- **Arquivo:** `ordem-de-entrega-br-entregas.json` (nodes[Send an Email1].parameters.toEmail)
- **Descrição:** O campo 'toEmail' do node 'Send an Email1' contém um endereço de e-mail fixo ('c***@exemplo.com.br') salvo dentro do arquivo de workflow, que normalmente é compartilhado/versionado em repositórios de projeto. Isso vaza informação de contato e facilita phishing direcionado.
- **Recomendação:** Parametrize o e-mail via variável de ambiente do n8n ou credencial, em vez de deixá-lo em texto plano no export do workflow.

## [LOW] N8N012 — Falhas no workflow não geram aviso nem registro

- **Arquivo:** `ordem-de-entrega-br-entregas.json` (settings.errorWorkflow)
- **Descrição:** O workflow 'Ordem de Entrega — BR Entregas' não define errorWorkflow nem tratamento de erro nos nodes. Se uma consulta externa ou o envio de e-mail falhar, a execução para e o pedido pode ficar sem registro.
- **Evidência:** `sem errorWorkflow; nenhum node com onError`
- **Recomendação:** Crie um workflow de erro que avise o operador e grave o pedido antes de enviar o e-mail.

## [INFO] X001 — WhatsApp aponta para um webhook que não existe nos workflows

- **Arquivo:** `docker-compose.yaml` (services.waha.environment.WHATSAPP_HOOK_URL)
- **Descrição:** O serviço 'waha' envia as mensagens recebidas para /webhook/whatsapp-incoming, mas nenhum workflow analisado tem um node Webhook com esse caminho. A integração parece incompleta.
- **Evidência:** `/webhook/whatsapp-incoming`
- **Recomendação:** Crie o webhook e valide a origem das chamadas com um segredo compartilhado (header ou HMAC).

## [INFO] N8N013 — Tabela de preços com todos os valores em zero

- **Arquivo:** `ordem-de-entrega-br-entregas.json` (Code node de tarifas)
- **Descrição:** A tabela de tarifas tem 17 faixas com valor_cliente 0; todo pedido sai com valor e margem zerados.
- **Evidência:** `17 linhas com valor_cliente: 0`
- **Recomendação:** Preencha a tabela antes de apresentar, ou use valores fictícios identificados como exemplo.

## [INFO] N8N005 — Dados pessoais de clientes/destinatários persistidos em serviço de terceiros

- **Arquivo:** `ordem-de-entrega-br-entregas.json` (nodes[Append row in sheet])
- **Descrição:** O node 'Append row in sheet' grava campos com dados pessoais (CEP de Destino, CEP de Origem, Endereço completo de Destino, Endereço completo de Origem , Nome do destinatario:, Nome do solicitante, Referencia) coletados no formulário público em um serviço externo (planilha/DB). Isso é esperado para o negócio, mas deve ser tratado como dado pessoal sob a LGPD: exige controle de acesso, retenção definida e um responsável pelo tratamento.
- **Recomendação:** Restrinja o compartilhamento da planilha/tabela a quem realmente precisa, documente a base legal e o prazo de retenção desses dados (LGPD), e considere mascarar/criptografar campos sensíveis em repouso.

