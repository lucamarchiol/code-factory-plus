import tempfile
import unittest
from pathlib import Path

from bridge.decisions import eligibility, escalation, proposal, resolve_collision
from cf2.collaboration import Effects
from cf2.repository import Repo


class Decisions(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.p = Path(d.name)
        self.log = Effects(self.p / "events.db")
        self.addCleanup(self.log.close)

    def test_conflict_after_first_target_lands(self):
        src = self.p / "src"
        src.mkdir()
        p = src / "name.txt"
        p.write_text("base\n")
        repo = Repo(self.p, 50)
        base = repo.init(src, "integration")
        p.write_text("accepted A\n")
        trunk = repo.record(src, "refs/heads/integration", base, "A")
        p.write_text("independent B\n")
        b = repo.record(src, repo.ref, base, "B")
        self.assertEqual(
            resolve_collision(repo, self.log, "project:50", trunk, b), "rework"
        )
        self.assertEqual(
            resolve_collision(repo, self.log, "project:50", trunk, b), "rework"
        )
        p.write_text("still conflicting B\n")
        again = repo.record(src, repo.ref, b, "B2")
        self.assertEqual(
            resolve_collision(repo, self.log, "project:50", trunk, again), "owner"
        )
        self.assertEqual(repo.git("rev-parse", "integration"), trunk)

    def test_quota_and_override(self):
        for remaining, expected in [
            (20, "normal"),
            (10, "finish_only"),
            (9, "pause"),
            (None, "serial"),
        ]:
            self.assertEqual(eligibility(remaining, False, {}), expected)
        self.assertEqual(eligibility(None, True, {}), "pause")
        for k in ("model_override", "provider_override", "reasoning_effort"):
            self.assertEqual(eligibility(99, False, {k: "test"}), "deny")

    def test_escalation_is_not_sticky(self):
        self.assertEqual(
            escalation(self.log, "p:42", "coder", "functional_rework", "run-5", True),
            "high",
        )
        self.assertEqual(
            escalation(self.log, "p:42", "reviewer", None, "run-6", False), "high"
        )
        with self.assertRaises(ValueError):
            escalation(self.log, "p:42", "coder", "functional_rework", "run-7", True)
        with self.assertRaises(ValueError):
            escalation(self.log, "p:46", "coder", "functional_rework", "run-8", False)

    def test_no_skill_install(self):
        self.assertTrue(proposal(self.log, "review", "show diff"))
        self.assertFalse(proposal(self.log, "review", "show diff"))
        self.assertFalse((self.p / "skills").exists())
