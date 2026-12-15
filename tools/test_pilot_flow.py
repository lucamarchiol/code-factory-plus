import unittest, json
from pilot_flow import render, permit, Stop, matching


class Flow(unittest.TestCase):
    def test_valid(self):
        a, b = render(
            "last_word",
            json.dumps(
                {
                    "code": "def last_word(text):\n    words = text.split()\n    return words[-1] if words else ''",
                    "cases": [
                        ["", ""],
                        ["  ", ""],
                        ["x", "x"],
                        ["y z", "z"],
                        ["c a!", "a!"],
                    ],
                }
            ),
        )
        self.assertIn("def last_word", a)
        self.assertEqual(b.count("def test_"), 5)

    def test_unsafe(self):
        for code in [
            "import os",
            "def last_word(text):\n return open(text)",
            "def last_word(text):\n return text.__class__",
            "def last_word(text):\n while True: pass",
        ]:
            with self.assertRaises(Stop):
                render(
                    "last_word",
                    json.dumps(dict(code=code, cases=[[str(x), ""] for x in range(5)])),
                )

    def test_unlisted(self):
        with self.assertRaises(Stop):
            permit("exec")

    def test_scope(self):
        self.assertFalse(matching("CF-AUTO: last_word", "other"))
        self.assertFalse(matching("CF-AUTO: exec", "CF-PILOT-V1-AUTO"))
        self.assertTrue(matching("CF-AUTO: last_word", "CF-PILOT-V1-AUTO"))

    def test_worktree_binding(self):
        import pilot_flow as m
        from unittest.mock import patch

        with patch.object(m.c, "WT", "/test/current"), patch.object(m.c, "git") as git:
            m.git_at_task("status")
            git.assert_called_once_with("status", root="/test/current")
            m.git_at_task("status", root="/test/base")
            git.assert_called_with("status", root="/test/base")

    def test_delivery_binds_tested_files_before_issue(self):
        import pilot_flow as m
        from unittest.mock import patch

        x = dict(
            base="a" * 40,
            branch="cf/test",
            id="t_00000000",
            name="last_word",
            blobs={},
            data={"normalize.py": "different"},
        )
        with (
            patch.object(m, "checkrun"),
            patch.object(m, "health"),
            patch.object(m, "update") as store,
            patch.object(m, "scoped") as scoped,
            patch.object(m, "d"),
            patch.object(m, "c"),
        ):
            with self.assertRaises(Stop):
                m.deliver(x)
            store.assert_not_called()
            scoped.assert_not_called()

    def test_catalog_examples(self):
        from pilot_flow import expected

        for name, value in [
            ("last_word", "三"),
            ("second_word", "due!"),
            ("reverse_words", "三 due! uno"),
        ]:
            self.assertEqual(expected(name, " uno\u00a0due!\u3000三 "), value)
            self.assertEqual(expected(name, "  "), "")
