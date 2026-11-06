"""Estruturas de dados compartilhadas pelo scanner."""

from __future__ import annotations

from dataclasses import dataclass, field

# Ordem de severidade, da mais crítica para a menos crítica.
SEVERITY_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]


@dataclass
class Finding:
    """Um achado (finding) de segurança reportado por uma regra de análise."""

    rule_id: str
    severity: str
    title: str
    description: str
    file: str
    location: str
    recommendation: str
    evidence: str = ""
    # "confirmada": está escrito nos arquivos. "a confirmar": depende de algo fora do repositório (ex.: .env).
    certainty: str = "confirmada"

    def severity_rank(self) -> int:
        try:
            return SEVERITY_ORDER.index(self.severity)
        except ValueError:
            return len(SEVERITY_ORDER)


@dataclass
class ScanResult:
    """Resultado agregado de uma varredura sobre um diretório de projeto."""

    target: str
    title: str = ""  # nome exibido no painel HTML (padrão: nome da pasta analisada)
    findings: list[Finding] = field(default_factory=list)
    files_scanned: int = 0
    # Boas práticas encontradas (dicts com id, titulo, simples...) e estrutura do fluxo, usados pelo painel HTML.
    strengths: list[dict] = field(default_factory=list)
    flow: dict = field(default_factory=dict)

    def add(self, finding: Finding) -> None:
        self.findings.append(finding)

    def sorted_findings(self) -> list[Finding]:
        return sorted(self.findings, key=lambda f: (f.severity_rank(), f.file, f.location))

    def counts_by_severity(self) -> dict[str, int]:
        counts = {s: 0 for s in SEVERITY_ORDER}
        for f in self.findings:
            counts[f.severity] = counts.get(f.severity, 0) + 1
        return counts
