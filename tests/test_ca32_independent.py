"""Independent NumPy verification of CA-32 reference binary traces and oracle."""

import unittest

try:
    import numpy as np
except ModuleNotFoundError:  # pragma: no cover
    np = None

from evaluation.ca32 import oracle


def _np_beat(t_all, v_all, stim_ms, bcl_ms):
    rel = t_all - stim_ms
    mask = (rel >= -10.0) & (rel <= bcl_ms - 10.0)
    t = rel[mask]
    v = v_all[mask]
    base = float(np.mean(v[(t >= -10.0) & (t < 0.0)]))
    p_mask = (t >= 0.0) & (t <= 30.0)
    p_indices = np.flatnonzero(p_mask)
    p_idx = int(p_indices[int(np.argmax(v[p_indices]))])
    peak = float(v[p_idx])
    peak_t = float(t[p_idx])
    amp = peak - base
    assert amp >= 70.0
    onset = None
    for i in range(len(v) - 1):
        if v[i] < -20.0 <= v[i + 1]:
            x = float(t[i] + (t[i + 1] - t[i]) * (-20.0 - v[i]) / (v[i + 1] - v[i]))
            if 0.0 <= x <= peak_t:
                onset = x
                break
    assert onset is not None
    apds = []
    for frac in (0.8, 0.9):
        target = peak - frac * amp
        dur = None
        for i in range(len(v) - 1):
            if v[i] > target >= v[i + 1]:
                x = float(t[i] + (t[i + 1] - t[i]) * (target - v[i]) / (v[i + 1] - v[i]))
                if x > peak_t and float(np.max(v[i + 1 :])) <= target:
                    dur = x - onset
                    break
        assert dur is not None
        apds.append(dur)
    return dict(baseline_mv=base, peak_mv=peak, amplitude_mv=amp, onset_ms=onset, apd80_ms=apds[0], apd90_ms=apds[1])


@unittest.skipIf(np is None, "NumPy required for independent verification")
class CA32IndependentTests(unittest.TestCase):
    def _load(self, name):
        folder = oracle.REFERENCES / name
        t = np.fromfile(folder / "cell.t.bin", dtype="<f8")
        v = np.fromfile(folder / "cell.Vm.bin", dtype="<f8")
        self.assertEqual(len(t), len(v))
        return t, v

    def test_pacing_matches_independent_numpy(self):
        expected = oracle.reference("pacing")
        for name, bcl in (("slow", 1000.0), ("fast", 400.0)):
            t, v = self._load(name)
            beats = [_np_beat(t, v, 20.0 + k * bcl, bcl) for k in range(4)]
            for got, ref in zip([b["apd90_ms"] for b in beats], expected["trains"][name]["beat_apd90_ms"]):
                self.assertAlmostEqual(got, ref, places=9)
            for k, val in beats[3].items():
                self.assertAlmostEqual(val, expected["trains"][name]["beat4"][k], places=9)

    def test_contrast_matches_independent_numpy(self):
        expected = oracle.reference("contrast")
        for name in ("baseline", "perturbed"):
            t, v = self._load(name)
            b1 = _np_beat(t, v, 20.0, 1000.0)
            b4 = _np_beat(t, v, 3020.0, 1000.0)
            self.assertAlmostEqual(b1["apd90_ms"], expected["conditions"][name]["beat1_apd90_ms"], places=9)
            for k, val in b4.items():
                self.assertAlmostEqual(val, expected["conditions"][name]["beat4"][k], places=9)
            self.assertAlmostEqual(
                b4["apd90_ms"] - b4["apd80_ms"],
                expected["conditions"][name]["beat4"]["triangulation_ms"],
                places=9,
            )


if __name__ == "__main__":
    unittest.main()
