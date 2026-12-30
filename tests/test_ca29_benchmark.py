"""Tests for CA-29 authentic openCARP tutorial recording benchmark."""

import copy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from evaluation.ca29 import oracle

ROOT = Path(__file__).resolve().parents[1]
CA29 = ROOT / "evaluation" / "ca29"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestCA29Benchmark(unittest.TestCase):
    def test_prompt_matches_ca28(self):
        self.assertEqual(
            (CA29 / "prompt.txt").read_bytes(),
            (ROOT / "evaluation/ca28/prompt.txt").read_bytes(),
        )

    def test_provenance_matches_pins(self):
        prov = json.loads((CA29 / "provenance.json").read_text(encoding="utf-8"))
        self.assertEqual(prov["prompt_sha256"], _sha(CA29 / "prompt.txt"))
        for task in ("mapping", "population"):
            self.assertEqual(prov["tasks"][task]["packet_files"], oracle.PINS[task])
            folder = oracle.PUBLIC / task
            actual = {
                p.name: _sha(p)
                for p in folder.iterdir()
                if p.is_file() and not p.is_symlink()
            }
            self.assertEqual(actual, oracle.PINS[task])

    def test_mapping_reference_and_coverage_withholding(self):
        ref = oracle.reference("mapping")
        s = ref["summary"]
        self.assertTrue(s["all_zones_vm_complete"])
        self.assertTrue(s["vm_propagates_left_to_right"])
        self.assertEqual(s["ineligible_phie_zones"], ["zone_3"])
        self.assertTrue(s["phie_leads_vm_in_eligible_zones"])
        z3 = ref["zones"]["zone_3"]
        self.assertFalse(z3["phie_eligible"])
        self.assertIsNone(z3["phie_act_median_ms"])
        self.assertIsNone(z3["phie_minus_vm_act_median_ms"])
        self.assertEqual(z3["phie_act_count"], 354)
        self.assertEqual(z3["phie_act_missing"], 309)

    def test_population_reference_and_biophysics(self):
        ref = oracle.reference("population")
        s = ref["summary"]
        self.assertEqual(s["captured_count"], 7)
        self.assertEqual(
            s["uncaptured_cells"], ["cell_GNa0.1_Gsi0.5", "cell_GNa0.1_Gsi1.0"]
        )
        self.assertTrue(s["gsi_rescues_low_gna"])
        self.assertTrue(s["apd90_increases_with_gsi"])
        self.assertTrue(s["onset_slows_with_lower_gna_at_gsi2p0"])
        self.assertGreater(s["apd90_span_at_gna1p0_ms"], 360.0)
        self.assertIsNone(ref["cells"]["cell_GNa0.1_Gsi0.5"]["apd80_ms"])
        self.assertAlmostEqual(
            ref["cells"]["cell_GNa0.1_Gsi2.0"]["peak_time_ms"], 52.0, places=3
        )

    def test_grade_accepts_reference_and_top_level_commentary(self):
        for task in ("mapping", "population"):
            ref = oracle.reference(task)
            with TemporaryDirectory() as tmp:
                ws = Path(tmp)
                (ws / "answer.json").write_text(json.dumps(ref), encoding="utf-8")
                self.assertTrue(oracle.grade(task, ws))
                with_note = dict(ref)
                with_note["notes"] = "Top-level commentary allowed."
                (ws / "answer.json").write_text(json.dumps(with_note), encoding="utf-8")
                self.assertTrue(oracle.grade(task, ws))

    def test_grade_rejects_extra_nested_keys_and_bad_values(self):
        for task in ("mapping", "population"):
            ref = oracle.reference(task)
            with TemporaryDirectory() as tmp:
                ws = Path(tmp)
                bad = copy.deepcopy(ref)
                bad["summary"]["extra"] = 1
                (ws / "answer.json").write_text(json.dumps(bad), encoding="utf-8")
                self.assertFalse(oracle.grade(task, ws))

                bad_num = copy.deepcopy(ref)
                if task == "mapping":
                    bad_num["zones"]["zone_0"]["vm_act_median_ms"] += 0.002
                else:
                    bad_num["summary"]["apd90_span_at_gna1p0_ms"] += 0.002
                (ws / "answer.json").write_text(json.dumps(bad_num), encoding="utf-8")
                self.assertFalse(oracle.grade(task, ws))

                (ws / "answer.json").write_text('{"a": 1, "a": 2}', encoding="utf-8")
                self.assertFalse(oracle.grade(task, ws))

                real = ws / "real.json"
                real.write_text(json.dumps(ref), encoding="utf-8")
                ans = ws / "answer.json"
                ans.unlink()
                ans.symlink_to(real)
                self.assertFalse(oracle.grade(task, ws))


if __name__ == "__main__":
    unittest.main()
