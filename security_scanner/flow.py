"""Monta a estrutura do fluxo (etapas do workflow e serviços Docker) para o painel HTML."""

from __future__ import annotations

import json
import re

import yaml

from .checks.docker_compose import DOCKER_COMPOSE_FILENAMES
from .checks.hardening import _services
from .checks.n8n_workflow import CODE_NODE_TYPES, PII_FIELD_HINTS, _looks_like_n8n_workflow

URL_HOST_PATTERN = re.compile(r"https?://([a-zA-Z0-9.-]+\.[a-z]{2,})")


def _porta_exposta(item: str) -> bool:
    partes = str(item).split("/")[0].split(":")
    return len(partes) < 3 or partes[0] not in ("127.0.0.1", "localhost", "::1")


def _etapas(data: dict) -> list[dict]:
    nodes = {n["name"]: n for n in data["nodes"] if isinstance(n, dict) and n.get("type") != "n8n-nodes-base.stickyNote"}
    destinos = {x["node"] for v in data["connections"].values() for lst in v.get("main", []) for x in lst}
    atual = next((k for k in nodes if k not in destinos), None)
    ordem: list[str] = []
    while atual and atual not in ordem:
        ordem.append(atual)
        prox = data["connections"].get(atual, {}).get("main", [[]])
        atual = prox[0][0]["node"] if prox and prox[0] else None

    etapas = []
    for nome in ordem:
        n = nodes[nome]
        tipo, p = n.get("type", ""), n.get("parameters", {}) or {}
        if tipo.endswith("formTrigger") or tipo.endswith(".webhook"):
            labels = [str(f.get("fieldLabel", "")).strip(" :") for f in (p.get("formFields", {}) or {}).get("values", []) or []]
            etapas.append({"nome": "Formulário público", "sub": nome, "tipo": "entrada",
                           "detalhe": "Qualquer pessoa com o link envia um pedido.",
                           "dados": [l for l in labels if any(h in l.lower() for h in PII_FIELD_HINTS)], "externos": []})
        elif tipo in CODE_NODE_TYPES:
            hosts = sorted(set(URL_HOST_PATTERN.findall(str(p.get("jsCode", "")))))
            if hosts:
                etapas.append({"nome": "Cálculo da rota", "sub": nome, "tipo": "terceiros",
                               "detalhe": "Consulta serviços públicos gratuitos para medir a distância.",
                               "dados": ["CEP", "rua e cidade"], "externos": hosts})
            else:
                etapas.append({"nome": "Cálculo do preço", "sub": nome, "tipo": "interno",
                               "detalhe": "Aplica a tabela de preços por veículo e distância.", "dados": [], "externos": []})
        elif tipo.endswith("emailSend"):
            etapas.append({"nome": "E-mail ao operador", "sub": nome, "tipo": "saida",
                           "detalhe": "Envia o pedido completo por SMTP.", "dados": ["todos os campos"], "externos": []})
        elif tipo.endswith("googleSheets"):
            etapas.append({"nome": "Planilha Google", "sub": nome, "tipo": "armazenamento",
                           "detalhe": "Guarda uma linha por pedido, sem prazo de descarte.", "dados": ["todos os campos"], "externos": []})
    return etapas


def build_flow(contents: dict[str, str]) -> dict:
    flow = {"etapas": [], "infra": []}
    for path, content in contents.items():
        nome = path.replace("\\", "/").rsplit("/", 1)[-1]
        if nome in DOCKER_COMPOSE_FILENAMES:
            for srv, svc in _services(content).items():
                if isinstance(svc, dict):
                    portas = [{"texto": str(p), "exposta": _porta_exposta(p)} for p in (svc.get("ports") or [])]
                    flow["infra"].append({"servico": srv, "imagem": str(svc.get("image", "?")), "portas": portas})
        elif path.endswith(".json") and not flow["etapas"]:
            try:
                data = json.loads(content)
            except json.JSONDecodeError:
                continue
            if _looks_like_n8n_workflow(data):
                flow["etapas"] = _etapas(data)
    return flow
