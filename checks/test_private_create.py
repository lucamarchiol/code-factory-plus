import json
import sqlite3
import unittest

from live import private_create as m


class Consent(unittest.TestCase):
    def setUp(self):
        self.db = db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("""create table sessions(id,source,created_source,profile_name);
        insert into sessions values(1,'local','desktop','software-architect');
        create table messages(id,session_id,role,content,timestamp,tool_name);""")
        self.line = "Confermo creazione privata lucamarchiol/sample " + "a" * 64
        result = json.dumps({"result": json.dumps({"confirmation": self.line})})
        for n, (role, text) in enumerate(
            [
                ("tool", result),
                ("assistant", "Tre file. " + self.line),
                ("user", self.line),
            ],
            1,
        ):
            db.execute(
                "insert into messages values(?,1,?,?,100,?)",
                (n, role, text, "mcp__factory__save_design"),
            )

    def check_line(self, op="save_design", now=101):
        return m.consent(self.db, op, self.line, now)

    def test_binding(self):
        self.assertEqual(self.check_line(), 3)
        self.assertFalse(self.check_line("approve_design"))
        self.assertFalse(self.check_line(now=9999))
        self.assertFalse(m.consent(self.db, "save_design", self.line + "x", 101))
        for sql in [
            "update sessions set created_source='cron'",
            "update sessions set profile_name='orchestrator'",
            "update messages set session_id=2 where id=1",
            "update messages set content='{}' where id=1",
            "update messages set content='no' where id=2",
            "insert into messages values(4,1,'user','no',102,null)",
        ]:
            self.db.execute("savepoint test")
            self.db.execute(sql)
            self.assertFalse(self.check_line(), sql)
            self.db.execute("rollback to test")

    def test_incomplete_answer_not_consent(self):
        self.db.execute(
            "insert into messages values(0,1,'tool',?,99,'clarify')",
            (json.dumps({"outcome": "timed_out"}),),
        )
        self.assertFalse(self.check_line())
