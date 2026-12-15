import unittest

from project_files import validate


class ProjectFiles(unittest.TestCase):
    def test_no_scope_escape(self):
        for name in [
            "../main.py",
            "/tmp/x.py",
            ".github/workflows/test.yml",
            ".env",
            "docs/SPEC.md",
            "build/../x",
            "x/.git/config",
            "lib/secret.pem",
            "x\\z.py",
            "AGENTS.md",
        ]:
            with self.assertRaises(ValueError):
                validate({name: "x"})

    def test_modules(self):
        self.assertEqual(
            len(
                validate(
                    {
                        "src/order.py": "x",
                        "src/reader.py": "x",
                        "tests/test_order.py": "x",
                    }
                )
            ),
            3,
        )

    def test_collision(self):
        with self.assertRaises(ValueError):
            validate({"lib/A.py": "x", "lib/a.py": "y"})
