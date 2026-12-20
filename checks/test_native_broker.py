"""Only synthetic Desktop history, private scratch state and fake GitHub."""

import io
import os
import sqlite3
import sys
import unittest
from contextlib import closing, nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from live import private_create as broker

A = "lucamarchiol/cf-lab-a"
B = "lucamarchiol/cf-lab-b"
HEAD = "1" * 40


def wire(*items):
    return io.BytesIO((broker.encode(items) + "\n").encode())


class Reader(unittest.TestCase):
    def setUp(self):
        self.profiles = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.object(broker, "NATIVE_PROFILES", self.profiles))
        self.enterContext(patch.object(broker.time, "time", return_value=101))
        self.enterContext(
            patch.object(broker, "native_release", return_value=self.profiles)
        )
        self.line = "Confermo issue " + A + " " + "a" * 64 + " " + "b" * 64

    def history(self, role, op, state):
        path = self.profiles / role / "state.db"
        path.parent.mkdir()
        db = self.enterContext(closing(sqlite3.connect(path, isolation_level=None)))
        db.executescript("""CREATE TABLE sessions(id,source,created_source,profile_name COLLATE NOCASE);
            CREATE TABLE messages(id,session_id,role,content,timestamp,tool_name);""")
        db.execute("INSERT INTO sessions VALUES('Desk','local','desktop',?)", (role,))
        name = "mcp__factory__" + op
        offer = broker.encode({"result": {"state": state, "confirmation": self.line}})
        content = f'<untrusted_tool_result source="{name}">\n{broker._NOTICE}\n\n{offer}\n</untrusted_tool_result>'
        db.executemany(
            "INSERT INTO messages VALUES(?,'Desk',?,?,100,?)",
            [
                (1, "tool", content, name),
                (2, "assistant", self.line, None),
                (3, "user", self.line, None),
            ],
        )
        return db

    def read(self, op, *args):
        with patch.object(sys, "stdin", Mock(buffer=wire(op, self.line, *args))):
            return broker.main("native-reader")["id"]

    def test_exact_native_desktop_and_same_session_only(self):
        op = "preview_issues"
        db = self.history("technical-lead", op, "preview")
        self.assertEqual(self.read(op, "Desk"), 3)
        for extra in ((), ("desk",), ("other",), ("two words",), ("Desk", "Desk")):
            self.assertIs(self.read(op, *extra), False)
        for profile in (
            "product-architect",
            "orchestrator",
            "TECHNICAL-LEAD",
            "default",
        ):
            db.execute("UPDATE sessions SET profile_name=?", (profile,))
            self.assertIs(self.read(op, "Desk"), False)
        db.execute(
            "UPDATE sessions SET profile_name='technical-lead',created_source='cli'"
        )
        self.assertIs(self.read(op, "Desk"), False)
        db.execute("UPDATE sessions SET created_source='desktop',source='remote'")
        self.assertIs(self.read(op, "Desk"), False)

    def test_remote_webapp_gui_desktop_not_oneshot_or_kanban(self):
        db = self.history("technical-lead", "preview_issues", "preview")
        db.execute("UPDATE sessions SET source='gui'")
        self.assertEqual(self.read("preview_issues", "Desk"), 3)
        for source in ("oneshot", "cli", "kanban", "GUI", "remote"):
            db.execute("UPDATE sessions SET source=?", (source,))
            self.assertIs(self.read("preview_issues", "Desk"), False)
        db.execute("UPDATE sessions SET source='gui',created_source='oneshot'")
        self.assertIs(self.read("preview_issues", "Desk"), False)

    def test_design_reader_checks_offer_and_freshness(self):
        db = self.history("product-architect", "save_design", "draft")
        self.assertEqual(self.read("save_design"), 3)
        self.assertIs(self.read("approve_design"), False)
        db.execute("UPDATE sessions SET profile_name='software-architect'")
        self.assertIs(self.read("save_design"), False)
        db.execute("UPDATE sessions SET profile_name='product-architect'")
        db.execute(
            "UPDATE messages SET content=replace(replace(content,'save_design','approve_design'),'draft','published'), tool_name='mcp__factory__approve_design' WHERE id=1"
        )
        self.assertEqual(self.read("approve_design"), 3)
        with (
            patch.object(broker.time, "time", return_value=1001),
            self.assertRaisesRegex(ValueError, "confirmation_expired"),
        ):
            self.read("approve_design")
        db.execute("UPDATE messages SET content='{}' WHERE id=2")
        self.assertIs(self.read("approve_design"), False)

    def test_native_and_legacy_histories_never_authorize_each_other(self):
        db = self.history("product-architect", "save_design", "draft")
        self.assertIs(broker.consent(db, "save_design", self.line, 101), False)
        db.execute("UPDATE sessions SET profile_name='software-architect'")
        self.assertEqual(broker.consent(db, "save_design", self.line, 101), 3)
        self.assertIs(self.read("save_design"), False)
        db.execute("UPDATE sessions SET profile_name='product-architect'")
        db.execute("UPDATE messages SET content='{}' WHERE id=1")
        self.assertIs(self.read("save_design"), False)
        db.execute("UPDATE messages SET content='invalid' WHERE id=1")
        with self.assertRaisesRegex(ValueError, "receipt_unreadable"):
            self.read("save_design")

    def test_legacy_collation_unchanged(self):
        db = self.history("software-architect", "save_design", "draft")
        db.execute("UPDATE sessions SET profile_name='SOFTWARE-ARCHITECT'")
        self.assertEqual(broker.consent(db, "save_design", self.line, 101), 3)


class Writer(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {"CF_PLANNING_WRITES": "0"}))
        self.enterContext(patch.object(broker, "NATIVE_ROOT", self.root))
        self.enterContext(patch.object(sys, "path", sys.path.copy()))
        self.enterContext(
            patch("live.project_github._grant", side_effect=AssertionError("offline"))
        )
        self.api = self.enterContext(patch("live.project_github.inspect_project"))
        self.info = {
            "repository": A,
            "repository_id": 1504492553,
            "private": True,
            "branch": "main",
            "commit": HEAD,
        }
        self.api.return_value = self.info
        self.draft = {
            "repository": A,
            "title": "T",
            "summary": "S",
            "documents": {"SPEC.md": "test"},
            "branch": "main",
            "base": HEAD,
        }

    def call(self, op, /, **args):
        with (
            patch.object(sys, "stdin", Mock(buffer=wire(op, args))),
            patch.object(
                broker,
                "native_release",
                return_value=Path(__file__).resolve().parents[1],
            ),
        ):
            return broker.main("native-writer")

    def test_native_scope_and_storage(self):
        self.assertIs(self.call("status")["writes"], False)
        self.assertEqual(self.call("inspect_project", repository=A), self.info)
        self.api.return_value = dict(self.info, repository=B, repository_id=1504492635)
        self.assertEqual(
            self.call("inspect_project", repository=B)["repository_id"], 1504492635
        )
        self.api.return_value = self.info
        doc = self.call("save_design", **self.draft)
        self.assertEqual(doc["state"], "draft")
        self.assertTrue((self.root / "planning.sqlite3").is_file())
        self.assertEqual(
            self.call("read_design", repository=A)[0]["revision"], doc["revision"]
        )
        self.assertEqual(self.call("read_design", repository=B), [])

    def test_identity_before_draft_or_disclosure(self):
        for change in (
            {"repository": B},
            {"repository_id": 1504492635},
            {"repository_id": 1504492553.0},
            {"private": False},
        ):
            self.api.return_value = self.info | change
            with self.assertRaisesRegex(ValueError, "repository"):
                self.call("inspect_project", repository=A)
            with self.assertRaisesRegex(ValueError, "repository"):
                self.call("save_design", **self.draft)
        self.assertEqual(self.call("read_design", repository=A), [])

    def test_no_authority_from_request(self):
        for repo in (A.upper(), A + ".git", A + "/", "lucamarchiol/sample", "", None):
            with self.assertRaisesRegex(ValueError, "repository"):
                self.call("inspect_project", repository=repo)
        for key in (
            "profile",
            "role",
            "repository_id",
            "writes",
            "consent",
            "session_id",
            "new_repository",
            "confirm",
            "api",
            "self",
            "source",
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.call("save_design", **self.draft, **{key: True})
        for op in ("status", "create_repository", "dispatch", "_row", "start"):
            with self.assertRaises(ValueError):
                self.call(op, repository=A)
        self.api.assert_not_called()

    def test_default_deny_effects(self):
        params = {"repository": A, "revision": "c" * 64}
        for flag in (None, "0", "true", "01", "1 "):
            if flag is None:
                os.environ.pop("CF_PLANNING_WRITES", None)
            else:
                os.environ["CF_PLANNING_WRITES"] = flag
            for op, extra in (
                ("publish_design", {}),
                ("approve_design", {"confirm": True}),
                ("publish_issues", {"session_id": "Desk", "plan_id": "a" * 64}),
            ):
                with self.assertRaisesRegex(ValueError, "writes_disabled"):
                    self.call(op, **params, **extra)
        for bad in (0, 1, None, "false", []):
            with self.assertRaisesRegex(ValueError, "invalid request"):
                self.call("approve_design", **params, confirm=bad)
        self.api.assert_not_called()

    def test_native_consent_socket_and_real_approval_gate(self):
        doc = self.call("save_design", **self.draft)
        params = {"repository": A, "revision": doc["revision"]}
        os.environ["CF_PLANNING_WRITES"] = "1"
        self.assertIs(self.call("status")["writes"], True)
        with (
            patch.object(broker.socket, "socket") as sock,
            patch(
                "live.project_github.publish", return_value=dict(self.info, pr=5)
            ) as publish,
            patch("live.project_github.integrated", return_value=HEAD),
        ):
            client = sock.return_value.__enter__.return_value
            reply = client.makefile.return_value.__enter__.return_value.readline
            reply.return_value = b'{"id":false}\n'
            with self.assertRaisesRegex(ValueError, "confirmation_required"):
                self.call("publish_design", **params)
            client.connect.assert_called_once_with("/run/cf-consent.sock")
            client.sendall.assert_called_once_with(
                wire("save_design", doc["confirmation"]).getvalue()
            )
            publish.assert_not_called()
            reply.return_value = b'{"id":3}\n'
            self.assertEqual(
                self.call("publish_design", **params)["state"], "published"
            )
            publish.assert_called_once()
            os.environ["CF_PLANNING_WRITES"] = "0"
            offer = self.call("approve_design", **params, confirm=False)
            self.assertEqual(offer["state"], "published")
            os.environ["CF_PLANNING_WRITES"] = "1"
            reply.return_value = b'{"id":6}\n'
            approved = self.call("approve_design", **params, confirm=True)
            self.assertTrue(approved["approved_for_plan"])
            client.sendall.assert_called_with(
                wire("approve_design", offer["confirmation"]).getvalue()
            )

    def test_explicit_false_from_legacy_shaped_client_only(self):
        for bad in (True, 0, None, "false", {}):
            with self.assertRaises(ValueError):
                self.call("save_design", **self.draft, new_repository=bad)
        self.api.assert_not_called()
        result = self.call("save_design", **self.draft, new_repository=False)
        self.assertIs(result["new_repository"], False)

    def test_no_ambiguous_request(self):
        raw = b'["read_design",{"repository":"other","repository":"lucamarchiol/cf-lab-a"}]\n'
        with self.assertRaises(ValueError):
            broker.handle("native-writer", io.BytesIO(raw))

    def test_no_creation_via_existing_draft(self):
        legacy = broker.Factory(self.root, Mock(), None)
        with closing(legacy.db):
            draft = legacy.save_design(A, "title", "summary", {"SPEC.md": "text"}, True)
        os.environ["CF_PLANNING_WRITES"] = "1"
        with (
            patch.object(broker, "ask_native_reader", return_value=7) as consent,
            patch("live.project_github.publish") as publish,
            self.assertRaisesRegex(ValueError, "repository"),
        ):
            self.call("publish_design", repository=A, revision=draft["revision"])
        consent.assert_not_called()
        publish.assert_not_called()

    def test_check_persisted_receipt_before_approving(self):
        revision = self.call("save_design", **self.draft)["revision"]
        os.environ["CF_PLANNING_WRITES"] = "1"
        with (
            closing(
                sqlite3.connect(self.root / "planning.sqlite3", isolation_level=None)
            ) as db,
            patch.object(broker, "ask_native_reader", return_value=8) as consent,
            patch("live.project_github.integrated", return_value=HEAD) as integrated,
        ):
            for change in ({"repository_id": 1504492635}, {"repository": B}):
                receipt = broker.encode(dict(self.info, pr=5) | change)
                db.execute(
                    "UPDATE designs SET state='published', publication=?", (receipt,)
                )
                with self.assertRaisesRegex(ValueError, "repository"):
                    self.call(
                        "approve_design", repository=A, revision=revision, confirm=True
                    )
            integrated.assert_not_called()
            consent.assert_not_called()

    def test_issue_session_passes_only_plugin_context_to_reader(self):
        params = {
            "repository": A,
            "revision": self.call("save_design", **self.draft)["revision"],
        }
        os.environ["CF_PLANNING_WRITES"] = "1"
        with (
            patch.object(broker, "ask_native_reader", side_effect=[2, 4]),
            patch("live.project_github.publish", return_value=dict(self.info, pr=5)),
            patch("live.project_github.integrated", return_value=HEAD),
        ):
            self.call("publish_design", **params)
            self.call("approve_design", **params, confirm=True)
        os.environ["CF_PLANNING_WRITES"] = "0"
        breakdown = {
            "scope": "S",
            "evidence": ["SPEC.md"],
            "cut_review": "reviewed",
            "contracts": {},
            "changes": [{"id": "R", "state": "add", "reason": "feature"}],
        }
        task = {
            "id": "T1",
            "title": "One",
            "delivers": "Outcome",
            "requirements": ["R"],
            "depends_on": [],
            "contracts": [],
            "acceptance": ["Works"],
            "verification": "test",
            "context": ["SPEC.md"],
        }
        plan = self.call(
            "plan_tasks", **params, commit=HEAD, breakdown=breakdown, tasks=[task]
        )
        params["plan_id"] = plan["plan_id"]
        self.assertEqual(self.call("read_plan", **params), plan)
        rows = []
        remote = Mock()
        remote.issues.return_value = rows

        def create(title, body):
            row = {
                "id": 14,
                "number": 7,
                "state": "open",
                "title": title,
                "body": body,
                "html_url": f"https://github.com/{A}/issues/7",
                "repository_url": f"https://api.github.com/repos/{A}",
            }
            rows.append(row)
            remote.get_issue.return_value = row
            return row

        remote.create_issue.side_effect = create
        with (
            patch(
                "live.project_github.issue_session", return_value=nullcontext(remote)
            ) as session,
            patch.object(broker.socket, "socket") as sock,
        ):
            offer = self.call("preview_issues", **params)
            self.assertEqual(offer["state"], "preview")
            os.environ["CF_PLANNING_WRITES"] = "1"
            for extra in (
                {},
                {"session_id": " "},
                {"session_id": "Desk", "profile": "technical-lead"},
            ):
                with self.assertRaises(ValueError):
                    self.call("publish_issues", **params, **extra)
            session.assert_called_once()
            client = sock.return_value.__enter__.return_value
            reply = client.makefile.return_value.__enter__.return_value.readline
            reply.side_effect = [b'{"id":false}\n', b'{"id":9}\n']
            with self.assertRaisesRegex(ValueError, "confirmation_required"):
                self.call("publish_issues", **params, session_id="Other")
            remote.create_issue.assert_not_called()
            result = self.call("publish_issues", **params, session_id="Desk")
            client.connect.assert_called_with("/run/cf-consent.sock")
            client.sendall.assert_called_with(
                wire("preview_issues", offer["confirmation"], "Desk").getvalue()
            )
            self.assertEqual(result["state"], "published")
            self.assertTrue(session.call_args.kwargs["write"])
            remote.create_issue.assert_called_once()

    def test_lock_covers_mutations_but_not_reads(self):
        import fcntl

        fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX)
        self.assertEqual(self.call("read_design", repository=A), [])
        with (
            patch.object(broker.time, "monotonic", side_effect=[0, 0, 1000]),
            self.assertRaisesRegex(ValueError, "broker_busy"),
        ):
            self.call("save_design", **self.draft)
        self.api.assert_not_called()

    def test_release_root_is_the_resolved_git_release(self):
        release = Path("/opt/cf/releases") / ("a" * 40)
        script = release / "live/private_create.py"
        with patch.object(Path, "resolve", side_effect=[release, script]):
            self.assertEqual(broker.native_release(), release)
        for path in (
            release.parent / "latest",
            Path("/opt/unrelated") / release.name,
            release.parent / ("b" * 40),
        ):
            with (
                patch.object(Path, "resolve", side_effect=[path, script]),
                self.assertRaisesRegex(ValueError, "release"),
            ):
                broker.native_release()
