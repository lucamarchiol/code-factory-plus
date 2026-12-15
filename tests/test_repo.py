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
            r = Repo(root, 42)
            base = r.init(src, "trunk")
            (src / "app").write_text("new")
            head = r.record(src, "refs/heads/cf/42", base, "test")
            self.assertNotEqual(base, head)
            self.assertEqual(r.git("rev-parse", "trunk"), base)
            (src / "README.md").rename(src / "other")
            with self.assertRaises(ValueError):
                r.record(src, "refs/heads/cf/42", head, "rename")

    def test_scoped_erratum(self):
        import hashlib

        with tempfile.TemporaryDirectory() as d:
            repo = Repo(Path(d), 42)
            src = Path(d) / "base"
            (src / "codefactorydata").mkdir(parents=True)
            (src / "codefactorydata/brief.md").write_text("criteria")
            oid = repo.init(src, "dev")
            (src / "codefactorydata/errata.md").write_text("example")
            ref = "refs/heads/cf/42"
            with self.assertRaises(ValueError):
                repo.record(src, ref, oid, "no grant")
            with self.assertRaises(ValueError):
                repo.record(src, ref, oid, "wrong", note="wrong")
            sha = repo.record(
                src, ref, oid, "note", note=hashlib.sha256(b"example").hexdigest()
            )
            self.assertNotEqual(sha, oid)

    def test_not_fixed_to_issue_42(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Repo(Path(d), 108)
            src = Path(d) / "base"
            src.mkdir()
            (src / "a").write_text("a")
            oid = repo.init(src, "integration")
            self.assertEqual(repo.git("rev-parse", "cf/108"), oid)
            self.assertNotIn("cf/42", repo.git("show-ref"))
