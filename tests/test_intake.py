import unittest

from cf2.policy import admit, classify, fingerprint, key, project


class Intake(unittest.TestCase):
    def setUp(self):
        self.p = {
            "id": 77,
            "repo": "team/service",
            "branch": "release",
            "base": "b" * 40,
            "board": "svc",
            "project": "p_a",
            "owners": [8],
            "protected": True,
            "checks": [["suite", 10]],
            "delivery": 11,
            "review": 12,
        }
        self.u = {
            "issue": 42,
            "revision": "e" * 64,
            "spec": "a" * 64,
            "goal": "correct",
            "scope": "filter",
            "accept": ["A"],
            "parents": [],
            "human": False,
            "complete": True,
            "open": True,
        }
        self.event = {
            "actor": 8,
            "source": "desktop",
            "binding": fingerprint(self.p, self.u),
            "at": 10,
            "expiry": 50,
            "action": "develop",
            "verified": True,
        }

    def test_existing_default_and_no_implicit_creation(self):
        self.assertEqual(project("update", [self.p]), "read")
        self.assertEqual(project("update", []), "not_found")
        self.assertEqual(project("pitch", []), "discuss")
        self.assertEqual(project("new", [self.p]), "exists")
        self.assertEqual(
            project("new", [], owner="a", name="b", visibility="private"), "draft_dev"
        )
        self.assertEqual(project("update", [self.p, self.p]), "ambiguous")

    def test_no_consent_by_silence_or_scope_drift(self):
        self.assertEqual(admit(self.p, self.u, [], 12), "note")
        self.assertEqual(admit(self.p, self.u, [self.event], 12), "admit")
        for change in (
            {"revision": "d" * 64},
            {"goal": "changed"},
            {"accept": []},
            {"human": True},
            {"complete": False},
            {"open": False},
        ):
            self.assertNotEqual(
                admit(self.p, self.u | change, [self.event], 12), "admit"
            )
        for change in (
            {"actor": 9},
            {"verified": False},
            {"expiry": 11},
            {"action": "plan"},
            {"action": "merge"},
            {"at": 13},
        ):
            self.assertNotEqual(
                admit(self.p, self.u, [self.event | change], 12), "admit"
            )
        for change in (
            {"protected": False},
            {"base": "d" * 40},
            {"repo": "other/r"},
            {"owners": []},
            {"review": 11},
        ):
            self.assertNotEqual(
                admit(self.p | change, self.u, [self.event], 12), "admit"
            )

    def test_label_must_be_current(self):
        label = self.event | {
            "source": "github",
            "label": "factory:approved",
            "current": True,
        }
        self.assertEqual(admit(self.p, self.u, [label], 12), "admit")
        for change in (
            {"actor": 99},
            {"current": False},
            {"label": "other"},
            {"binding": "old"},
        ):
            self.assertNotEqual(admit(self.p, self.u, [label | change], 12), "admit")

    def test_groups_and_changes(self):
        r = {
            "number": 42,
            "title": "Fix   pagination",
            "state": "open",
            "updated_at": "t",
            "assignees": [],
        }
        self.assertNotEqual(key(1, 42), key(2, 42))
        self.assertEqual(key(1, 42), key(1, 42))
        rows = [
            r,
            r | {"number": 48, "title": "fix pagination"},
            r | {"number": 49, "assignees": [1]},
            r | {"number": 50, "pr": True, "merged": True},
        ]
        v = classify(rows)
        self.assertEqual(v["duplicates"], [[42, 48, 49]])
        self.assertEqual(v["human"], [49])
        self.assertEqual(v["integrated"], [50])
        self.assertEqual(classify(rows, v["cursor"])["changed"], [])
        self.assertEqual(
            classify([r | {"updated_at": "later"}], v["cursor"])["changed"], [42]
        )
