<h1 align="center">Rastro</h1>

<p align="center">
Análise de segurança e privacidade (LGPD) para automações de entrega,<br>
com um painel feito para ser entendido por quem não é da área.
</p>

<p align="center">
<img alt="Python 3" src="https://img.shields.io/badge/python-3.9%2B-1f5fbf">
<img alt="Análise estática" src="https://img.shields.io/badge/an%C3%A1lise-est%C3%A1tica-14171c">
<img alt="Foco" src="https://img.shields.io/badge/foco-seguran%C3%A7a%20e%20LGPD-b3261e">
</p>

<p align="center">
<img src="docs/img/painel-topo.png" alt="Topo do painel: título, etiqueta de remessa com nível de atenção e código de barras dos alertas" width="900">
</p>

## O problema

Um projeto de extensão automatiza pedidos de entrega por formulário, WhatsApp e planilha.
Funciona, mas ninguém tinha olhado por onde os dados dos clientes passam, o que está
exposto na internet e o que a LGPD pede. Relatório técnico de segurança costuma ser lido
só por quem já é da área, e o público de um congresso não é.

O Rastro faz as duas coisas: lê os arquivos do projeto e aponta as más configurações, e
conta cada achado em linguagem simples, com analogia e um desenho de "como está hoje" e
"como deveria ficar".

O nome vem do rastreio de encomenda e do rastro que os dados do cliente deixam no caminho.
O pacote Python se chama `security_scanner`.

## O que ele entrega

**Um painel em um único arquivo HTML**, com as fontes embutidas, que abre direto no navegador.

<p align="center">
<img src="docs/img/painel-caminho.png" alt="Seção O caminho do pedido, com as paradas por onde os dados passam, e a seção Portas abertas" width="900">
</p>

- **O caminho do pedido:** as paradas por onde os dados passam, com os serviços de fora
  destacados e o número de alertas de cada parada.
- **Portas abertas:** cada serviço Docker e se a porta está aberta para a rede.
- **O que encontramos:** lista filtrável por gravidade. Cada item explica em palavras
  simples, dá uma analogia, diz o que pode acontecer, como corrigir e onde está.
- **Honestidade sobre incerteza:** o que depende de algo fora do repositório, como o `.env`,
  aparece como "a confirmar". E-mails aparecem mascarados.

<p align="center">
<img src="docs/img/painel-achado.png" alt="Um achado aberto, com explicação simples, analogia, impacto e correção" width="900">
</p>

**Um modo apresentação** para usar em palco: capa e um slide por achado, todos com o mesmo
padrão, sem rolagem, em qualquer tamanho de tela. Cada slide mostra duas cenas desenhadas,
"como está hoje" e "como deveria ficar".

<p align="center">
<img src="docs/img/slide-capa.png" alt="Capa da apresentação" width="440">
<img src="docs/img/slide-achado.png" alt="Slide de um achado com as cenas antes e depois" width="440">
</p>

**Também em linha de comando**, com saída em Markdown e JSON e código de saída para uso em CI.

## Como rodar

```bash
git clone https://github.com/Saravtb/Projeto-Extensao-Analise.git
cd Projeto-Extensao-Analise
pip install -r requirements.txt

# Painel HTML (abre no navegador)
python3 -m security_scanner sample_target --format html --title "BR Entregas" --output reports/painel_br_entregas.html

# Relatório em Markdown
python3 -m security_scanner sample_target --format markdown --output reports/relatorio.md

# JSON, para integrar com outra ferramenta
python3 -m security_scanner sample_target --format json

# Falha com código 1 se houver algo crítico (útil em CI)
python3 -m security_scanner sample_target --fail-on CRITICAL
```

Para analisar outro projeto, troque `sample_target` pelo caminho da pasta.
`sample_target/` traz uma cópia dos arquivos do projeto BR Entregas
(`docker-compose.yaml`, `api.py` e o export do workflow n8n) usada como exemplo.
Os resultados prontos estão em [`reports/`](reports/).

Testes: `python3 -m unittest discover tests`.

## Resultado no projeto de exemplo

No BR Entregas a análise encontrou 19 pontos de atenção e 3 boas práticas já presentes:
2 críticos, 1 alto, 5 médios, 8 baixos e 3 observações.

- **Crítico:** o painel do n8n e o gateway do WhatsApp estão publicados sem nenhuma
  autenticação visível no `docker-compose.yaml`. Os dois estão marcados como "a confirmar",
  porque a configuração pode estar no `.env`, que não faz parte do repositório.
- **Alto:** o cookie de sessão do n8n está configurado como não seguro.
- **Médio:** o formulário público não tem proteção contra abuso, coleta dados pessoais sem
  aviso de privacidade, e campos digitados entram no HTML do e-mail sem tratamento.
- **Já está bom:** o `.env` está no `.gitignore`, não há senhas no código e a consulta de
  endereço envia só rua e cidade, sem nome nem número.

A gravidade indica a **prioridade de correção**, não que algo já tenha acontecido.

## Como funciona

1. `scanner.py` percorre a pasta e aplica uma checagem por tipo de arquivo: Docker Compose
   (YAML), workflows n8n (JSON), scripts Python (via `ast`) e busca de segredos por padrões.
2. Checagens entre arquivos cruzam informações, por exemplo o webhook que o WhatsApp chama
   com os workflows que existem de fato.
3. `flow.py` reconstrói o caminho do pedido seguindo as conexões do workflow.
4. `explain.py` liga cada regra à explicação em linguagem simples.
5. `report.py` gera console, Markdown, JSON ou o painel, que é um modelo HTML preenchido
   com os dados em JSON.

<details>
<summary><strong>Regras verificadas (25)</strong></summary>


#### Docker Compose (`security_scanner/checks/docker_compose.py`)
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

#### Workflows n8n (`security_scanner/checks/n8n_workflow.py`)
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

#### Scripts Python (`security_scanner/checks/python_code.py`, via `ast`)
| Regra | Severidade | O que detecta |
|---|---|---|
| PY001 | LOW | Chamada `requests.*` sem `timeout=` |
| PY002 | MEDIUM | Entrada de `input()` usada em URL sem validação de formato |
| PY003 | LOW | Chamada de rede fora de `try/except` |
| PY005 | HIGH | Uso de `eval`/`exec`/`pickle.loads` |

#### Segredos em qualquer arquivo texto (`security_scanner/checks/secrets.py`)
Regex para AWS keys, Google API keys, tokens do Slack, blocos de chave
privada e atribuições `senha=`/`token=`/`secret=` em texto plano.

</details>

## Decisões de design do painel

- **Linguagem visual de logística:** fita de aviso, etiqueta de remessa e código de barras
  dos alertas, porque o assunto é entrega. A fita aparece uma vez por tela, como assinatura.
- **Sem ícones decorativos na tela principal.** Os desenhos aparecem só no modo apresentação,
  uma ideia por slide.
- **Figuras neutras:** "quem não deveria entrar" é um contorno tracejado com interrogação,
  sem traços que identifiquem uma pessoa.
- **Palco fixo no modo apresentação:** altura de 720 px escalada de uma vez, para que todos
  os slides tenham os mesmos tamanhos de texto.
- **Fontes embutidas:** Barlow e Barlow Condensed (licença OFL), para o arquivo funcionar sozinho.

## Limitações

É uma análise estática por padrões, pensada para uso didático em um projeto de extensão.
Não executa o sistema, não substitui um pentest nem uma revisão manual de código e não
chega ao nível de um SAST completo como Semgrep ou Bandit. Falsos positivos e falsos
negativos são esperados, e a busca por senhas por padrões não garante cobertura total.
Cada achado deve ser validado antes de virar ação corretiva.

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
