<p align="center">
  <img src="docs/img/banner.png" alt="Rastro: segurança e privacidade para automações de entrega, explicadas para qualquer pessoa" width="100%">
</p>

<p align="center">
  <img alt="Testes" src="https://github.com/Saravtb/Projeto-Extensao-Analise/actions/workflows/testes.yml/badge.svg">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.9%2B-1f5fbf?style=for-the-badge&labelColor=14171c">
  <img alt="Tipo" src="https://img.shields.io/badge/An%C3%A1lise-est%C3%A1tica-ffcf1f?style=for-the-badge&labelColor=14171c">
  <img alt="Foco" src="https://img.shields.io/badge/Foco-Seguran%C3%A7a%20%2B%20LGPD-b3261e?style=for-the-badge&labelColor=14171c">
  <img alt="Licença" src="https://img.shields.io/badge/Licen%C3%A7a-MIT-6b7280?style=for-the-badge&labelColor=14171c">
  <img alt="Saída" src="https://img.shields.io/badge/Sa%C3%ADda-HTML%20%7C%20Markdown%20%7C%20JSON-1f7a4c?style=for-the-badge&labelColor=14171c">
</p>

<p align="center">
  <a href="#o-problema">O problema</a> &middot;
  <a href="#o-que-ele-entrega">O que entrega</a> &middot;
  <a href="#como-rodar">Como rodar</a> &middot;
  <a href="#resultado-no-projeto-de-exemplo">Resultado</a> &middot;
  <a href="#como-funciona">Como funciona</a> &middot;
  <a href="#limitações">Limitações</a>
</p>

<p align="center">
  <img src="docs/img/painel-topo.png" alt="Painel do Rastro: título, etiqueta de remessa com nível de atenção e código de barras dos alertas" width="900">
</p>

---

## O problema

Um projeto de extensão automatiza pedidos de entrega por formulário, WhatsApp e planilha.
Funciona, mas ninguém tinha olhado por onde os dados dos clientes passam, o que está
exposto na internet e o que a LGPD pede. Relatório técnico de segurança costuma ser lido
só por quem já é da área, e o público de um congresso não é.

> [!NOTE]
> O nome vem do rastreio de encomenda e do rastro que os dados do cliente deixam no
> caminho. O pacote Python se chama `security_scanner`.

O Rastro faz duas coisas: **lê os arquivos do projeto e aponta as más configurações**, e
**conta cada achado em linguagem simples**, com uma analogia do dia a dia e um desenho de
"como está hoje" e "como deveria ficar".

## O que ele entrega

| | Painel HTML | Modo apresentação | Linha de comando |
|---|---|---|---|
| **O que é** | Um arquivo único, com fontes embutidas, que abre direto no navegador | Capa e um slide por achado, em tela cheia | Relatório em Markdown ou JSON, com código de saída para CI |
| **Para quem** | Quem quer explorar o resultado | Quem vai apresentar para um público leigo | Quem quer integrar a outra ferramenta |
| **Destaques** | Caminho do pedido, portas abertas e lista filtrável por gravidade | Mesmo padrão em todos os slides, sem rolagem, em qualquer tamanho de tela | `--fail-on CRITICAL` falha a execução se houver algo crítico |

Cada achado é explicado em cinco partes: **o que é, em palavras simples**, **uma analogia**,
**o que pode acontecer**, **como corrigir** e **onde está**. O que depende de algo fora do
repositório, como o `.env`, aparece como *a confirmar*, e e-mails aparecem mascarados.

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
`sample_target/` traz uma cópia dos arquivos do projeto BR Entregas (`docker-compose.yaml`,
`api.py` e o export do workflow n8n), usada como exemplo. Os resultados prontos estão em
[`reports/`](reports/). Testes: `python3 -m unittest discover tests`.

## Resultado no projeto de exemplo

20 pontos de atenção e 3 boas práticas já presentes. O painel agrupa por regra, então a linha de
comando, que lista cada ocorrência (25 no total), mostra um número maior:

<p>
  <img alt="2 críticos" src="https://img.shields.io/badge/Cr%C3%ADtica-2-b3261e?style=for-the-badge&labelColor=14171c">
  <img alt="1 alto" src="https://img.shields.io/badge/Alta-1-d4500a?style=for-the-badge&labelColor=14171c">
  <img alt="6 médios" src="https://img.shields.io/badge/M%C3%A9dia-6-ffcf1f?style=for-the-badge&labelColor=14171c">
  <img alt="8 baixos" src="https://img.shields.io/badge/Baixa-8-1f5fbf?style=for-the-badge&labelColor=14171c">
  <img alt="3 observações" src="https://img.shields.io/badge/Observa%C3%A7%C3%A3o-3-6b7280?style=for-the-badge&labelColor=14171c">
  <img alt="3 boas práticas" src="https://img.shields.io/badge/J%C3%A1%20est%C3%A1%20bom-3-1f7a4c?style=for-the-badge&labelColor=14171c">
</p>

| Gravidade | O que foi encontrado |
|---|---|
| **Crítica** | O painel do n8n e o gateway do WhatsApp estão publicados sem nenhuma autenticação visível no `docker-compose.yaml`. Ambos aparecem como *a confirmar*, porque a configuração pode estar no `.env`, que não faz parte do repositório. |
| **Alta** | O cookie de sessão do n8n está configurado como não seguro. |
| **Média** | O formulário público não tem proteção contra abuso, coleta dados pessoais sem aviso de privacidade, e campos digitados entram no HTML do e-mail sem tratamento, e no script `api.py` o valor digitado vai direto para a URL de uma API. |
| **Já está bom** | Não há senhas nos arquivos, a consulta de endereço envia só rua e cidade, sem nome nem número, e há uma pausa entre as consultas ao serviço público de mapas. |

> [!IMPORTANT]
> A gravidade indica a **prioridade de correção**, não que algo já tenha acontecido.

## Como funciona

```mermaid
flowchart LR
    A[Pasta do projeto] --> B[scanner.py<br/>checagens por tipo de arquivo]
    B --> C[Achados]
    A --> D[flow.py<br/>caminho do pedido]
    C --> E[explain.py<br/>linguagem simples]
    D --> F[report.py]
    E --> F
    F --> G[Painel HTML]
    F --> H[Markdown]
    F --> I[JSON]
    F --> J[Console]
```

1. O `scanner.py` percorre a pasta e aplica uma checagem por tipo de arquivo: Docker Compose
   (YAML), workflows n8n (JSON), scripts Python (via `ast`) e busca de segredos por padrões.
2. Checagens entre arquivos cruzam informações, por exemplo o webhook que o WhatsApp chama
   com os workflows que existem de fato.
3. O `flow.py` reconstrói o caminho do pedido seguindo as conexões do workflow.
4. O `explain.py` liga cada regra à explicação em linguagem simples.
5. O `report.py` gera a saída escolhida. O painel é um modelo HTML preenchido com os dados em JSON.

### Regras verificadas

<details>
<summary><strong>Ver as 25 regras</strong></summary>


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

#### Segredos em qualquer arquivo texto (`security_scanner/checks/secrets.py`, regra SEC001)
Regex para AWS keys, Google API keys, tokens do Slack, blocos de chave
privada e atribuições `senha=`/`token=`/`secret=` em texto plano.

</details>

## Decisões de design

| Decisão | Motivo |
|---|---|
| Linguagem visual de logística: fita de aviso, etiqueta de remessa e código de barras dos alertas | O assunto é entrega, e isso dá identidade própria ao painel |
| Sem ícones decorativos na tela principal; desenhos só no modo apresentação | Uma ideia por slide e uma tela principal limpa |
| "Quem não deveria entrar" é um contorno tracejado com interrogação | Figura neutra, sem traços que identifiquem uma pessoa |
| Palco fixo de 720 px de altura, escalado de uma vez | Todos os slides têm os mesmos tamanhos de texto |
| Fontes Barlow e Barlow Condensed (licença OFL) embutidas | O arquivo funciona sozinho, sem internet |

## Limitações

> [!WARNING]
> É uma análise estática por padrões, pensada para uso didático em um projeto de extensão.
> Não executa o sistema, não substitui um pentest nem uma revisão manual de código e não
> chega ao nível de um SAST completo como Semgrep ou Bandit.

Falsos positivos e falsos negativos são esperados, e a busca por senhas por padrões não
garante cobertura total. Cada achado deve ser validado antes de virar ação corretiva.

## Créditos

- Os arquivos em `sample_target/` são uma cópia do projeto de extensão
  [`PrediN/projeto-extensao-cyber-dados`](https://github.com/PrediN/projeto-extensao-cyber-dados),
  usados aqui como exemplo de análise. A autoria da automação é dos respectivos autores. O
  único ajuste na cópia foi trocar o e-mail de teste do workflow por um endereço fictício.
- Fontes Barlow e Barlow Condensed, de Jeremy Tribby, sob a licença SIL OFL
  (texto em `security_scanner/templates/fonts/OFL-Barlow.txt`).

## Licença

MIT, em [`LICENSE`](LICENSE).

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
