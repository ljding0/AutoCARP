"""Tests for CA-32 multi-model single-cell benchmark packets, traces, and oracle."""

import json
from pathlib import Path
import shutil
import tempfile
import unittest

from evaluation.ca32 import oracle


class CA32BenchmarkTests(unittest.TestCase):
    def test_prompt_matches_ca31_and_has_no_trailing_newline(self):
        ca32_prompt = (oracle.PUBLIC.parent / "prompt.txt").read_bytes()
        ca31_prompt = (oracle.PUBLIC.parent.parent / "ca31/prompt.txt").read_bytes()
        self.assertEqual(ca32_prompt, ca31_prompt)
        self.assertFalse(ca32_prompt.endswith(b"\n"))

    def test_reference_values_and_decisions(self):
        p = oracle.reference("pacing")
        self.assertAlmostEqual(p["trains"]["slow"]["beat4"]["apd90_ms"], 305.223, places=2)
        self.assertAlmostEqual(p["trains"]["fast"]["beat4"]["apd90_ms"], 252.484, places=2)
        self.assertTrue(p["restitution"]["fast_shortens_apd90"])
        self.assertTrue(p["restitution"]["fast_reduces_peak"])
        self.assertTrue(p["restitution"]["fast_alternates"])
        self.assertTrue(p["restitution"]["opposite_train_adaptation"])

        c = oracle.reference("contrast")
        self.assertAlmostEqual(c["conditions"]["baseline"]["beat4"]["apd90_ms"], 269.866, places=2)
        self.assertAlmostEqual(c["conditions"]["perturbed"]["beat4"]["apd90_ms"], 414.753, places=2)
        self.assertTrue(c["contrast"]["apd90_prolonged"])
        self.assertTrue(c["contrast"]["triangulation_increased"])
        self.assertFalse(c["contrast"]["onset_delayed"])
        self.assertTrue(c["contrast"]["stronger_train_shortening"])

    def _stage_valid(self, task, tmpdir):
        ws = Path(tmpdir)
        for sub in oracle.REF_PINS[task]:
            shutil.copytree(oracle.REFERENCES / sub, ws / sub)
        (ws / "answer.json").write_text(json.dumps(oracle.reference(task)), encoding="utf-8")
        return ws

    def test_grade_accepts_valid_and_top_level_commentary_but_rejects_extra_nested_keys(self):
        for task in ("pacing", "contrast"):
            with tempfile.TemporaryDirectory() as td:
                ws = self._stage_valid(task, td)
                self.assertTrue(oracle.grade(task, ws))

                ans = json.loads((ws / "answer.json").read_text(encoding="utf-8"))
                ans["notes"] = "optional top-level commentary"
                (ws / "answer.json").write_text(json.dumps(ans), encoding="utf-8")
                self.assertTrue(oracle.grade(task, ws))

                key = "restitution" if task == "pacing" else "contrast"
                ans[key]["extra"] = 1
                (ws / "answer.json").write_text(json.dumps(ans), encoding="utf-8")
                self.assertFalse(oracle.grade(task, ws))

    def test_grade_rejects_missing_or_swapped_traces_and_wrong_booleans(self):
        with tempfile.TemporaryDirectory() as td:
            ws = self._stage_valid("contrast", td)
            ans = json.loads((ws / "answer.json").read_text(encoding="utf-8"))
            ans["contrast"]["onset_delayed"] = True
            (ws / "answer.json").write_text(json.dumps(ans), encoding="utf-8")
            self.assertFalse(oracle.grade("contrast", ws))

        with tempfile.TemporaryDirectory() as td:
            ws = self._stage_valid("pacing", td)
            shutil.rmtree(ws / "fast")
            shutil.copytree(oracle.REFERENCES / "slow", ws / "fast")
            self.assertFalse(oracle.grade("pacing", ws))


if __name__ == "__main__":
    unittest.main()
