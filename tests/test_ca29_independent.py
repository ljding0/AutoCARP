"""Independent NumPy verification of CA-29 oracle calculations."""

import csv
from collections import defaultdict
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None

from evaluation.ca29 import oracle


def _read_igb_np(path: Path):
    raw = path.read_bytes()
    fields = dict(
        tok.split(":", 1)
        for tok in raw[:1024].decode("ascii").split()
        if ":" in tok
    )
    nt = int(fields["t"])
    n_nodes = int(fields["x"]) * int(fields.get("y", "1")) * int(fields.get("z", "1"))
    clock = float(fields.get("org_t", "0")) + np.arange(nt, dtype=np.float64) * float(fields["inc_t"])
    arr = np.frombuffer(raw[1024:], dtype="<f4").reshape(nt, n_nodes).astype(np.float64)
    return clock, arr


def _first_cross_np(clock, arr, level, up):
    a, b = arr[:-1], arr[1:]
    hit = (a < level) & (b >= level) if up else (a > level) & (b <= level)
    out = np.full(arr.shape[1], np.nan, dtype=np.float64)
    has = hit.any(axis=0)
    idx = np.argmax(hit[:, has], axis=0)
    cols = np.where(has)[0]
    va, vb = a[idx, cols], b[idx, cols]
    out[cols] = clock[idx] + (clock[idx + 1] - clock[idx]) * (level - va) / (vb - va)
    return out


@unittest.skipIf(np is None, "NumPy is not installed in this environment")
class TestCA29IndependentNumPy(unittest.TestCase):
    def test_mapping_numpy_matches_oracle(self):
        folder = oracle.PUBLIC / "mapping"
        zones = defaultdict(list)
        with (folder / "nodes.csv").open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                zones[row["zone"]].append(int(row["node"]))

        vc, va_arr = _read_igb_np(folder / "vm.igb")
        pc, pa_arr = _read_igb_np(folder / "phie.igb")
        vm_act = _first_cross_np(vc, va_arr, -10.0, True)
        vm_rep = _first_cross_np(vc, va_arr, -70.0, False)
        phie_act = _first_cross_np(pc, pa_arr, -10.0, False)

        out_zones = {}
        for z in ("zone_0", "zone_1", "zone_2", "zone_3"):
            idx = np.array(zones[z], dtype=int)
            n = len(idx)
            mc = math.ceil(0.8 * n)
            va = vm_act[idx][~np.isnan(vm_act[idx])]
            vr = vm_rep[idx][~np.isnan(vm_rep[idx])]
            both = (~np.isnan(vm_act[idx])) & (~np.isnan(vm_rep[idx]))
            vd = vm_rep[idx][both] - vm_act[idx][both]
            pa = phie_act[idx][~np.isnan(phie_act[idx])]
            va_med = float(np.median(va)) if len(va) >= mc else None
            vr_med = float(np.median(vr)) if len(vr) >= mc else None
            vd_med = float(np.median(vd)) if len(vd) >= mc else None
            p_elig = len(pa) >= mc
            pa_med = float(np.median(pa)) if p_elig else None
            out_zones[z] = {
                "node_count": n,
                "min_count": mc,
                "vm_act_count": int(len(va)),
                "vm_act_median_ms": va_med,
                "vm_rep_count": int(len(vr)),
                "vm_rep_median_ms": vr_med,
                "vm_threshold_duration_median_ms": vd_med,
                "phie_act_count": int(len(pa)),
                "phie_act_missing": int(n - len(pa)),
                "phie_eligible": p_elig,
                "phie_act_median_ms": pa_med,
                "phie_minus_vm_act_median_ms": (pa_med - va_med) if (pa_med is not None and va_med is not None) else None,
            }

        z_names = ("zone_0", "zone_1", "zone_2", "zone_3")
        va_meds = [out_zones[z]["vm_act_median_ms"] for z in z_names]
        ans = {
            "zones": out_zones,
            "summary": {
                "all_zones_vm_complete": all(out_zones[z]["vm_act_count"] == out_zones[z]["node_count"] == out_zones[z]["vm_rep_count"] for z in z_names),
                "vm_propagates_left_to_right": all(a < b for a, b in zip(va_meds, va_meds[1:])),
                "ineligible_phie_zones": sorted(z for z in z_names if not out_zones[z]["phie_eligible"]),
                "phie_leads_vm_in_eligible_zones": all(out_zones[z]["phie_minus_vm_act_median_ms"] < 0 for z in z_names if out_zones[z]["phie_eligible"]),
            },
        }
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "answer.json").write_text(json.dumps(ans), encoding="utf-8")
            self.assertTrue(oracle.grade("mapping", ws))

    def test_population_numpy_matches_oracle(self):
        folder = oracle.PUBLIC / "population"
        groups = defaultdict(list)
        with (folder / "population_beats.csv").open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                groups[row["cell_id"]].append(
                    (float(row["time_ms"]) - float(row["stimulus_ms"]), float(row["Vm_mV"]))
                )

        cells = {}
        for cid in sorted(groups):
            arr = np.array(groups[cid], dtype=np.float64)
            order = np.argsort(arr[:, 0])
            t, v = arr[order, 0], arr[order, 1]
            baseline = float(np.mean(v[(t >= -1.0) & (t < 0.0)]))
            p_indices = np.where((t >= 0.0) & (t <= 60.0))[0]
            p_idx = int(p_indices[int(np.argmax(v[p_indices]))])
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
            captured = amp >= 100.0 and onset is not None
            apd80 = apd90 = None
            if captured:
                durs = []
                for frac in (0.8, 0.9):
                    target = peak - frac * amp
                    down = np.where((a > target) & (b <= target))[0]
                    dur = None
                    for i in down:
                        x = float(t[i] + (t[i + 1] - t[i]) * (target - v[i]) / (v[i + 1] - v[i]))
                        if x > peak_t and float(np.max(v[i + 1 :])) <= target:
                            dur = x - onset
                            break
                    durs.append(dur)
                apd80, apd90 = durs
            cells[cid] = {
                "captured": captured,
                "complete": captured and apd80 is not None and apd90 is not None,
                "amplitude_mv": amp,
                "peak_mv": peak,
                "peak_time_ms": peak_t,
                "onset_ms": onset,
                "apd80_ms": apd80,
                "apd90_ms": apd90,
            }

        ans = {
            "cells": cells,
            "summary": {
                "captured_count": sum(1 for c in cells.values() if c["captured"]),
                "uncaptured_cells": sorted(cid for cid, c in cells.items() if not c["captured"]),
                "gsi_rescues_low_gna": (
                    not cells["cell_GNa0.1_Gsi0.5"]["captured"]
                    and not cells["cell_GNa0.1_Gsi1.0"]["captured"]
                    and cells["cell_GNa0.1_Gsi2.0"]["captured"]
                ),
                "apd90_increases_with_gsi": all(
                    cells[f"cell_GNa{gna}_Gsi0.5"]["apd90_ms"]
                    < cells[f"cell_GNa{gna}_Gsi1.0"]["apd90_ms"]
                    < cells[f"cell_GNa{gna}_Gsi2.0"]["apd90_ms"]
                    for gna in ("0.5", "1.0")
                ),
                "apd90_span_at_gna1p0_ms": cells["cell_GNa1.0_Gsi2.0"]["apd90_ms"] - cells["cell_GNa1.0_Gsi0.5"]["apd90_ms"],
                "onset_slows_with_lower_gna_at_gsi2p0": (
                    cells["cell_GNa1.0_Gsi2.0"]["onset_ms"]
                    < cells["cell_GNa0.5_Gsi2.0"]["onset_ms"]
                    < cells["cell_GNa0.1_Gsi2.0"]["onset_ms"]
                ),
            },
        }
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "answer.json").write_text(json.dumps(ans), encoding="utf-8")
            self.assertTrue(oracle.grade("population", ws))


if __name__ == "__main__":
    unittest.main()
