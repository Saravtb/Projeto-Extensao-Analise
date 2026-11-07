"""Renderização do resultado da varredura em console, Markdown ou JSON."""

from __future__ import annotations

import json
import re
from dataclasses import asdict
from datetime import date
from pathlib import Path

from .explain import EXPLAIN
from .models import SEVERITY_ORDER, ScanResult

SEVERITY_COLOR = {
    "CRITICAL": "\033[91m",  # vermelho
    "HIGH": "\033[91m",
    "MEDIUM": "\033[93m",  # amarelo
    "LOW": "\033[94m",  # azul
    "INFO": "\033[90m",  # cinza
}
RESET = "\033[0m"


def render_console(result: ScanResult, use_color: bool = True) -> str:
    lines = []
    lines.append(f"Relatório de análise de segurança — alvo: {result.target}")
    lines.append(f"Arquivos analisados: {result.files_scanned}")
    counts = result.counts_by_severity()
    summary = " | ".join(f"{sev}: {counts[sev]}" for sev in SEVERITY_ORDER)
    lines.append(f"Resumo: {summary}")
    lines.append("=" * 78)

    if not result.findings:
        lines.append("Nenhum achado de segurança encontrado.")
        return "\n".join(lines)

    for f in result.sorted_findings():
        color = SEVERITY_COLOR.get(f.severity, "") if use_color else ""
        reset = RESET if use_color else ""
        lines.append(f"[{color}{f.severity}{reset}] {f.rule_id} — {f.title}")
        lines.append(f"  Arquivo: {f.file} ({f.location})")
        lines.append(f"  Descrição: {f.description}")
        if f.evidence:
            lines.append(f"  Evidência: {f.evidence}")
        lines.append(f"  Recomendação: {f.recommendation}")
        lines.append("-" * 78)

    return "\n".join(lines)


def render_markdown(result: ScanResult) -> str:
    lines = []
    lines.append(f"# Relatório de análise de segurança — `{result.target}`")
    lines.append("")
    counts = result.counts_by_severity()
    lines.append(f"**Arquivos analisados:** {result.files_scanned}")
    lines.append("")
    lines.append("| Severidade | Quantidade |")
    lines.append("|---|---|")
    for sev in SEVERITY_ORDER:
        lines.append(f"| {sev} | {counts[sev]} |")
    lines.append("")

    if not result.findings:
        lines.append("Nenhum achado de segurança encontrado.")
        return "\n".join(lines)

    for f in result.sorted_findings():
        lines.append(f"## [{f.severity}] {f.rule_id} — {f.title}")
        lines.append("")
        lines.append(f"- **Arquivo:** `{f.file}` ({f.location})")
        lines.append(f"- **Descrição:** {_mascara(f.description)}")
        if f.evidence:
            lines.append(f"- **Evidência:** `{_mascara(f.evidence)}`")
        lines.append(f"- **Recomendação:** {f.recommendation}")
        lines.append("")

    return "\n".join(lines)


def render_json(result: ScanResult) -> str:
    payload = {
        "target": result.target,
        "files_scanned": result.files_scanned,
        "summary": result.counts_by_severity(),
        "findings": [asdict(f) for f in result.sorted_findings()],
        "strengths": result.strengths,
        "flow": result.flow,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- painel HTML
_SEV_MAP = {"CRITICAL": "critica", "HIGH": "alta", "MEDIUM": "media", "LOW": "baixa", "INFO": "info"}
_EMAIL = re.compile(r"([\w.+-])[\w.+-]*@([\w-]+\.[\w.]+)")


def _mascara(text: str) -> str:
    """Mascara e-mails (x***@dominio)."""
    return _EMAIL.sub(r"\1***@\2", str(text))


def _clean(text: str) -> str:
    """Mascara e-mails e troca travessões do texto técnico por vírgulas."""
    return _EMAIL.sub(r"\1***@\2", str(text)).replace(" \u2014 ", ", ")


def build_dashboard_data(result: ScanResult) -> dict:
    """Converte o resultado do scanner no formato usado pelo painel (achados agrupados por regra)."""
    grupos: dict[str, list] = {}
    for f in result.sorted_findings():
        grupos.setdefault(f.rule_id, []).append(f)

    achados = []
    for rule_id, fs in grupos.items():
        f = fs[0]
        cat, simples, analogia, impacto = EXPLAIN.get(rule_id, ("Geral", f.description, "", ""))
        evid = []
        for x in fs:
            evid.append(f"{x.file} ({x.location})")
            if x.evidence:
                evid.append(x.evidence)
        achados.append({
            "id": rule_id, "severidade": _SEV_MAP.get(f.severity, "info"), "categoria": cat,
            "titulo": _clean(f.title), "onde": f.file, "simples": _clean(simples), "analogia": analogia,
            "impacto": _clean(impacto), "correcao": _clean(f.recommendation), "tecnico": _clean(f.description),
            "evidencia": [_clean(e) for e in evid],
            "certeza": "a confirmar" if any(x.certainty == "a confirmar" for x in fs) else "confirmada",
        })
    for s in result.strengths:
        achados.append({**s, "severidade": "ok", "tecnico": "", "certeza": "confirmada"})

    contagem = {k: sum(1 for a in achados if a["severidade"] == k) for k in ("critica", "alta", "media", "baixa", "info", "ok")}
    nivel = "crítico" if contagem["critica"] else "alto" if contagem["alta"] else "médio" if contagem["media"] else "baixo"
    return {
        "projeto": result.title or Path(result.target).resolve().name, "data": date.today().isoformat(),
        "resumo": {"arquivos": result.files_scanned}, "contagem": contagem, "nivel": nivel,
        "fluxo": result.flow or {"etapas": [], "infra": []}, "achados": achados,
    }


def _fontes_css() -> str:
    """Embute as fontes em base64 para o painel funcionar em um unico arquivo."""
    import base64
    pasta = Path(__file__).parent / "templates" / "fonts"
    faces = [
        ("Barlow Condensed", 700, "barlow-condensed-latin-700-normal.woff2"),
        ("Barlow Condensed", 800, "barlow-condensed-latin-800-normal.woff2"),
        ("Barlow", 400, "barlow-latin-400-normal.woff2"),
        ("Barlow", 600, "barlow-latin-600-normal.woff2"),
    ]
    css = []
    for familia, peso, arq in faces:
        f = pasta / arq
        if not f.exists():
            continue
        b64 = base64.b64encode(f.read_bytes()).decode("ascii")
        css.append(
            f"@font-face{{font-family:'{familia}';font-weight:{peso};font-style:normal;"
            f"font-display:swap;src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
        )
    return "\n".join(css)


def render_html(result: ScanResult) -> str:
    modelo = (Path(__file__).parent / "templates" / "painel.html").read_text(encoding="utf-8")
    ilustracoes = (Path(__file__).parent / "templates" / "ilustracoes.js").read_text(encoding="utf-8")
    modelo = modelo.replace("/*__ILUSTRACOES__*/", ilustracoes)
    modelo = modelo.replace("/*__FONTES__*/", _fontes_css())
    carga = json.dumps(build_dashboard_data(result), ensure_ascii=False).replace("</", "<\\/")
    return modelo.replace("__DADOS__", carga)


RENDERERS = {
    "console": render_console,
    "markdown": render_markdown,
    "json": render_json,
    "html": render_html,
}
