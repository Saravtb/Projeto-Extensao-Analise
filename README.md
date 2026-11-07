# Lacre

Análise de segurança e privacidade (LGPD) para automações de entrega.

O nome vem do lacre de encomenda: o selo que mostra se alguém mexeu no pacote
antes de chegar ao destino. A ferramenta faz isso com o projeto, mostrando onde
os dados do cliente podem ser vistos ou alterados no caminho. O nome é só de
exibição; o pacote Python continua se chamando `security_scanner`.

Ferramenta de linha de comando que analisa estaticamente projetos de
**automação de entregas/coletas via WhatsApp + n8n** (como o fluxo
"Solicitação → Registro → Cálculos → Distribuição → Aceite → Execução →
Confirmação" do projeto BR Entregas) em busca de más configurações,
segredos expostos e falta de validação de entrada.

Ela nasceu da análise do projeto `projeto-extensao-cyber-dados`, que
implementa a automação com:

- **n8n** - orquestração do fluxo (formulário → cálculo de rota/preço →
  e-mail → planilha);
- **WAHA** - gateway HTTP para o WhatsApp Business;
- **api.py** - script Python equivalente ao Code node do n8n (CEP →
  lat/long via ViaCEP + Nominatim → rota via OSRM);
- **docker-compose.yaml** - orquestra os dois containers.

A ferramenta foi escrita para esse tipo de stack, mas os checks de
Docker Compose, segredos e Python são genéricos e reaproveitáveis em
outros projetos.

## Como rodar

```bash
pip install -r requirements.txt

# Analisar um diretório (ex.: o projeto de exemplo incluído neste repo)
python3 -m security_scanner sample_target

# Saída em Markdown, salva em arquivo
python3 -m security_scanner sample_target --format markdown --output reports/relatorio.md

# Painel HTML em linguagem simples, para apresentar a quem não é da área
python3 -m security_scanner sample_target --format html --title "BR Entregas" --output reports/painel_br_entregas.html

# Saída em JSON (para integrar com outra ferramenta/CI)
python3 -m security_scanner sample_target --format json

# Fazer a análise falhar (exit code 1) se houver algo CRITICAL ou pior - útil em CI
python3 -m security_scanner sample_target --fail-on CRITICAL
```

`sample_target/` contém uma cópia dos três arquivos do projeto BR
Entregas (`docker-compose.yaml`, `api.py` e o export do workflow n8n
`ordem-de-entrega-br-entregas.json`) usada para demonstrar e validar a
ferramenta. O relatório gerado a partir dela está em
[`reports/relatorio_br_entregas.md`](reports/relatorio_br_entregas.md).

## Painel HTML para apresentação

`--format html` gera um arquivo único, com as fontes embutidas, que abre direto no navegador.
Foi pensado para público sem formação em cibersegurança.

**Tela principal**
- Cabeçalho com uma etiqueta de remessa: nível de atenção, contagem por gravidade e um
  código de barras em que cada traço é um alerta (mais largo quanto mais grave).
- "O caminho do pedido": as paradas por onde os dados passam, com os serviços de fora
  destacados e o número de alertas de cada parada.
- "Portas abertas": cada serviço Docker, se a porta está aberta ou fechada.
- "O que encontramos": lista com filtro por gravidade. Cada item abre com explicação em
  palavras simples, analogia, o que pode acontecer, como corrigir e onde está.
- Achados que dependem de algo fora do repositório (por exemplo o `.env`) aparecem como
  "a confirmar". E-mails aparecem mascarados.

**Modo apresentação** ("Apresentar em tela cheia", setas do teclado, Esc para sair)
- Capa e um slide por achado, todos com o mesmo padrão e sem rolagem.
- Cada slide traz duas cenas desenhadas, "como está hoje" e "como deveria ficar".
  As cenas ficam em `security_scanner/templates/ilustracoes.js`.
- A tela é escalada de uma vez só, então o visual é igual em qualquer tamanho de janela.

As explicações ficam em `security_scanner/explain.py`. Exemplo pronto em
[`reports/painel_br_entregas.html`](reports/painel_br_entregas.html).

Testes: `python3 -m unittest discover tests`.

## O que a ferramenta verifica

### Docker Compose (`security_scanner/checks/docker_compose.py`)
| Regra | Severidade | O que detecta |
|---|---|---|
| DC001 | HIGH | `N8N_SECURE_COOKIE=false` (cookie de sessão sem flag Secure) |
| DC002 | CRITICAL | n8n exposto sem nenhuma variável de autenticação configurada |
| DC003 | MEDIUM | Serviço publicado no host sem nenhum proxy reverso/TLS na stack |
| DC004 | CRITICAL | Gateway de WhatsApp (WAHA) sem `WAHA_API_KEY`/`WHATSAPP_API_KEY` |
| DC005 | HIGH | Segredo aparentemente em texto plano em `environment:` |
| DC006 | LOW | Imagem Docker sem versão fixa (`latest` ou sem tag) |
| DC007 | LOW | Sessão do WhatsApp em volume e motor não oficial (NOWEB) |
| DC008 | MEDIUM | Banco de dados na mesma rede que serviço exposto publicamente |

### Workflows n8n (`security_scanner/checks/n8n_workflow.py`)
| Regra | Severidade | O que detecta |
|---|---|---|
| N8N001 | MEDIUM | Formulário/webhook público sem CAPTCHA/rate limit |
| N8N002 | MEDIUM | Campos do formulário interpolados em HTML de e-mail sem escaping (injeção de HTML) |
| N8N003 | MEDIUM | CEP do formulário usado para montar URL de API sem validar formato |
| N8N004 | LOW | Chamada HTTP em Code node sem `timeout` |
| N8N005 | INFO | Dados pessoais persistidos em serviço externo (LGPD) |
| N8N006 | LOW | E-mail real hardcoded no workflow versionado |
| N8N008 | HIGH | Segredo aparentemente em texto plano nos parâmetros de um node |
| N8N010 | MEDIUM | Formulário coleta dados pessoais sem aviso de privacidade (LGPD) |
| N8N011 | LOW | Google Sheets sem `cellFormat: RAW` (injeção de fórmula), a confirmar |
| N8N012 | LOW | Workflow sem tratamento de erro (`errorWorkflow`/`onError`) |
| N8N013 | INFO | Tabela de preços com todos os valores em zero |
| X001 | INFO | WAHA aponta para um webhook que não existe nos workflows (entre arquivos) |

### Scripts Python (`security_scanner/checks/python_code.py`, via `ast`)
| Regra | Severidade | O que detecta |
|---|---|---|
| PY001 | LOW | Chamada `requests.*` sem `timeout=` |
| PY002 | MEDIUM | Entrada de `input()` usada em URL sem validação de formato |
| PY003 | LOW | Chamada de rede fora de `try/except` |
| PY005 | HIGH | Uso de `eval`/`exec`/`pickle.loads` |

### Segredos em qualquer arquivo texto (`security_scanner/checks/secrets.py`)
Regex para AWS keys, Google API keys, tokens do Slack, blocos de chave
privada e atribuições `senha=`/`token=`/`secret=` em texto plano.

## Principais achados no projeto BR Entregas

A varredura do `sample_target/` (relatório completo em
[`reports/relatorio_br_entregas.md`](reports/relatorio_br_entregas.md))
aponta, em resumo:

- **CRÍTICO** - n8n exposto na porta 80 sem nenhuma autenticação
  configurada no `docker-compose.yaml`: quem alcançar essa porta acessa
  o editor de workflows, as credenciais salvas (SMTP, Google Sheets) e
  os webhooks.
- **CRÍTICO** - WAHA (gateway do WhatsApp, ponto 1 do fluxo —
  "Solicitação") exposto na porta 3000 sem chave de API: qualquer um
  poderia ler/enviar mensagens da conta da empresa.
- **ALTO** - `N8N_SECURE_COOKIE=false` deixa o cookie de sessão do n8n
  vulnerável a interceptação fora de uma rede confiável.
- **MÉDIO** - o corpo HTML do e-mail de notificação (nó "Send an
  Email1") interpola campos do formulário sem escaping, permitindo
  injeção de HTML/links falsos por um solicitante malicioso.
- **MÉDIO** - o formulário público de solicitação não tem
  CAPTCHA/rate limit, e o CEP informado é usado para montar URLs de
  API sem validar o formato antes.
- **BAIXO/INFO** - chamadas HTTP (Python e Code node) sem `timeout` nem
  tratamento de exceção; e-mail de teste hardcoded no workflow; dados
  pessoais (nome, CEP, endereço) do formulário sendo gravados em uma
  planilha do Google compartilhada - um lembrete de LGPD, não um bug
  de código.

Nenhum desses achados aponta uma falha na *lógica de negócio* do
fluxo (cálculo de rota/preço, distribuição a parceiros); todos são
sobre como o sistema é exposto e como os dados dos clientes/parceiros
são protegidos em trânsito e em repouso.

## Limitações

Esta é uma análise estática por heurísticas/regex, pensada para uso
didático em um projeto de extensão - ela não substitui um pentest, uma
revisão manual de código ou uma ferramenta de SAST completa (ex.:
Semgrep, Bandit). Falsos positivos e falsos negativos são esperados;
cada achado deve ser validado manualmente antes de virar uma ação
corretiva.

## Estrutura do repositório

```
security_scanner/        # pacote da ferramenta
  checks/                 # uma checagem por tipo de arquivo
  models.py               # Finding / ScanResult
  scanner.py              # percorre o diretório e aplica as checagens
  report.py               # renderiza console / markdown / json / html
  explain.py              # explicações em linguagem simples (painel HTML)
  flow.py                 # fluxo e serviços Docker para o painel
  templates/painel.html   # modelo do painel e do modo apresentação
  templates/ilustracoes.js # desenhos SVG e cenas por regra
  templates/fonts/        # fontes Barlow (licença OFL), embutidas no painel
  cli.py                  # argparse + entrypoint
sample_target/            # cópia do projeto BR Entregas usada como exemplo
reports/                  # relatório e painel gerados a partir do sample_target
tests/                    # testes automatizados (python3 -m unittest discover tests)
```
