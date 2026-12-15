import tempfile
import unittest
from pathlib import Path

from lab.release import Selector


class Release(unittest.TestCase):
    def test_compare_exchange(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            a = Selector(p)
            (p / "pilot.tar").write_bytes(b"old")
            (p / "native.tar").write_bytes(b"new")
            v1 = a.pin("pilot")
            v2 = a.pin("native")
            a.select(None, v1, active=0)
            self.assertEqual(a.payload(), b"old")
            with self.assertRaises(ValueError):
                a.select(v1, v2, active=1)
            with self.assertRaises(ValueError):
                a.select(None, v2, active=0)
            a.select(v1, v2, active=0)
            self.assertEqual(a.payload(), b"new")
            a.select(v2, v1, active=0)
            self.assertEqual(a.payload(), b"old")
            (p / "native.tar").write_bytes(b"drift")
            with self.assertRaises(ValueError):
                a.select(v1, v2, active=0)
