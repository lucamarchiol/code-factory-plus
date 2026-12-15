import sqlite3, unittest
import project_plan as p


class Consent(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.addCleanup(self.c.close)
        self.c.executescript(
            "create table sessions(id,source);insert into sessions values(1,'local');create table messages(id integer primary key,session_id default 1,role,content,tool_name,timestamp,active default 1,compacted default 0);"
        )
        self.key = "b" * 64
        self.rev = "a" * 64
        self.c.executemany(
            "insert into messages(role,content,tool_name,timestamp) values(?,?,?,?)",
            [
                (
                    "tool",
                    "CFPLAN:" + self.rev + ":" + self.key,
                    "mcp__factory__plan_tasks",
                    100,
                ),
                (
                    "assistant",
                    p.REPO + " dev Autorizzo lo sviluppo " + self.key[:12],
                    None,
                    105,
                ),
                ("user", "Autorizzo lo sviluppo " + self.key[:12], None, 110),
            ],
        )

    def read(self):
        return p.development_reply(self.c, 115)

    def test_valid(self):
        self.assertEqual(self.read(), [self.rev, self.key, 3])

    def test_wrong_source(self):
        self.c.execute("update sessions set source='oneshot'")
        self.assertIsNone(self.read())

    def test_not_approval(self):
        for v in [
            "procedi",
            "Autorizzo lo sviluppo",
            "Autorizzo lo sviluppo aaaaaaaaaaaa",
            "Non autorizzo lo sviluppo bbbbbbbbbbbb",
        ]:
            self.c.execute("update messages set content=? where id=3", (v,))
            self.assertIsNone(self.read())

    def test_other_session(self):
        self.c.execute("update messages set session_id=2 where id=2")
        self.assertIsNone(self.read())

    def test_stale(self):
        self.assertIsNone(p.development_reply(self.c, 90000))

    def test_other_tool(self):
        self.c.execute("update messages set tool_name='other'")
        self.assertIsNone(self.read())

    def test_cancelled(self):
        self.c.execute(
            "insert into messages(role,content,timestamp) values('user','stop',114)"
        )
        self.assertIsNone(self.read())
