"""Independent NumPy verification of CA-30 oracle calculations."""

import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None

from evaluation.ca30 import oracle


@unittest.skipIf(np is None, "NumPy is not installed in this environment")
class TestCA30IndependentNumPy(unittest.TestCase):
    def _measure_np(self, folder: Path, stim: float):
        t = np.fromfile(folder / "cell.t.bin", dtype="<f8") - stim
        v = np.fromfile(folder / "cell.Vm.bin", dtype="<f8")
        m = (t >= -10.0) & (t <= 490.0)
        t, v = t[m], v[m]
        baseline = float(np.mean(v[(t >= -10.0) & (t < 0.0)]))
        p_idx = int(np.where((t >= 0.0) & (t <= 30.0))[0][int(np.argmax(v[(t >= 0.0) & (t <= 30.0)]))])
        peak_t, peak = float(t[p_idx]), float(v[p_idx])
        amp = peak - baseline
        a, b = v[:-1], v[1:]
        up = np.where((a < -20.0) & (b >= -20.0))[0]
        onset = None
        for i in up:
            x = float(t[i] + (t[i + 1] - t[i]) * (-20.0 - v[i]) / (v[i + 1] - v[i]))
            if 0.0 <= x <= peak_t:
                onset = x
                break
        durs = []
        for frac in (0.8, 0.9):
            tgt = peak - frac * amp
            down = np.where((a > tgt) & (b <= tgt))[0]
            dur = None
            for i in down:
                x = float(t[i] + (t[i + 1] - t[i]) * (tgt - v[i]) / (v[i + 1] - v[i]))
                if x > peak_t and float(np.max(v[i + 1 :])) <= tgt:
                    dur = x - onset
                    break
            durs.append(dur)
        return {
            "baseline_mv": baseline,
            "peak_mv": peak,
            "amplitude_mv": amp,
            "onset_ms": onset,
            "apd80_ms": durs[0],
            "apd90_ms": durs[1],
        }

    def test_pacing_numpy_matches_oracle(self):
        beats = {
            str(k): self._measure_np(oracle.REFERENCES / "pacing", s)
            for k, s in ((1, 10.0), (2, 510.0), (3, 1010.0))
        }
        diff_3_1 = beats["3"]["apd90_ms"] - beats["1"]["apd90_ms"]
        ans = {
            "beats": beats,
            "summary": {
                "all_captured": True,
                "all_complete": True,
                "apd90_beat3_minus_beat1_ms": diff_3_1,
                "apd90_beat3_exceeds_beat1": diff_3_1 > 0,
                "apd90_non_monotonic": beats["2"]["apd90_ms"] > beats["1"]["apd90_ms"] and beats["2"]["apd90_ms"] > beats["3"]["apd90_ms"],
            },
        }
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            shutil.copytree(oracle.REFERENCES / "pacing", ws / "pacing")
            (ws / "answer.json").write_text(json.dumps(ans), encoding="utf-8")
            self.assertTrue(oracle.grade("pacing", ws))

    def test_contrast_numpy_matches_oracle(self):
        c = self._measure_np(oracle.REFERENCES / "control", 510.0)
        p = self._measure_np(oracle.REFERENCES / "perturbed", 510.0)
        ans = {
            "conditions": {"control": c, "perturbed": p},
            "contrast": {
                "delta_peak_mv": p["peak_mv"] - c["peak_mv"],
                "delta_onset_ms": p["onset_ms"] - c["onset_ms"],
                "delta_apd80_ms": p["apd80_ms"] - c["apd80_ms"],
                "delta_apd90_ms": p["apd90_ms"] - c["apd90_ms"],
                "peak_reduced": p["peak_mv"] < c["peak_mv"],
                "onset_delayed": p["onset_ms"] > c["onset_ms"],
                "apd90_prolonged": p["apd90_ms"] > c["apd90_ms"],
            },
        }
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            for sub in ("control", "perturbed"):
                shutil.copytree(oracle.REFERENCES / sub, ws / sub)
            (ws / "answer.json").write_text(json.dumps(ans), encoding="utf-8")
            self.assertTrue(oracle.grade("contrast", ws))


if __name__ == "__main__":
    unittest.main()
