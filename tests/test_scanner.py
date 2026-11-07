"""Testes de fumaça do scanner e do painel HTML. Rode com: python3 -m unittest discover tests"""

import json
import re
import unittest
from pathlib import Path

from security_scanner.report import build_dashboard_data, render_html, render_json
from security_scanner.scanner import scan_project

ALVO = str(Path(__file__).resolve().parent.parent / "sample_target")


class ScannerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = scan_project(ALVO)
        cls.rules = {f.rule_id for f in cls.result.findings}

    def test_regras_originais_e_novas(self):
        esperadas = {"DC001", "DC002", "DC004", "N8N001", "N8N002", "N8N003", "DC006", "DC007", "N8N010", "N8N012", "X001"}
        self.assertTrue(esperadas <= self.rules, esperadas - self.rules)

    def test_incertezas_marcadas(self):
        por_regra = {f.rule_id: f.certainty for f in self.result.findings}
        self.assertEqual(por_regra["DC002"], "a confirmar")
        self.assertEqual(por_regra["DC004"], "a confirmar")  # compose usa env_file
        self.assertEqual(por_regra["DC001"], "confirmada")

    def test_fluxo_extraido(self):
        tipos = [e["tipo"] for e in self.result.flow["etapas"]]
        self.assertEqual(tipos, ["entrada", "terceiros", "interno", "saida", "armazenamento"])
        self.assertTrue(all(p["exposta"] for s in self.result.flow["infra"] for p in s["portas"]))

    def test_painel_html(self):
        dados = build_dashboard_data(self.result)
        self.assertEqual(dados["nivel"], "crítico")
        self.assertEqual(sum(dados["contagem"].values()), len(dados["achados"]))
        html = render_html(self.result)
        self.assertNotIn("__DADOS__", html)
        self.assertIsNone(re.search(r"[\w.]+@gmail\.com", html), "e-mail não mascarado")
        # achados repetidos (PY001 aparece em vários pontos) viram um só card
        ids = [a["id"] for a in dados["achados"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_painel_tem_ilustracoes(self):
        html = render_html(self.result)
        self.assertNotIn("/*__ILUSTRACOES__*/", html)
        self.assertIn("function ilustra(", html)
        self.assertIn("function jornada(", html)

    def test_json_inclui_fluxo(self):
        self.assertIn("flow", json.loads(render_json(self.result)))


if __name__ == "__main__":
    unittest.main()
