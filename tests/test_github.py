import unittest

from cf2.github import Snapshot


class ReadOnly(unittest.TestCase):
    def test_partial_read(self):
        def unavailable(*a, **kw):
            raise TimeoutError()

        report = Snapshot("owner/repo", 7, unavailable).read()
        self.assertFalse(report["complete"])
        self.assertNotIn("cursor", report)

    def test_identity(self):
        with self.assertRaises(ValueError):
            Snapshot("../a/b", 1)
        report = Snapshot(
            "a/b", 1, lambda *a, **kw: {"full_name": "a/b", "id": 2}
        ).read()
        self.assertFalse(report["complete"])
