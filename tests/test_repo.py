import tempfile
import unittest
from pathlib import Path

from cf2.repository import Repo


class History(unittest.TestCase):
    def test_isolated_refs_and_protected_rename(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            src = root / "base"
            src.mkdir()
            (src / "README.md").write_text("team")
            r = Repo(root)
            base = r.init(src, "trunk")
            (src / "app").write_text("new")
            head = r.record(src, "refs/heads/cf/42", base, "test")
            self.assertNotEqual(base, head)
            self.assertEqual(r.git("rev-parse", "trunk"), base)
            (src / "README.md").rename(src / "other")
            with self.assertRaises(ValueError):
                r.record(src, "refs/heads/cf/42", head, "rename")
