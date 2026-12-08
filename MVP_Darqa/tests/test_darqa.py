"""Tests hors ligne du MVP DARQA (unittest, aucune dependance)."""
import os
import unittest

os.environ["DARQA_DISABLE_LLM"] = "1"
from darqa.coach import analyze, analyze_rules  # noqa: E402
from darqa.scan import grade, normalize_domain  # noqa: E402


class TestDomain(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize_domain("https://www.Exemple.MA/contact"), "exemple.ma")

    def test_reject_invalid(self):
        for bad in ("", "localhost", "exa mple.ma", "-x.ma", "a" * 70 + ".ma"):
            with self.assertRaises(ValueError):
                normalize_domain(bad)

    def test_grade(self):
        self.assertEqual([grade(s) for s in (90, 75, 55, 35, 10)], ["A", "B", "C", "D", "E"])


class TestCoach(unittest.TestCase):
    def test_darija_phishing_high(self):
        r = analyze_rules("CNSS: lcompte dyalek gha ytbloka daba. Seft lina lcode li wslek: http://cnss-ma.info/verif")
        self.assertEqual(r["level"], "eleve")
        keys = {s["key"] for s in r["signals"]}
        self.assertTrue({"urgence", "code", "usurpation", "lien"} <= keys)

    def test_arabic_script(self):
        r = analyze_rules("مبروك ربحتي جائزة، صيفط ليا الكود دابا")
        self.assertIn(r["level"], ("moyen", "eleve"))

    def test_official_domain_not_flagged_as_lookalike(self):
        r = analyze_rules("Votre attestation est disponible sur https://www.cnss.ma")
        self.assertFalse(any("imite" in s["label"] for s in r["signals"]))

    def test_benign_low(self):
        self.assertEqual(analyze_rules("Bonjour, la reunion d'equipe est deplacee a 15h demain.")["level"], "faible")

    def test_engine_rules_when_llm_disabled(self):
        self.assertEqual(analyze("Salam, kif dayr?")["engine"], "regles")


class TestStatic(unittest.TestCase):
    def test_serves_whitelisted_asset(self):
        from app import static_asset
        body, ctype = static_asset("/static/js/fx/core.js")
        self.assertIn(b"DarqaFX", body)
        self.assertTrue(ctype.startswith("text/javascript"))

    def test_refuses_traversal_and_other_types(self):
        from app import static_asset
        for bad in ("/static/../app.py", "/static/js/../../app.py", "/static/%2e%2e/app.py", "/static/index.html",
                    "/static/", "/static//etc/passwd", "/static/js\\..\\..\\app.py", "/static/js/fx/missing.js"):
            self.assertIsNone(static_asset(bad), bad)


if __name__ == "__main__":
    unittest.main()
