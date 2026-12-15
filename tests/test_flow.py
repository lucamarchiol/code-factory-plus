import unittest

from cf2 import flow

A = "a" * 40
B = "b" * 40


class Flow(unittest.TestCase):
    def setUp(self):
        self.ci = {"sha": A, "tree": B, "script": "abc", "status": 0}
        self.code = {"role": "coder", "run": 3, "head": A, "session": "first"}
        self.review = {
            "role": "reviewer",
            "run": 4,
            "head": A,
            "input": A,
            "session": "second",
            "summary": "APPROVE " + A + "\nchecked",
        }

    def test_exact_review_gate(self):
        flow.green(self.ci, self.code, A, B, "abc", 3)
        for bad in [
            {"status": 1},
            {"status": None},
            {"sha": B},
            {"tree": A},
            {"script": "old"},
        ]:
            with self.assertRaises(ValueError):
                flow.green(self.ci | bad, self.code, A, B, "abc", 3)
        with self.assertRaises(ValueError):
            flow.green(self.ci, self.code, A, B, "abc", 2)

    def test_verdict(self):
        self.assertEqual(flow.verdict(self.code, self.review, A, 4), "APPROVE")
        for bad in [
            {"head": B},
            {"run": 3},
            {"role": "coder"},
            {"session": "first"},
            {"summary": "APPROVE " + B},
            {"summary": "maybe"},
        ]:
            with self.assertRaises(ValueError):
                flow.verdict(self.code, self.review | bad, A, 4)
