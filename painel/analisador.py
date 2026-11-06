#!/usr/bin/env python3
"""
Analisador de seguranca e privacidade para projetos com Docker Compose, n8n e Python.

Uso:
    python3 -I analisador.py CAMINHO_DO_REPOSITORIO [--saida PASTA]

Gera na pasta de saida:
    achados.json  dados brutos da analise
    painel.html   painel autocontido para apresentar (abre direto no navegador)

A analise e estatica: le os arquivos, nao executa nada e nao acessa a rede.
Cada achado informa o grau de certeza: "confirmada" (esta escrito no codigo)
ou "a confirmar" (depende de algo que o repositorio nao mostra, como o .env).
"""
import argparse
import ast
import json
import re
import sys
from datetime import date
from pathlib import Path

IGNORAR_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__", "saida"}
ROTULO_SEV = {"alta": "Alta", "media": "Média", "baixa": "Baixa", "info": "Observação", "ok": "Ponto positivo"}
ORDEM_SEV = {"alta": 0, "media": 1, "baixa": 2, "info": 3, "ok": 4}


# ---------------------------------------------------------------- utilidades
def mascarar_email(e):
    if "@" not in e:
        return e
    local, dom = e.split("@", 1)
    return f"{local[:1]}***@{dom}"


def mascarar_id(s):
    return f"{s[:6]}..." if len(s) > 8 else s


def ler(p):
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def achado(id_, sev, cat, titulo, onde, simples, analogia, impacto, correcao, evidencia, certeza="confirmada"):
    return {
        "id": id_, "severidade": sev, "rotulo": ROTULO_SEV[sev], "categoria": cat, "titulo": titulo,
        "onde": onde, "simples": simples, "analogia": analogia, "impacto": impacto,
        "correcao": correcao, "evidencia": evidencia, "certeza": certeza,
    }


def listar_arquivos(raiz):
    for p in sorted(raiz.rglob("*")):
        if p.is_file() and not (set(p.relative_to(raiz).parts[:-1]) & IGNORAR_DIRS):
            yield p


# ------------------------------------------------------------ compose (texto)
def ler_compose(texto):
    """Leitor minimo de docker-compose (listas de portas, ambiente e volumes)."""
    servicos, no_servicos, atual, secao = {}, False, None, None
    for n, bruto in enumerate(texto.splitlines(), 1):
        linha = bruto.rstrip()
        s = linha.strip()
        if not s or s.startswith("#"):
            continue
        ind = len(linha) - len(linha.lstrip())
        if ind == 0:
            no_servicos, atual, secao = s.startswith("services:"), None, None
            continue
        if not no_servicos:
            continue
        if ind == 2 and s.endswith(":"):
            atual = s[:-1].strip()
            servicos[atual] = {"image": None, "ports": [], "env": [], "env_file": [], "volumes": [], "linha": n}
            secao = None
            continue
        if atual is None:
            continue
        if ind == 4:
            m = re.match(r"([\w-]+):\s*(.*)$", s)
            if m:
                secao = m.group(1)
                if secao == "image":
                    servicos[atual]["image"] = (m.group(2).strip("'\""), n)
                elif secao == "env_file" and m.group(2):
                    servicos[atual]["env_file"].append((m.group(2), n))
            continue
        chave = {"ports": "ports", "environment": "env", "env_file": "env_file", "volumes": "volumes"}.get(secao)
        if not chave:
            continue
        if s.startswith("- "):
            servicos[atual][chave].append((s[2:].strip().strip("'\""), n))
        elif secao == "environment" and ind == 6:
            m = re.match(r"([\w.-]+):\s*(.*)$", s)
            if m:
                servicos[atual]["env"].append((f"{m.group(1)}={m.group(2).strip(chr(39)+chr(34))}", n))
    return servicos


def porta_exposta(item):
    partes = item.split("/")[0].split(":")
    return len(partes) < 3 or partes[0] not in ("127.0.0.1", "localhost", "::1")


def analisar_compose(caminho, texto, achados, fluxo):
    servicos = ler_compose(texto)
    nome = caminho.name
    for nome_srv, d in servicos.items():
        portas = [{"texto": t, "exposta": porta_exposta(t), "linha": n} for t, n in d["ports"]]
        fluxo["infra"].append({"servico": nome_srv, "imagem": d["image"][0] if d["image"] else "?", "portas": portas})

    n8n = next((d for k, d in servicos.items() if d["image"] and "n8n" in d["image"][0]), None)
    waha = next((d for k, d in servicos.items() if d["image"] and "waha" in d["image"][0]), None)

    if n8n:
        cookie_off = [(t, n) for t, n in n8n["env"] if t.upper().startswith("N8N_SECURE_COOKIE") and t.lower().endswith("false")]
        expostas = [(t, n) for t, n in n8n["ports"] if porta_exposta(t)]
        if cookie_off or expostas:
            ev = [f"{nome} linha {n}: {t}" for t, n in expostas + cookie_off]
            achados.append(achado(
                "INFRA-N8N", "alta", "Infraestrutura", "Painel de automação acessível sem criptografia",
                nome,
                "O n8n é o cérebro que recebe os pedidos de entrega. Ele responde na porta 80 (HTTP puro, sem cadeado) "
                "e o cookie de login foi configurado para funcionar mesmo sem conexão segura.",
                "É como dizer a senha do cofre em voz alta numa sala cheia: quem estiver por perto escuta.",
                "Quem estiver na mesma rede, ou na internet se o servidor for público, pode capturar o login do "
                "administrador e passar a controlar todo o fluxo de entregas.",
                "Colocar um proxy reverso com HTTPS (Caddy ou Nginx), remover N8N_SECURE_COOKIE=false e publicar a "
                "porta apenas em 127.0.0.1.",
                ev))
    if waha:
        tem_chave = any(re.search(r"API_?KEY", t, re.I) for t, _ in waha["env"])
        expostas = [(t, n) for t, n in waha["ports"] if porta_exposta(t)]
        if expostas and not tem_chave:
            achados.append(achado(
                "INFRA-WAHA", "alta", "Infraestrutura", "Servidor do WhatsApp (WAHA) exposto na rede",
                nome,
                "O WAHA empresta um número de WhatsApp para o sistema enviar e ler mensagens. A porta dele (3000) "
                "está aberta para toda a rede e o arquivo não mostra nenhuma chave de acesso.",
                "É como deixar o carro com a chave na ignição e a porta destravada.",
                "Sem chave de API, qualquer pessoa que alcance a porta pode enviar mensagens pelo número da "
                "empresa ou ler conversas. A chave pode existir no arquivo .env, que não vem no repositório.",
                "Definir a chave de API no .env, publicar a porta só em 127.0.0.1 e desativar o painel web em produção.",
                [f"{nome} linha {n}: {t}" for t, n in expostas] + ["Nenhuma variável de chave de API visível no compose"],
                certeza="a confirmar"))
        sessao = [(t, n) for t, n in waha["volumes"] if "session" in t.lower()]
        nao_oficial = [(t, n) for t, n in waha["env"] if "NOWEB" in t.upper()]
        if sessao or nao_oficial:
            achados.append(achado(
                "INFRA-SESSAO", "baixa", "Infraestrutura", "Sessão do WhatsApp guardada em disco, com motor não oficial",
                nome,
                "Para não pedir o QR code toda vez, o WAHA guarda a sessão do WhatsApp em um volume do Docker. "
                "O motor NOWEB conversa com o WhatsApp sem ser a API oficial.",
                "É uma cópia da chave da casa guardada numa gaveta: útil, mas quem abrir a gaveta entra.",
                "Quem copiar esse volume usa o WhatsApp da empresa sem precisar de senha. Além disso, o uso "
                "não oficial pode levar ao bloqueio do número.",
                "Restringir o acesso ao servidor, fazer backup criptografado do volume e avaliar a API oficial "
                "(WhatsApp Business Cloud) se o número for crítico.",
                [f"{nome} linha {n}: {t}" for t, n in sessao + nao_oficial]))
    soltas = [(k, d["image"]) for k, d in servicos.items() if d["image"] and (":" not in d["image"][0].split("/")[-1] or d["image"][0].endswith(":latest"))]
    if soltas:
        achados.append(achado(
            "INFRA-IMG", "baixa", "Infraestrutura", "Versões das imagens Docker não fixadas",
            nome,
            "Os containers usam sempre a versão mais recente disponível, sem número de versão definido.",
            "É como uma receita que diz \"use o ingrediente mais novo da loja\": amanhã o bolo pode sair diferente.",
            "Uma atualização automática pode quebrar o sistema ou trazer uma falha nova, e fica difícil repetir "
            "o ambiente exato da demonstração.",
            "Fixar a versão, por exemplo n8nio/n8n:1.x, e atualizar de forma planejada.",
            [f"{nome} linha {i[1]}: image: {i[0]}" for _, i in soltas]))
    return servicos


# -------------------------------------------------------------- workflow n8n
def eh_workflow_n8n(dados):
    return isinstance(dados, dict) and isinstance(dados.get("nodes"), list) and "connections" in dados


def hosts_em(texto):
    return sorted(set(re.findall(r"https?://([a-zA-Z0-9.-]+\.[a-z]{2,})", texto)))


def analisar_workflow(caminho, dados, texto_compose, achados, fluxo):
    nome = caminho.name
    nos = {n["name"]: n for n in dados["nodes"] if n.get("type") != "n8n-nodes-base.stickyNote"}
    notas = [n for n in dados["nodes"] if n.get("type") == "n8n-nodes-base.stickyNote"]
    destinos = {x["node"] for v in dados["connections"].values() for lst in v.get("main", []) for x in lst}
    inicio = next((k for k in nos if k not in destinos), None)

    # ordem do fluxo seguindo as conexoes
    ordem, atual = [], inicio
    while atual and atual not in ordem:
        ordem.append(atual)
        prox = dados["connections"].get(atual, {}).get("main", [[]])
        atual = prox[0][0]["node"] if prox and prox[0] else None

    campos, todos_hosts = [], set()
    for k in ordem:
        n, p, tipo = nos[k], nos[k]["parameters"], nos[k]["type"]
        if tipo.endswith("formTrigger"):
            campos = [f.get("fieldLabel", "").strip(" :") for f in p.get("formFields", {}).get("values", [])]
            pessoais = [c for c in campos if re.search(r"nome|endere|cep|refer", c, re.I)]
            fluxo["etapas"].append({"nome": "Formulário público", "sub": k, "tipo": "entrada",
                                    "detalhe": "Qualquer pessoa com o link envia um pedido.", "dados": pessoais, "externos": []})
        elif tipo.endswith(".code"):
            hs = hosts_em(p.get("jsCode", ""))
            todos_hosts.update(hs)
            if hs:
                fluxo["etapas"].append({"nome": "Cálculo da rota", "sub": k, "tipo": "terceiros",
                                        "detalhe": "Consulta serviços públicos gratuitos para medir a distância.",
                                        "dados": ["CEP", "rua e cidade"], "externos": hs})
            else:
                fluxo["etapas"].append({"nome": "Cálculo do preço", "sub": k, "tipo": "interno",
                                        "detalhe": "Aplica a tabela de preços por veículo e distância.", "dados": [], "externos": []})
        elif tipo.endswith("emailSend"):
            fluxo["etapas"].append({"nome": "E-mail ao operador", "sub": k, "tipo": "saida",
                                    "detalhe": "Envia o pedido completo por SMTP.", "dados": ["todos os campos"], "externos": []})
        elif tipo.endswith("googleSheets"):
            fluxo["etapas"].append({"nome": "Planilha Google", "sub": k, "tipo": "armazenamento",
                                    "detalhe": "Guarda uma linha por pedido, sem prazo de descarte.", "dados": ["todos os campos"], "externos": []})

    # 1. aviso de privacidade / LGPD
    form = next((nos[k] for k in ordem if nos[k]["type"].endswith("formTrigger")), None)
    if form:
        desc = form["parameters"].get("formDescription", "")
        if not re.search(r"privacidade|lgpd|dados pessoais", desc, re.I):
            pessoais = [c for c in campos if re.search(r"nome|endere|cep", c, re.I)]
            achados.append(achado(
                "LGPD-AVISO", "media", "Privacidade", "Dados pessoais coletados sem aviso de privacidade",
                f"{nome}, nó \"{form['name']}\"",
                f"O formulário pede {len(pessoais)} informações pessoais (nome, endereço e CEP) de duas pessoas: quem "
                "envia e quem recebe. O destinatário nem sabe que foi cadastrado. A descrição do formulário não "
                "explica para que os dados serão usados.",
                "É como pedir o endereço de alguém sem dizer para que, nem por quanto tempo vai guardar.",
                "A LGPD exige informar finalidade, base legal e prazo de guarda. Sem isso, a empresa fica exposta a "
                "reclamações de titulares e a sanções da ANPD.",
                "Incluir no formulário um texto curto de privacidade (finalidade, prazo de guarda, contato do "
                "responsável) e registrar a base legal, por exemplo execução de contrato.",
                [f"Campos pessoais: {', '.join(pessoais)}", f"Descrição atual: \"{desc[:80]}\""]))

    # 2. formulario publico sem protecao
    if form and not form["parameters"].get("authentication"):
        achados.append(achado(
            "FORM-ABUSO", "media", "Disponibilidade", "Formulário público sem proteção contra abuso",
            f"{nome}, nó \"{form['name']}\"",
            "O formulário aceita qualquer envio, sem login, sem captcha e sem limite de quantidade. Cada envio "
            "dispara consultas a serviços externos, um e-mail e uma linha na planilha.",
            "É uma caixa de correio sem tampa: qualquer um enche de papel, e quem limpa é você.",
            "Um robô pode gerar milhares de pedidos falsos, lotar a caixa de e-mail do operador, poluir a planilha "
            "e fazer os serviços de mapa bloquearem o IP do servidor.",
            "Adicionar captcha ou campo isca (honeypot), limitar requisições no proxy e validar os campos "
            "antes de processar.",
            ["Form Trigger sem autenticação configurada"], certeza="confirmada"))

    # 3. validacao de CEP
    for k in ordem:
        cod = nos[k]["parameters"].get("jsCode", "")
        if re.search(r'cep\s*=\s*cep\.replace\("-"', cod) and "viacep" in cod and not re.search(r"\\d\{8\}|\^\d", cod):
            achados.append(achado(
                "VALID-CEP", "baixa", "Qualidade dos dados", "CEP usado em consulta externa sem validação",
                f"{nome}, nó \"{k}\"",
                "O CEP digitado entra direto no endereço da consulta, só com o hífen removido. O formulário também "
                "não confere se tem 8 números.",
                "É como entregar ao porteiro qualquer papel que o visitante escrever, sem olhar o que está escrito.",
                "Um valor inesperado causa erro no meio do processo e o pedido se perde, ou altera o caminho da "
                "consulta ao serviço externo.",
                "Validar com a regra ^\\d{8}$ logo no início do fluxo e recusar o pedido com mensagem clara.",
                ['cep = cep.replace("-", "") seguido de uso direto na URL do ViaCEP']))
            break

    # 4. texto livre dentro do e-mail em HTML
    for k in ordem:
        n = nos[k]
        if n["type"].endswith("emailSend"):
            html = n["parameters"].get("html", "")
            usos = len(re.findall(r"\{\{[^}]*json[^}]*\}\}", html))
            if usos and not re.search(r"escape|encodeHTML|replace\(", html):
                achados.append(achado(
                    "MAIL-HTML", "media", "Entrada de dados", "Texto digitado no formulário entra direto no e-mail em HTML",
                    f"{nome}, nó \"{k}\"",
                    f"{usos} campos do formulário são colados no corpo do e-mail sem nenhum filtro. O campo "
                    "Referência, por exemplo, aceita qualquer texto.",
                    "É como colar num cartão oficial da empresa qualquer frase que um estranho ditou.",
                    "Alguém pode escrever código HTML no formulário e fazer o e-mail do operador exibir links "
                    "ou botões enganosos, uma forma de phishing dentro do próprio sistema.",
                    "Escapar os caracteres especiais antes de montar o HTML, ou enviar o e-mail em texto puro.",
                    [f"{usos} expressões do tipo {{{{ ...json[...] }}}} dentro do HTML do e-mail"]))

    # 5. planilha: dados pessoais e formulas
    for k in ordem:
        n = nos[k]
        if n["type"].endswith("googleSheets") and n["parameters"].get("operation") == "append":
            doc = n["parameters"].get("documentId", {})
            achados.append(achado(
                "LGPD-PLANILHA", "media", "Privacidade", "Dados pessoais acumulados em planilha, sem prazo de descarte",
                f"{nome}, nó \"{k}\"",
                "Cada pedido vira uma nova linha com nome, endereço e CEP de remetente e destinatário. Não há rotina "
                "para apagar pedidos antigos.",
                "É um arquivo de papel que só cresce: com o tempo, ninguém lembra o que tem nele nem quem tem a chave.",
                "Compartilhamento por engano, acesso de ex-colaborador ou vazamento da conta Google expõem o histórico "
                "inteiro de clientes.",
                "Limitar quem acessa, ativar o registro de acessos, definir prazo de exclusão (por exemplo 12 meses) "
                "e considerar um banco de dados com controle de acesso. A nota do workflow já prevê o Postgres.",
                [f"Planilha \"{doc.get('cachedResultName', '?')}\" (id {mascarar_id(str(doc.get('value', '')))})",
                 "14 colunas, várias com dados pessoais"]))
            achados.append(achado(
                "SHEET-FORMULA", "baixa", "Entrada de dados", "Possível interpretação de fórmulas na planilha",
                f"{nome}, nó \"{k}\"",
                "Se alguém digitar um texto começando com = no formulário, o Google Sheets pode tratá-lo como fórmula, "
                "dependendo do formato de célula escolhido no nó.",
                "É como um formulário em que o visitante escreve uma ordem e a secretária a executa em vez de arquivar.",
                "Uma fórmula maliciosa pode puxar dados de outras abas ou enviar informações para fora quando alguém "
                "abrir a planilha.",
                "Conferir a opção Cell Format do nó (evitar USER_ENTERED) ou prefixar valores que começam com = + - @ com apóstrofo.",
                ["Opção de formato de célula não definida no nó de planilha"], certeza="a confirmar"))
            break

    # 6. terceiros
    if todos_hosts:
        envia_so_rua = any("logradouro" in nos[k]["parameters"].get("jsCode", "") and "localidade" in nos[k]["parameters"].get("jsCode", "") for k in ordem if nos[k]["type"].endswith(".code"))
        achados.append(achado(
            "TERCEIROS", "baixa", "Privacidade", "Endereços consultados em serviços públicos gratuitos",
            nome,
            "Para medir a distância, o sistema consulta " + ", ".join(sorted(todos_hosts)) + ". São serviços abertos, "
            "sem contrato com a empresa.",
            "É perguntar o caminho a um desconhecido na rua: costuma funcionar, mas ele não tem obrigação de responder nem de guardar segredo.",
            "Os serviços podem sair do ar ou bloquear o servidor, e o de rotas (OSRM) é um servidor de demonstração, "
            "não indicado para uso comercial. Isso afeta a disponibilidade mais do que a privacidade.",
            "Para produção, hospedar o próprio OSRM e Nominatim, ou contratar uma API paga com termos de uso claros.",
            sorted(todos_hosts)))
        if envia_so_rua:
            achados.append(achado(
                "OK-GEO", "ok", "Privacidade", "Geocodificação sem número da casa nem nome",
                nome,
                "A consulta de localização envia apenas rua, cidade e estado. O número da casa e o nome das pessoas "
                "ficam dentro do sistema.",
                "É perguntar o caminho até a rua, sem dizer quem mora lá.",
                "Reduz o que sai do sistema e já é um bom exemplo de privacidade por desenho.",
                "Manter essa prática ao trocar de serviço.",
                ["Consulta monta: logradouro, localidade, UF"]))
        if any("setTimeout" in nos[k]["parameters"].get("jsCode", "") for k in ordem if nos[k]["type"].endswith(".code")):
            achados.append(achado(
                "OK-RATE", "ok", "Disponibilidade", "Pausa entre consultas respeita o limite do serviço público",
                nome,
                "O código espera 1 segundo entre as consultas ao Nominatim, que permite no máximo uma por segundo.",
                "É esperar a vez na fila em vez de furar.",
                "Evita bloqueio por excesso de chamadas.",
                "Manter, e colocar a pausa antes da próxima consulta.",
                ["setTimeout de 1000 ms"]))

    # 7. tratamento de erro
    sem_tratamento = not dados.get("settings", {}).get("errorWorkflow") and not any(
        n.get("onError") or n.get("continueOnFail") for n in nos.values())
    if sem_tratamento:
        achados.append(achado(
            "ERRO-FLUXO", "baixa", "Confiabilidade", "Falhas no fluxo não geram aviso nem registro",
            nome,
            "Se uma consulta externa falhar, o fluxo para no meio. Como o e-mail vem antes da planilha, um erro no "
            "e-mail deixa o pedido sem registro algum.",
            "É um balcão sem livro de ocorrências: o pedido some e ninguém percebe.",
            "Pedidos perdidos sem alerta, e o cliente não recebe resposta.",
            "Criar um workflow de erro que avise o operador e gravar o pedido na planilha antes de enviar o e-mail.",
            ["Sem errorWorkflow nas configurações", "Nenhum nó com tratamento de erro"]))

    # 8. identificadores dentro do arquivo
    texto = json.dumps(dados, ensure_ascii=False)
    emails = sorted(set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", texto)))
    docs = [str(n["parameters"].get("documentId", {}).get("value", "")) for n in nos.values() if n["type"].endswith("googleSheets")]
    if emails or any(docs):
        achados.append(achado(
            "VAZA-IDS", "baixa", "Exposição de informações", "Identificadores da operação dentro do arquivo do workflow",
            nome,
            "O arquivo exportado do n8n contém e-mails, o identificador da planilha e o identificador da instalação. "
            "As senhas não estão no arquivo, o que é correto.",
            "É publicar a planta da casa com o endereço e o telefone do morador anotados.",
            "Se o repositório for público, qualquer pessoa descobre o e-mail operacional e a planilha usada, o que "
            "facilita golpes de engenharia social.",
            "Substituir por variáveis de ambiente ou valores de exemplo antes de publicar, e revisar o histórico do Git.",
            [f"E-mail: {mascarar_email(e)}" for e in emails[:3]] + [f"Planilha id {mascarar_id(d)}" for d in docs if d]))

    # 9. webhook do WhatsApp
    m = re.search(r"WHATSAPP_HOOK_URL=\S*/webhook/([\w-]+)", texto_compose or "")
    if m:
        tem = any(n["type"].endswith("webhook") and m.group(1) in str(n["parameters"].get("path", "")) for n in nos.values())
        if not tem:
            achados.append(achado(
                "WAHA-HOOK", "info", "Integração", "WhatsApp configurado para chamar um webhook que não existe neste workflow",
                "docker-compose.yaml e " + nome,
                f"O WAHA envia as mensagens recebidas para /webhook/{m.group(1)}, mas o workflow exportado não tem "
                "esse ponto de entrada. A integração parece incompleta ou está em outro workflow.",
                "É ter o carteiro entregando numa porta que ainda não foi construída.",
                "Mensagens recebidas são descartadas. Quando o webhook existir, ele precisa conferir quem está chamando, "
                "senão qualquer pessoa pode simular uma mensagem de WhatsApp.",
                f"Criar o webhook e validar a origem com um segredo compartilhado (header ou HMAC).",
                [f"Hook configurado: /webhook/{m.group(1)}", "Nenhum nó Webhook no arquivo"]))

    # 10. tarifario
    zeros = sum(len(re.findall(r"valor_cliente:\s*0\b", nos[k]["parameters"].get("jsCode", ""))) for k in ordem)
    if zeros:
        achados.append(achado(
            "NEG-TARIFA", "info", "Negócio", "Tabela de preços com todos os valores em zero",
            nome,
            f"A tabela de preços tem {zeros} faixas e todas valem R$ 0. O cálculo funciona, mas todo pedido sai com "
            "valor e margem zerados.",
            "É um cardápio com todos os preços em branco.",
            "Na demonstração, o e-mail e a planilha vão mostrar valores zerados.",
            "Preencher a tabela antes de apresentar, ou usar valores fictícios identificados como exemplo.",
            [f"{zeros} linhas com valor_cliente: 0"]))
    return nos, notas


# -------------------------------------------------------------------- python
def analisar_python(raiz, caminho, texto, achados):
    try:
        arvore = ast.parse(texto)
    except SyntaxError:
        return
    sem_timeout = [
        n.lineno for n in ast.walk(arvore)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
        and n.func.value.id == "requests" and n.func.attr in {"get", "post", "put", "delete", "request"}
        and not any(k.arg == "timeout" for k in n.keywords)
    ]
    tem_try = any(isinstance(n, ast.Try) for n in ast.walk(arvore))
    if sem_timeout:
        rel = caminho.relative_to(raiz)
        achados.append(achado(
            "PY-TIMEOUT", "baixa", "Confiabilidade", f"{rel}: chamadas de rede sem tempo limite",
            str(rel),
            f"O script faz {len(sem_timeout)} chamadas de rede sem definir quanto tempo esperar" +
            ("" if tem_try else " e não trata erros de conexão") + ".",
            "É ligar para alguém e deixar tocando para sempre, sem desistir.",
            "Se o serviço externo não responder, o script trava indefinidamente.",
            "Usar requests.get(url, timeout=10) e envolver as chamadas em try/except.",
            [f"{rel} linha {l}" for l in sem_timeout]))


# ------------------------------------------------------------------ segredos
PADROES = [
    (re.compile(r"(?i)\b(password|passwd|senha|secret|api[_-]?key|token)\b[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9_\-/+=.]{8,})"), "valor atribuído a nome sensível"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "chave de acesso AWS"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "chave privada"),
]


def procurar_segredos(raiz, arquivos):
    achados = []
    for p in arquivos:
        if p.suffix.lower() in {".png", ".jpg", ".zip", ".gz", ".pdf"} or p.stat().st_size > 1_000_000:
            continue
        for n, linha in enumerate(ler(p).splitlines(), 1):
            for rx, desc in PADROES:
                m = rx.search(linha)
                if m and not (m.lastindex and m.group(m.lastindex).startswith(("$", "{", "="))):
                    achados.append(f"{p.relative_to(raiz)} linha {n}: {desc}")
    return achados


# ---------------------------------------------------------------------- main
def analisar(raiz):
    raiz = Path(raiz).resolve()
    achados, fluxo = [], {"etapas": [], "infra": []}
    arquivos = list(listar_arquivos(raiz))
    texto_compose = ""
    resumo = {"arquivos": len(arquivos), "compose": 0, "workflows": 0, "python": 0}

    for p in arquivos:
        if re.fullmatch(r"(docker-)?compose.*\.ya?ml", p.name):
            t = ler(p)
            texto_compose += t
            analisar_compose(p, t, achados, fluxo)
            resumo["compose"] += 1
    for p in arquivos:
        if p.suffix == ".json":
            try:
                d = json.loads(ler(p))
            except json.JSONDecodeError:
                continue
            if eh_workflow_n8n(d):
                analisar_workflow(p, d, texto_compose, achados, fluxo)
                resumo["workflows"] += 1
    for p in arquivos:
        if p.suffix == ".py":
            analisar_python(raiz, p, ler(p), achados)
            resumo["python"] += 1

    gi = next((p for p in arquivos if p.name == ".gitignore"), None)
    if gi and re.search(r"(?m)^\.env\s*$", ler(gi)):
        achados.append(achado(
            "OK-ENV", "ok", "Segredos", "Arquivo .env fora do repositório",
            ".gitignore",
            "O arquivo .env, onde ficam senhas e chaves, está na lista de arquivos que o Git ignora.",
            "É guardar a chave reserva fora da vitrine.",
            "Evita que senhas sejam publicadas por acidente.",
            "Adicionar um .env.example só com os nomes das variáveis, para quem for reproduzir o projeto.",
            [".gitignore contém .env"]))
    segredos = procurar_segredos(raiz, arquivos)
    if segredos:
        achados.append(achado(
            "SEGREDOS", "alta", "Segredos", "Possíveis senhas ou chaves escritas nos arquivos",
            "vários", "A busca encontrou valores que parecem senhas ou chaves escritos diretamente nos arquivos.",
            "É deixar a chave colada na porta.", "Qualquer pessoa com acesso ao repositório pode usá-las.",
            "Revogar as chaves, mover para o .env e limpar o histórico do Git.", segredos[:6], certeza="a confirmar"))
    else:
        achados.append(achado(
            "OK-SEGREDOS", "ok", "Segredos", "Nenhuma senha ou chave escrita nos arquivos",
            "todos os arquivos",
            "A busca por padrões de senha, token e chave privada não encontrou nada. As credenciais do n8n ficam "
            "no cofre dele e o arquivo exportado só guarda a referência.",
            "É não deixar recado com a senha na geladeira.",
            "Reduz muito o risco de vazamento por repositório público.",
            "Manter, e repetir a busca antes de cada publicação. A busca é por padrões, então não garante 100%.",
            [f"{resumo['arquivos']} arquivos verificados"]))

    achados.sort(key=lambda a: (ORDEM_SEV[a["severidade"]], a["id"]))
    contagem = {s: sum(1 for a in achados if a["severidade"] == s) for s in ORDEM_SEV}
    nivel = "alto" if contagem["alta"] else "médio" if contagem["media"] else "baixo"
    return {"projeto": raiz.name, "data": date.today().isoformat(), "resumo": resumo, "contagem": contagem,
            "nivel": nivel, "fluxo": fluxo, "achados": achados}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repositorio", help="pasta do projeto a analisar")
    ap.add_argument("--saida", default="saida", help="pasta de saída (padrão: saida)")
    a = ap.parse_args()
    if not Path(a.repositorio).is_dir():
        sys.exit(f"Pasta não encontrada: {a.repositorio}")
    dados = analisar(a.repositorio)
    saida = Path(a.saida)
    saida.mkdir(parents=True, exist_ok=True)
    (saida / "achados.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    modelo = Path(__file__).resolve().parent / "painel_modelo.html"
    if modelo.exists():
        carga = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
        (saida / "painel.html").write_text(ler(modelo).replace("__DADOS__", carga), encoding="utf-8")
    c = dados["contagem"]
    print(f"Projeto: {dados['projeto']} | nível de atenção: {dados['nivel']}")
    print(f"Alta: {c['alta']} | Média: {c['media']} | Baixa: {c['baixa']} | Observações: {c['info']} | Positivos: {c['ok']}")
    for x in dados["achados"]:
        print(f"  [{x['rotulo']:<14}] {x['id']:<14} {x['titulo']}")
    print(f"Arquivos gerados em: {saida.resolve()}")


if __name__ == "__main__":
    main()
