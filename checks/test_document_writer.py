"""Offline wire-contract tests; all Git objects are local synthetic fixture data."""

import base64
import copy
import hashlib
import subprocess
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from typing import Any
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from live.document_writer import Approved, Attempt, Stopped, apply


class Wire:
    repo = "lucamarchiol/Fixture"
    rid = 42
    old = b"prima\n"
    docs = (
        ("SPEC.md", b"nuova\r\n"),
        ("docs/GLOSSARY.md", "città".encode()),
        ("docs/SAME.md", b"identico"),
    )

    def __init__(self, path):
        def git(*args, raw=None):
            return subprocess.check_output(["git", *args], cwd=path, input=raw)

        git("init", "-q", "--template=", "--object-format=sha1")
        self.blobs, self.trees = {}, {}

        def snapshot(files):
            for name, data in files:
                f = path / name
                f.parent.mkdir(exist_ok=True, parents=True)
                f.write_bytes(data)
                oid = git("hash-object", "-w", "--stdin", raw=data).decode().strip()
                self.blobs[oid] = data
                git("update-index", "--add", "--cacheinfo", "100644", oid, name)
            tree = git("write-tree").decode().strip()
            rows = []
            for line in git("ls-tree", "-r", "-t", tree).decode().splitlines():
                meta, name = line.split("\t")
                mode, kind, oid = meta.split()
                rows.append({"mode": mode, "type": kind, "sha": oid, "path": name})
            self.trees[tree] = rows
            return tree

        self.t0 = snapshot(
            [("SPEC.md", self.old), self.docs[2], ("other.txt", b"untouched")]
        )
        self.t1 = snapshot(self.docs)
        self.base, self.commit = "1" * 40, "2" * 40
        self.identity = {
            "id": self.rid,
            "full_name": self.repo,
            "owner": {"login": "lucamarchiol"},
            "private": True,
            "visibility": "private",
        }
        self.head = None
        self.pr: Any = None
        self.posts, self.gets = [], []
        self.issues, self.others = [], []
        self.fail = None
        self.bad_files = False

        def oid(raw):
            return next(k for k, v in self.blobs.items() if v == raw)

        fields = ["cf-docs-v1", "42", self.repo, "dev", self.base, self.t0, self.t1]
        for (name, data), action, before in zip(
            self.docs, ("M", "A", "="), (oid(self.old), "-", oid(self.docs[2][1]))
        ):
            fields += [
                name,
                action,
                "100644",
                before,
                oid(data),
                str(len(data)),
                hashlib.sha256(data).hexdigest(),
            ]
        key = hashlib.sha256(("\0".join(fields) + "\0").encode()).hexdigest()
        self.branch = "docs/proposta-" + key
        self.approved = Approved(
            self.repo,
            self.rid,
            "dev",
            self.base,
            self.t0,
            self.t1,
            key,
            self.docs,
            "Documenti",
            "Solo documentazione.",
            (),
            hashlib.sha256(b"[]").hexdigest(),
        )

    def ref(self, name, oid):
        return {"ref": "refs/heads/" + name, "object": {"type": "commit", "sha": oid}}

    def __call__(self, method, path, body: Any = None, status=200):
        if path == "/graphql":
            assert method == "POST" and self.head == self.base
            self.posts.append("commit")
            v = body["variables"]["i"]
            assert v["expectedHeadOid"] == self.base and v["branch"] == {
                "repositoryNameWithOwner": self.repo,
                "branchName": self.branch,
            }
            assert v["message"] == {"headline": self.approved.title}
            assert list(v["fileChanges"]) == ["additions"]
            assert [
                (r["path"], base64.b64decode(r["contents"], validate=True))
                for r in v["fileChanges"]["additions"]
            ] == list(self.docs[:2])
            self.head = self.commit
            if self.fail == "graphql":
                return {"errors": [{"message": "fixture"}]}
            return {
                "data": {
                    "createCommitOnBranch": {
                        "commit": {"oid": self.commit, "tree": {"oid": self.t1}}
                    }
                }
            }
        prefix = "/repos/" + self.repo
        assert path == prefix or path.startswith(prefix + "/")
        url = urlsplit(path[len(prefix) :])
        p = url.path
        if method == "POST":
            assert status == 201
            if p == "/git/refs":
                assert self.head is None and body == {
                    "ref": "refs/heads/" + self.branch,
                    "sha": self.base,
                }
                self.posts.append("branch")
                self.head = self.base
                if self.fail == "unknown":
                    raise TimeoutError("private transport diagnostic")
                return self.ref(self.branch, self.base)
            assert (
                p == "/pulls"
                and self.pr is None
                and body
                == {
                    "base": "dev",
                    "head": self.branch,
                    "title": self.approved.title,
                    "body": self.approved.body,
                    "maintainer_can_modify": False,
                }
            )
            self.posts.append("pr")
            self.pr = {
                "number": 7,
                "state": "open",
                "merged": False,
                "title": body["title"],
                "body": body["body"],
                "commits": 1,
                "changed_files": 2,
                "html_url": "https://github.com/" + self.repo + "/pull/7",
                "head": {"repo": self.identity, "ref": self.branch, "sha": self.head},
                "base": {"repo": self.identity, "ref": "dev", "sha": self.base},
            }
            if self.fail == "pr":
                raise TimeoutError()
            return {"number": 7}
        assert method == "GET"
        self.gets.append(p)
        if p == "":
            return self.identity
        if p == "/git/ref/heads/dev":
            return self.ref("dev", self.base)
        if p == "/git/ref/heads/" + self.branch:
            return self.ref(self.branch, self.head)
        if p.startswith("/git/matching-refs/"):
            return ([self.ref(self.branch, self.head)] if self.head else [], False)
        if p.startswith("/git/commits/"):
            h = p.split("/")[-1]
            assert h in (self.base, self.commit)
            return {
                "sha": h,
                "tree": {"sha": self.t0 if h == self.base else self.t1},
                "parents": [] if h == self.base else [{"sha": self.base}],
                "message": self.approved.title,
            }
        if p.startswith("/git/trees/"):
            h = p.split("/")[-1]
            assert url.query == "recursive=1"
            return {"sha": h, "truncated": False, "tree": self.trees[h]}
        if p.startswith("/git/blobs/"):
            h = p.split("/")[-1]
            raw = self.blobs[h]
            return {
                "sha": h,
                "size": len(raw),
                "encoding": "base64",
                "content": base64.b64encode(raw).decode(),
            }
        if p in ("/issues", "/pulls"):
            q = parse_qs(url.query)
            assert q["state"] == ["all"]
            if (
                self.fail == "after-branch"
                and self.head == self.base
                or self.fail == "after-commit"
                and self.head == self.commit
            ):
                raise TimeoutError()
            return (
                self.issues
                if p == "/issues"
                else self.others + ([self.pr] if self.pr else [])
            ), False
        if p == "/pulls/7":
            return self.pr
        if p == "/pulls/7/files":
            rows = [
                {
                    "filename": n,
                    "status": s,
                    "sha": next(k for k, v in self.blobs.items() if v == b),
                }
                for (n, b), s in zip(self.docs, ("modified", "added"))
            ]
            return rows[:1] if self.bad_files else rows, False
        raise AssertionError("unexpected request: " + p)


class WriterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.api = Wire(Path(tmp.name))
        self.p = self.api.approved
        self.attempt = Attempt()
        guard = patch(
            "socket.socket.connect", side_effect=AssertionError("network forbidden")
        )
        guard.start()
        self.addCleanup(guard.stop)

    def run_writer(self, **kw):
        return apply(replace(self.p, **kw), self.api, self.attempt)

    def test_exact_bytes_atomic_commit_and_read_only_reentry(self):
        first = self.run_writer()
        self.assertEqual(first["number"], 7)
        self.assertEqual(first, self.run_writer())
        self.assertEqual(self.api.posts, ["branch", "commit", "pr"])
        self.assertEqual(
            set(first), {"repository_id", "branch", "commit", "number", "url"}
        )

    def test_uncertain_pr_response_is_read_back(self):
        self.api.fail = "pr"
        with self.assertRaises(Stopped):
            self.run_writer()
        self.assertEqual(self.run_writer()["number"], 7)
        self.assertEqual(self.api.posts.count("pr"), 1)

    def test_resume_from_attributed_branch(self):
        self.api.fail = "after-branch"
        with self.assertRaises(Stopped):
            self.run_writer()
        self.api.fail = None
        self.assertEqual(self.run_writer()["number"], 7)
        self.assertEqual(self.api.posts, ["branch", "commit", "pr"])

    def test_unattributed_branch_not_reused_even_after_timeout(self):
        self.api.fail = "unknown"
        for _ in range(2):
            with self.assertRaises(Stopped) as caught:
                self.run_writer()
            self.assertNotIn("private transport", str(caught.exception))
        self.assertEqual(self.api.posts, ["branch"])

    def test_acknowledged_commit_only_needs_pr(self):
        self.api.fail = "after-commit"
        with self.assertRaises(Stopped):
            self.run_writer()
        self.assertEqual(self.api.posts, ["branch", "commit"])
        self.api.fail = None
        self.assertEqual(self.run_writer()["number"], 7)
        self.assertEqual(self.api.posts, ["branch", "commit", "pr"])

    def test_graphql_errors_without_attribution_never_replay(self):
        self.api.fail = "graphql"
        for _ in range(2):
            with self.assertRaises(Stopped):
                self.run_writer()
        self.assertEqual(self.api.posts, ["branch", "commit"])

    def test_concurrent_issue_and_incomplete_tree_stop_before_writing(self):
        self.api.issues = [
            {
                "number": 9,
                "state": "open",
                "updated_at": "changed",
                "title": "drift",
                "body": None,
            }
        ]
        with self.assertRaisesRegex(Stopped, "concurrent work"):
            self.run_writer()
        self.api.issues = []
        self.api.trees[self.p.t0] = [
            row for row in self.api.trees[self.p.t0] if row["path"] != "other.txt"
        ]
        with self.assertRaisesRegex(Stopped, "incomplete tree"):
            self.run_writer()
        self.assertFalse(self.api.posts)

    def test_unchanged_document_verified_without_any_write(self):
        name, raw = self.p.documents[2]
        blob = next(k for k, v in self.api.blobs.items() if v == raw)
        fields = [
            "cf-docs-v1",
            "42",
            self.p.repository,
            "dev",
            self.p.base,
            self.p.t0,
            self.p.t0,
            name,
            "=",
            "100644",
            blob,
            blob,
            str(len(raw)),
            hashlib.sha256(raw).hexdigest(),
        ]
        key = hashlib.sha256(("\0".join(fields) + "\0").encode()).hexdigest()
        receipt = self.run_writer(documents=((name, raw),), t1=self.p.t0, key=key)
        self.assertTrue(receipt["unchanged"])
        self.assertFalse(self.api.posts)

    def test_in_flight_attempt_does_not_read_or_write(self):
        with self.attempt.lock, self.assertRaisesRegex(Stopped, "in flight"):
            self.run_writer()
        self.assertFalse(self.api.posts or self.api.gets)

    def test_denied_second_issue_page_is_not_an_empty_inventory(self):
        pages = []

        def transport(method, path, *args):
            if "/issues?" in path:
                page = parse_qs(urlsplit(path).query)["page"]
                pages.extend(page)
                if page == ["1"]:
                    return [
                        {
                            "number": n,
                            "state": "open",
                            "updated_at": "unchanged",
                            "title": "Fixture",
                            "body": None,
                        }
                        for n in range(1, 101)
                    ], True
                raise PermissionError("synthetic denial")
            return self.api(method, path, *args)

        with self.assertRaises(Stopped):
            apply(self.p, transport, self.attempt)
        self.assertEqual(pages, ["1", "2"])
        self.assertFalse(self.api.posts)

    def test_changed_base_after_commit_never_opens_pr(self):
        def transport(method, path, *args):
            if path.endswith("/git/ref/heads/dev") and self.api.commit == self.api.head:
                return self.api.ref("dev", "f" * 40)
            return self.api(method, path, *args)

        with self.assertRaisesRegex(Stopped, "base changed"):
            apply(self.p, transport, self.attempt)
        self.assertEqual(self.api.posts, ["branch", "commit"])

    def test_already_merged_reads_result_not_a_new_pr(self):
        self.run_writer()
        self.api.pr.update(
            merged=True, state="closed", merge_commit_sha=self.api.commit
        )
        self.api.head = None
        with self.assertRaisesRegex(
            Stopped, "resulting documents verified at " + self.api.commit
        ):
            self.run_writer()
        self.assertEqual(self.api.posts, ["branch", "commit", "pr"])

    def test_merged_pr_on_advanced_base_checks_result_without_writing(self):
        self.run_writer()
        self.api.pr.update(
            merged=True, state="closed", merge_commit_sha=self.api.commit
        )
        self.api.pr["base"]["sha"] = "4" * 40
        self.api.head = None
        self.api.gets.clear()
        with self.assertRaisesRegex(
            Stopped,
            "already merged; base changed; resulting documents verified at "
            + self.api.commit,
        ):
            self.run_writer()
        self.assertIn("/git/commits/" + self.api.commit, self.api.gets)
        self.assertEqual(self.api.posts, ["branch", "commit", "pr"])

    def test_merged_pr_does_not_certify_an_unreviewed_head(self):
        self.run_writer()
        self.api.pr.update(
            merged=True, state="closed", merge_commit_sha=self.api.commit
        )
        self.api.pr["head"]["sha"] = self.api.base
        with self.assertRaises(Stopped) as caught:
            self.run_writer()
        self.assertNotIn("resulting documents verified", str(caught.exception))

    def test_read_existing_delivery_despite_unrelated_issue_update(self):
        receipt = self.run_writer()
        self.api.issues.append(
            {
                "number": 12,
                "title": "Unrelated",
                "body": None,
                "state": "open",
                "updated_at": "later",
            }
        )
        self.assertEqual(self.run_writer(), receipt)
        self.assertEqual(self.api.posts, ["branch", "commit", "pr"])

    def test_operational_template_excluded_during_validation(self):
        for path in (
            "docs/PULL_REQUEST_TEMPLATE.md",
            "PULL_REQUEST_TEMPLATE/feature.md",
        ):
            with self.subTest(path=path), self.assertRaises(Stopped):
                self.run_writer(documents=((path, b"template"),))
            self.assertEqual(self.api.gets, [])

    def test_commit_body_over_budget_never_creates_branch(self):
        with (
            patch("live.document_writer.MAX_COMMIT_JSON_BYTES", 1, create=True),
            self.assertRaisesRegex(Stopped, "commit payload exceeds"),
        ):
            self.run_writer()
        self.assertEqual(self.api.posts, [])

    def test_unverifiable_delta_never_creates_branch(self):
        with (
            patch(
                "live.document_writer._verify_delta",
                return_value=dict.fromkeys(range(3001)),
            ),
            self.assertRaises(Stopped),
        ):
            self.run_writer()
        self.assertEqual(self.api.posts, [])

    def test_closed_retargeted_duplicate_or_incomplete_pr_never_repaired(self):
        self.run_writer()
        original = copy.deepcopy(self.api.pr)
        for case in ("closed", "base", "duplicate", "files", "missing"):
            with self.subTest(case=case):
                self.api.pr = copy.deepcopy(original)
                self.api.others = []
                self.api.bad_files = False
                if case == "closed":
                    self.api.pr["state"] = "closed"
                if case == "base":
                    self.api.pr["base"]["ref"] = "other"
                if case == "duplicate":
                    self.api.others = [dict(self.api.pr, number=8)]
                if case == "files":
                    self.api.bad_files = True
                if case == "missing":
                    self.api.head = self.api.pr = None
                with self.assertRaises(Stopped):
                    self.run_writer()
                self.assertEqual(self.api.posts, ["branch", "commit", "pr"])

    def test_deny_before_writes(self):
        for changes in (
            {"repository_id": 1},
            {"base_ref": "main"},
            {"base": "3" * 40},
            {"t1": "4" * 40},
            {"key": "0" * 64},
            {"documents": self.p.documents[:1]},
            {"documents": (("AGENTS.md", b"data"),)},
            {"documents": (("docs/../a.md", b"x"),)},
            {"documents": (("DOCS/X.md", b"x"),)},
            {"documents": (("docs/X.md", b"password=example"),)},
        ):
            with self.subTest(changes=list(changes)):
                self.attempt = Attempt()
                with self.assertRaises(Stopped):
                    self.run_writer(**changes)
                self.assertFalse(self.api.posts)
        self.attempt = Attempt()
        self.api.gets.clear()
        self.api.identity["private"] = False
        with self.assertRaises(Stopped):
            self.run_writer()
        self.assertEqual(self.api.gets, [""])
