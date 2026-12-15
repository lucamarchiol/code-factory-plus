import tempfile
import unittest
from pathlib import Path

from cf2.actions import Port


class LabPort(unittest.TestCase):
    def test_exactly_once_and_human_threads(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "service.db"
            port = Port(path)
            key = "github:91:42"
            other = "github:15:42"
            self.assertEqual(port.issue(key, "feature"), port.issue(key, "feature"))
            self.assertNotEqual(
                port.issue(other, "feature"), port.issue(key, "feature")
            )
            self.assertEqual(port.card(key, "t_one"), "t_one")
            with self.assertRaises(ValueError):
                port.card(key, "t_two")
            pr = port.deliver(key, "a" * 40, "note 1")
            port.reply(key, "please preserve")
            port.close()
            port = Port(path)
            self.assertEqual(port.deliver(key, "b" * 40, "note 2"), pr)
            self.assertEqual(port.threads(key), ["note 2", "please preserve"])
            self.assertEqual(
                port.review(key, "b" * 40, "APPROVE"),
                port.review(key, "b" * 40, "APPROVE"),
            )
            with self.assertRaises(ValueError):
                port.review(key, "a" * 40, "APPROVE")
            with self.assertRaises(ValueError):
                port.review(key, "b" * 40, "CHANGES")
            port.close()
