"""VPS-only intake contract. Real SQLite rows and Git objects; no grant or consent."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

from checks.test_document_writer import Wire
from live import pa_document_intake as intake
from live import pa_publication_scope as scope
from live.document_writer import digest
from live.project_github import _blob_id


class IntakeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name).resolve()
        git = folder / "wire"
        git.mkdir()
        self.wire = Wire(git)
        self.home = folder / "profiles" / "product-architect"
        self.home.mkdir(parents=True)
        home = patch.object(scope, "_pa_home", return_value=self.home)
        home.start()
        self.addCleanup(home.stop)
        self.binding = intake.Source(
            "PA-A",
            118,
            self.wire.repo,
            self.wire.rid,
            tuple((p, p.split("/")[-1]) for p, _ in self.wire.docs),
        )
        self.material = {"title": "Documenti", "body": "Solo documentazione."}
        w = self.wire
        fields = ["cf-docs-v1", str(w.rid), w.repo, "dev", w.base, w.t0, w.t1]
        for (path, new), old in zip(w.docs, [w.old, None, w.docs[2][1]]):
            fields += [
                path,
                "A" if old is None else "=" if old == new else "M",
                "100644",
                "-" if old is None else _blob_id(old),
                _blob_id(new),
                str(len(new)),
                digest(new),
            ]
        self.manifest = ("\0".join(fields) + "\0").encode()
        self.text = (
            "Testo privato fuori allegato\n--- Attached Context ---\n\n"
            + "\n\n".join(
                f"📄 {path.split('/')[-1]} (127 tokens)\n```markdown\n"
                + new.decode()
                + "\n```"
                for path, new in reversed(w.docs)
            )
        )
        with closing(sqlite3.connect(self.home / "state.db")) as db, db:
            db.execute(
                "create table messages (id integer primary key, session_id text, role text, content text)"
            )
            db.executemany(
                "insert into messages values (?,?,?,?)",
                [
                    (118, "PA-A", "user", self.text),
                    (119, "PA-B", "user", self.text),
                    (120, "PA-A", "assistant", self.text),
                ],
            )

    def get(self, path):
        return self.wire("GET", path)

    def build(self, **kw):
        args = {
            "source": self.binding,
            "manifest": self.manifest,
            "materials": self.material,
            "get": self.get,
        }
        return intake.prepare_review(**(args | kw))

    def change_text(self, text):
        with closing(sqlite3.connect(self.home / "state.db")) as db, db:
            db.execute("update messages set content=? where id=118", (text,))

    def test_exact_review_in_manifest_order(self):
        r = self.build()
        self.assertIs(type(r), scope.Review)
        self.assertEqual((r.session_id, r.manifest), ("PA-A", self.manifest))
        self.assertEqual(
            r.documents,
            tuple(
                zip(
                    (self.wire.old, None, self.wire.docs[2][1]),
                    (b for _, b in self.wire.docs),
                )
            ),
        )
        self.assertIn("+nuova\r\n", r.diff)
        self.assertIn("No newline at end of file", r.diff)
        self.assertNotIn("Testo privato", repr(r))
        self.assertEqual(r.work_digest, digest(b"[]"))
        self.assertEqual(self.wire.posts, [])

    def test_message_binding_and_untrusted_fields(self):
        for binding in (
            replace(self.binding, session_id="PA-B"),
            replace(self.binding, message_id=119),
            replace(self.binding, message_id=120),
            replace(self.binding, message_id=True),
        ):
            with self.subTest(binding=binding), self.assertRaises(intake.IntakeError):
                self.build(source=binding)
        for field in (
            "source_path",
            "diff",
            "old",
            "session_id",
            "work_digest",
            "query",
        ):
            with self.subTest(field=field), self.assertRaises(intake.IntakeError):
                self.build(materials=self.material | {field: "worker assertion"})
        self.assertFalse(self.wire.gets)

    def test_no_normalization_guess_or_partial_proposal(self):
        repeated = self.text + "\n📄 SPEC.md (732 tokens)\n```markdown\nnuova\r\n\n```"
        for text in (
            self.text.replace("\r\n", "\n"),
            self.text.replace("📄 SPEC.md", "📄 Other.md"),
            self.text.replace("```markdown", "```md"),
            repeated,
            self.text[:-1],
            "RAG: " + self.wire.docs[0][1].decode(),
        ):
            self.change_text(text)
            with self.subTest(), self.assertRaises(intake.IntakeError):
                self.build()
        self.assertFalse(self.wire.gets)

    def test_repo_base_tree_and_old_bytes_are_independent(self):
        for before, after in (
            (self.wire.repo.encode(), b"other/repo"),
            (b"\x0042\x00", b"\x0043\x00"),
            (self.wire.base.encode(), b"4" * 40),
            (self.wire.t1.encode(), b"5" * 40),
            (_blob_id(self.wire.old).encode(), _blob_id(b"elsewhere").encode()),
            (digest(self.wire.docs[0][1]).encode(), b"6" * 64),
        ):
            with self.subTest(before=before), self.assertRaises(intake.IntakeError):
                self.build(manifest=self.manifest.replace(before, after))
        self.assertNotIn("/git/blobs/" + _blob_id(b"elsewhere"), self.wire.gets)
        self.wire.blobs[_blob_id(self.wire.old)] = b"wrong GitHub response"
        with self.assertRaises(intake.IntakeError):
            self.build()

    def test_literal_markdown_fences_are_bytes_not_frame_boundaries(self):
        raw = "prima\r\n```python\npass\n```\nultima è".encode()
        prefix = "\n--- Attached Context ---\n📄 SPEC.md (732 tokens)\n```markdown\n".encode()

        def extract(raw):
            row = [
                "SPEC.md",
                "A",
                "100644",
                "-",
                _blob_id(raw),
                str(len(raw)),
                digest(raw),
            ]
            return intake._attachments(prefix + raw + b"\n```", {"SPEC.md": row})

        self.assertEqual(extract(raw), {"SPEC.md": raw})
        with self.assertRaises(ValueError):
            extract(
                raw + "\n```\n\n📄 EXTRA.md (1 tokens)\n```markdown\nother".encode()
            )

    def test_private_identity_precedes_project_reads(self):
        self.wire.identity["private"] = False
        with self.assertRaises(intake.IntakeError):
            self.build()
        self.assertEqual(self.wire.gets, [""])

    def test_nonempty_inventory_needs_pinned_server_assessment(self):
        self.wire.issues = [
            {
                "number": 9,
                "state": "closed",
                "updated_at": "now",
                "title": "Other",
                "body": "",
            }
        ]
        with self.assertRaises(intake.IntakeError):
            self.build()
        work = intake.Work(
            digest(self.manifest),
            (),
            digest(b'[["issues",9,"closed","now","Other",""]]'),
            "Issue 9 chiusa, estranea ai documenti.",
        )
        self.assertEqual(self.build(work=work).concurrency, work.summary)
        with self.assertRaises(intake.IntakeError):
            self.build(work=replace(work, manifest_key="a" * 64))
        self.wire.issues[0]["title"] = "Changed"
        with self.assertRaises(intake.IntakeError):
            self.build(work=work)

    def test_concurrent_work_change_or_preexisting_branch_blocks(self):
        def changed(path):
            if "/issues?" in path and self.wire.gets.count("/issues"):
                self.wire.issues = [
                    {
                        "number": 9,
                        "state": "open",
                        "updated_at": "now",
                        "title": "New",
                        "body": "",
                    }
                ]
            return self.get(path)

        with self.assertRaises(intake.IntakeError):
            self.build(get=changed)
        self.wire.issues = []
        self.wire.head = self.wire.base
        with self.assertRaises(intake.IntakeError):
            self.build()

    def test_substituted_nonmanifest_field_cannot_acquire_operation(self):
        review = self.build()
        for change in (
            {"title": "diverso"},
            {"body": "diverso"},
            {"relevant": (9,)},
            {"work_digest": "f" * 64},
        ):
            operation = Mock(side_effect=AssertionError("no grant"))
            with self.subTest(field=next(iter(change))):
                scope.presented(review, operation)
                with (
                    scope.open_review("PA-A", digest(self.manifest)) as lease,
                    self.assertRaises(RuntimeError),
                    lease.consume(replace(self.wire.approved, **change)),
                ):
                    self.fail("unexpected operation")
                operation.assert_not_called()
                scope.revoke("PA-A")

    def test_deliver_before_register_never_acquire_operation(self):
        operation = Mock(side_effect=AssertionError("no grant"))
        args = {
            "source": self.binding,
            "manifest": self.manifest,
            "materials": self.material,
            "get": self.get,
            "open_operation": operation,
        }
        with patch.object(scope, "presented", wraps=scope.presented) as registered:
            with self.assertRaises(intake.IntakeError):
                intake.receive_proposal(**args, deliver=Mock(return_value=False))
            registered.assert_not_called()

            def deliver(review):
                registered.assert_not_called()
                return True

            key = intake.receive_proposal(**args, deliver=deliver)
            registered.assert_called_once()
            self.addCleanup(scope.revoke, "PA-A")
            with scope.open_review("PA-A", key) as lease:
                self.assertEqual(lease.manifest, self.manifest)
            with self.assertRaises(ValueError), scope.open_review("PA-B", key):
                pass
        operation.assert_not_called()
