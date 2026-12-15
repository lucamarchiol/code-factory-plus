import tempfile
import unittest
from pathlib import Path

from cf2.status import Journal


class Observability(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.db = Journal(Path(d.name) / "timeline.db")
        self.addCleanup(self.db.close)

    def test_revision_and_clock(self):
        d = self.db
        d.record("p", "old", "done", 20, "known", "f" * 40)
        d.record("p", "new", "rejected", 21, "scope")
        self.assertEqual(d.view("p", "new", 25)["stage"], "rejected")
        self.assertNotIn("proof", d.view("p", "new", 25))
        self.assertEqual(d.view("p", "absent", 25)["stage"], "unknown")
        self.assertEqual(d.view("p", "old", 1500)["stage"], "stale")
        self.assertEqual(d.view("p", "old", 5)["stage"], "unknown")
        with self.assertRaises(ValueError):
            d.record("p", "new", "done", 22, "known")
        with self.assertRaises(ValueError):
            d.record("p", "new", "running", 10, "known")

    def test_dedup_uncertain_and_recurrence(self):
        d = self.db
        self.assertFalse(d.signal("p", "x", "healthy"))
        self.assertTrue(d.signal("p", "x", "blocked"))
        self.assertFalse(d.signal("p", "x", "blocked"))
        self.assertEqual(d.delivery("p", "x"), "uncertain")
        d.ack("p", "x")
        self.assertFalse(d.signal("p", "x", "blocked"))
        self.assertFalse(d.signal("p", "x", "healthy"))
        self.assertTrue(d.signal("p", "x", "blocked"))

    def test_account_lock(self):
        d = self.db
        self.assertTrue(d.take("project:1", "run"))
        self.assertFalse(d.take("project:2", "other"))
        with self.assertRaises(ValueError):
            d.release("project:2", "other")
        d.release("project:1", "run")
        self.assertTrue(d.take("project:2", "other"))

    def test_pre_admission_rejection_is_visible(self):
        d = self.db
        d.record("job", "old", "done", 20, "known", "f" * 40)
        status = d.assess(
            "job", "latest", {"protected": False}, {"human": False}, [{}], 21
        )
        self.assertEqual(status["stage"], "rejected")
        self.assertEqual(status["cause"], "scope")
        self.assertEqual(d.view("job", "latest", 23)["decision"], "correct_scope")
        self.assertNotIn("proof", status)
