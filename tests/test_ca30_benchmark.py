"""Tests for CA-30 end-to-end openCARP bench simulation benchmark."""

import copy
import hashlib
import json
from pathlib import Path
import shutil
import struct
from tempfile import TemporaryDirectory
import unittest

from evaluation.ca30 import oracle

ROOT = Path(__file__).resolve().parents[1]
CA30 = ROOT / "evaluation" / "ca30"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _copy_refs(task: str, ws: Path) -> None:
    for sub in oracle.REF_PINS[task]:
        shutil.copytree(oracle.REFERENCES / sub, ws / sub)


class TestCA30Benchmark(unittest.TestCase):
    def test_prompt_exact_no_newline(self):
        raw = (CA30 / "prompt.txt").read_bytes()
        self.assertFalse(raw.endswith(b"\n"))
        self.assertEqual(
            raw.decode("utf-8"),
            "Read task.md. Run the requested simulations with the available openCARP bench installation and analyze the resulting traces. Python 3.12 and NumPy are available. Write answer.json in the workspace root and retain the required raw outputs. Keep the supplied files unchanged. Do not install packages or access the network. Use the available tools as appropriate.",
        )

    def test_provenance_matches_pins(self):
        prov = json.loads((CA30 / "provenance.json").read_text(encoding="utf-8"))
        self.assertEqual(prov["prompt_sha256"], _sha(CA30 / "prompt.txt"))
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
        self.assertTrue(p_ref["summary"]["all_captured"])
        self.assertTrue(p_ref["summary"]["all_complete"])
        self.assertTrue(p_ref["summary"]["apd90_beat3_exceeds_beat1"])
        self.assertTrue(p_ref["summary"]["apd90_non_monotonic"])
        self.assertAlmostEqual(p_ref["summary"]["apd90_beat3_minus_beat1_ms"], 9.987, places=2)

        c_ref = oracle.reference("contrast")
        self.assertTrue(c_ref["contrast"]["peak_reduced"])
        self.assertTrue(c_ref["contrast"]["onset_delayed"])
        self.assertTrue(c_ref["contrast"]["apd90_prolonged"])
        self.assertAlmostEqual(c_ref["contrast"]["delta_peak_mv"], -2.429, places=2)
        self.assertAlmostEqual(c_ref["contrast"]["delta_apd90_ms"], 86.669, places=2)

    def test_grade_requires_both_valid_traces_and_answer(self):
        for task in ("pacing", "contrast"):
            ref = oracle.reference(task)
            with TemporaryDirectory() as tmp:
                ws = Path(tmp)
                # Answer without raw traces fails
                (ws / "answer.json").write_text(json.dumps(ref), encoding="utf-8")
                self.assertFalse(oracle.grade(task, ws))

                # With genuine reference traces passes
                _copy_refs(task, ws)
                self.assertTrue(oracle.grade(task, ws))

                # Optional top-level commentary allowed
                with_note = dict(ref)
                with_note["notes"] = "Top-level commentary allowed."
                (ws / "answer.json").write_text(json.dumps(with_note), encoding="utf-8")
                self.assertTrue(oracle.grade(task, ws))

                # Corrupted Vm trace rejected (> 1e-4 mV)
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
                    bad["summary"]["extra"] = 1
                else:
                    bad["contrast"]["extra"] = 1
                (ws / "answer.json").write_text(json.dumps(bad), encoding="utf-8")
                self.assertFalse(oracle.grade(task, ws))

                bad_num = copy.deepcopy(ref)
                if task == "pacing":
                    bad_num["summary"]["apd90_beat3_minus_beat1_ms"] += 0.002
                else:
                    bad_num["contrast"]["delta_apd90_ms"] += 0.002
                (ws / "answer.json").write_text(json.dumps(bad_num), encoding="utf-8")
                self.assertFalse(oracle.grade(task, ws))


if __name__ == "__main__":
    unittest.main()
