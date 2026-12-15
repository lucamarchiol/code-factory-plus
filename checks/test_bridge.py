import tempfile
import unittest
from pathlib import Path

from bridge.contract import GrantBook, approvals, confirm, dispatchable
from cf2.policy import fingerprint


class Contract(unittest.TestCase):
    def setUp(self):
        self.p = {
            "owners": [17],
            "id": 22,
            "project": "p_lab",
            "board": "board",
            "branch": "staging",
            "base": "4" * 40,
            "repo": "lab/store",
            "delivery": 21,
            "review": 22,
            "protected": True,
            "checks": [["suite", 10]],
        }
        self.unit = {
            "issue": 9,
            "goal": "goal",
            "scope": "one",
            "accept": ["x"],
            "parents": [],
            "spec": "d" * 64,
            "revision": "a" * 64,
            "open": True,
            "complete": True,
            "human": False,
        }
        self.spec = "d" * 64
        self.plan = [self.unit]

    def grant(self, role, action, binding):
        offer = {
            "role": role,
            "action": action,
            "binding": binding,
            "session": "s",
            "id": 10,
            "at": 110,
            "expiry": 130,
        }
        reply = {
            "session": "s",
            "source": "local",
            "role": "user",
            "actor": 17,
            "after": 10,
            "id": 11,
            "at": 113,
            "action": action,
            "binding": binding,
            "outcome": "submitted",
            "answer": "approved",
        }
        return offer, reply

    def test_exact_owner_event(self):
        offer, reply = self.grant(
            "orchestrator", "develop", fingerprint(self.p, self.plan)
        )
        self.assertTrue(confirm(self.p, offer, reply, 115)["verified"])
        for change in (
            {"session": "z"},
            {"source": "oneshot"},
            {"after": 9},
            {"at": 131},
            {"actor": 4},
            {"outcome": "timed_out"},
            {"binding": "wrong"},
            {"role": "assistant"},
            {"answer": ""},
        ):
            with self.assertRaises(ValueError):
                confirm(self.p, offer, reply | change, 115)

    def test_no_replay_no_per_card_reapproval(self):
        spec = confirm(
            self.p,
            *self.grant("software-architect", "plan", fingerprint(self.p, self.spec)),
            115,
        )
        plan = confirm(
            self.p,
            *self.grant("orchestrator", "develop", fingerprint(self.p, self.plan)),
            115,
        )
        with tempfile.TemporaryDirectory() as d:
            book = GrantBook(Path(d) / "facts.db")
            self.addCleanup(book.close)
            self.assertEqual(
                approvals(book, self.p, self.plan, spec, plan, 115), ["github:22:9"]
            )
            self.assertEqual(
                approvals(book, self.p, self.plan, spec, plan, 116), ["github:22:9"]
            )
            with self.assertRaises(ValueError):
                approvals(book, self.p, [self.unit | {"goal": "more"}], spec, plan, 116)
            with self.assertRaises(ValueError):
                approvals(book, self.p, self.plan, plan, spec, 116)

    def test_successor_needs_verified_base(self):
        u = self.unit | {"parents": [7]}
        obs = {
            7: {
                "branch": "staging",
                "repo": 22,
                "issue": 7,
                "commit": "c" * 40,
                "verified": True,
                "closed": True,
            }
        }
        self.assertFalse(dispatchable(self.p, u, {}, lambda *args: True))
        self.assertFalse(dispatchable(self.p, u, obs, lambda *args: False))
        self.assertTrue(
            dispatchable(
                self.p, u, obs, lambda old, new: old == "c" * 40 and new == "4" * 40
            )
        )
        self.assertFalse(
            dispatchable(self.p, u, {7: obs[7] | {"repo": 9}}, lambda *args: True)
        )

    def test_pinned_batch_including_dependencies(self):
        import copy

        units = [self.unit, self.unit | {"issue": 10, "parents": [9]}]
        spec = confirm(
            self.p,
            *self.grant("software-architect", "plan", fingerprint(self.p, self.spec)),
            115,
        )
        plan = confirm(
            self.p,
            *self.grant("orchestrator", "develop", fingerprint(self.p, units)),
            115,
        )
        initial = copy.deepcopy(plan)
        with tempfile.TemporaryDirectory() as d:
            book = GrantBook(Path(d) / "facts.db")
            self.addCleanup(book.close)
            self.assertEqual(
                approvals(book, self.p, units, spec, plan, 115),
                ["github:22:9", "github:22:10"],
            )
            self.assertEqual(plan, initial)
            with self.assertRaises(ValueError):
                approvals(book, self.p, units[::-1], spec, plan, 115)
            with self.assertRaises(ValueError):
                book.remember(plan | {"binding": "e" * 64})

    def test_capacity_race_and_effect_recovery(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        from cf2.status import Journal

        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "capac.db"
            Journal(path).close()
            barrier = Barrier(2)

            def take(run):
                j = Journal(path)
                barrier.wait(timeout=4)
                try:
                    return j.take("project:" + run, run)
                finally:
                    j.close()

            with ThreadPoolExecutor(2) as pool:
                won = list(pool.map(take, ["a", "b"]))
            self.assertEqual(sorted(won), [False, True])
