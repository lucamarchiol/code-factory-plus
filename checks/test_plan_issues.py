"""Offline flow: actual broker, immutable plans, SQLite + an isolated repository."""

import io
import json
import unittest
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from live import private_create as service

REPO = "lucamarchiol/sample"
HEAD = "1" * 40


class Remote:
    def __init__(self):
        self.rows = {}
        self.edges = set()
        self.writes = []
        self.valid = True
        self.fail = None

    @contextmanager
    def issue_session(self, pub, head, *, write=False):
        if pub["repository_id"] != 23 or head != HEAD:
            raise ValueError("scope")
        self.write = write
        self.check()
        yield self

    def check(self):
        if not self.valid:
            raise ValueError("stale")

    def issues(self):
        return list(self.rows.values())

    def authored_by_app(self, row):
        return row.get("user") == {
            "type": "Bot",
            "login": "factory-test[bot]",
        } and row.get("performed_via_github_app") == {"id": 27, "slug": "factory-test"}

    def get_issue(self, number):
        if self.fail == "second_get" and number == 11:
            raise TimeoutError
        return self.rows[number]

    def create_issue(self, title, body):
        assert self.write
        n = len(self.rows) + 10
        self.writes.append(("issue", n))
        if self.fail == "unknown":
            raise TimeoutError
        row = {
            "id": n + 100,
            "number": n,
            "title": title,
            "body": body,
            "state": "open",
            "user": {"type": "Bot", "login": "factory-test[bot]"},
            "performed_via_github_app": {"id": 27, "slug": "factory-test"},
            "html_url": f"https://github.com/{REPO}/issues/{n}",
            "repository_url": f"https://api.github.com/repos/{REPO}",
        }
        self.rows[n] = row
        if self.fail == "issue" or self.fail == ("issue", n):
            # Simulate the worker exiting before it can perform inline recovery.
            raise RuntimeError("batch interrupted")
        return row

    def blockers(self, number):
        if self.fail == ("blockers", number):
            raise TimeoutError
        return [self.rows[i - 100] for n, i in self.edges if n == number]

    def block(self, number, blocker_id):
        assert self.write
        self.writes.append(("edge", number, blocker_id))
        self.edges.add((number, blocker_id))
        if self.fail == "edge":
            raise TimeoutError
        return self.rows[blocker_id - 100]


class Publish(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.api = Remote()
        self.consent = Mock(return_value=4)
        self.factory = service.Factory(self.root, self.api, self.consent)
        self.addCleanup(self.factory.db.close)
        self.api.publish = Mock(
            return_value={
                "repository": REPO,
                "repository_id": 23,
                "private": True,
                "branch": "main",
                "commit": HEAD,
                "pr": 0,
            }
        )
        self.api.integrated = Mock(return_value=HEAD)
        self.api.inspect_project = Mock(return_value=self.api.publish.return_value)
        self.rev = self.factory.save_design(
            REPO, "Title", "Summary", {"SPEC.md": "Product"}, True
        )["revision"]
        self.factory.publish_design(REPO, self.rev)
        self.factory.approve_design(REPO, self.rev, True)
        self.consent.reset_mock()
        self.consent.return_value = False
        self.breakdown = {
            "scope": "Slice",
            "evidence": ["SPEC.md"],
            "cut_review": "Serialized",
            "contracts": {"C": "Shared types"},
            "changes": [{"id": "R", "state": "add", "reason": "new"}],
        }
        first = {
            "id": "T1",
            "title": "First",
            "delivers": "Outcome",
            "requirements": ["R"],
            "depends_on": [],
            "contracts": ["C"],
            "acceptance": ["See result"],
            "verification": "Check",
            "context": ["SPEC.md"],
        }
        self.tasks = [first, dict(first, id="T2", title="Second", depends_on=["T1"])]
        self.save()

    def save(self):
        self.plan = self.factory.plan_tasks(
            REPO, self.rev, HEAD, self.breakdown, self.tasks
        )
        self.params = {
            "repository": REPO,
            "revision": self.rev,
            "plan_id": self.plan["plan_id"],
        }

    def call(self, op="preview_issues", **changes):
        data = json.dumps([op, self.params | changes]) + "\n"
        return service.handle("writer", io.BytesIO(data.encode()), self.factory)

    def publish(self, mid=12):
        self.consent.return_value = mid
        return self.call("publish_issues", session_id="local-A")

    def test_native_fanout(self):
        task = self.tasks[0]
        self.tasks = [
            dict(
                task,
                id=f"T{i}",
                title=f"Item {i}",
                depends_on=[] if i == 1 else [f"T{min(i - 1, 5)}"],
            )
            for i in range(1, 8)
        ]
        self.save()
        p = self.call()
        self.assertEqual((len(p["create"]), len(p["link"])), (7, 6))
        self.assertEqual(self.publish()["state"], "published")
        self.assertEqual(
            self.api.edges,
            {(11, 110), (12, 111), (13, 112), (14, 113), (15, 114), (16, 114)},
        )
        self.assertEqual(self.call()["state"], "published")
        self.assertEqual(len(self.api.writes), 13)

    def test_changed_body_during_blocker_read(self):
        def changed(number):
            self.api.rows[number]["body"] = "new content"
            return []

        self.api.blockers = changed
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.assertFalse(self.api.edges)

    def test_changed_body_before_link(self):
        original = self.api.create_issue

        def changed(title, body):
            row = original(title, body)
            if row["number"] == 11:
                self.api.rows[10]["body"] = "Edited by someone"
            return row

        self.api.create_issue = changed
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.assertFalse(self.api.edges)

    def test_broker_through_github_adapter(self):
        self.adapter_roundtrip(interrupt=False)

    def test_adapter_recovers_both_writes_and_an_interrupted_get(self):
        self.adapter_roundtrip(interrupt=True)

    def adapter_fixture(self):
        from checks import test_project_github as contract
        from live import project_github

        # Keep the actual grants, paging, identity and transport contracts;
        # simulate only signing and the REST boundary. No credentials or I/O.
        fixture = contract.GitHub(
            "test_issue_session_checks_on_entry_and_rechecks_live_target"
        )
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.install["app_slug"] = "factory-test"
        fixture.repo.update(full_name=REPO, id=23, private=True)
        url = "/repos/" + REPO
        routes = fixture.routes
        routes["GET", url] = fixture.repo
        routes["GET", url + "/git/ref/heads/main"] = {
            "ref": "refs/heads/main",
            "object": {"type": "commit", "sha": HEAD},
        }
        routes[
            "GET",
            url + "/issues?state=all&sort=created&direction=asc&per_page=100&page=1",
        ] = lambda _: (self.api.issues(), False)

        self.factory.api = project_github
        return fixture, url

    def test_interrupted_mixed_page_retains_verified_prerequisite(self):
        self.api.fail = "second_get"
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.api.fail = None
        fixture, url = self.adapter_fixture()
        path = url + "/issues/11/dependencies/blocked_by?per_page=100&page=1"
        first = self.api.rows[10]
        external = dict(
            first, id=300, repository_url="https://api.github.com/repos/other/project"
        )
        fixture.routes["GET", path] = ([first, external], False)
        with self.assertRaisesRegex(ValueError, "GitHub verification failed"):
            self.call()
        fixture.routes["GET", path] = ([], False)
        result = self.call()
        self.assertEqual(result["state"], "reconcile_required")
        self.assertEqual(result["reason"], "dependency_missing")
        self.assertEqual(result["tasks"], ["T2", "T1"])
        self.assertTrue(
            all(g["permissions"]["issues"] == "read" for g in fixture.grants)
        )
        self.assertFalse(self.api.edges)

    def adapter_roundtrip(self, *, interrupt):
        fixture, url = self.adapter_fixture()
        routes = fixture.routes

        def create(body):
            self.assertEqual(set(body), {"title", "body"})
            row = self.api.create_issue(**body)
            path = url + f"/issues/{row['number']}"
            routes["GET", path] = row
            if interrupt and row["number"] == 10:

                def reconnect(_):
                    routes["GET", path] = row
                    raise ConnectionResetError

                routes["GET", path] = reconnect
                raise TimeoutError
            return row

        def link(body):
            self.assertEqual(body, {"issue_id": 110})
            result = self.api.block(11, body["issue_id"])
            if interrupt:
                raise ConnectionResetError
            return result

        dependency = url + "/issues/11/dependencies/blocked_by"
        routes["POST", url + "/issues"] = create
        routes["POST", dependency] = link
        routes["GET", dependency + "?per_page=100&page=1"] = lambda _: (
            self.api.blockers(11),
            False,
        )
        self.api.write = True
        self.assertEqual(self.call()["state"], "preview")
        self.assertFalse(self.api.writes)
        self.assertEqual(self.publish()["state"], "published")
        self.assertEqual(self.call()["state"], "published")
        self.assertEqual(
            self.api.writes, [("issue", 10), ("issue", 11), ("edge", 11, 110)]
        )
        self.assertEqual(
            [g["permissions"]["issues"] for g in fixture.grants],
            ["read", "read", "write", "read"],
        )
        self.assertTrue(all(g["repository_ids"] == [23] for g in fixture.grants))
        self.assertEqual(
            sum(m == "DELETE" for m, _, _ in fixture.requests), len(fixture.grants)
        )

    def test_roundtrip(self):
        p = self.call()
        self.assertEqual(p["state"], "preview")
        self.assertIn(self.plan["plan_id"], p["confirmation"])
        self.assertEqual(p["create"], ["T1", "T2"])
        self.assertEqual(p["link"], [["T2", "T1"]])
        self.assertFalse(self.api.write)
        with self.assertRaisesRegex(ValueError, "confirmation_required"):
            self.call("publish_issues", session_id="local-A")
        self.assertFalse(self.api.writes)
        result = self.publish()
        self.consent.assert_called_with("preview_issues", p["confirmation"], "local-A")
        self.assertEqual(result["state"], "published")
        self.assertFalse(result["started"])
        self.assertEqual(
            self.api.writes, [("issue", 10), ("issue", 11), ("edge", 11, 110)]
        )
        for s in (
            "Shared types",
            "See result",
            "Check",
            "Outcome",
            "SPEC.md",
            HEAD,
            self.rev,
            self.plan["plan_id"],
        ):
            self.assertIn(s, self.api.rows[10]["body"])
        self.assertEqual(result["issues"]["T2"]["number"], 11)
        self.api.rows[10]["state"] = "closed"
        self.assertEqual(self.call()["state"], "published")
        self.assertEqual(self.publish()["state"], "published")
        self.assertEqual(len(self.api.writes), 3)
        self.assertEqual(self.factory.read_plan(**self.params), self.plan)

    def test_stale_and_invalid(self):
        for change in (
            {"repository": "lucamarchiol/other"},
            {"plan_id": ""},
            {"plan_id": "b" * 64},
            {"title": "inject"},
        ):
            with self.assertRaises((ValueError, TypeError)):
                self.call(**change)
        self.api.valid = False
        with self.assertRaises(ValueError):
            self.publish()
        self.api.valid = True
        for sql in (
            "update designs set state='superseded'",
            "update designs set state='approved',approved_commit='other'",
        ):
            self.factory.db.execute(sql)
            with self.assertRaises(ValueError):
                self.publish()
        self.assertFalse(self.api.writes)

    def test_empty(self):
        self.tasks = []
        self.breakdown["changes"][0]["state"] = "covered"
        self.save()
        self.assertNotIn("confirmation", self.call())
        self.assertEqual(self.publish()["state"], "empty")
        self.assertFalse(self.api.writes)

    def test_secret(self):
        self.tasks[1]["context"] = ["gh" + "p_" + "a" * 36]
        self.save()
        with self.assertRaisesRegex(ValueError, "sensitive content"):
            self.publish()
        self.assertFalse(self.api.writes)

    def test_unknown_never_replay(self):
        self.api.fail = "unknown"
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.api.fail = None
        self.assertNotIn("confirmation", self.call())
        self.assertEqual(self.publish(13)["state"], "reconcile_required")
        self.assertEqual(len(self.api.writes), 1)

    def replace_first_issue(self):
        self.api.rows[15] = dict(
            self.api.rows.pop(10),
            id=115,
            number=15,
            html_url=f"https://github.com/{REPO}/issues/15",
        )

    def test_post_identity_survives_failed_get(self):
        self.api.get_issue = Mock(side_effect=TimeoutError)
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.api.get_issue.assert_called_once_with(10)
        self.replace_first_issue()
        self.assertEqual(self.call()["state"], "reconcile_required")
        self.assertEqual(self.api.writes, [("issue", 10)])

    def test_exact_copy_can_cover_an_unbound_task(self):
        self.api.fail = "issue"
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.api.fail = None
        self.replace_first_issue()
        self.api.rows[15]["user"] = {"type": "User", "login": "someone"}
        self.api.rows[15]["performed_via_github_app"] = None
        recovered = self.call()
        self.assertEqual(recovered["state"], "preview")
        self.assertEqual(recovered["issues"]["T1"]["id"], 115)
        self.assertEqual(recovered["create"], ["T2"])
        self.assertEqual(recovered["equivalent"], ["T1"])
        self.assertEqual(self.api.writes, [("issue", 10)])

    def test_copied_marker_alone_is_not_equivalence(self):
        self.api.fail = "issue"
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.api.fail = None
        self.replace_first_issue()
        self.api.rows[15]["body"] = (
            "Something else\n" + self.api.rows[15]["body"].splitlines()[-1]
        )
        self.assertEqual(self.call()["state"], "reconcile_required")
        self.assertEqual(self.api.writes, [("issue", 10)])

    def test_recovery_rechecks_candidate_by_number(self):
        self.api.fail = "issue"
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.api.fail = None
        self.api.get_issue = Mock(return_value=dict(self.api.rows[10], body="changed"))
        self.assertEqual(self.call()["state"], "reconcile_required")
        self.assertIsNone(
            self.factory.db.execute("SELECT receipt FROM issue_effects").fetchone()[0]
        )

    def test_duplicate_marker_does_not_pin_lost_post_reply(self):
        self.api.fail = "issue"
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.api.fail = None
        original = self.api.rows[10]
        self.replace_first_issue()
        self.api.rows[10] = original
        self.assertEqual(self.call()["state"], "reconcile_required")
        del self.api.rows[15]
        self.assertEqual(self.call()["issues"]["T1"]["number"], 10)
        self.assertEqual(self.api.writes, [("issue", 10)])

    def test_lost_post_reply_pins_first_reconciled_identity(self):
        self.api.fail = "issue"
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.api.fail = None
        self.assertEqual(self.call()["create"], ["T2"])
        self.replace_first_issue()
        self.assertEqual(self.call()["state"], "reconcile_required")
        self.assertEqual(self.publish(13)["state"], "reconcile_required")
        self.assertEqual(self.api.writes, [("issue", 10)])

    def test_partial_new_consent(self):
        line = self.call()["confirmation"]
        self.api.fail = "issue"
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.api.fail = None
        now = self.call()
        self.assertNotEqual(now["confirmation"], line)
        self.assertEqual(now["create"], ["T2"])
        with self.assertRaisesRegex(ValueError, "confirmation_required"):
            self.publish()
        self.assertEqual(self.publish(13)["state"], "published")
        self.assertEqual(len(self.api.writes), 3)

    def test_lost_post_identity_survives_blockers_timeout(self):
        self.api.fail = ("issue", 11)
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.api.fail = ("blockers", 11)
        with self.assertRaises(TimeoutError):
            self.call()
        self.api.fail = None
        self.api.rows[11]["id"] = 999
        self.assertEqual(self.call()["state"], "reconcile_required")
        self.assertEqual(self.api.writes, [("issue", 10), ("issue", 11)])

    def test_observed_dependency_survives_next_blockers_timeout(self):
        self.tasks.append(dict(self.tasks[1], id="T3", title="Third"))
        self.save()
        self.api.fail = ("issue", 12)
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.api.edges.update({(11, 110), (12, 110)})
        self.api.fail = ("blockers", 12)
        with self.assertRaises(TimeoutError):
            self.call()
        self.api.fail = None
        self.api.edges.remove((11, 110))
        self.assertEqual(self.call()["state"], "reconcile_required")
        self.assertEqual(self.publish(13)["state"], "reconcile_required")
        self.assertEqual(self.api.writes, [("issue", 10), ("issue", 11), ("issue", 12)])

    def fan_in(self):
        self.tasks[1]["depends_on"] = []
        self.tasks.append(
            dict(self.tasks[1], id="T3", title="Third", depends_on=["T1", "T2"])
        )
        self.save()
        self.api.fail = ("issue", 12)
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.api.fail = None
        self.api.edges.update({(12, 110), (12, 111)})

    def test_one_scan_per_child(self):
        self.fan_in()
        rows = self.api.blockers(12)
        self.api.blockers = Mock(side_effect=[rows, TimeoutError()])
        self.assertEqual(self.call()["state"], "published")
        self.api.blockers.assert_called_once_with(12)
        self.api.blockers = Mock(return_value=[self.api.rows[10]])
        self.assertEqual(self.call()["state"], "reconcile_required")
        self.assertEqual(len(self.api.writes), 3)

    def test_interrupted_page_records_all_seen_parents(self):
        self.fan_in()

        def pages(number):
            yield self.api.rows[10]
            yield self.api.rows[11]
            raise TimeoutError

        self.api.blockers = pages
        with self.assertRaises(TimeoutError):
            self.call()
        self.api.blockers = Mock(return_value=[self.api.rows[10]])
        self.assertEqual(self.call()["state"], "reconcile_required")
        self.assertEqual(len(self.api.writes), 3)

    def test_issue_cannot_belong_to_two_plans(self):
        self.api.fail = "issue"
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.api.fail = None
        self.replace_first_issue()
        other = service.encode(
            {"id": 115, "number": 15, "url": self.api.rows[15]["html_url"]}
        )
        self.factory.db.execute(
            "INSERT INTO issue_effects(scope,effect,nonce,receipt,message) VALUES (?,?,?,?,?)",
            ("other", service.encode(["T7"]), "other", other, 7),
        )
        self.assertEqual(self.call()["state"], "reconcile_required")
        self.assertEqual(len(self.api.writes), 1)

    def test_disconnect_after_create_finishes_same_batch_once(self):
        create = self.api.create_issue

        def lost(title, body):
            row = create(title, body)
            if row["number"] == 10:
                raise TimeoutError
            return row

        self.api.create_issue = lost
        self.assertEqual(self.publish()["state"], "published")
        self.assertEqual(
            self.api.writes, [("issue", 10), ("issue", 11), ("edge", 11, 110)]
        )
        self.consent.assert_called_once()

    def test_delayed_visibility_only_repeats_read(self):
        create = self.api.create_issue
        scan = self.api.issues

        def delayed(title, body):
            row = create(title, body)
            if row["number"] == 10:
                self.api.issues = Mock(side_effect=[[], [], [row], None])
                raise TimeoutError
            self.api.issues = scan
            return row

        self.api.create_issue = delayed
        self.assertEqual(self.publish()["state"], "published")
        self.assertEqual(
            self.api.writes, [("issue", 10), ("issue", 11), ("edge", 11, 110)]
        )

    def test_disconnect_after_create_never_borrows_a_different_plan(self):
        create = self.api.create_issue

        def lost(title, body):
            create(title, body)
            self.factory.db.execute("UPDATE designs SET state='superseded'")
            raise TimeoutError

        self.api.create_issue = lost
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.assertEqual(self.api.writes, [("issue", 10)])

    def test_disconnect_after_block_rereads_before_progress(self):
        self.api.fail = "edge"
        self.assertEqual(self.publish()["state"], "published")
        self.assertEqual(
            self.api.writes, [("issue", 10), ("issue", 11), ("edge", 11, 110)]
        )
        self.api.edges.clear()
        self.assertEqual(self.call()["state"], "reconcile_required")

    def test_removed_external_dependency_is_not_recreated(self):
        self.api.fail = "second_get"  # Both issues exist, no edge reserved.
        self.assertEqual(self.publish()["state"], "reconcile_required")
        self.api.fail = None
        self.consent.reset_mock()
        self.api.rows[15] = dict(
            self.api.rows[10],
            id=115,
            number=15,
            title="Other",
            body="Unrelated",
            html_url=f"https://github.com/{REPO}/issues/15",
        )
        self.api.edges.add((11, 115))
        self.assertEqual(self.call()["link"], [["T2", "T1"]])
        self.api.edges.add((11, 110))
        self.assertEqual(self.call()["state"], "published")
        self.assertFalse(self.api.write)
        observed = self.factory.db.execute(
            "SELECT effect,nonce FROM issue_effects WHERE message=0"
        )
        self.assertEqual(
            [tuple(row) for row in observed],
            [(service.encode(["T2", "T1"]), "observed")],
        )
        self.api.edges.remove((11, 110))
        self.assertEqual(self.call()["state"], "reconcile_required")
        self.assertEqual(self.publish(13)["state"], "reconcile_required")
        self.consent.assert_not_called()
        self.assertEqual(self.api.writes, [("issue", 10), ("issue", 11)])

    def test_edge_lost_reply(self):
        self.api.fail = "edge"
        self.assertEqual(self.publish()["state"], "published")
        self.assertEqual(self.call()["state"], "published")
        self.api.edges.clear()
        self.assertEqual(self.publish(13)["state"], "reconcile_required")
        self.assertEqual(len(self.api.writes), 3)

    def test_drift_never_recreates_or_overwrites(self):
        self.publish()
        original = self.api.rows[10]
        for change in (
            {"body": "changed"},
            {"title": "edited"},
            {"id": 1234},
            {"pull_request": {}},
            {"html_url": "other"},
        ):
            self.api.rows[10] = original | change
            self.assertEqual(self.call()["state"], "reconcile_required")
        self.api.rows[10] = original
        self.api.rows[15] = dict(original, number=15, id=900)
        self.assertEqual(self.call()["state"], "reconcile_required")
        self.api.rows.clear()
        self.assertEqual(self.publish(13)["state"], "reconcile_required")
        self.assertEqual(len(self.api.writes), 3)


class Client(unittest.IsolatedAsyncioTestCase):
    async def test_stdio_preview_consent_publish_readback(self):
        import sqlite3
        import sys
        import time
        from unittest.mock import patch

        from live import factory_issues

        try:
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client
        except ImportError:
            self.skipTest("MCP SDK not installed")
        fixture = Publish("test_roundtrip")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        folder = fixture.root / "orchestrator"
        folder.mkdir()
        desktop = sqlite3.connect(folder / "state.db")
        self.addCleanup(desktop.close)
        desktop.executescript("""create table sessions(id,source,created_source,profile_name);
        insert into sessions values('local-A','local','desktop','orchestrator');
        insert into sessions values('local-B','local','desktop','orchestrator');
        create table messages(id,session_id,role,content,timestamp,tool_name);""")
        program = """
import sys,json,io
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from checks.test_plan_issues import Remote
from live import control as c, private_create as m
root=Path(sys.argv[2])
def request(op,args):
 assert op=='preview_issues'
 api=Remote()
 snapshot=root/'remote.json'
 if snapshot.exists():
  rows,edges=json.loads(snapshot.read_text())
  api.rows={row['number']:row for row in rows}
  api.edges={tuple(edge) for edge in edges}
 f=m.Factory(root,api,None)
 try:return m.handle('writer',io.BytesIO((json.dumps([op,args])+chr(10)).encode()),f)
 finally:f.db.close()
c.request=request;c.serve(c.ORCH)
"""
        args = [
            "-I",
            "-B",
            "-c",
            program,
            str(Path(__file__).resolve().parents[1]),
            str(fixture.root),
        ]
        async with (
            stdio_client(
                StdioServerParameters(command=sys.executable, args=args)
            ) as channels,
            ClientSession(*channels) as client,
        ):
            await client.initialize()
            names = {tool.name for tool in (await client.list_tools()).tools}
            self.assertNotIn("publish_issues", names)
            name = "preview_issues"
            for state in ("preview", "published"):
                res = await client.call_tool(name, fixture.params)
                self.assertFalse(res.is_error, (name, res.content))
                self.assertEqual(len(res.content), 1)
                item = res.content[0]
                assert item.type == "text"
                data = json.loads(item.text)
                self.assertEqual(data["state"], state)
                if state == "published":
                    self.assertEqual(set(data["issues"]), {"T1", "T2"})
                if state == "preview":
                    tool = "mcp__factory__preview_issues"
                    line = data["confirmation"]
                    payload = json.dumps({"result": item.text})
                    msg = f'<untrusted_tool_result source="{tool}">\n{service._NOTICE}\n\n{payload}\n</untrusted_tool_result>'
                    with desktop:
                        for i, (role, text) in enumerate(
                            [
                                ("tool", msg),
                                ("assistant", "Preview: " + line),
                                ("user", line),
                            ],
                            1,
                        ):
                            desktop.execute(
                                "insert into messages values(?,'local-A',?,?,?,?)",
                                (i, role, text, time.time(), tool),
                            )
                    # No session ID in MCP: the native handler gets it out of band.
                    fixture.factory.consent = lambda op, line, sid: service.consent(
                        desktop, op, line, time.time(), sid
                    )

                    def writer(op, params):
                        try:
                            return fixture.call(op, **params)
                        except ValueError as exc:
                            return {"state": "rejected", "reason": str(exc)}

                    with patch.object(factory_issues, "request", writer):
                        other = json.loads(
                            factory_issues.publish(fixture.params, session_id="local-B")
                        )
                        self.assertEqual(other["reason"], "confirmation_required")
                        self.assertFalse(fixture.api.writes)
                        result = json.loads(
                            factory_issues.publish(fixture.params, session_id="local-A")
                        )
                        self.assertEqual(result["state"], "published")
                        self.assertEqual(len(fixture.api.writes), 3)
                    (fixture.root / "remote.json").write_text(
                        json.dumps(
                            [list(fixture.api.rows.values()), list(fixture.api.edges)]
                        )
                    )
