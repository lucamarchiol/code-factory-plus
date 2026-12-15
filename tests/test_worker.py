import unittest

from cf2 import worker


class Boundary(unittest.TestCase):
    def test_denial_stops_run(self):
        calls = []
        w = worker.Terminal(
            lambda *_: calls.append(1), lambda *a, **kw: {"approved": False}
        )
        self.assertIn("denied", w.call({"command": "example"}))
        self.assertFalse(calls)
        self.assertTrue(w.stopped)

    def test_only_exact_tools(self):
        worker.verify_tools(["workspace_terminal"])
        for names in [
            [],
            ["workspace_terminal", "terminal"],
            ["workspace_terminal", "workspace_terminal"],
        ]:
            with self.assertRaises(ValueError):
                worker.verify_tools(names)
