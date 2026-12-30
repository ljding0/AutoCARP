import unittest
from copy import deepcopy
from evaluation.ca33.schedule import LOCKED, compare


class MatchedSchedule(unittest.TestCase):
    def test_strict_match(self):
        base = dict.fromkeys(LOCKED, None)
        base.update(
            profiles={str(i): str(i) for i in range(5)}, automatic_retries=False
        )
        base["slots"] = [
            dict(model=m, task_id=f"{t}/{j}", trial=i, arm=a, track=t, seconds=300)
            for t in ("tier2_in_scope", "tier3_out_of_catalog")
            for m in base["profiles"]
            for j in range(6)
            for i in (1, 2)
            for a in ("native", "autocarp")
        ]
        self.assertEqual(compare(base, deepcopy(base)), 240)
        for k in LOCKED:
            with self.assertRaises(ValueError):
                compare(base, {**base, k: "drift"})
        for key, value in [("seconds", 301), ("seconds", 300.0), ("arm", "autocarp")]:
            changed = deepcopy(base)
            changed["slots"][0][key] = value
            with self.assertRaises(ValueError):
                compare(base, changed)
        changed = deepcopy(base)
        changed["slots"][0] = changed["slots"][1]
        with self.assertRaises(ValueError):
            compare(changed, changed)
