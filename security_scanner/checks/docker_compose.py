"""Checagens de segurança para arquivos docker-compose.yaml/yml.

Focadas no padrão de implantação usado em automações n8n + gateways de
WhatsApp (ex.: WAHA), mas escritas de forma genérica o suficiente para
qualquer docker-compose que exponha serviços web.
"""

from __future__ import annotations

import re

import yaml

from ..models import Finding

DOCKER_COMPOSE_FILENAMES = {"docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"}

SECRET_KEY_PATTERN = re.compile(r"(password|secret|token|apikey|api_key|private_key)", re.IGNORECASE)
VAR_REFERENCE_PATTERN = re.compile(r"^\$\{.*\}$")

# Imagens conhecidas de proxy reverso/terminação TLS; se um serviço exposto
# não usa uma dessas imagens, presumimos que o tráfego chega em texto claro.
TLS_TERMINATING_IMAGES = ("nginx", "traefik", "caddy", "haproxy", "envoy")

DATASTORE_IMAGE_HINTS = ("postgres", "mysql", "mariadb", "mongo", "redis", "elasticsearch", "influxdb")

WHATSAPP_GATEWAY_IMAGE_HINTS = ("waha", "whatsapp")


def _service_env_dict(service: dict) -> dict[str, str]:
    """Normaliza `environment:` (lista `KEY=VAL` ou mapa) em um dict simples."""
    env = service.get("environment")
    result: dict[str, str] = {}
    if isinstance(env, dict):
        for k, v in env.items():
            result[str(k)] = "" if v is None else str(v)
    elif isinstance(env, list):
        for item in env:
            if isinstance(item, str) and "=" in item:
                k, _, v = item.partition("=")
                result[k] = v
    return result


def check_docker_compose(path: str, content: str) -> list[Finding]:
    findings: list[Finding] = []

    filename = path.rsplit("/", 1)[-1]
    if filename not in DOCKER_COMPOSE_FILENAMES:
        return findings

    try:
        data = yaml.safe_load(content)
    except yaml.YAMLError:
        return findings

    if not isinstance(data, dict):
        return findings

    services = data.get("services") or {}
    if not isinstance(services, dict):
        return findings

    exposed_web_services = []
    datastore_services = []

    for name, service in services.items():
        if not isinstance(service, dict):
            continue

        image = str(service.get("image", ""))
        env = _service_env_dict(service)
        ports = service.get("ports") or []

        has_host_port = bool(ports)
        if has_host_port:
            exposed_web_services.append(name)
        if any(hint in image.lower() for hint in DATASTORE_IMAGE_HINTS):
            datastore_services.append(name)

        # DC001: cookie de sessão do n8n marcado como não seguro.
        if "n8n" in image.lower() or "n8n" in name.lower():
            secure_cookie = env.get("N8N_SECURE_COOKIE", "").strip().lower()
            if secure_cookie == "false":
                findings.append(
                    Finding(
                        rule_id="DC001",
                        severity="HIGH",
                        title="Cookie de sessão do n8n configurado como não seguro (N8N_SECURE_COOKIE=false)",
                        description=(
                            f"O serviço '{name}' desativa a flag Secure do cookie de sessão do n8n. "
                            "Isso é necessário quando o n8n roda atrás de HTTP puro, mas significa que "
                            "o cookie de sessão pode ser interceptado em uma rede não confiável (ex.: "
                            "Wi-Fi público) já que o navegador o envia mesmo sem HTTPS."
                        ),
                        file=path,
                        location=f"services.{name}.environment.N8N_SECURE_COOKIE",
                        recommendation=(
                            "Coloque o n8n atrás de um proxy reverso com TLS (nginx/traefik/caddy) e "
                            "defina N8N_SECURE_COOKIE=true (ou remova a variável, que é o padrão seguro)."
                        ),
                    )
                )

            # DC002: n8n sem indício de autenticação habilitada.
            # N8N_USER_MANAGEMENT_DISABLED=true DESLIGA o login, então não conta como proteção.
            basic_auth_active = env.get("N8N_BASIC_AUTH_ACTIVE", "").strip().lower() == "true"
            user_mgmt = env.get("N8N_USER_MANAGEMENT_DISABLED", "").strip().lower()
            user_mgmt_off = user_mgmt == "true"   # login desligado de forma explícita
            user_mgmt_on = user_mgmt == "false"   # login ligado de forma explícita
            if user_mgmt_off or not (basic_auth_active or user_mgmt_on):
                findings.append(
                    Finding(
                        rule_id="DC002",
                        severity="CRITICAL",
                        title="Nenhuma autenticação configurada explicitamente para o n8n",
                        description=(
                            f"O serviço '{name}' expõe a porta {ports} sem nenhuma variável de "
                            "autenticação (N8N_BASIC_AUTH_ACTIVE, gerenciamento de usuários, etc.) "
                            "definida no docker-compose. Se o setup inicial de usuário não tiver sido "
                            "concluído (ou se user management estiver desabilitado), o editor de "
                            "workflows, as credenciais salvas e os webhooks ficam acessíveis a qualquer "
                            "pessoa que alcance essa porta na rede."
                        ),
                        file=path,
                        location=f"services.{name}.environment",
                        certainty="confirmada" if user_mgmt_off else "a confirmar",
                        recommendation=(
                            "Habilite o gerenciamento de usuários do n8n (owner account) ou "
                            "N8N_BASIC_AUTH_ACTIVE=true, e nunca exponha a porta do editor diretamente "
                            "à internet — use um proxy com autenticação adicional ou restrição por IP/VPN."
                        ),
                    )
                )

        # DC004: gateway de WhatsApp (WAHA) sem chave de API.
        if any(hint in image.lower() for hint in WHATSAPP_GATEWAY_IMAGE_HINTS):
            api_key_vars = {"WHATSAPP_API_KEY", "WAHA_API_KEY", "API_KEY"}
            if not any(v in env and env[v].strip() for v in api_key_vars):
                findings.append(
                    Finding(
                        rule_id="DC004",
                        severity="CRITICAL",
                        title="Gateway de WhatsApp (WAHA) sem chave de API configurada",
                        description=(
                            f"O serviço '{name}' expõe a API HTTP do WAHA na porta {ports} sem definir "
                            "WHATSAPP_API_KEY/WAHA_API_KEY. Sem essa chave, qualquer pessoa que alcance "
                            "essa porta pode ler/enviar mensagens da conta de WhatsApp da empresa, "
                            "iniciar novas sessões ou encerrar a sessão existente (sequestro do canal "
                            "usado no passo 1 do fluxo — 'Solicitação via WhatsApp')."
                        ),
                        file=path,
                        location=f"services.{name}.environment",
                        certainty="a confirmar" if service.get("env_file") else "confirmada",
                        recommendation=(
                            "Defina WHATSAPP_API_KEY/WAHA_API_KEY com um valor forte vindo de um "
                            "arquivo .env (fora do controle de versão) e exija esse header em toda "
                            "chamada à API do WAHA."
                        ),
                    )
                )

        # DC005: segredo aparentemente hardcoded em environment (não é referência ${VAR}).
        for key, value in env.items():
            if SECRET_KEY_PATTERN.search(key) and value and not VAR_REFERENCE_PATTERN.match(value):
                findings.append(
                    Finding(
                        rule_id="DC005",
                        severity="HIGH",
                        title="Possível segredo em texto plano no docker-compose",
                        description=(
                            f"A variável '{key}' do serviço '{name}' parece conter um segredo "
                            "diretamente no arquivo versionado, em vez de referenciar um .env "
                            "(`${" + key + "}`) ou um secret manager."
                        ),
                        file=path,
                        location=f"services.{name}.environment.{key}",
                        recommendation=(
                            "Mova o valor para um arquivo .env não versionado (já presente no "
                            ".gitignore) ou para um gerenciador de segredos, referenciando-o como "
                            f"${{{key}}} no docker-compose."
                        ),
                        evidence=f"{key}=***",
                    )
                )

    # DC003: serviço web exposto ao host sem indício de terminação TLS na stack.
    has_tls_proxy = any(
        any(hint in str(services[s].get("image", "")).lower() for hint in TLS_TERMINATING_IMAGES)
        for s in services
        if isinstance(services[s], dict)
    )
    if exposed_web_services and not has_tls_proxy:
        findings.append(
            Finding(
                rule_id="DC003",
                severity="MEDIUM",
                title="Serviços expostos diretamente sem proxy reverso/TLS na stack",
                description=(
                    "Os serviços "
                    + ", ".join(exposed_web_services)
                    + " publicam portas diretamente no host e nenhum serviço na stack (nginx/"
                    "traefik/caddy/haproxy) parece terminar TLS. Isso indica que o tráfego "
                    "(incluindo webhooks do formulário de entrega e da API do WhatsApp) trafega "
                    "em HTTP puro se exposto à internet."
                ),
                file=path,
                location="services.*.ports",
                recommendation=(
                    "Coloque um proxy reverso com certificado TLS (Let's Encrypt) na frente desses "
                    "serviços, ou publique-os apenas em uma rede interna/VPN."
                ),
            )
        )

    # DC008: serviço tipo datastore compartilhando rede com serviços expostos publicamente.
    if datastore_services and exposed_web_services:
        findings.append(
            Finding(
                rule_id="DC008",
                severity="MEDIUM",
                title="Banco de dados na mesma rede que serviços expostos publicamente",
                description=(
                    "Os serviços de dados ("
                    + ", ".join(datastore_services)
                    + ") compartilham a mesma rede Docker que serviços com portas publicadas ao "
                    "host ("
                    + ", ".join(exposed_web_services)
                    + "). Se um desses serviços expostos for comprometido, o atacante já está na "
                    "mesma rede do banco que guarda as ordens de entrega."
                ),
                file=path,
                location="networks",
                recommendation=(
                    "Separe o banco de dados em uma rede Docker interna (sem `ports:` publicado) "
                    "acessível apenas pelos serviços de automação que realmente precisam dele."
                ),
            )
        )

    return findings