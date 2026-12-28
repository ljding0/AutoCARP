import unittest
from unittest.mock import patch

from evaluation.ca21 import launcher as l


class MatchedLaunch(unittest.TestCase):
    def test_same_schedule(self):
        for phase, n in (("smoke", 20), ("controls", 30), ("scored", 240)):
            self.assertEqual(len(l.inventory(phase)), n)
        self.assertEqual(len(l.PROFILES), 5)

    def test_no_legacy_root_or_candidate(self):
        with self.assertRaises(ValueError):
            l.validate_root(l.OLD / "phases/scored", "scored")
        with self.assertRaises(ValueError):
            l.configuration(l.ledger.CANDIDATE, "unused", l.ledger.WHEEL)

    def test_drift(self):
        plan = dict.fromkeys(
            (
                "slots",
                "profiles",
                "tasks_sha256",
                "task_hashes",
                "task_inputs",
                "inputs",
                "reference_hashes",
                "refs",
            ),
            "original",
        )
        l.matched(plan, plan)
        for k in plan:
            with self.assertRaises(ValueError):
                l.matched(plan | {k: "changed"}, plan)

    def test_release_scope(self):
        root = l.MAC / "phases/smoke"
        plan = dict(phase="smoke", candidate="a", wheel="b", campaign="CA-21")
        with patch.object(l.ledger, "binding", return_value={"plan": "id"}):
            for campaign, candidate, wheel in [
                ("CA-20", "a", "b"),
                ("CA-21", "x", "b"),
                ("CA-21", "a", "x"),
            ]:
                with (
                    patch.object(
                        l,
                        "load",
                        side_effect=[
                            dict(campaign=campaign),
                            dict(candidate=candidate, wheel=wheel),
                        ],
                    ),
                    self.assertRaises(ValueError),
                ):
                    l.binding(root, plan, "release")
