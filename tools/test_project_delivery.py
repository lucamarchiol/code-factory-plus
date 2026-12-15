import unittest
import project_delivery as p
from review_gate import Stop


class Project(unittest.TestCase):
    def setUp(self):
        self.base = {
            "normalize.py": "def word_count(text):return len(text.split())\n",
            "test_normalize.py": "import unittest\n",
        }
        self.files = {
            "src/units.py": "def size(x):return len(x)",
            "tests/test_units.py": 'import unittest\nclass Test(unittest.TestCase):\n def test_len(self):\n  from units import size\n  self.assertEqual(size(""),0)',
        }

    def test_bridge(self):
        red, green = p.candidates(self.base, self.files)
        self.assertNotIn("src/units.py", red)
        self.assertIn("tests/test_units.py", red)
        self.assertTrue(
            green["test_normalize.py"].startswith(self.base["test_normalize.py"])
        )
        self.assertEqual(green["test_normalize.py"].count("def load_tests"), 1)

    def test_paths(self):
        for name in [
            "normalize.py",
            "test_normalize.py",
            "src/../other.py",
            "tests/extra.py",
            "src/.git/config",
            "src/os.py",
            ".github/workflows/test.yml",
            "docs/SPEC.md",
        ]:
            with self.assertRaises((ValueError, Stop)):
                p.candidates(self.base, {**self.files, name: "pass"})

    def test_no_lost_tests(self):
        _, green = p.candidates(self.base, self.files)
        with self.assertRaises(Stop):
            p.candidates(green, dict(self.files, **{"tests/test_units.py": "pass"}))

    def test_manifest(self):
        x = {
            "id": "t_01234567",
            "name": "cf-plan-" + "a" * 32 + "-1",
            "title": "Example",
            "body": "Spec: " + "a" * 64 + "\nDo something testable",
            "parents": [],
        }
        auth = dict(
            id=x["id"], key=x["name"], title=x["title"], body=x["body"], parents=[]
        )
        p.match(x, auth)
        for k in ("id", "title", "body", "parents"):
            with self.assertRaises(Stop):
                p.match(dict(x, **{k: "changed"}), auth)

    def test_account_requirement(self):
        self.assertTrue(
            p.safe_card(
                "Account",
                "Un invito attiva nome utente e password; rifiutare inviti scaduti.",
            )
        )
        for item in (
            "password: valore",
            "password=valore",
            "mostra nome utente e password",
            "invia password",
            "attiva nome utente e password: valore",
            "attiva nome utente e password; password=valore",
            "attiva nome utente e password; sudo",
            "attiva nome utente e password; https://example.invalid",
        ):
            self.assertFalse(p.safe_card("Account", item), item)
        self.assertFalse(
            p.safe_card("password=valore", "attiva nome utente e password;")
        )
        self.assertTrue(p.safe_card("Account", "Gestire gli inviti"))
