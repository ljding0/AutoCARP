"""Independent NumPy verification of CA-31 oracle calculations."""

import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None

from evaluation.ca31 import oracle


@unittest.skipIf(np is None, "NumPy is not installed in this environment")
class TestCA31IndependentNumPy(unittest.TestCase):
    def _measure_np(self, folder: Path, stim: float, bcl: float):
        t = np.fromfile(folder / "cell.t.bin", dtype="<f8") - stim
        v = np.fromfile(folder / "cell.Vm.bin", dtype="<f8")
        m = (t >= -10.0) & (t <= bcl - 10.0)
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
        trains = {}
        for name, bcl in (("slow", 800.0), ("fast", 350.0)):
            b1 = self._measure_np(oracle.REFERENCES / name, 20.0, bcl)
            b4 = self._measure_np(oracle.REFERENCES / name, 20.0 + 3.0 * bcl, bcl)
            trains[name] = {
                "beat1": b1,
                "beat4": b4,
                "apd90_beat4_minus_beat1_ms": b4["apd90_ms"] - b1["apd90_ms"],
            }
        s4, f4 = trains["slow"]["beat4"], trains["fast"]["beat4"]
        ans = {
            "trains": trains,
            "restitution": {
                "delta_baseline_mv": f4["baseline_mv"] - s4["baseline_mv"],
                "delta_apd80_ms": f4["apd80_ms"] - s4["apd80_ms"],
                "delta_apd90_ms": f4["apd90_ms"] - s4["apd90_ms"],
                "fast_shortens_apd90": f4["apd90_ms"] < s4["apd90_ms"],
                "opposite_train_adaptation": trains["slow"]["apd90_beat4_minus_beat1_ms"] * trains["fast"]["apd90_beat4_minus_beat1_ms"] < 0,
            },
        }
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            for sub in ("slow", "fast"):
                shutil.copytree(oracle.REFERENCES / sub, ws / sub)
            (ws / "answer.json").write_text(json.dumps(ans), encoding="utf-8")
            self.assertTrue(oracle.grade("pacing", ws))

    def test_contrast_numpy_matches_oracle(self):
        conds = {}
        for name in ("baseline", "blocked"):
            b1 = self._measure_np(oracle.REFERENCES / name, 20.0, 400.0)
            b4 = self._measure_np(oracle.REFERENCES / name, 1220.0, 400.0)
            conds[name] = {
                "beat1_apd90_ms": b1["apd90_ms"],
                "beat4": b4,
                "apd90_beat4_minus_beat1_ms": b4["apd90_ms"] - b1["apd90_ms"],
            }
        b4, k4 = conds["baseline"]["beat4"], conds["blocked"]["beat4"]
        ans = {
            "conditions": conds,
            "contrast": {
                "delta_peak_mv": k4["peak_mv"] - b4["peak_mv"],
                "delta_onset_ms": k4["onset_ms"] - b4["onset_ms"],
                "delta_apd80_ms": k4["apd80_ms"] - b4["apd80_ms"],
                "delta_apd90_ms": k4["apd90_ms"] - b4["apd90_ms"],
                "peak_reduced": k4["peak_mv"] < b4["peak_mv"],
                "onset_delayed": k4["onset_ms"] > b4["onset_ms"],
                "apd90_shortened": k4["apd90_ms"] < b4["apd90_ms"],
                "opposite_train_adaptation": conds["baseline"]["apd90_beat4_minus_beat1_ms"] * conds["blocked"]["apd90_beat4_minus_beat1_ms"] < 0,
            },
        }
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            for sub in ("baseline", "blocked"):
                shutil.copytree(oracle.REFERENCES / sub, ws / sub)
            (ws / "answer.json").write_text(json.dumps(ans), encoding="utf-8")
            self.assertTrue(oracle.grade("contrast", ws))


if __name__ == "__main__":
    unittest.main()
