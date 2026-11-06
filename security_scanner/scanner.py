"""Motor de varredura: percorre um diretório e aplica todas as checagens."""

from __future__ import annotations

import os

from .checks import ALL_CHECKS
from .checks.hardening import check_project, find_strengths
from .flow import build_flow
from .models import ScanResult

DEFAULT_IGNORED_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".pytest_cache"}

# Limite de tamanho para evitar tentar ler binários grandes como texto.
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024


def _iter_project_files(root: str):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in DEFAULT_IGNORED_DIRS]
        for filename in filenames:
            full_path = os.path.join(dirpath, filename)
            try:
                if os.path.getsize(full_path) > MAX_FILE_SIZE_BYTES:
                    continue
            except OSError:
                continue
            yield full_path


def scan_project(root: str) -> ScanResult:
    result = ScanResult(target=root)
    contents: dict[str, str] = {}

    for full_path in _iter_project_files(root):
        try:
            with open(full_path, "r", encoding="utf-8", errors="ignore") as fh:
                content = fh.read()
        except (OSError, UnicodeDecodeError):
            continue

        result.files_scanned += 1
        rel_path = os.path.relpath(full_path, root)
        contents[rel_path] = content

        for check in ALL_CHECKS:
            for finding in check(rel_path, content):
                result.add(finding)

    for finding in check_project(contents):
        result.add(finding)
    result.strengths = find_strengths(contents, result.findings)
    result.flow = build_flow(contents)
    return result
