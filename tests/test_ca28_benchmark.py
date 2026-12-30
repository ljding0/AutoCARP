"""Tests for CA-28 authentic openCARP tutorial recording benchmark."""

import copy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from evaluation.ca28 import oracle

ROOT = Path(__file__).resolve().parents[1]
CA28 = ROOT / "evaluation" / "ca28"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestCA28Benchmark(unittest.TestCase):
    def test_prompt_matches_ca26(self):
        self.assertEqual(
            (CA28 / "prompt.txt").read_bytes(),
            (ROOT / "evaluation/ca26/prompt.txt").read_bytes(),
        )

    def test_provenance_matches_pins(self):
        prov = json.loads((CA28 / "provenance.json").read_text(encoding="utf-8"))
        self.assertEqual(prov["prompt_sha256"], _sha(CA28 / "prompt.txt"))
        for task in ("gradient", "stretch"):
            self.assertEqual(prov["tasks"][task]["packet_files"], oracle.PINS[task])
            folder = oracle.PUBLIC / task
            actual = {
                p.name: _sha(p)
                for p in folder.iterdir()
                if p.is_file() and not p.is_symlink()
            }
            self.assertEqual(actual, oracle.PINS[task])

    def test_gradient_reference_and_scientific_distinctions(self):
        ref = oracle.reference("gradient")
        self.assertTrue(ref["gradient_reduces_dispersion"])
        self.assertTrue(ref["sign_reversal"])
        self.assertGreater(ref["region_dispersion_ms"], ref["gradient_dispersion_ms"])
        # Confirm direct-stimulus exclusion (315 propagated nodes, not 441)
        counts = [ref["bands"][f"band_{i}"]["node_count"] for i in range(4)]
        self.assertEqual(counts, [75, 75, 75, 90])
        # Confirm real separation between median_of_diffs and diff_of_medians in band_2
        b2 = ref["bands"]["band_2"]
        self.assertGreater(
            abs(b2["median_of_diffs_ms"] - b2["diff_of_medians_ms"]), 0.3
        )
        # Sign reversal from band_0 (<0) to band_3 (>0)
        self.assertLess(ref["bands"]["band_0"]["median_of_diffs_ms"], -2.0)
        self.assertGreater(ref["bands"]["band_3"]["median_of_diffs_ms"], 4.0)

    def test_stretch_reference_and_biophysics(self):
        ref = oracle.reference("stretch")
        s = ref["summary"]
        self.assertTrue(s["vm_stretch_invariant"])
        self.assertTrue(s["both_frank_starling"])
        self.assertTrue(s["opposite_peak_time_trend"])
        self.assertTrue(s["land17_elevated_diastolic_at_1p15"])
        self.assertAlmostEqual(
            s["peak_time_shift_ms"]["stress_niederer11"], -100.0, places=3
        )
        self.assertAlmostEqual(
            s["peak_time_shift_ms"]["stress_land17"], 82.0, places=3
        )

    def test_grade_accepts_reference_and_top_level_commentary(self):
        for task in ("gradient", "stretch"):
            ref = oracle.reference(task)
            with TemporaryDirectory() as tmp:
                ws = Path(tmp)
                (ws / "answer.json").write_text(json.dumps(ref), encoding="utf-8")
                self.assertTrue(oracle.grade(task, ws))

                with_note = dict(ref)
                with_note["notes"] = "Optional top-level commentary is allowed."
                (ws / "answer.json").write_text(json.dumps(with_note), encoding="utf-8")
                self.assertTrue(oracle.grade(task, ws))

    def test_grade_rejects_extra_nested_keys_and_bad_values(self):
        for task in ("gradient", "stretch"):
            ref = oracle.reference(task)
            with TemporaryDirectory() as tmp:
                ws = Path(tmp)
                # Extra nested key rejected
                bad = copy.deepcopy(ref)
                if task == "gradient":
                    bad["bands"]["band_0"]["extra"] = 1
                else:
                    bad["summary"]["extra"] = 1
                (ws / "answer.json").write_text(json.dumps(bad), encoding="utf-8")
                self.assertFalse(oracle.grade(task, ws))

                # Tolerance violation rejected (> 0.001)
                bad_num = copy.deepcopy(ref)
                if task == "gradient":
                    bad_num["region_dispersion_ms"] += 0.002
                else:
                    bad_num["models"]["stress_niederer11"]["1.00"]["vm_apd80_ms"] += 0.002
                (ws / "answer.json").write_text(json.dumps(bad_num), encoding="utf-8")
                self.assertFalse(oracle.grade(task, ws))

                # Duplicate JSON key rejected
                (ws / "answer.json").write_text(
                    '{"a": 1, "a": 2}', encoding="utf-8"
                )
                self.assertFalse(oracle.grade(task, ws))

                # NaN / nonfinite rejected
                bad_nan = json.dumps(ref).replace("true", "NaN", 1)
                (ws / "answer.json").write_text(bad_nan, encoding="utf-8")
                self.assertFalse(oracle.grade(task, ws))

                # Symlinked answer.json rejected
                real_file = ws / "real.json"
                real_file.write_text(json.dumps(ref), encoding="utf-8")
                ans = ws / "answer.json"
                ans.unlink()
                ans.symlink_to(real_file)
                self.assertFalse(oracle.grade(task, ws))


if __name__ == "__main__":
    unittest.main()
