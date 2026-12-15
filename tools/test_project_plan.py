import tempfile
import unittest
from pathlib import Path

import project_plan as p


class Plan(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path = Path(t.name).resolve() / "plans"
        self.base = "a" * 40
        self.data = [
            "Progetto di prova",
            "# Specifica\nGestire ordini, magazzino e report. " * 4,
            "# Istruzioni\nEseguire i test di regressione prima del merge.",
        ]

    def test_draft(self):
        rev = p.draft(self.path, self.base, *self.data)
        self.assertEqual(rev, p.draft(self.path, self.base, *self.data))
        self.assertEqual(p.read(self.path, rev, self.base)["spec"], self.data[1])
        self.assertRaises(ValueError, p.read, self.path, rev, "b" * 40)
        self.assertRaises(ValueError, p.read, self.path, "../file", self.base)

    def test_approval(self):
        key = "a" * 64
        self.assertTrue(p.confirmed(key, "Bozza " + key, "Approvo la specifica."))
        for msg in (
            "Non approvo la specifica",
            "Approvo la specifica ma cambia il prezzo",
            "Approvo?",
            "forse",
        ):
            self.assertFalse(p.confirmed(key, "Bozza " + key, msg))
        self.assertFalse(p.confirmed(key, "altra revisione", "Approvo la specifica"))

    def test_graph(self):
        first = dict(
            title="Importa movimenti",
            acceptance="Importare il file con importi decimali",
            parents=[],
        )
        last = dict(
            title="Genera report",
            acceptance="Totale uguale alla somma dei movimenti",
            parents=[1],
        )
        self.assertEqual(len(p.graph([first, last])), 2)
        for items in (
            [],
            [last],
            [first, first],
            [first, dict(last, parents=[2])],
            [first, dict(last, parents=[True])],
            [dict(first, branch="main")],
        ):
            self.assertRaises(ValueError, p.graph, items)

    def test_receipt_only_local_after_matching_tool_and_summary(self):
        import sqlite3
        from unittest.mock import patch

        home = self.path.parent
        folder = home / "profiles/software-architect"
        folder.mkdir(parents=True)
        key = "c" * 64
        with sqlite3.connect(folder / "state.db") as db:
            db.executescript(
                "CREATE TABLE sessions(id TEXT,source TEXT); CREATE TABLE messages(id INTEGER PRIMARY KEY, session_id TEXT,role TEXT,content TEXT,tool_name TEXT); INSERT INTO sessions VALUES('test','oneshot');"
            )
            db.executemany(
                "insert into messages(session_id,role,content,tool_name) values ('test',?,?,?)",
                [
                    ("tool", key, "mcp__factory__save_design"),
                    ("assistant", "Revisione: " + key, None),
                    ("user", "Approvo la specifica", None),
                ],
            )
            db.commit()
            with patch.object(p, "HOME", home):
                self.assertIsNone(p.receipt(key))
                db.execute("update sessions set source='local'")
                db.commit()
                self.assertEqual(p.receipt(key), 3)
                db.execute("update messages set content='changed' where id=1")
                db.commit()
                self.assertIsNone(p.receipt(key))
