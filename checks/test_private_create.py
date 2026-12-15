import sqlite3, unittest, tempfile
from pathlib import Path
from live import private_create as m


class Consent(unittest.TestCase):
    def test_binding(self):
        db = sqlite3.connect(":memory:")
        db.executescript(
            """create table sessions(id,source,created_source,profile_name);insert into sessions values(1,'local','desktop','software-architect');create table messages(id,session_id,role,content,timestamp,tool_name);"""
        )
        rev = "a" * 64
        repo = "lucamarchiol/sample"
        line = m.phrase(repo, rev)
        for n, (role, text) in enumerate(
            [("tool", rev), ("assistant", line), ("user", line)]
        ):
            db.execute(
                "insert into messages values(?,1,?,?,100,?)",
                (n, role, text, "mcp__factory__save_design"),
            )
        self.assertTrue(m.consent(db, repo, rev, 101))
        self.assertFalse(m.consent(db, repo, rev, 9999))
        self.assertFalse(m.consent(db, "lucamarchiol/other", rev, 101))
        self.assertFalse(m.consent(db, repo, "b" * 64, 101))
        db.execute("update sessions set created_source='cron'")
        self.assertFalse(m.consent(db, repo, rev, 101))
        db.execute("update sessions set created_source='desktop'")
        db.execute("insert into messages values(4,1,'user','no',102,null)")
        self.assertFalse(m.consent(db, repo, rev, 103))

    def test_deny_without_receipt(self):
        from unittest.mock import patch

        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(m, "ROOT", Path(d)),
            patch.object(m, "request", return_value={"state": "confirmation_required"}),
            patch.object(m, "publish") as publish,
        ):
            self.assertEqual(
                m.execute("lucamarchiol/sample", "a" * 64)["state"],
                "confirmation_required",
            )
            publish.assert_not_called()

    def test_invalid(self):
        for name in [
            "other/repo",
            "lucamarchiol/..",
            "lucamarchiol/a.git",
            "lucamarchiol/code-factory-plus-pilot",
            "lucamarchiol/a/b",
        ]:
            with self.assertRaises(ValueError):
                m.validate(name, "0" * 64)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as d:
            m.reserve(Path(d), "a" * 64)
            with self.assertRaises(FileExistsError):
                m.reserve(Path(d), "a" * 64)
