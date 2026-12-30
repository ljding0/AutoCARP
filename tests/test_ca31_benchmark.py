"""Tests for CA-31 fixed-BCL rate-dependence and conductance contrast benchmark."""

import copy
import hashlib
import json
from pathlib import Path
import shutil
import struct
from tempfile import TemporaryDirectory
import unittest

from evaluation.ca31 import oracle

ROOT = Path(__file__).resolve().parents[1]
CA31 = ROOT / "evaluation" / "ca31"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _copy_refs(task: str, ws: Path) -> None:
    for sub in oracle.REF_PINS[task]:
        shutil.copytree(oracle.REFERENCES / sub, ws / sub)


class TestCA31Benchmark(unittest.TestCase):
    def test_prompt_matches_ca30(self):
        self.assertEqual(
            (CA31 / "prompt.txt").read_bytes(),
            (ROOT / "evaluation/ca30/prompt.txt").read_bytes(),
        )

    def test_provenance_matches_pins(self):
        prov = json.loads((CA31 / "provenance.json").read_text(encoding="utf-8"))
        self.assertEqual(prov["prompt_sha256"], _sha(CA31 / "prompt.txt"))
        for task in ("pacing", "contrast"):
            self.assertEqual(prov["tasks"][task]["packet_files"], oracle.PINS[task])
            self.assertEqual(prov["tasks"][task]["reference_files"], oracle.REF_PINS[task])
            folder = oracle.PUBLIC / task
            self.assertEqual(
                {p.name: _sha(p) for p in folder.iterdir() if p.is_file() and not p.is_symlink()},
                oracle.PINS[task],
            )

    def test_pacing_and_contrast_references(self):
        p_ref = oracle.reference("pacing")
        r = p_ref["restitution"]
        self.assertTrue(r["fast_shortens_apd90"])
        self.assertTrue(r["opposite_train_adaptation"])
        self.assertAlmostEqual(r["delta_apd90_ms"], -43.800, places=2)
        self.assertGreater(p_ref["trains"]["slow"]["apd90_beat4_minus_beat1_ms"], 20.0)
        self.assertLess(p_ref["trains"]["fast"]["apd90_beat4_minus_beat1_ms"], -15.0)

        c_ref = oracle.reference("contrast")
        c = c_ref["contrast"]
        self.assertTrue(c["peak_reduced"])
        self.assertTrue(c["onset_delayed"])
        self.assertTrue(c["apd90_shortened"])
        self.assertTrue(c["opposite_train_adaptation"])
        self.assertAlmostEqual(c["delta_apd90_ms"], -98.851, places=2)

    def test_grade_requires_both_valid_traces_and_answer(self):
        for task in ("pacing", "contrast"):
            ref = oracle.reference(task)
            with TemporaryDirectory() as tmp:
                ws = Path(tmp)
                (ws / "answer.json").write_text(json.dumps(ref), encoding="utf-8")
                self.assertFalse(oracle.grade(task, ws))

                _copy_refs(task, ws)
                self.assertTrue(oracle.grade(task, ws))

                with_note = dict(ref)
                with_note["notes"] = "Optional commentary allowed."
                (ws / "answer.json").write_text(json.dumps(with_note), encoding="utf-8")
                self.assertTrue(oracle.grade(task, ws))

                sub = next(iter(oracle.REF_PINS[task]))
                vm_path = ws / sub / "cell.Vm.bin"
                vals = list(struct.unpack(f"<{vm_path.stat().st_size // 8}d", vm_path.read_bytes()))
                vals[10] += 0.01
                vm_path.write_bytes(struct.pack(f"<{len(vals)}d", *vals))
                self.assertFalse(oracle.grade(task, ws))

    def test_grade_rejects_extra_nested_keys_and_bad_values(self):
        for task in ("pacing", "contrast"):
            ref = oracle.reference(task)
            with TemporaryDirectory() as tmp:
                ws = Path(tmp)
                _copy_refs(task, ws)
                bad = copy.deepcopy(ref)
                if task == "pacing":
                    bad["restitution"]["extra"] = 1
                else:
                    bad["contrast"]["extra"] = 1
                (ws / "answer.json").write_text(json.dumps(bad), encoding="utf-8")
                self.assertFalse(oracle.grade(task, ws))

                bad_num = copy.deepcopy(ref)
                if task == "pacing":
                    bad_num["restitution"]["delta_apd90_ms"] += 0.002
                else:
                    bad_num["contrast"]["delta_apd90_ms"] += 0.002
                (ws / "answer.json").write_text(json.dumps(bad_num), encoding="utf-8")
                self.assertFalse(oracle.grade(task, ws))


if __name__ == "__main__":
    unittest.main()
