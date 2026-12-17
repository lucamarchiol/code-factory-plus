"""Offline GitHub REST contract tests. Never load a key or open a socket."""

import base64
import hashlib
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from live import project_github as gh

REPO = "lucamarchiol/Example"
URL = "/repos/" + REPO
ACCOUNT = {"login": "lucamarchiol", "id": 41}
BASE = "1" * 40


ROOT = "2" * 40
SAVED = "3" * 40
SUBTREE = "4" * 40
DOCS = "5" * 40
REV = "c" * 64
MERGED = "6" * 40
HEAD = "7" * 40
BRANCH = "cf-docs/" + DOCS
DOCUMENTS = {"SPEC.md": "# Documentazione\n", "docs/guide.md": "Guida è\r\n"}
DESIGN = {
    "repository": REPO,
    "new_repository": False,
    "repository_id": 22,
    "private": False,
    "title": "Example",
    "summary": "Summary",
    "documents": DOCUMENTS,
    "branch": "main",
    "base": BASE,
}
RECEIPT = {
    "repository": REPO,
    "repository_id": 22,
    "private": False,
    "branch": "main",
    "commit": DOCS,
    "pr": 7,
}


def entry(path, oid, mode="100644", kind="blob"):
    return {"path": path, "sha": oid, "mode": mode, "type": kind}


def commit(oid, tree, *parents):
    return {"sha": oid, "tree": {"sha": tree}, "parents": [{"sha": p} for p in parents]}


NEW = dict(
    DESIGN, new_repository=True, repository_id=0, branch="", base="", private=True
)


class GitHub(unittest.TestCase):
    def setUp(self):
        self.repo = {
            "full_name": REPO,
            "id": 22,
            "private": False,
            "owner": ACCOUNT,
            "default_branch": "main",
            "description": "Progetto",
        }
        self.install = {
            "id": 19,
            "app_id": 27,
            "account": ACCOUNT,
            "suspended_at": None,
            "repository_selection": "all",
            "permissions": {"repository_creation": "write"},
        }
        self.refs = {"main": BASE}
        self.requests = []
        self.routes = {}
        self.grants = []
        self.enterContext(
            patch.dict(os.environ, CF_APP_ID="27", CF_INSTALLATION_ID="19")
        )
        self.enterContext(patch.object(gh, "_sign", return_value="signed"))
        self.enterContext(patch.object(gh, "_request", side_effect=self.request))

    def request(self, token, method, path, body=None, status=200):
        self.requests.append((method, path, body))
        if (method, path) in self.routes:
            reply = self.routes[method, path]
            return reply(body) if callable(reply) else reply
        if path.startswith("/app/"):
            self.assertEqual(token, "signed")
            if path == "/app/installations/19" and method == "GET":
                return self.install
            self.assertEqual(
                (method, path, status),
                ("POST", "/app/installations/19/access_tokens", 201),
            )
            self.grants.append(body)
            return {
                "token": "scoped",
                "permissions": {"metadata": "read", **body["permissions"]},
                "repositories": [self.repo],
            }
        self.assertEqual(token, "scoped")
        if (method, path, status) == ("DELETE", "/installation/token", 204):
            return None
        if method == "GET" and path == URL:
            return self.repo
        if method == "GET" and path.startswith(URL + "/git/ref/heads/"):
            branch = path.split("/heads/")[1]
            return {
                "ref": "refs/heads/" + branch,
                "object": {"type": "commit", "sha": self.refs[branch]},
            }
        self.fail((method, path, status))

    def test_scoped_inspection(self):
        result = gh.inspect_project(REPO, commit=BASE)
        self.assertEqual(
            self.grants,
            [{"repositories": ["Example"], "permissions": {"contents": "read"}}],
        )
        self.assertEqual(self.requests[-1], ("DELETE", "/installation/token", None))
        self.assertEqual(
            (
                result["repository"],
                result["repository_id"],
                result["branch"],
                result["commit"],
                result["private"],
            ),
            (REPO, 22, "main", BASE, False),
        )
        self.assertEqual(result["summary"]["description"], "Progetto")
        self.assertTrue(result["complete"])

    def tree(self, oid, *entries):
        self.routes["GET", URL + "/git/trees/" + oid] = {
            "sha": oid,
            "truncated": False,
            "tree": list(entries),
        }

    def file(self, path, text):
        raw = text.encode()
        oid = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
        self.routes["GET", URL + "/git/blobs/" + oid] = {
            "sha": oid,
            "encoding": "base64",
            "size": len(raw),
            "content": base64.encodebytes(raw).decode(),
        }
        return entry(path, oid)

    def test_scoped_tree_and_file_pages(self):
        self.routes["GET", URL + "/git/commits/" + BASE] = commit(BASE, ROOT)
        subtree = "4" * 40
        self.tree(ROOT, entry("docs", subtree, "040000", "tree"))
        self.tree(
            subtree,
            self.file("design.md", "è" * 16000 + "fine"),
            entry(".env.dev", BASE),
        )
        tree = gh.inspect_project(REPO, path="docs", view="tree")
        self.assertEqual([x["path"] for x in tree["tree"]], ["docs/design.md"])
        self.assertFalse(tree["complete"])
        first = gh.inspect_project(REPO, path="docs/design.md", view="file")
        last = gh.inspect_project(
            REPO, path="docs/design.md", view="file", page=first["next_page"]
        )
        self.assertEqual(first["file"] + last["file"], "è" * 16000 + "fine")
        self.assertTrue(last["complete"])
        self.assertIsNone(last["next_page"])

    def test_no_sensitive_or_binary_files(self):
        self.routes["GET", URL + "/git/commits/" + BASE] = commit(BASE, ROOT)
        self.tree(
            ROOT,
            self.file(".env", "never"),
            self.file("key.pem", "never"),
            self.file("data.txt", "password = 'never'"),
            self.file("binary", "x\x00y"),
            entry("link", ROOT, "120000"),
        )
        for path in [".env", "key.pem", "../a", "link", "data.txt", "binary"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                gh.inspect_project(REPO, path=path, view="file")
        self.assertEqual(sum("/git/blobs/" in p for _, p, _ in self.requests), 2)

    def test_lists_are_filtered_and_sanitized(self):
        item = {
            "number": 4,
            "title": "Important\u202e",
            "body": "ghp_" + "Z" * 36,
            "state": "open",
        }
        self.routes["GET", URL + "/issues?state=open&per_page=20&page=1"] = (
            [item, dict(item, pull_request={})],
            True,
        )
        self.routes["GET", URL + "/pulls?state=open&per_page=20&page=2"] = (
            [item],
            False,
        )
        issues = gh.inspect_project(REPO, view="issues")
        self.assertEqual(len(issues["issues"]), 1)
        self.assertEqual(issues["next_page"], 2)
        self.assertFalse(issues["complete"])
        pulls = gh.inspect_project(REPO, view="pulls", page=2)
        self.assertEqual(pulls["pulls"][0]["title"], "Important")
        self.assertNotIn("ghp_", str(pulls))
        self.assertEqual(
            self.grants[-1]["permissions"],
            {"contents": "read", "pull_requests": "read"},
        )
        self.assertEqual(
            self.grants[0]["permissions"], {"contents": "read", "issues": "read"}
        )

    def objects(self):
        self.routes["GET", URL + "/git/commits/" + BASE] = commit(BASE, ROOT)
        self.routes["GET", URL + "/git/commits/" + DOCS] = commit(DOCS, SAVED, BASE)
        self.tree(ROOT, entry("src.py", BASE))
        self.tree(
            SAVED,
            entry("src.py", BASE),
            self.file("SPEC.md", DOCUMENTS["SPEC.md"]),
            entry("docs", SUBTREE, "040000", "tree"),
        )
        self.tree(SUBTREE, self.file("guide.md", DOCUMENTS["docs/guide.md"]))
        self.routes["POST", URL + "/git/trees"] = {"sha": SAVED}
        self.routes["POST", URL + "/git/commits"] = {"sha": DOCS}

        def make_ref(body):
            self.assertEqual(body, {"ref": "refs/heads/" + BRANCH, "sha": DOCS})
            self.refs[BRANCH] = DOCS
            return {"ref": body["ref"], "object": {"sha": DOCS, "type": "commit"}}

        self.routes["POST", URL + "/git/refs"] = make_ref

        def create_pull(payload):
            self.pr["body"] = payload["body"]
            return {"number": 7}

        self.routes["POST", URL + "/pulls"] = create_pull
        self.pr = {
            "number": 7,
            "state": "open",
            "merged": False,
            "base": {"repo": self.repo, "ref": "main", "sha": BASE},
            "head": {"repo": self.repo, "ref": BRANCH, "sha": DOCS},
        }
        self.routes["GET", URL + "/pulls/7"] = self.pr

    def writes(self):
        return [
            (m, path[len(URL) :], body)
            for m, path, body in self.requests
            if path.startswith(URL) and m != "GET"
        ]

    def test_document_to_plan(self):
        import tempfile
        from contextlib import closing
        from pathlib import Path

        from live.private_create import Factory

        self.objects()
        with (
            tempfile.TemporaryDirectory() as d,
            closing(Factory(Path(d).resolve(), gh, lambda *a: 42).db) as db,
        ):
            # Reopen the protected broker state across the approval/plan boundary.
            f = Factory(Path(d).resolve(), gh, lambda *a: 42)
            self.addCleanup(f.db.close)
            args = {
                k: v for k, v in DESIGN.items() if k not in ("private", "repository_id")
            }
            rev = f.save_design(**args)["revision"]
            self.assertEqual(f.publish_design(REPO, rev)["publication"], RECEIPT)
            with self.assertRaises(ValueError):
                f.approve_design(REPO, rev)
            self.merged()
            self.assertTrue(f.approve_design(REPO, rev, True)["approved_for_plan"])
            self.assertEqual(
                db.execute("select approved_commit from designs").fetchone()[0], HEAD
            )
            old = self.writes()
            breakdown = {
                "scope": "Extend existing project",
                "contracts": {},
                "changes": [
                    {"id": "USR-04", "state": "modify", "reason": "30 to 120 minutes"},
                    {"id": "NOT-01", "state": "add", "reason": "not implemented"},
                    {"id": "CSV", "state": "in_progress", "reason": "human PR"},
                ],
                "evidence": ["SPEC.md", "docs/guide.md"],
                "cut_review": "independent, 0 rework",
            }
            tasks = [
                {
                    "id": k,
                    "title": label,
                    "delivers": label,
                    "requirements": [k],
                    "depends_on": [],
                    "contracts": [],
                    "acceptance": [proof],
                    "context": ["SPEC.md"],
                    "verification": "check " + proof,
                }
                for k, label, proof in [
                    ("USR-04", "timeout", "120 minutes"),
                    ("NOT-01", "notify", "one email"),
                ]
            ]
            plan = f.plan_tasks(REPO, rev, HEAD, breakdown, tasks)
            self.assertEqual(f.read_plan(REPO, rev, plan["plan_id"]), plan)
            self.assertEqual(plan["state"], "planned")
            self.assertFalse(plan["started"])

            tip = "8" * 40
            self.refs["main"] = tip
            self.routes["GET", URL + f"/compare/{MERGED}...{tip}?per_page=1"] = (
                self.comparison
            )
            self.routes["GET", URL + "/git/commits/" + tip] = commit(tip, SAVED, HEAD)
            with self.assertRaises(ValueError):
                f.plan_tasks(REPO, rev, HEAD, breakdown, tasks)
            offer = f.approve_design(REPO, rev)
            self.assertIn(tip, offer["confirmation"])
            with self.assertRaises(ValueError):
                f.plan_tasks(REPO, rev, tip, breakdown, tasks)
            reopened = Factory(Path(d).resolve(), gh, lambda *a: 53)
            self.addCleanup(reopened.db.close)
            reopened.approve_design(REPO, rev, True)
            with self.assertRaises(ValueError):
                reopened.plan_tasks(REPO, rev, HEAD, breakdown, tasks)
            updated = reopened.plan_tasks(REPO, rev, tip, breakdown, tasks)
            self.assertNotEqual(updated["plan_id"], plan["plan_id"])
            self.assertEqual(reopened.read_plan(REPO, rev, plan["plan_id"]), plan)
            self.assertEqual(self.writes(), old)
            self.assertIn(DESIGN["summary"], old[-1][2]["body"])

    def test_reject_outgoing_secrets_before_any_request(self):
        self.objects()
        for design in (DESIGN, NEW):
            for change in (
                {"summary": "Basic dXNlcjpwYXNz"},
                {"summary": "Basic authorization: " + "x" * 32},
                {"summary": "Basic " + base64.b64encode(b"j:kjjkjjk").decode()},
                {"summary": "Bea\u200brer " + "x" * 32},
                {"documents": {"SPEC.md": "https://user:example@host.invalid"}},
                {"documents": {"SPEC.md": "sk-" + "x" * 32}},
            ):
                with self.subTest(
                    new=design["new_repository"], field=next(iter(change))
                ):
                    with self.assertRaises(ValueError):
                        gh.publish(design | change, REV)
                    self.assertEqual(self.requests, [])

    def test_existing_pr_only(self):
        self.objects()
        self.assertEqual(gh.publish(DESIGN, REV), RECEIPT)
        self.assertEqual(
            self.grants,
            [
                {
                    "repository_ids": [22],
                    "permissions": {"contents": "write", "pull_requests": "write"},
                }
            ],
        )
        writes = self.writes()
        self.assertEqual(
            [(m, p) for m, p, _ in writes],
            [
                ("POST", p)
                for p in ("/git/trees", "/git/commits", "/git/refs", "/pulls")
            ],
        )
        self.assertEqual(
            writes[0][2],
            {
                "base_tree": ROOT,
                "tree": [
                    {"path": p, "content": t, "mode": "100644", "type": "blob"}
                    for p, t in DOCUMENTS.items()
                ],
            },
        )
        self.assertEqual(writes[1][2]["parents"], [BASE])
        self.assertEqual(writes[1][2]["tree"], SAVED)
        self.assertEqual(writes[-1][2]["head"], BRANCH)
        self.assertEqual(writes[-1][2]["base"], "main")
        self.assertIn(("GET", URL + "/pulls/7", None), self.requests)
        self.assertEqual(self.refs["main"], BASE)

    def test_refuse_drift_and_unsafe_ancestors_before_write(self):
        self.objects()
        for change in (
            {"repository_id": 23},
            {"private": True},
            {"base": DOCS},
            {"private": 0},
            {"documents": {"../test.md": "x"}},
            {"documents": {"run.py": "x"}},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                gh.publish(dict(DESIGN, **change), REV)
        for unsafe in (
            entry("docs", BASE, "120000"),
            entry("docs", BASE, "160000", "commit"),
            entry("SPEC.md", BASE, "120000"),
            entry("Docs", BASE, "040000", "tree"),
        ):
            self.tree(ROOT, unsafe)
            with self.subTest(unsafe=unsafe), self.assertRaises(ValueError):
                gh.publish(DESIGN, REV)
        self.assertEqual(self.writes(), [])

    def test_extra_change_stops_before_ref(self):
        self.objects()
        self.routes["GET", URL + "/git/trees/" + SAVED]["tree"][0]["sha"] = ROOT
        with self.assertRaises(ValueError):
            gh.publish(DESIGN, REV)
        self.assertNotIn(BRANCH, self.refs)

    def test_wrong_pr_head_not_verified(self):
        self.objects()
        self.pr["head"]["sha"] = BASE
        with self.assertRaises(ValueError):
            gh.publish(DESIGN, REV)
        self.assertIn(("GET", URL + "/pulls/7", None), self.requests)

    def test_create_private_nonforce(self):
        self.objects()
        self.repo["private"] = True
        self.routes["POST", "/user/repos"] = self.repo

        def update(body):
            self.assertEqual(body, {"sha": DOCS, "force": False})
            self.refs["main"] = DOCS
            return {"ref": "refs/heads/main", "object": {"type": "commit", "sha": DOCS}}

        self.routes["PATCH", URL + "/git/refs/heads/main"] = update
        self.assertEqual(gh.publish(NEW, REV), dict(RECEIPT, private=True, pr=0))
        self.assertEqual(
            self.grants,
            [
                {"permissions": {"repository_creation": "write"}},
                {"permissions": {"contents": "write"}, "repository_ids": [22]},
            ],
        )
        self.assertIn(
            (
                "POST",
                "/user/repos",
                {
                    "name": "Example",
                    "private": True,
                    "auto_init": True,
                    "has_wiki": False,
                    "has_projects": False,
                },
            ),
            self.requests,
        )
        self.assertEqual(
            [p for m, p, b in self.writes()],
            ["/git/trees", "/git/commits", "/git/refs/heads/main"],
        )
        self.assertEqual(self.requests[-2][:2], ("GET", URL + "/git/ref/heads/main"))

    def test_creation_requires_private_and_rechecks_init_ref(self):
        self.objects()
        self.routes["POST", "/user/repos"] = self.repo
        with self.assertRaises(ValueError):
            gh.publish(NEW, REV)
        self.assertFalse(self.writes())
        self.repo["private"] = True
        self.routes["PATCH", URL + "/git/refs/heads/main"] = {}
        with self.assertRaises(ValueError):
            gh.publish(NEW, REV)
        self.assertEqual(self.refs["main"], BASE)
        self.assertEqual(self.writes()[-1][0], "PATCH")

    def merged(self):
        self.objects()
        self.refs["main"] = HEAD
        self.pr.update(
            merged=True,
            state="closed",
            merged_at="2026-10-12T12:00:00Z",
            merge_commit_sha=MERGED,
        )
        self.comparison = {
            "status": "ahead",
            "merge_base_commit": {"sha": MERGED},
            "base_commit": {"sha": MERGED},
            "behind_by": 0,
        }
        self.routes["GET", URL + f"/compare/{MERGED}...{HEAD}?per_page=1"] = (
            self.comparison
        )
        self.routes["GET", URL + "/git/commits/" + HEAD] = commit(HEAD, SAVED, MERGED)

    def test_squash_merge_with_newer_head(self):
        self.merged()
        self.assertEqual(gh.integrated(RECEIPT, DOCUMENTS), HEAD)
        self.assertEqual(
            self.grants,
            [
                {
                    "repository_ids": [22],
                    "permissions": {"contents": "read", "pull_requests": "read"},
                }
            ],
        )
        self.assertFalse(self.writes())

    def test_integrated_initial_private_commit(self):
        self.objects()
        self.repo["private"] = True
        self.refs["main"] = DOCS
        self.assertEqual(
            gh.integrated(dict(RECEIPT, private=True, pr=0), DOCUMENTS), DOCS
        )
        self.assertEqual(self.grants[0]["permissions"], {"contents": "read"})

    def test_integration_rejects_drift_missing_or_rewritten_history(self):
        self.merged()
        for item, field, other in [
            (self.pr, "merged", False),
            (self.pr["head"], "sha", HEAD),
            (self.pr["base"], "ref", "other"),
            (self.repo, "private", True),
            (self.repo, "id", 23),
            (self.comparison, "status", "diverged"),
            (self.comparison, "merge_base_commit", {"sha": BASE}),
        ]:
            with (
                self.subTest(field=field),
                patch.dict(item, {field: other}),
                self.assertRaises(ValueError),
            ):
                gh.integrated(RECEIPT, DOCUMENTS)
        for docs in ({}, {"docs/guide.md": "Guida è\n"}, {"missing.md": "none"}):
            with self.assertRaises(ValueError):
                gh.integrated(RECEIPT, docs)
        self.tree(SUBTREE, entry("guide.md", BASE, "120000"))
        with self.assertRaises(ValueError):
            gh.integrated(RECEIPT, DOCUMENTS)

    def test_owner_scope_and_revocation(self):
        for name in [
            "Other/Example",
            "Lucamarchiol/Example",
            REPO + "/other",
            REPO + "?ref=main",
        ]:
            with self.assertRaises(ValueError):
                gh.inspect_project(name)
        self.assertEqual(self.requests, [])
        for mismatch in [
            {"account": {"login": "other", "id": 41}},
            {"suspended_at": "today"},
            {"app_id": 28},
            {"id": 20},
        ]:
            with patch.dict(self.install, mismatch), self.assertRaises(ValueError):
                gh.inspect_project(REPO)
        self.assertEqual(self.grants, [])
        for scope, permissions in [
            ([self.repo, self.repo], {"contents": "read"}),
            ([self.repo], {"contents": "write"}),
            ([dict(self.repo, full_name=REPO.lower())], {"contents": "read"}),
        ]:
            self.routes["POST", "/app/installations/19/access_tokens"] = {
                "token": "scoped",
                "permissions": permissions,
                "repositories": scope,
            }
            with self.assertRaises(ValueError):
                gh.inspect_project(REPO)
            self.assertEqual(self.requests[-1][:2], ("DELETE", "/installation/token"))
        self.assertFalse(any(p == URL for _, p, _ in self.requests))

    def test_ref_drift_at_readback(self):
        with self.assertRaises(ValueError):
            gh.inspect_project(REPO, commit=DOCS)
        tips = iter([BASE, HEAD])
        self.routes["GET", URL + "/git/ref/heads/main"] = lambda _: {
            "ref": "refs/heads/main",
            "object": {"type": "commit", "sha": next(tips)},
        }
        with self.assertRaises(ValueError):
            gh.inspect_project(REPO, commit=BASE)
        self.assertEqual(next(tips, None), None)

    def test_no_commit_for_wrong_blob_or_incomplete_trees(self):
        self.objects()
        for (m, path), response in self.routes.items():
            if "/git/blobs/" in path:
                response["content"] = base64.b64encode(b"X" * response["size"]).decode()
        with self.assertRaises(ValueError):
            gh.publish(DESIGN, REV)
        self.assertEqual([p for m, p, b in self.writes()], ["/git/trees"])
        self.routes["GET", URL + "/git/trees/" + ROOT]["truncated"] = True
        with self.assertRaises(ValueError):
            gh.inspect_project(REPO, view="tree")

    def test_reject_equivalent_name_and_malformed_inputs(self):
        for name in ["lucamarchiol/.foo", "lucamarchiol/-foo"]:
            with self.assertRaises(ValueError):
                gh.inspect_project(name)
        for field in [
            {"path": ".npmrc", "view": "file"},
            {"page": True},
            {"view": "unknown"},
            {"branch": "../refs"},
            {"branch": "ghp_" + "a" * 36},
        ]:
            with self.assertRaises(ValueError):
                gh.inspect_project(REPO, **field)
        self.assertEqual(self.requests, [])

    def test_no_initial_commit_on_advanced_new_repo(self):
        self.objects()
        self.repo["private"] = True
        self.routes["POST", "/user/repos"] = self.repo
        self.routes["GET", URL + "/git/commits/" + BASE] = commit(BASE, ROOT, HEAD)
        with self.assertRaises(ValueError):
            gh.publish(NEW, REV)
        self.assertEqual(self.writes(), [])

    def test_scope_readback_if_grant_has_no_repositories(self):
        self.routes["POST", "/app/installations/19/access_tokens"] = {
            "token": "scoped",
            "permissions": {"contents": "read"},
        }
        scope = {"total_count": 1, "repositories": [self.repo]}
        self.routes["GET", "/installation/repositories?per_page=2"] = scope
        self.assertEqual(gh.inspect_project(REPO)["repository_id"], 22)
        scope["total_count"] = 2
        with self.assertRaises(ValueError):
            gh.inspect_project(REPO)
        self.assertEqual(self.requests[-1][:2], ("DELETE", "/installation/token"))

    def test_nested_and_sensitive_paths(self):
        self.routes["GET", URL + "/git/commits/" + BASE] = commit(BASE, ROOT)
        self.tree(
            ROOT,
            self.file("tokens.json", "should not appear"),
            self.file("auth.txt", "Basic dXNlcjpwYXNz"),
        )
        for path in ["tokens.json", "auth.txt"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                gh.inspect_project(REPO, path=path, view="file")


class Transport(unittest.TestCase):
    def test_unavailable_repository_not_permission_to_create(self):
        import json

        install = {"id": 19, "app_id": 27, "account": ACCOUNT, "suspended_at": None}
        with (
            patch.dict(os.environ, CF_APP_ID="27", CF_INSTALLATION_ID="19"),
            patch.object(gh, "_sign", return_value="signed"),
            patch.object(gh, "HTTPSConnection") as connect,
        ):
            conn = connect.return_value
            for code in (404, 422):
                conn.reset_mock()
                conn.getresponse.side_effect = [
                    SimpleNamespace(
                        status=200, read=lambda _: json.dumps(install).encode()
                    ),
                    SimpleNamespace(status=code),
                ]
                with self.assertRaisesRegex(ValueError, "^repository_unavailable$"):
                    gh.inspect_project(REPO)
                self.assertEqual(
                    [x.args[1] for x in conn.request.call_args_list],
                    ["/app/installations/19", "/app/installations/19/access_tokens"],
                )
            conn.getresponse.side_effect = [SimpleNamespace(status=404)]
            with self.assertRaisesRegex(ValueError, "^GitHub verification failed$"):
                gh.inspect_project(REPO)
            conn.getresponse.side_effect = [SimpleNamespace(status=404)]
            with self.assertRaisesRegex(ValueError, "^repository_unavailable$"):
                gh._request("placeholder", "GET", URL)
            conn.getresponse.side_effect = [SimpleNamespace(status=404)]
            with self.assertRaisesRegex(ValueError, "^GitHub verification failed$"):
                gh._request("placeholder", "GET", URL + "/git/ref/heads/main")

    def test_credential_confined_to_systemd(self):
        with (
            patch.dict(os.environ, CREDENTIALS_DIRECTORY="/other/service"),
            patch.object(gh.Path, "read_bytes") as read,
            patch.dict(sys.modules, jwt=SimpleNamespace()),
        ):
            with self.assertRaises(ValueError):
                gh._sign(27)
            read.assert_not_called()

    def test_fixed_origin_pagination_and_no_redirects(self):
        with patch.object(gh, "HTTPSConnection") as connect:
            conn = connect.return_value
            response = conn.getresponse.return_value
            response.status = 200
            response.getheader.return_value = '<https://invalid.invalid/>; rel="next"'
            response.read.return_value = b"[]"
            self.assertEqual(gh._request("placeholder", "GET", URL), ([], True))
            connect.assert_called_once_with("api.github.com", timeout=12)
            headers = conn.request.call_args.args[3]
            self.assertEqual(headers["X-GitHub-Api-Version"], "2022-11-28")
            self.assertEqual(headers["Authorization"], "Bearer placeholder")
            response.status = 301
            with self.assertRaises(ValueError):
                gh._request("placeholder", "GET", URL)
            self.assertEqual(conn.request.call_count, 2)
            self.assertEqual(conn.close.call_count, 2)
