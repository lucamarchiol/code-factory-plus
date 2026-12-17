import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from live import breakdown


class Comparison(unittest.TestCase):
    def test_only_paths_and_exact_content_determine_the_delta(self):
        previous = {"old": "", "config": "x=1", "unchanged": "fixed", "Z": "a\n"}
        current = {"z": "", "unchanged": "fixed", "config": "x=2", "Z": "a", "A": "new"}
        self.assertEqual(
            breakdown.compare(previous, current),
            {"added": ["A", "z"], "changed": ["Z", "config"], "removed": ["old"]},
        )


class Plans(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "plans"
        self.repo, self.rev, self.commit = "org/équipe", "a" * 64, "b" * 40
        self.detail = {
            "scope": "Export a selection",
            "evidence": ["Decision 21", "Existing export tests"],
            "changes": [
                {"id": "R", "state": "add", "reason": "Only full export exists"}
            ],
            "contracts": {"C": "Preserve order"},
            "cut_review": "Single independently testable slice",
        }
        self.task = {
            "id": "export",
            "title": "Export selected records",
            "delivers": "Users can save a subset",
            "requirements": ["R"],
            "contracts": ["C"],
            "depends_on": [],
            "acceptance": ["Only selected records appear"],
            "verification": "Compare output to selection",
            "context": ["Decision 21"],
        }
        self.tasks = [self.task]

    def save(self):
        return breakdown.save(
            self.folder, self.repo, self.rev, self.commit, self.detail, self.tasks
        )

    def read(self, plan_id=""):
        return breakdown.read(self.folder, self.repo, self.rev, plan_id)

    def test_round_trip_planning_only(self):
        self.assertEqual(self.read(), [])
        self.assertFalse(self.folder.exists())
        plan = self.save()
        self.assertRegex(plan["plan_id"], r"^[a-f0-9]{64}$")
        self.assertEqual(
            plan,
            {
                "plan_id": plan["plan_id"],
                "state": "planned",
                "started": False,
                "repository": self.repo,
                "revision": self.rev,
                "commit": self.commit,
                "breakdown": self.detail,
                "tasks": self.tasks,
            },
        )
        self.assertEqual(self.read(plan["plan_id"]), plan)
        (summary,) = self.read()
        self.assertEqual(summary["plan_id"], plan["plan_id"])
        self.assertEqual(summary["task_count"], 1)
        self.assertNotIn("tasks", summary)
        self.assertNotIn("breakdown", summary)

    def test_exact_lookup_and_immutable_retries(self):
        plan = self.save()
        (original,) = self.folder.iterdir()
        inode = original.stat().st_ino
        self.detail = dict(reversed(self.detail.items()))
        self.assertEqual(self.save(), plan)
        self.assertEqual(original.stat().st_ino, inode)
        self.task["title"] = "Different cut"
        second = self.save()
        self.commit = "c" * 40
        third = self.save()
        ids = {p["plan_id"] for p in (plan, second, third)}
        self.assertEqual(len(ids), 3)
        self.assertEqual({p["plan_id"] for p in self.read()}, ids)
        self.assertEqual(self.read(plan["plan_id"]), plan)

    def test_repository_and_revision_are_exact_and_never_used_as_paths(self):
        plan_id = self.save()["plan_id"]
        for repo, rev in [
            (self.repo.upper(), self.rev),
            (self.repo, self.rev[:-1]),
            ("../elsewhere", "../../other"),
        ]:
            with self.subTest(repo=repo, rev=rev):
                self.assertEqual(breakdown.read(self.folder, repo, rev), [])
                with self.assertRaises(ValueError):
                    breakdown.read(self.folder, repo, rev, plan_id)
        for invalid in ["../escape", plan_id[:-1], plan_id.upper(), None, False]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.read(invalid)

    def test_tampering_is_not_silently_read_or_repaired(self):
        plan = self.save()
        (path,) = self.folder.iterdir()
        raw = path.read_bytes()
        for corrupt in [raw.replace(b"Preserve", b"Reverse"), raw + b" ", b"{}"]:
            path.write_bytes(corrupt)
            for call in [self.read, lambda: self.read(plan["plan_id"]), self.save]:
                with self.subTest(call=call), self.assertRaises(ValueError):
                    call()
            self.assertEqual(path.read_bytes(), corrupt)

    def test_refuse_symlink_to_even_a_valid_plan_or_directory(self):
        plan_id = self.save()["plan_id"]
        (path,) = self.folder.iterdir()
        outside = path.rename(self.folder.parent / "outside")
        path.symlink_to(outside)
        for call in [self.save, self.read, lambda: self.read(plan_id)]:
            with self.subTest(call=call), self.assertRaises((ValueError, OSError)):
                call()
        path.unlink()
        outside.rename(path)
        actual = self.folder.rename(self.folder.parent / "actual")
        self.folder.symlink_to(actual, target_is_directory=True)
        for call in [self.save, self.read, lambda: self.read(plan_id)]:
            with self.subTest(call=call), self.assertRaises((ValueError, OSError)):
                call()
        self.folder /= "nested"
        with self.assertRaises((ValueError, OSError)):
            self.save()
        self.assertFalse((actual / "nested").exists())

    def test_concurrent_retries_publish_one_complete_private_file(self):
        self.task["context"] = ["large context" * 10000]
        with ThreadPoolExecutor(max_workers=8) as pool:
            plans = list(pool.map(lambda _: self.save(), range(16)))
        self.assertTrue(all(plan == plans[0] for plan in plans))
        (path,) = self.folder.iterdir()
        self.assertEqual(self.folder.stat().st_mode & 0o077, 0)
        self.assertEqual(path.stat().st_mode & 0o077, 0)
        self.assertEqual(self.read(plans[0]["plan_id"]), plans[0])

    def test_require_complete_nonblank_records_before_writing(self):
        for record in [self.detail, self.detail["changes"][0], self.task]:
            for field, value in list(record.items()):
                bad = [None, " ", False, [""]]
                if field not in {"depends_on", "contracts"}:
                    bad.append([])
                for invalid in bad:
                    with (
                        self.subTest(field=field, invalid=invalid),
                        self.assertRaises(ValueError),
                    ):
                        record[field] = invalid
                        self.save()
                del record[field]
                with self.subTest(missing=field), self.assertRaises(ValueError):
                    self.save()
                record[field] = value
        self.assertFalse(self.folder.exists())

    def test_reject_invalid_collections_contracts_and_states(self):
        for field, bad in [
            ("contracts", {"C": " "}),
            ("contracts", {"": "term"}),
            ("contracts", {"C": 1}),
            ("changes", [{}]),
            ("changes", [dict(self.detail["changes"][0], state="ready")]),
            ("changes", [None]),
            ("evidence", "not a list"),
        ]:
            with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                breakdown.save(
                    self.folder,
                    self.repo,
                    self.rev,
                    self.commit,
                    self.detail | {field: bad},
                    self.tasks,
                )
        for bad in [None, {}, ["not a task"], [None]]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                breakdown.save(
                    self.folder, self.repo, self.rev, self.commit, self.detail, bad
                )

    def test_graph_rejects_duplicate_or_unknown_references_and_cycles(self):
        second = dict(
            self.task, id="show", title="Show selection", depends_on=["export"]
        )
        for bad in [
            dict(self.task),
            dict(second, requirements=["missing"]),
            dict(second, contracts=["other"]),
            dict(second, depends_on=["other"]),
            dict(second, depends_on=["show"]),
            dict(second, contracts=["C", "C"]),
            dict(second, requirements=["R", "R"]),
            dict(second, depends_on=["export", "export"]),
        ]:
            self.tasks = [self.task, bad]
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.save()
        self.tasks = [second, dict(self.task, depends_on=["show"])]
        with self.assertRaises(ValueError):
            self.save()
        self.tasks = [self.task]
        self.detail["changes"] *= 2
        with self.assertRaises(ValueError):
            self.save()

    def test_only_actionable_changes_can_and_must_be_planned(self):
        for state in [
            "add",
            "modify",
            "remove",
            "in_progress",
            "out_of_scope",
            "uncertain",
            "covered",
        ]:
            with self.subTest(state=state):
                self.detail["changes"][0]["state"] = state
                work, no_work = [self.task], []
                if state in {"add", "modify", "remove"}:
                    valid, invalid = work, no_work
                else:
                    valid, invalid = no_work, work
                self.tasks = valid
                self.assertEqual(self.save()["tasks"], valid)
                self.tasks = invalid
                with self.assertRaises(ValueError):
                    self.save()
        self.detail["changes"] = [
            {"id": i, "state": "modify", "reason": "amended"} for i in ["R", "Q"]
        ]
        self.tasks = [self.task]
        with self.assertRaises(ValueError):
            self.save()

    def test_forward_references_in_large_acyclic_plan(self):
        self.tasks = [
            dict(self.task, id=str(i), depends_on=[str(i - 1)] if i else [])
            for i in reversed(range(1500))
        ]
        self.assertEqual(self.save()["tasks"], self.tasks)

    def test_descriptions_are_data_not_execution_controls(self):
        self.detail["notes"] = "No change to the development workflow"
        self.task["risks"] = ["Large selections"]
        self.detail["changes"][0]["description"] = "Export only the selected records"
        plan = self.save()
        self.assertEqual(plan["breakdown"], self.detail)
        self.assertEqual(plan["tasks"], self.tasks)
        for record in [self.detail, self.detail["changes"][0], self.task]:
            for field, value in [
                ("dispatch", True),
                ("auto_merge", "yes"),
                ("started", False),
                ("publish", "no"),
                ("status", "queued"),
                ("development", True),
                ("notes", [{"start": "yes"}]),
            ]:
                before = record.get(field)
                record[field] = value
                with self.subTest(field=field), self.assertRaises(ValueError):
                    self.save()
                if before is None:
                    del record[field]
                else:
                    record[field] = before

    def test_missing_id_does_not_create_store_or_fall_back_to_listing(self):
        with self.assertRaises(ValueError):
            self.read("1" * 64)
        self.assertFalse(self.folder.exists())
        self.save()
        with self.assertRaises(ValueError):
            self.read("1" * 64)

    def test_no_execution_controls_in_commit_metadata(self):
        self.commit = {"dispatch": True}
        with self.assertRaises(ValueError):
            self.save()
