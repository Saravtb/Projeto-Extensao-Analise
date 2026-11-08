"""Checagens de segurança para arquivos .py usando análise de AST.

Focadas em padrões comuns de scripts que integram com APIs externas
(requests) a partir de entrada de usuário, como o api.py do projeto.
"""

from __future__ import annotations

import ast

from ..models import Finding

REQUESTS_METHODS = {"get", "post", "put", "delete", "patch", "head", "options"}
DANGEROUS_CALLS = {
    "eval": "HIGH",
    "exec": "HIGH",
    "pickle.loads": "HIGH",
}


def _call_full_name(node: ast.Call) -> str | None:
    func = node.func
    if isinstance(func, ast.Attribute):
        parts = []
        cur = func
        while isinstance(cur, ast.Attribute):
            parts.append(cur.attr)
            cur = cur.value
        if isinstance(cur, ast.Name):
            parts.append(cur.id)
        return ".".join(reversed(parts))
    if isinstance(func, ast.Name):
        return func.id
    return None


def _is_requests_call(full_name: str | None) -> bool:
    if not full_name:
        return False
    parts = full_name.split(".")
    return len(parts) == 2 and parts[0] in {"requests", "r", "session", "sess", "client"} and parts[1] in REQUESTS_METHODS


def _call_has_keyword(node: ast.Call, keyword: str) -> bool:
    return any(kw.arg == keyword for kw in node.keywords)


def _enclosing_try(node: ast.AST, tree: ast.AST) -> bool:
    """Verifica (de forma aproximada) se `node` está dentro de um bloco try em `tree`."""
    for parent in ast.walk(tree):
        if isinstance(parent, ast.Try):
            for child in ast.walk(parent):
                if child is node:
                    return True
    return False


def _input_derived_names(tree: ast.AST) -> set[str]:
    """Nomes de variáveis atribuídas diretamente a partir de `input(...)`."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            fn = _call_full_name(node.value)
            if fn == "input" or (isinstance(node.value.func, ast.Name) and node.value.func.id == "str" and node.value.args and isinstance(node.value.args[0], ast.Call) and _call_full_name(node.value.args[0]) == "input"):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        names.add(target.id)
    return names


def check_python_file(path: str, content: str) -> list[Finding]:
    findings: list[Finding] = []

    if not path.endswith(".py"):
        return findings

    try:
        tree = ast.parse(content, filename=path)
    except SyntaxError:
        return findings

    input_vars = _input_derived_names(tree)
    has_no_validation = bool(input_vars)  # heurística: nenhuma validação encontrada ainda
    # Segue o dado de input() para dentro das funções: se f(cep1) recebe uma variável de input(),
    # o parâmetro correspondente de f também passa a ser tratado como entrada do usuário.
    funcs = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    mudou = True
    while mudou:
        mudou = False
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in funcs:
                params = [a.arg for a in funcs[node.func.id].args.args]
                for nome, arg in zip(params, node.args):
                    usados = {n.id for n in ast.walk(arg) if isinstance(n, ast.Name)}
                    if usados & input_vars and nome not in input_vars:
                        input_vars.add(nome)
                        mudou = True

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        full_name = _call_full_name(node)

        # PY005: uso de funções perigosas.
        if full_name in DANGEROUS_CALLS:
            findings.append(
                Finding(
                    rule_id="PY005",
                    severity=DANGEROUS_CALLS[full_name],
                    title=f"Uso de função potencialmente perigosa: {full_name}()",
                    description=(
                        f"A chamada a `{full_name}()` na linha {node.lineno} executa código/dados "
                        "dinamicamente e é uma primitiva clássica de execução de código arbitrário "
                        "se qualquer parte do argumento vier de entrada não confiável."
                    ),
                    file=path,
                    location=f"linha {node.lineno}",
                    recommendation="Evite eval/exec/pickle sobre dados não confiáveis; use alternativas seguras (json, ast.literal_eval).",
                )
            )

        if not _is_requests_call(full_name):
            continue

        # PY001: chamada de rede sem timeout.
        if not _call_has_keyword(node, "timeout"):
            findings.append(
                Finding(
                    rule_id="PY001",
                    severity="LOW",
                    title="Chamada de rede sem timeout definido",
                    description=(
                        f"A chamada `{full_name}(...)` na linha {node.lineno} não define `timeout=`. "
                        "Se a API externa (ViaCEP/Nominatim/OSRM) não responder, o processo pode "
                        "ficar bloqueado indefinidamente — um vetor simples de negação de serviço "
                        "quando esse código roda por trás de uma API/serviço, e não apenas via CLI."
                    ),
                    file=path,
                    location=f"linha {node.lineno}",
                    recommendation="Adicione timeout=(3, 10) (connect, read) ou similar em toda chamada requests.*.",
                )
            )

        # PY003: chamada de rede fora de qualquer try/except.
        if not _enclosing_try(node, tree):
            findings.append(
                Finding(
                    rule_id="PY003",
                    severity="LOW",
                    title="Chamada de rede sem tratamento de exceção",
                    description=(
                        f"A chamada `{full_name}(...)` na linha {node.lineno} não está protegida por "
                        "try/except. Uma falha de rede/DNS ou uma resposta não-JSON derruba o "
                        "processo com um stack trace, o que é especialmente ruim se este código for "
                        "chamado a partir de um serviço/API voltado ao usuário."
                    ),
                    file=path,
                    location=f"linha {node.lineno}",
                    recommendation="Envolva as chamadas de rede em try/except tratando erros de conexão e de parsing de JSON, retornando uma mensagem de erro apropriada.",
                )
            )

        # PY002: entrada do usuário (input()) usada para montar a URL sem validação de formato.
        for arg in list(node.args) + [kw.value for kw in node.keywords]:
            names_used = {n.id for n in ast.walk(arg) if isinstance(n, ast.Name)}
            if names_used & input_vars and has_no_validation:
                findings.append(
                    Finding(
                        rule_id="PY002",
                        severity="MEDIUM",
                        title="Entrada do usuário usada em URL de requisição sem validação de formato",
                        description=(
                            f"Na linha {node.lineno}, uma variável originada de `input()` "
                            f"({', '.join(sorted(names_used & input_vars))}) é usada para montar a "
                            "URL/parâmetros da requisição, sem que haja validação de formato (ex.: "
                            "CEP precisa ser 8 dígitos) antes disso."
                        ),
                        file=path,
                        location=f"linha {node.lineno}",
                        recommendation="Valide o formato da entrada (regex ^\\d{8}$ para CEP) antes de usá-la para montar qualquer URL.",
                    )
                )
                break

    return findings
