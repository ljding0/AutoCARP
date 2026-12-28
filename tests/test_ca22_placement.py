import unittest
from unittest.mock import patch

from evaluation.ca22.placement import placement


class PlacementTests(unittest.TestCase):
    def test_matched_queues(self):
        for phase, counts in (("dev", [4,4]), ("smoke",[12,8]), ("controls",[18,12]), ("scored",[144,96])):
            plan = placement(phase)
            queues = plan["hosts"]
            self.assertEqual([sum(map(len, queues[h])) for h in ("ana","mac")], counts)
            owners = {}
            for host, lanes in queues.items():
                for lane, ids in enumerate(lanes):
                    self.assertEqual(ids, sorted(ids))
                    for i in ids:
                        model = plan["slots"][i]["model"].split("/")[0]
                        self.assertEqual(owners.setdefault(model, (host,lane)), (host,lane))
            if phase != "dev":
                self.assertEqual(owners["mistral-local"], owners["glimmer-local"])
                self.assertEqual(owners["nemotron-local"][0], "mac")
                self.assertEqual(owners["gptoss-local"][0], "ana")
            self.assertEqual(owners["gemma-local"][0], "mac")
            self.assertEqual(owners["mistral-local"][0], "ana")

    def test_incomplete_and_duplicate_placement(self):
        from evaluation.ca22.placement import QUEUES
        for extra in ({"ana": ()}, {"other": QUEUES["ana"]}):
            with patch.dict(QUEUES, extra), self.assertRaises(ValueError):
                placement("scored")
