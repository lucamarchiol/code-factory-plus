import unittest
from unittest.mock import patch


class HistoricalChecks(unittest.TestCase):
    def test_unavailable(self):
        from tools import factory_control as fc

        with (
            patch.object(
                fc, "github", return_value={"ok": False, "error": "pilot_unavailable"}
            ),
            patch.object(fc, "quota", return_value={}),
        ):
            row = fc.sources()
            self.assertFalse(row["github"]["ok"])
            self.assertEqual(row["errors"], ["github:pilot_unavailable"])

    def test_permission_transition(self):
        from tools.review_gate import pilot_permissions

        base = {"contents": "write"}
        new = dict(base, repository_creation="write")
        for app, installed in [(base, base), (new, base), (new, new)]:
            self.assertTrue(pilot_permissions("delivery", base, app, installed))
        self.assertFalse(pilot_permissions("review", base, new, new))
        self.assertFalse(pilot_permissions("delivery", base, base, new))
        self.assertFalse(
            pilot_permissions("delivery", base, new, dict(new, administration="write"))
        )
        self.assertFalse(pilot_permissions("delivery", base, new, {}))

    def test_scope(self):
        from tools import review_gate as g

        for selection in ("all", "selected"):
            self.assertTrue(g.valid_scope(selection))
        self.assertFalse(g.valid_scope("unknown"))
        self.assertEqual(
            g.target_request({"contents": "read"})["repository_ids"], [g.RID]
        )
