"""Varredura genérica de segredos em texto plano, por padrão de regex.

Roda sobre qualquer arquivo texto do projeto (independente de ser
docker-compose, workflow n8n ou script Python), como uma última rede de
segurança contra chaves/credenciais esquecidas no repositório.
"""

from __future__ import annotations

import re

from ..models import Finding

# (nome, regex, severidade)
SECRET_PATTERNS = [
    ("AWS Access Key ID", re.compile(r"AKIA[0-9A-Z]{16}"), "CRITICAL"),
    ("Google API Key", re.compile(r"AIza[0-9A-Za-z\-_]{35}"), "CRITICAL"),
    ("Slack Token", re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}"), "CRITICAL"),
    (
        "Bloco de chave privada",
        re.compile(r"-----BEGIN( RSA| EC| OPENSSH)? PRIVATE KEY-----"),
        "CRITICAL",
    ),
    (
        "Atribuição de senha/segredo/token em texto plano",
        re.compile(
            r"(?:password|senha|secret|token|api[_-]?key)\s*[:=]\s*[\"']([^\"'\s]{8,})[\"']",
            re.IGNORECASE,
        ),
        "HIGH",
    ),
]

# Extensões binárias/geradas que não vale a pena varrer.
SKIP_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".ico", ".woff", ".woff2"}


def check_secrets(path: str, content: str) -> list[Finding]:
    findings: list[Finding] = []

    if any(path.lower().endswith(ext) for ext in SKIP_EXTENSIONS):
        return findings

    lines = content.splitlines()
    for name, pattern, severity in SECRET_PATTERNS:
        for i, line in enumerate(lines, start=1):
            match = pattern.search(line)
            if not match:
                continue
            findings.append(
                Finding(
                    rule_id="SEC001",
                    severity=severity,
                    title=f"Possível segredo exposto: {name}",
                    description=(
                        f"A linha {i} do arquivo '{path}' contém um padrão compatível com "
                        f"'{name}'. Se este arquivo estiver versionado em um repositório "
                        "(mesmo privado), o segredo deve ser considerado comprometido."
                    ),
                    file=path,
                    location=f"linha {i}",
                    recommendation=(
                        "Revogue/rotacione a credencial imediatamente, remova-a do arquivo e do "
                        "histórico do git, e passe a carregá-la via variável de ambiente/.env "
                        "(fora do controle de versão) ou um gerenciador de segredos."
                    ),
                    evidence=line.strip()[:120],
                )
            )

    return findings
