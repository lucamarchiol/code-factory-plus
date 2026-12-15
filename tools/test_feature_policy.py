import unittest, json
from feature_policy import proposal, admit_job, Stop, retryable, job_key


class FeaturePolicy(unittest.TestCase):
    def setUp(self):
        self.base = "def present(text):\n    return text\n"
        self.raw = {
            "code": 'def count_a(text):\n return text.casefold().count("a")',
            "cases": [[[""], 0], [["A"], 1], [["a a"], 2]],
        }

    def test_dynamic(self):
        code, tests, n = proposal(json.dumps(self.raw), self.base, "t_abcd0001")
        self.assertIn("count_a", code)
        self.assertEqual(n, 3)
        self.assertIn("assertEqual", tests)

    def test_edit(self):
        code, _, _ = proposal(
            json.dumps(dict(self.raw, code="def present(text):\n return text.strip()")),
            self.base,
            "t_abcd0001",
        )
        self.assertEqual(code.count("def present"), 1)

    def test_reject_unsafe(self):
        for code in [
            "import sys",
            "def a(text):\n return eval(text)",
            "def a(text):\n return text.__class__",
            "def a(text):\n return open(text)",
            "def a(x=print(1)):\n return x",
            "@print\ndef a(text):\n return text",
            "def a(text):\n return text.format()",
        ]:
            with self.assertRaises(Stop):
                proposal(json.dumps(dict(self.raw, code=code)), self.base, "t_abcd0001")

    def test_refuse_permissions(self):
        for task in [
            "Deploy sul server di produzione",
            "Carica password: segreto",
            "Modifica .github/workflows/test.yml",
            "https://example.org",
            "Aggiorna il firmware del server",
        ]:
            with self.assertRaises(Stop):
                admit_job("Modifica funzionale", task)

    def test_contract(self):
        self.assertNotEqual(
            job_key("Funzione Python", "requisito primo"),
            job_key("Funzione Python", "requisito secondo"),
        )

    def test_two_rounds(self):
        for reason in ("tests", "review", "ci"):
            self.assertTrue(retryable(1, reason))
            self.assertFalse(retryable(2, reason))
        self.assertFalse(retryable(1, "unknown_write"))
