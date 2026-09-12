"""Renderização do resultado da varredura em console, Markdown ou JSON."""

from __future__ import annotations

import json
from dataclasses import asdict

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
        lines.append(f"- **Descrição:** {f.description}")
        if f.evidence:
            lines.append(f"- **Evidência:** `{f.evidence}`")
        lines.append(f"- **Recomendação:** {f.recommendation}")
        lines.append("")

    return "\n".join(lines)


def render_json(result: ScanResult) -> str:
    payload = {
        "target": result.target,
        "files_scanned": result.files_scanned,
        "summary": result.counts_by_severity(),
        "findings": [asdict(f) for f in result.sorted_findings()],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


RENDERERS = {
    "console": render_console,
    "markdown": render_markdown,
    "json": render_json,
}
