import unittest, json
from serial_coder import parse, admit, Denied


class Serial(unittest.TestCase):
    def setUp(self):
        self.code = (
            'def first_word(text):\n    return text.split()[0] if text.split() else ""'
        )
        self.tests = 'class TestFirstWord(unittest.TestCase):\n    def test_empty(self):\n        from normalize import first_word\n        self.assertEqual(first_word(""), "")'

    def test_valid(self):
        self.assertIn(
            "first_word",
            parse(json.dumps(dict(code=self.code, tests=self.tests)))["code"],
        )

    def test_unsafe(self):
        for code in [
            "import os",
            self.code + "\nnormalize = None",
            self.code.replace("text.split()", "eval(text)"),
            self.code.replace("split", "__class__"),
        ]:
            with self.assertRaises(Denied):
                parse(json.dumps(dict(code=code, tests=self.tests)))

    def test_targets(self):
        with self.assertRaises(Denied):
            parse(json.dumps({"code": self.code, "tests": self.tests, "path": "x"}))

    def test_admit(self):
        d = dict(
            at=1000,
            errors=[],
            expired=[],
            wakeAgent=False,
            quota={"action": "normal"},
            github={"ok": True, "dev": "a" * 40, "prs": []},
            project="p_8fca4e4f",
            board="cf-pilot",
        )
        admit(d, "a" * 40, 1010)
        for x in [
            dict(at=1),
            dict(at=1100),
            dict(quota={"action": "pause"}),
            dict(errors=["github"]),
            dict(project="other"),
            dict(github={"ok": True, "dev": "b" * 40, "prs": []}),
        ]:
            with self.assertRaises(Denied):
                admit(dict(d, **x), "a" * 40, 1010)
