import tempfile
import unittest
from pathlib import Path

from live import admission as a


class NewIntake(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p = Path(self.tmp.name)
        self.design = {
            "title": "An existing project",
            "spec": "s" * 110,
            "instructions": "project rules " * 2,
            "project": a.pp.PROJECT,
            "base": "a" * 40,
            "repository": a.pp.REPO,
        }
        self.rev = a.pp.sha(a.pp.encode(self.design))
        self.tickets = [
            {
                "title": "Short fix",
                "acceptance": "Add an acceptance example",
                "parents": [],
            }
        ]
        self.body = a.contract(self.design, 20, self.tickets, "./test -q")
        self.pin = a.digest(self.body)

    def test_exact_fresh_consent(self):
        self.assertEqual(
            a.verify(self.body, self.rev, self.pin, 21, 19, self.design["base"]),
            self.pin,
        )
        for update in [
            {"verification": "other"},
            {"approval": 17},
            {"tickets": []},
            {"repo": "wrong"},
            {"version": "v1"},
        ]:
            with self.assertRaises(ValueError):
                a.verify(
                    self.body | update, self.rev, self.pin, 21, 19, self.design["base"]
                )
        for mid, water, base in [(19, 19, "a" * 40), (21, 19, "b" * 40)]:
            with self.assertRaises(ValueError):
                a.verify(self.body, self.rev, self.pin, mid, water, base)

    def test_stale_status(self):
        data = {"stage": "ready", "at": 200, "release": "abc"}
        self.assertEqual(a.visible(data, "abc", 210)["stage"], "ready")
        for rel, t in [("abc", 500), ("new", 212), ("abc", 180)]:
            self.assertEqual(a.visible(data, rel, t)["stage"], "unverified")

    def test_verification_is_project_owned(self):
        with self.assertRaises(ValueError):
            a.contract(self.design, 20, self.tickets, " ")
        self.assertEqual(self.body["verification"], "./test -q")

    def test_control_replaces_pilot_not_a_fallback(self):
        from unittest.mock import patch

        from live import execution_control as control

        with (
            patch.object(a, "WORK", self.p),
            patch.object(a, "policy", return_value={"release": "v2"}),
            patch.object(a, "read", side_effect=FileNotFoundError),
        ):
            v = control.status()
            self.assertEqual(v["mode"], "cf2")
            self.assertEqual(v["flow"]["stage"], "unverified")
            self.assertFalse(control.submit_feature("legacy", "legacy")["started"])
