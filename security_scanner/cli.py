"""Interface de linha de comando da ferramenta de análise de segurança."""

from __future__ import annotations

import argparse
import sys

from .models import SEVERITY_ORDER
from .report import RENDERERS
from .scanner import scan_project


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="security_scanner",
        description=(
            "Analisa a segurança de um projeto de automação (n8n, docker-compose, "
            "scripts Python) e reporta más configurações, dados sensíveis expostos "
            "e falta de validação de entrada."
        ),
    )
    parser.add_argument("path", nargs="?", default=".", help="Diretório do projeto a analisar (padrão: diretório atual).")
    parser.add_argument(
        "--format",
        choices=sorted(RENDERERS.keys()),
        default="console",
        help="Formato de saída do relatório (padrão: console).",
    )
    parser.add_argument("--output", help="Arquivo onde salvar o relatório (padrão: imprime na saída padrão).")
    parser.add_argument(
        "--fail-on",
        choices=SEVERITY_ORDER,
        help="Encerra com código de saída != 0 se houver algum achado nessa severidade ou mais crítico (útil em CI).",
    )
    parser.add_argument("--title", help="Nome do projeto exibido no painel HTML (formato html).")
    parser.add_argument("--no-color", action="store_true", help="Desativa cores no formato console.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    result = scan_project(args.path)
    result.title = args.title or ""
    renderer = RENDERERS[args.format]

    if args.format == "console":
        report = renderer(result, not args.no_color)
    else:
        report = renderer(result)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(report + "\n")
    else:
        print(report)

    if args.fail_on:
        threshold_rank = SEVERITY_ORDER.index(args.fail_on)
        if any(f.severity_rank() <= threshold_rank for f in result.findings):
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
