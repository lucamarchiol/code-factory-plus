import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import factory_control as fc
import project_plan as pp


class Architect(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def test_catalog(self):
        d = self.root / "software-architect/skills"
        refs = [
            "grilling/references/decision-policy.md",
            "grilling/references/technology-stacks.md",
            "domain-modeling/GLOSSARY-FORMAT.md",
        ]
        for name in refs + [
            "grilling/SKILL.md",
            "domain-modeling/SKILL.md",
            "grilling/secret.md",
        ]:
            path = d / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(name)
            path.chmod(0o644)
        stat = Path.stat

        def trusted(path, *args, **kwargs):
            info = list(stat(path, *args, **kwargs))
            info[4] = 0
            return os.stat_result(info)

        with (
            patch.object(fc, "Path", return_value=self.root),
            patch.object(Path, "stat", trusted),
        ):
            get = fc.catalog_for("software-architect")
            for name in refs:
                self.assertEqual(get(name), name)
            for name in (
                "../secret",
                "grilling/secret.md",
                "grilling/references/../secret.md",
            ):
                self.assertRaises(RuntimeError, get, name)
            (d / refs[0]).chmod(0o666)
            self.assertRaises(RuntimeError, get, refs[0])
            (d / refs[1]).unlink()
            (d / refs[1]).symlink_to(d / "grilling/secret.md")
            self.assertRaises(RuntimeError, get, refs[1])

    def test_timeout(self):
        d = self.root / "profiles/software-architect"
        d.mkdir(parents=True)
        db = sqlite3.connect(d / "state.db")
        self.addCleanup(db.close)
        db.executescript(
            "CREATE TABLE sessions(id,source); INSERT INTO sessions VALUES(1,'local'); CREATE TABLE messages(id INTEGER PRIMARY KEY,session_id,role,tool_name,content);"
        )
        rev = "a" * 64

        def add(role, text, tool=None):
            db.execute(
                "INSERT INTO messages(session_id,role,tool_name,content) VALUES(1,?,?,?)",
                (role, tool, text),
            )
            db.commit()

        def offer():
            add("tool", rev, "mcp__factory__save_design")
            add("assistant", rev)
            add("user", "approvo la specifica")

        with patch.object(pp, "HOME", self.root):
            add("user", "progetta")
            add("tool", json.dumps({"outcome": "timed_out"}), "clarify")
            offer()
            self.assertIsNone(pp.receipt(rev))
            add("user", "sì a tutte")
            offer()
            self.assertIsNotNone(pp.receipt(rev))

    def test_outcomes(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE messages(id,session_id,role,tool_name,content)")
        answer = {"status": "answered", "user_response": "No"}
        for outcome, answers, expected in (
            ("submitted", [answer], True),
            ("submitted", [answer, {"status": "skipped"}], False),
            ("cancelled", [], False),
            ("undelivered", [], False),
            ("submitted", [], False),
        ):
            db.execute("DELETE FROM messages")
            raw = json.dumps({"outcome": outcome, "responses": answers})
            db.execute("INSERT INTO messages VALUES(1,1,'tool','clarify',?)", (raw,))
            self.assertEqual(pp.settled_questions(db, 1, 2), expected)
            self.assertTrue(pp.settled_questions(db, 2, 2))
