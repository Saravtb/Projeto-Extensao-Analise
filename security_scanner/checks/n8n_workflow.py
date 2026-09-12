"""Checagens de segurança para exports de workflow do n8n (arquivos .json).

Um export de workflow n8n é reconhecido pela presença das chaves de topo
"nodes" e "connections". As regras aqui foram desenhadas observando o
padrão comum em fluxos de captação via formulário público -> cálculo em
Code node -> envio de e-mail/planilha, como o fluxo "Ordem de Entrega".
"""

from __future__ import annotations

import json
import re

from ..models import Finding

PII_FIELD_HINTS = (
    "nome",
    "endereco",
    "endereço",
    "cep",
    "telefone",
    "celular",
    "cpf",
    "email",
    "e-mail",
    "referencia",
    "referência",
)

EXPRESSION_PATTERN = re.compile(r"\{\{\s*(.*?)\s*\}\}", re.DOTALL)
HTML_TAG_PATTERN = re.compile(r"<[a-zA-Z][^>]*>")
FORM_NODE_TYPES = {"n8n-nodes-base.formTrigger", "n8n-nodes-base.webhook"}
CODE_NODE_TYPES = {"n8n-nodes-base.code", "n8n-nodes-base.function", "n8n-nodes-base.functionItem"}
EMAIL_ADDR_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
SECRET_LIKE_PATTERN = re.compile(
    r"(api[_-]?key|token|secret|password)\s*[:=]\s*[\"']([A-Za-z0-9\-_./+=]{12,})[\"']",
    re.IGNORECASE,
)


def _looks_like_n8n_workflow(data) -> bool:
    return isinstance(data, dict) and "nodes" in data and "connections" in data


def _has_user_supplied_expression(text: str) -> bool:
    """Detecta expressões n8n que puxam dado de um node de formulário/webhook."""
    for match in EXPRESSION_PATTERN.finditer(text or ""):
        expr = match.group(1)
        if "$json" in expr or "item.json" in expr or "$('" in expr or '$("' in expr:
            return True
    return False


def check_n8n_workflow(path: str, content: str) -> list[Finding]:
    findings: list[Finding] = []

    if not path.endswith(".json"):
        return findings

    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return findings

    if not _looks_like_n8n_workflow(data):
        return findings

    nodes = data.get("nodes") or []
    workflow_name = data.get("name", path)

    form_node_names = []
    pii_field_labels = set()

    for node in nodes:
        if not isinstance(node, dict):
            continue
        node_name = node.get("name", "?")
        node_type = node.get("type", "")
        params = node.get("parameters", {}) or {}

        # N8N001: formulário/webhook público sem nenhuma opção de proteção visível.
        if node_type in FORM_NODE_TYPES:
            form_node_names.append(node_name)
            options = params.get("options", {}) or {}
            has_protection = bool(
                options.get("ignoreBots")
                or options.get("rateLimit")
                or node.get("credentials")
            )
            if not has_protection:
                findings.append(
                    Finding(
                        rule_id="N8N001",
                        severity="MEDIUM",
                        title="Formulário/webhook de entrada público sem proteção contra abuso",
                        description=(
                            f"O node '{node_name}' ({node_type}) no workflow '{workflow_name}' recebe "
                            "submissões de qualquer pessoa na internet (é o ponto 'Solicitação' do "
                            "fluxo) sem CAPTCHA, autenticação ou limite de taxa configurado. Isso "
                            "permite spam de ordens de entrega falsas, consumo do limite de "
                            "requisições dos serviços externos (ViaCEP/Nominatim/OSRM) e possível DoS "
                            "no pipeline de precificação."
                        ),
                        file=path,
                        location=f"nodes[{node_name}]",
                        recommendation=(
                            "Adicione um CAPTCHA no formulário público, restrinja por IP/rate limit "
                            "no proxy reverso, ou exija um token de convite para clientes cadastrados."
                        ),
                    )
                )

            fields = (params.get("formFields", {}) or {}).get("values", []) or []
            for f in fields:
                label = str(f.get("fieldLabel", "")).lower()
                if any(hint in label for hint in PII_FIELD_HINTS):
                    pii_field_labels.add(f.get("fieldLabel"))

        # N8N002: dado de usuário interpolado direto em HTML (e-mail) sem sanitização.
        if "html" in params and isinstance(params["html"], str) and HTML_TAG_PATTERN.search(params["html"]):
            if _has_user_supplied_expression(params["html"]):
                findings.append(
                    Finding(
                        rule_id="N8N002",
                        severity="MEDIUM",
                        title="Campos de formulário interpolados em HTML de e-mail sem escaping",
                        description=(
                            f"O node '{node_name}' monta o corpo HTML do e-mail concatenando "
                            "diretamente campos preenchidos pelo cliente (nome, endereço, "
                            "referência, etc.) via expressões `{{ }}`, sem nenhum escaping de HTML. "
                            "Um solicitante malicioso pode injetar tags/atributos (ex.: "
                            "`<img src=x onerror=...>` ou links falsos) que serão renderizados no "
                            "cliente de e-mail de quem recebe a notificação da ordem de entrega."
                        ),
                        file=path,
                        location=f"nodes[{node_name}].parameters.html",
                        recommendation=(
                            "Sanitize/escape os campos de texto livre do formulário antes de "
                            "inseri-los no HTML (ex.: um node de código que faça o encode de "
                            "<, >, &, aspas) ou envie o e-mail em texto simples."
                        ),
                    )
                )

            # N8N006: endereço de e-mail real hardcoded no workflow versionado.
            for field_name in ("fromEmail", "toEmail"):
                value = params.get(field_name)
                if isinstance(value, str) and EMAIL_ADDR_PATTERN.fullmatch(value.strip()):
                    findings.append(
                        Finding(
                            rule_id="N8N006",
                            severity="LOW",
                            title="Endereço de e-mail real hardcoded no workflow versionado",
                            description=(
                                f"O campo '{field_name}' do node '{node_name}' contém um endereço de "
                                f"e-mail fixo ('{value}') salvo dentro do arquivo de workflow, que "
                                "normalmente é compartilhado/versionado em repositórios de projeto. "
                                "Isso vaza informação de contato e facilita phishing direcionado."
                            ),
                            file=path,
                            location=f"nodes[{node_name}].parameters.{field_name}",
                            recommendation=(
                                "Parametrize o e-mail via variável de ambiente do n8n ou credencial, "
                                "em vez de deixá-lo em texto plano no export do workflow."
                            ),
                        )
                    )

        # N8N003 / N8N004: Code node fazendo chamadas HTTP com dado de usuário sem validação/timeout.
        if node_type in CODE_NODE_TYPES:
            code = params.get("jsCode") or params.get("functionCode") or ""
            if isinstance(code, str) and "httpRequest" in code:
                uses_form_input = "$input.first().json" in code or "$json[" in code
                has_validation = bool(re.search(r"/\^?\\?d\{?8|test\(|match\(|regex", code, re.IGNORECASE))
                if uses_form_input and not has_validation:
                    findings.append(
                        Finding(
                            rule_id="N8N003",
                            severity="MEDIUM",
                            title="CEP do formulário usado em requisição HTTP sem validação de formato",
                            description=(
                                f"O node '{node_name}' monta a URL de consulta ao ViaCEP/Nominatim "
                                "concatenando diretamente o valor de 'CEP de Origem'/'CEP de Destino' "
                                "vindo do formulário público, sem validar que é uma string numérica de "
                                "8 dígitos. Entradas fora do formato esperado podem causar erros não "
                                "tratados no fluxo ou, no limite, ser usadas para sondar comportamento "
                                "inesperado da API de terceiros."
                            ),
                            file=path,
                            location=f"nodes[{node_name}].parameters.jsCode",
                            recommendation=(
                                "Valide o CEP com uma regex (^\\d{8}$) logo após o recebimento do "
                                "formulário e rejeite/normalize valores fora do padrão antes de "
                                "usá-los para montar qualquer URL."
                            ),
                        )
                    )

                if not re.search(r"\btimeout\s*[:=]", code, re.IGNORECASE):
                    findings.append(
                        Finding(
                            rule_id="N8N004",
                            severity="LOW",
                            title="Chamada HTTP em Code node sem timeout configurado",
                            description=(
                                f"O node '{node_name}' faz chamadas a APIs externas (ViaCEP, "
                                "Nominatim, OSRM) via `this.helpers.httpRequest` sem definir "
                                "`timeout`. Se uma dessas APIs de terceiros travar, a execução do "
                                "workflow (e a fila de execuções do n8n) pode ficar presa "
                                "indefinidamente, afetando a disponibilidade de todo o pipeline de "
                                "novas ordens de entrega."
                            ),
                            file=path,
                            location=f"nodes[{node_name}].parameters.jsCode",
                            recommendation=(
                                "Defina um `timeout` (ex.: 10000 ms) em cada chamada httpRequest e "
                                "trate o erro resultante com uma mensagem clara para o solicitante."
                            ),
                        )
                    )

        # N8N008: segredo aparentemente hardcoded dentro dos parâmetros do node.
        params_text = json.dumps(params, ensure_ascii=False)
        for match in SECRET_LIKE_PATTERN.finditer(params_text):
            findings.append(
                Finding(
                    rule_id="N8N008",
                    severity="HIGH",
                    title="Possível segredo em texto plano dentro do workflow n8n",
                    description=(
                        f"O node '{node_name}' contém um valor que parece ser uma chave/token/senha "
                        "gravado diretamente nos parâmetros do node, em vez de usar o cofre de "
                        "credenciais do n8n."
                    ),
                    file=path,
                    location=f"nodes[{node_name}].parameters",
                    recommendation=(
                        "Mova qualquer chave/token/senha para o gerenciador de credenciais do n8n "
                        "(Credentials), nunca para os parâmetros do node."
                    ),
                    evidence=f"{match.group(1)}=***",
                )
            )
            break  # evita repetir o mesmo achado várias vezes por node

    # N8N005: dados pessoais identificados sendo persistidos em serviço externo (Sheets/DB/etc.).
    storage_node_types = {
        "n8n-nodes-base.googleSheets",
        "n8n-nodes-base.airtable",
        "n8n-nodes-base.postgres",
        "n8n-nodes-base.mySql",
    }
    for node in nodes:
        if not isinstance(node, dict):
            continue
        if node.get("type") in storage_node_types and pii_field_labels:
            findings.append(
                Finding(
                    rule_id="N8N005",
                    severity="INFO",
                    title="Dados pessoais de clientes/destinatários persistidos em serviço de terceiros",
                    description=(
                        f"O node '{node.get('name', '?')}' grava campos com dados pessoais "
                        f"({', '.join(sorted(pii_field_labels))}) coletados no formulário público em "
                        "um serviço externo (planilha/DB). Isso é esperado para o negócio, mas deve "
                        "ser tratado como dado pessoal sob a LGPD: exige controle de acesso, retenção "
                        "definida e um responsável pelo tratamento."
                    ),
                    file=path,
                    location=f"nodes[{node.get('name', '?')}]",
                    recommendation=(
                        "Restrinja o compartilhamento da planilha/tabela a quem realmente precisa, "
                        "documente a base legal e o prazo de retenção desses dados (LGPD), e "
                        "considere mascarar/criptografar campos sensíveis em repouso."
                    ),
                )
            )
            break

    return findings
