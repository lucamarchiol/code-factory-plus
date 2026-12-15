import tempfile
import unittest
from pathlib import Path

from cf2 import collaboration as c
from cf2.policy import fingerprint


class Collaboration(unittest.TestCase):
    def setUp(self):
        self.p = {
            "id": 91,
            "repo": "one/app",
            "branch": "staging",
            "owners": [1],
            "protected": True,
            "checks": [["lint", 9]],
            "delivery": 21,
            "review": 22,
        }
        self.head = "a" * 40
        self.pr = {
            "id": 91,
            "issue": 42,
            "number": 20,
            "branch": "staging",
            "source": "cf/42",
            "base": "c" * 40,
            "head": self.head,
            "author": 21,
            "open": True,
            "draft": False,
            "complete": True,
        }
        self.checks = [
            {"name": "lint", "producer": 9, "sha": self.head, "result": "success"}
        ]
        self.rv = {
            "number": 20,
            "id": 91,
            "producer": 22,
            "sha": self.head,
            "verdict": "APPROVE",
            "counts": True,
        }
        self.m = {
            "actor": 1,
            "verified": True,
            "at": 10,
            "expiry": 99,
            "source": "desktop",
            "action": "merge",
            "binding": fingerprint(self.p, self.pr),
        }

    def test_exact_merge_and_review(self):
        def gate(pr=None, checks=None, rv=None, mandate=None):
            return c.gate(
                self.p,
                self.pr if pr is None else pr,
                self.head,
                self.checks if checks is None else checks,
                self.rv if rv is None else rv,
                self.m if mandate is None else mandate,
                20,
            )

        self.assertEqual(gate(), "merge")
        self.assertEqual(gate(rv={}), "review")
        self.assertEqual(gate(mandate={}), "owner")
        self.assertEqual(
            gate(
                pr=self.pr | {"author": 3},
                mandate={
                    **self.m,
                    "binding": fingerprint(self.p, self.pr | {"author": 3}),
                },
            ),
            "owner",
        )
        for update in [
            {"producer": 8},
            {"sha": "f" * 40},
            {"result": "pending"},
            {"result": "failure"},
        ]:
            self.assertNotIn(
                gate(checks=[self.checks[0] | update]), ("merge", "review")
            )
        for update in [
            {"sha": "e" * 40},
            {"counts": False},
            {"producer": 21},
            {"number": 22},
        ]:
            self.assertNotEqual(gate(rv=self.rv | update), "merge")
        for update in [
            {"head": "f" * 40},
            {"branch": "dev"},
            {"draft": True},
            {"id": 43},
            {"complete": False},
        ]:
            self.assertNotEqual(gate(pr=self.pr | update), "merge")
        self.assertNotEqual(gate(checks=[]), "review")
        self.assertNotEqual(gate(checks=self.checks * 2), "merge")

    def test_unknown_and_restart(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "receipts.db"
            a = c.Effects(path)
            b = c.Effects(path)
            self.assertEqual(a.reserve("91:42", "open-pr", "first"), "send")
            self.assertEqual(b.reserve("91:42", "open-pr", "first"), "reconcile")
            b.confirm("91:42", "open-pr", "first", "pr/20")
            self.assertEqual(a.reserve("91:42", "open-pr", "first"), "observed")
            with self.assertRaises(ValueError):
                b.confirm("91:42", "open-pr", "first", "pr/21")
            self.assertEqual(a.reject("91:42", "aaa", "ci"), 1)
            self.assertEqual(b.reject("91:42", "aaa", "ci"), 1)
            self.assertEqual(b.reject("91:42", "bbb", "technical"), 1)
            self.assertEqual(b.reject("91:42", "bbb", "review"), 2)
            self.assertEqual(b.reject("92:42", "bbb", "review"), 1)
            a.close()
            b.close()

    def test_readback_needed(self):
        evidence = {
            "branch": "staging",
            "id": 91,
            "number": 20,
            "head": self.head,
            "parent": "c" * 40,
            "tree": "a" * 40,
            "merged": True,
            "on_target": True,
            "commit": "b" * 40,
            "closed": True,
            "post": True,
            "issue": 42,
        }
        self.assertTrue(c.integrated(self.pr, "a" * 40, evidence))
        for change in [
            {"tree": "a"},
            {"on_target": False},
            {"post": False},
            {"branch": "dev"},
            {"closed": False},
            {"issue": 9},
        ]:
            self.assertFalse(c.integrated(self.pr, "a" * 40, evidence | change))

    def test_attribution(self):
        self.assertNotIn(
            "effort", c.credit({"role": "coder", "model": "x", "head": self.head})
        )
        self.assertEqual(c.credit({"role": "human"}), "")
        self.assertIn(
            "high",
            c.credit(
                {"role": "reviewer", "model": "y", "effort": "high", "head": self.head}
            ),
        )
