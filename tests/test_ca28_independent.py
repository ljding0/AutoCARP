"""Independent NumPy verification of CA-28 oracle calculations."""

import csv
from collections import defaultdict
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

try:
    import numpy as np
except ImportError:  # pragma: no cover - optional in bare stdlib environments
    np = None

from evaluation.ca28 import oracle


def _read_igb_numpy(path: Path):
    raw = path.read_bytes()
    fields = dict(
        tok.split(":", 1)
        for tok in raw[:1024].decode("ascii").split()
        if ":" in tok
    )
    nt = int(fields["t"])
    n_nodes = int(fields["x"]) * int(fields.get("y", "1")) * int(fields.get("z", "1"))
    org_t = float(fields.get("org_t", "0"))
    inc_t = float(fields["inc_t"])
    clock = org_t + np.arange(nt, dtype=np.float64) * inc_t
    arr = np.frombuffer(raw[1024:], dtype="<f4").reshape(nt, n_nodes).astype(np.float64)
    return clock, arr


def _first_crossings_numpy(clock, arr, level, up):
    a = arr[:-1]
    b = arr[1:]
    hit = (a < level) & (b >= level) if up else (a > level) & (b <= level)
    out = np.full(arr.shape[1], np.nan, dtype=np.float64)
    has = hit.any(axis=0)
    idx = np.argmax(hit[:, has], axis=0)
    cols = np.where(has)[0]
    va = a[idx, cols]
    vb = b[idx, cols]
    t0 = clock[idx]
    t1 = clock[idx + 1]
    out[cols] = t0 + (t1 - t0) * (level - va) / (vb - va)
    return out


@unittest.skipIf(np is None, "NumPy is not installed in this environment")
class TestCA28IndependentNumPy(unittest.TestCase):
    def test_gradient_numpy_matches_oracle(self):
        folder = oracle.PUBLIC / "gradient"
        bands = defaultdict(list)
        with (folder / "nodes.csv").open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["direct_stimulus"].strip().lower() == "false":
                    bands[row["band"]].append(int(row["node"]))

        rc, ra = _read_igb_numpy(folder / "region_vm.igb")
        gc, ga = _read_igb_numpy(folder / "gradient_vm.igb")
        rd = _first_crossings_numpy(rc, ra, -75.0, True)
        rr = _first_crossings_numpy(rc, ra, -75.0, False)
        gd = _first_crossings_numpy(gc, ga, -75.0, True)
        gr = _first_crossings_numpy(gc, ga, -75.0, False)

        out_bands = {}
        for name in ("band_0", "band_1", "band_2", "band_3"):
            idx = np.array(bands[name], dtype=int)
            r_dur = rr[idx] - rd[idx]
            g_dur = gr[idx] - gd[idx]
            r_dur_med = float(np.median(r_dur))
            g_dur_med = float(np.median(g_dur))
            out_bands[name] = {
                "node_count": int(len(idx)),
                "region_depol_median_ms": float(np.median(rd[idx])),
                "gradient_depol_median_ms": float(np.median(gd[idx])),
                "region_repol_median_ms": float(np.median(rr[idx])),
                "gradient_repol_median_ms": float(np.median(gr[idx])),
                "region_duration_median_ms": r_dur_med,
                "gradient_duration_median_ms": g_dur_med,
                "diff_of_medians_ms": g_dur_med - r_dur_med,
                "median_of_diffs_ms": float(np.median(g_dur - r_dur)),
            }

        reg_disp = (
            out_bands["band_0"]["region_duration_median_ms"]
            - out_bands["band_3"]["region_duration_median_ms"]
        )
        grad_disp = (
            out_bands["band_0"]["gradient_duration_median_ms"]
            - out_bands["band_3"]["gradient_duration_median_ms"]
        )
        answer = {
            "bands": out_bands,
            "region_dispersion_ms": reg_disp,
            "gradient_dispersion_ms": grad_disp,
            "gradient_reduces_dispersion": grad_disp < reg_disp,
            "sign_reversal": (
                out_bands["band_0"]["median_of_diffs_ms"] < 0
                and out_bands["band_3"]["median_of_diffs_ms"] > 0
            ),
        }
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "answer.json").write_text(json.dumps(answer), encoding="utf-8")
            self.assertTrue(oracle.grade("gradient", ws))

    def test_stretch_numpy_matches_oracle(self):
        folder = oracle.PUBLIC / "stretch"
        rows = defaultdict(list)
        with (folder / "em_beats.csv").open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                rows[(row["stress_model"], row["stretch"])].append(
                    (
                        float(row["time_ms"]) - float(row["stimulus_ms"]),
                        float(row["Vm_mV"]),
                        float(row["Tension_kPa"]),
                    )
                )

        def measure_np(t, y, peak_end, onset_level, fractions):
            order = np.argsort(t)
            t = t[order]
            y = y[order]
            baseline = float(np.mean(y[(t >= -10.0) & (t < 0.0)]))
            pmask = (t >= 0.0) & (t <= peak_end)
            p_indices = np.where(pmask)[0]
            p_idx = int(p_indices[int(np.argmax(y[p_indices]))])
            peak_t = float(t[p_idx])
            peak = float(y[p_idx])
            amp = peak - baseline
            a, b = y[:-1], y[1:]
            up = np.where((a < onset_level) & (b >= onset_level))[0]
            onset = None
            for i in up:
                x = float(t[i] + (t[i + 1] - t[i]) * (onset_level - y[i]) / (y[i + 1] - y[i]))
                if 0.0 <= x <= peak_t:
                    onset = x
                    break
            durs = []
            for frac in fractions:
                target = peak - frac * amp
                down = np.where((a > target) & (b <= target))[0]
                dur = None
                for i in down:
                    x = float(t[i] + (t[i + 1] - t[i]) * (target - y[i]) / (y[i + 1] - y[i]))
                    if x > peak_t and float(np.max(y[i + 1 :])) <= target:
                        dur = x - onset
                        break
                durs.append(dur)
            return baseline, amp, peak_t, onset, durs

        models = {}
        apd80s, apd90s = [], []
        for m in ("stress_niederer11", "stress_land17"):
            models[m] = {}
            for lam in ("0.85", "1.00", "1.15"):
                arr = np.array(rows[(m, lam)], dtype=np.float64)
                _, _, _, _, v_durs = measure_np(arr[:, 0], arr[:, 1], 30.0, -20.0, (0.8, 0.9))
                t_base, t_amp, t_pkt, t_on, t_durs = measure_np(arr[:, 0], arr[:, 2], 300.0, 10.0, (0.5, 0.8))
                apd80s.append(v_durs[0])
                apd90s.append(v_durs[1])
                models[m][lam] = {
                    "vm_apd80_ms": v_durs[0],
                    "vm_apd90_ms": v_durs[1],
                    "tension_baseline_kpa": t_base,
                    "tension_amplitude_kpa": t_amp,
                    "tension_peak_time_ms": t_pkt,
                    "tension_onset_ms": t_on,
                    "tension_dur50_ms": t_durs[0],
                    "tension_dur80_ms": t_durs[1],
                }

        shifts = {
            m: models[m]["1.15"]["tension_peak_time_ms"]
            - models[m]["0.85"]["tension_peak_time_ms"]
            for m in ("stress_niederer11", "stress_land17")
        }
        answer = {
            "models": models,
            "summary": {
                "vm_stretch_invariant": (max(apd80s) - min(apd80s) <= 0.01 and max(apd90s) - min(apd90s) <= 0.01),
                "both_frank_starling": all(
                    models[m]["0.85"]["tension_amplitude_kpa"]
                    < models[m]["1.00"]["tension_amplitude_kpa"]
                    < models[m]["1.15"]["tension_amplitude_kpa"]
                    for m in ("stress_niederer11", "stress_land17")
                ),
                "peak_time_shift_ms": shifts,
                "opposite_peak_time_trend": shifts["stress_niederer11"] * shifts["stress_land17"] < 0,
                "land17_elevated_diastolic_at_1p15": (
                    models["stress_land17"]["1.15"]["tension_baseline_kpa"]
                    - models["stress_niederer11"]["1.15"]["tension_baseline_kpa"]
                    >= 5.0
                ),
            },
        }
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "answer.json").write_text(json.dumps(answer), encoding="utf-8")
            self.assertTrue(oracle.grade("stretch", ws))


if __name__ == "__main__":
    unittest.main()
