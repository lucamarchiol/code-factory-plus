import json
import unittest
from serial_delivery import decision, g


class Verdict(unittest.TestCase):
    def test_stale(self):
        with self.assertRaises(g.Stop):
            decision(
                json.dumps(
                    dict(head="a" * 40, decision="APPROVE", reason="Reviewed diff")
                ),
                "b" * 40,
            )

    def test_rejection_preserved(self):
        d = dict(head="a" * 40, decision="REQUEST_CHANGES", reason="Missing empty case")
        self.assertEqual(decision(json.dumps(d), d["head"]), d)

    def test_invalid(self):
        for change in [
            dict(decision="OK"),
            dict(reason="https://example.org"),
            dict(override=True),
        ]:
            d = dict(head="a" * 40, decision="APPROVE", reason="Reviewed diff")
            d.update(change)
            with self.assertRaises(g.Stop):
                decision(json.dumps(d), d["head"])
