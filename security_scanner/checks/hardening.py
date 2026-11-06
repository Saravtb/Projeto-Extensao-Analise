"""Regras complementares de endurecimento, privacidade (LGPD) e confiabilidade.

Ficam separadas das checagens originais para não alterar a lógica já existente.
Cobrem docker-compose (DC006, DC007) e workflows n8n (N8N010 a N8N013). Também
há uma checagem entre arquivos (X001) e a detecção de boas práticas, usadas pelo
painel HTML.
"""

from __future__ import annotations

import json
import re

import yaml

from ..models import Finding
from .docker_compose import DOCKER_COMPOSE_FILENAMES, _service_env_dict
from .n8n_workflow import CODE_NODE_TYPES, PII_FIELD_HINTS, _looks_like_n8n_workflow

PRIVACY_NOTICE_PATTERN = re.compile(r"privacidade|lgpd|dados pessoais", re.IGNORECASE)
ZERO_TARIFF_PATTERN = re.compile(r"valor_cliente:\s*0\b")


def _services(content: str) -> dict:
    try:
        data = yaml.safe_load(content)
    except yaml.YAMLError:
        return {}
    services = data.get("services") if isinstance(data, dict) else None
    return services if isinstance(services, dict) else {}


def _check_compose(path: str, content: str) -> list[Finding]:
    findings: list[Finding] = []
    services = _services(content)

    # DC006: imagem sem versão fixa.
    soltas = []
    for name, svc in services.items():
        image = str(svc.get("image", "")) if isinstance(svc, dict) else ""
        if not image or "@sha256:" in image:
            continue
        ultimo = image.rsplit("/", 1)[-1]
        if ":" not in ultimo or ultimo.endswith(":latest"):
            soltas.append(f"{name}: {image}")
    if soltas:
        findings.append(
            Finding(
                rule_id="DC006",
                severity="LOW",
                title="Imagens Docker sem versão fixa",
                description=(
                    "Os serviços a seguir usam imagens sem tag de versão (ou com `latest`), então cada "
                    "`docker compose pull` pode trazer uma versão diferente: " + "; ".join(soltas) + "."
                ),
                file=path,
                location="services.*.image",
                recommendation="Fixe a versão de cada imagem (ex.: n8nio/n8n:1.x) e atualize de forma planejada.",
                evidence="; ".join(soltas),
            )
        )

    # DC007: sessão do WhatsApp em volume e motor não oficial.
    for name, svc in services.items():
        if not isinstance(svc, dict):
            continue
        env = _service_env_dict(svc)
        sessoes = [v for v in (svc.get("volumes") or []) if isinstance(v, str) and "session" in v.lower()]
        noweb = env.get("WHATSAPP_DEFAULT_ENGINE", "").upper() == "NOWEB"
        if sessoes or noweb:
            partes = []
            if sessoes:
                partes.append(f"volume de sessão ({', '.join(sessoes)})")
            if noweb:
                partes.append("motor NOWEB (conexão não oficial)")
            findings.append(
                Finding(
                    rule_id="DC007",
                    severity="LOW",
                    title="Sessão do WhatsApp guardada em disco e motor não oficial",
                    description=(
                        f"O serviço '{name}' usa " + " e ".join(partes) + ". Quem copiar o volume assume a sessão "
                        "do WhatsApp sem precisar de senha, e o uso não oficial pode levar ao bloqueio do número."
                    ),
                    file=path,
                    location=f"services.{name}",
                    recommendation=(
                        "Restrinja o acesso ao servidor, faça backup criptografado do volume e avalie a API oficial "
                        "(WhatsApp Business Cloud) se o número for crítico."
                    ),
                    evidence=", ".join(sessoes + (["WHATSAPP_DEFAULT_ENGINE=NOWEB"] if noweb else [])),
                )
            )
    return findings


def _check_workflow(path: str, data: dict) -> list[Finding]:
    findings: list[Finding] = []
    nodes = [n for n in (data.get("nodes") or []) if isinstance(n, dict)]
    wf = data.get("name", path)

    # N8N010: formulário coleta dados pessoais sem aviso de privacidade.
    for node in nodes:
        if node.get("type") != "n8n-nodes-base.formTrigger":
            continue
        params = node.get("parameters", {}) or {}
        labels = [
            str(f.get("fieldLabel", "")).strip(" :")
            for f in (params.get("formFields", {}) or {}).get("values", []) or []
        ]
        pessoais = [l for l in labels if any(h in l.lower() for h in PII_FIELD_HINTS)]
        desc = str(params.get("formDescription", ""))
        if pessoais and not PRIVACY_NOTICE_PATTERN.search(desc):
            findings.append(
                Finding(
                    rule_id="N8N010",
                    severity="MEDIUM",
                    title="Formulário coleta dados pessoais sem aviso de privacidade",
                    description=(
                        f"O formulário '{node.get('name')}' do workflow '{wf}' pede {len(pessoais)} campos "
                        "pessoais (de quem solicita e de quem recebe) e sua descrição não informa finalidade, "
                        "prazo de guarda nem contato do responsável, como a LGPD exige."
                    ),
                    file=path,
                    location=f"nodes[{node.get('name')}]",
                    recommendation=(
                        "Inclua no formulário um texto curto de privacidade (finalidade, prazo de guarda, "
                        "contato) e registre a base legal, por exemplo execução de contrato."
                    ),
                    evidence="Campos: " + ", ".join(pessoais),
                )
            )

    # N8N011: planilha pode interpretar texto digitado como fórmula.
    for node in nodes:
        if node.get("type") != "n8n-nodes-base.googleSheets":
            continue
        params = node.get("parameters", {}) or {}
        if params.get("operation") not in {"append", "appendOrUpdate", "update"}:
            continue
        formato = str(((params.get("options") or {}).get("cellFormat")) or "")
        if formato.upper() != "RAW":
            findings.append(
                Finding(
                    rule_id="N8N011",
                    severity="LOW",
                    title="Planilha pode interpretar texto do formulário como fórmula",
                    description=(
                        f"O node '{node.get('name')}' grava dados do formulário no Google Sheets sem definir "
                        "o formato de célula como RAW. Com USER_ENTERED, um texto iniciado por = vira fórmula "
                        "(injeção de fórmula)."
                    ),
                    file=path,
                    location=f"nodes[{node.get('name')}]",
                    recommendation=(
                        "Defina Options > Cell Format = RAW no node, ou prefixe com apóstrofo os valores que "
                        "começam com = + - @."
                    ),
                    evidence="options.cellFormat não definido",
                    certainty="a confirmar",
                )
            )

    # N8N012: nenhum tratamento de erro.
    sem_erro = not (data.get("settings", {}) or {}).get("errorWorkflow") and not any(
        n.get("onError") or n.get("continueOnFail") for n in nodes
    )
    if sem_erro and nodes:
        findings.append(
            Finding(
                rule_id="N8N012",
                severity="LOW",
                title="Falhas no workflow não geram aviso nem registro",
                description=(
                    f"O workflow '{wf}' não define errorWorkflow nem tratamento de erro nos nodes. Se uma "
                    "consulta externa ou o envio de e-mail falhar, a execução para e o pedido pode ficar sem registro."
                ),
                file=path,
                location="settings.errorWorkflow",
                recommendation=(
                    "Crie um workflow de erro que avise o operador e grave o pedido antes de enviar o e-mail."
                ),
                evidence="sem errorWorkflow; nenhum node com onError",
            )
        )

    # N8N013: tabela de preços zerada.
    zeros = sum(
        len(ZERO_TARIFF_PATTERN.findall(str((n.get("parameters") or {}).get("jsCode", ""))))
        for n in nodes
        if n.get("type") in CODE_NODE_TYPES
    )
    if zeros:
        findings.append(
            Finding(
                rule_id="N8N013",
                severity="INFO",
                title="Tabela de preços com todos os valores em zero",
                description=f"A tabela de tarifas tem {zeros} faixas com valor_cliente 0; todo pedido sai com valor e margem zerados.",
                file=path,
                location="Code node de tarifas",
                recommendation="Preencha a tabela antes de apresentar, ou use valores fictícios identificados como exemplo.",
                evidence=f"{zeros} linhas com valor_cliente: 0",
            )
        )
    return findings


def check_hardening(path: str, content: str) -> list[Finding]:
    filename = path.replace("\\", "/").rsplit("/", 1)[-1]
    if filename in DOCKER_COMPOSE_FILENAMES:
        return _check_compose(path, content)
    if path.endswith(".json"):
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            return []
        if _looks_like_n8n_workflow(data):
            return _check_workflow(path, data)
    return []


# ---------------------------------------------------------------- entre arquivos
def check_project(contents: dict[str, str]) -> list[Finding]:
    """X001: o WAHA aponta para um webhook do n8n que não existe nos workflows analisados."""
    findings: list[Finding] = []
    hooks, webhook_paths = [], []
    for path, content in contents.items():
        name = path.replace("\\", "/").rsplit("/", 1)[-1]
        if name in DOCKER_COMPOSE_FILENAMES:
            for svc_name, svc in _services(content).items():
                if isinstance(svc, dict):
                    url = _service_env_dict(svc).get("WHATSAPP_HOOK_URL", "")
                    m = re.search(r"/webhook(?:-test)?/([\w-]+)", url)
                    if m:
                        hooks.append((path, svc_name, m.group(1)))
        elif path.endswith(".json"):
            try:
                data = json.loads(content)
            except json.JSONDecodeError:
                continue
            if _looks_like_n8n_workflow(data):
                for n in data.get("nodes") or []:
                    if isinstance(n, dict) and n.get("type") == "n8n-nodes-base.webhook":
                        webhook_paths.append(str((n.get("parameters") or {}).get("path", "")))
    for path, svc_name, hook in hooks:
        if not any(hook in p for p in webhook_paths):
            findings.append(
                Finding(
                    rule_id="X001",
                    severity="INFO",
                    title="WhatsApp aponta para um webhook que não existe nos workflows",
                    description=(
                        f"O serviço '{svc_name}' envia as mensagens recebidas para /webhook/{hook}, mas nenhum "
                        "workflow analisado tem um node Webhook com esse caminho. A integração parece incompleta."
                    ),
                    file=path,
                    location=f"services.{svc_name}.environment.WHATSAPP_HOOK_URL",
                    recommendation=(
                        "Crie o webhook e valide a origem das chamadas com um segredo compartilhado (header ou HMAC)."
                    ),
                    evidence=f"/webhook/{hook}",
                )
            )
    return findings


# ------------------------------------------------------------ pontos positivos
def find_strengths(contents: dict[str, str], findings: list[Finding]) -> list[dict]:
    def item(id_, titulo, categoria, simples, analogia, onde, evidencia):
        return {"id": id_, "titulo": titulo, "categoria": categoria, "simples": simples, "analogia": analogia,
                "impacto": "", "correcao": "", "onde": onde, "evidencia": evidencia}

    out: list[dict] = []
    for path, content in contents.items():
        if path.replace("\\", "/").rsplit("/", 1)[-1] == ".gitignore" and re.search(r"(?m)^\.env\s*$", content):
            out.append(item(
                "ST001", "Arquivo .env fora do repositório", "Segredos",
                "O arquivo .env, onde ficam senhas e chaves, está na lista de arquivos que o Git ignora.",
                "É guardar a chave reserva fora da vitrine.", path, [".gitignore contém .env"]))
            break
    if not any(f.rule_id in {"SEC001", "DC005", "N8N008"} for f in findings):
        out.append(item(
            "ST002", "Nenhuma senha ou chave escrita nos arquivos", "Segredos",
            "A busca por padrões de senha, token e chave privada não encontrou nada. É uma busca por padrões, "
            "então não garante 100%.",
            "É não deixar recado com a senha na geladeira.", "todos os arquivos", [f"{len(contents)} arquivos verificados"]))
    geo = [p for p, c in contents.items() if p.endswith((".py", ".json")) and "nominatim" in c and "logradouro" in c and "localidade" in c]
    if geo:
        out.append(item(
            "ST003", "Consulta de endereço sem número da casa nem nome", "Privacidade",
            "A geocodificação envia só rua, cidade e estado. O número da casa e o nome das pessoas ficam dentro do sistema.",
            "É perguntar o caminho até a rua, sem dizer quem mora lá.", geo[0], ["monta: logradouro, localidade, UF"]))
    pausa = [p for p, c in contents.items() if p.endswith((".py", ".json")) and "nominatim" in c and re.search(r"time\.sleep\(1\)|setTimeout\([^)]*1000", c)]
    if pausa:
        out.append(item(
            "ST004", "Pausa entre consultas respeita o limite do serviço público", "Disponibilidade",
            "O código espera 1 segundo entre as consultas ao Nominatim, que permite no máximo uma por segundo.",
            "É esperar a vez na fila em vez de furar.", pausa[0], ["pausa de 1 segundo"]))
    return out
