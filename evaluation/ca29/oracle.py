"""Independent CA-29 public oracle using only the Python standard library."""

import csv
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
from statistics import median
import struct

PUBLIC = Path(__file__).resolve().parent / "public"
PINS = {
    "mapping": {
        "nodes.csv": "9774d881cd78213d44e072280d0d28dd2adf01752522c63c298c9b2fe0bf36bd",
        "phie.igb": "6db3bb595ae796a12efe709827861301d864c57a7e51a0884cb80a76b638a3f2",
        "task.md": "7d234c218502d42c03bb017c444ce161021210551f122c3bd75669f388a23e75",
        "vm.igb": "2845411a3d06de91d2b4da7176144767ceddd6fdaca56ce7253aa18cf8d93967",
    },
    "population": {
        "population_beats.csv": "909690e7c4f727c473463f986539c11c31a9d4330619bf3a76dbb5dbbfaade6c",
        "task.md": "983222c7aa084752072ec2f18f9f74d141eb3c5b9dd59d2fb3fa0749875a3091",
    },
}


def crossings(t, v, level, up):
    for i, (a, b) in enumerate(zip(v, v[1:])):
        if a < level <= b if up else a > level >= b:
            yield i + 1, t[i] + (t[i + 1] - t[i]) * (level - a) / (b - a)


def _read_igb(path):
    data = path.read_bytes()
    header = data[:1024].decode("ascii")
    fields = {}
    for item in header.split():
        if ":" in item:
            k, v = item.split(":", 1)
            fields[k] = v
    if fields.get("type") != "float" or fields.get("systeme") != "little_endian":
        raise ValueError("Unsupported IGB binary format")
    if fields.get("unites") != "mV" or fields.get("unites_t") != "ms":
        raise ValueError("Unexpected IGB units")
    n_nodes = int(fields["x"]) * int(fields.get("y", "1")) * int(fields.get("z", "1"))
    nt = int(fields["t"])
    org_t = float(fields.get("org_t", "0"))
    inc_t = float(fields["inc_t"])
    clock = [org_t + k * inc_t for k in range(nt)]
    frames = list(struct.iter_unpack(f"<{n_nodes}f", data[1024:]))
    if len(frames) != nt:
        raise ValueError("Truncated IGB recording")
    return clock, frames


def mapping(folder):
    zones = defaultdict(list)
    with (folder / "nodes.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            zones[row["zone"]].append(int(row["node"]))

    vm_clock, vm_frames = _read_igb(folder / "vm.igb")
    phie_clock, phie_frames = _read_igb(folder / "phie.igb")
    vm_sigs = list(zip(*vm_frames))
    phie_sigs = list(zip(*phie_frames))

    def first_cross(clock, sigs, level, up):
        return [
            next((x for _, x in crossings(clock, sig, level, up)), None)
            for sig in sigs
        ]

    vm_act = first_cross(vm_clock, vm_sigs, -10.0, True)
    vm_rep = first_cross(vm_clock, vm_sigs, -70.0, False)
    phie_act = first_cross(phie_clock, phie_sigs, -10.0, False)

    out_zones = {}
    for name in ("zone_0", "zone_1", "zone_2", "zone_3"):
        nodes = zones[name]
        n = len(nodes)
        mc = math.ceil(0.8 * n)
        va = [vm_act[i] for i in nodes if vm_act[i] is not None]
        vr = [vm_rep[i] for i in nodes if vm_rep[i] is not None]
        vd = [
            vm_rep[i] - vm_act[i]
            for i in nodes
            if vm_rep[i] is not None and vm_act[i] is not None
        ]
        pa = [phie_act[i] for i in nodes if phie_act[i] is not None]

        va_med = median(va) if len(va) >= mc else None
        vr_med = median(vr) if len(vr) >= mc else None
        vd_med = median(vd) if len(vd) >= mc else None
        p_elig = len(pa) >= mc
        pa_med = median(pa) if p_elig else None
        diff = (
            pa_med - va_med
            if pa_med is not None and va_med is not None
            else None
        )
        out_zones[name] = {
            "node_count": n,
            "min_count": mc,
            "vm_act_count": len(va),
            "vm_act_median_ms": va_med,
            "vm_rep_count": len(vr),
            "vm_rep_median_ms": vr_med,
            "vm_threshold_duration_median_ms": vd_med,
            "phie_act_count": len(pa),
            "phie_act_missing": n - len(pa),
            "phie_eligible": p_elig,
            "phie_act_median_ms": pa_med,
            "phie_minus_vm_act_median_ms": diff,
        }

    z_names = ("zone_0", "zone_1", "zone_2", "zone_3")
    va_meds = [out_zones[z]["vm_act_median_ms"] for z in z_names]
    summary = {
        "all_zones_vm_complete": all(
            out_zones[z]["vm_act_count"] == out_zones[z]["node_count"]
            and out_zones[z]["vm_rep_count"] == out_zones[z]["node_count"]
            for z in z_names
        ),
        "vm_propagates_left_to_right": (
            all(x is not None for x in va_meds)
            and all(a < b for a, b in zip(va_meds, va_meds[1:]))
        ),
        "ineligible_phie_zones": sorted(
            z for z in z_names if not out_zones[z]["phie_eligible"]
        ),
        "phie_leads_vm_in_eligible_zones": all(
            out_zones[z]["phie_minus_vm_act_median_ms"] is not None
            and out_zones[z]["phie_minus_vm_act_median_ms"] < 0
            for z in z_names
            if out_zones[z]["phie_eligible"]
        ),
    }
    return {"zones": out_zones, "summary": summary}


def population(folder):
    groups = defaultdict(list)
    with (folder / "population_beats.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            groups[row["cell_id"]].append(
                (float(row["time_ms"]) - float(row["stimulus_ms"]), float(row["Vm_mV"]))
            )

    cells = {}
    for cid in sorted(groups):
        ordered = sorted(groups[cid], key=lambda x: x[0])
        t, v = zip(*ordered)
        base_vals = [y for x, y in zip(t, v) if -1.0 <= x < 0.0]
        baseline = sum(base_vals) / len(base_vals)
        p_idx = max(
            (i for i, x in enumerate(t) if 0.0 <= x <= 60.0),
            key=lambda i: (v[i], -i),
        )
        peak_time = t[p_idx]
        peak = v[p_idx]
        amplitude = peak - baseline
        onset = next(
            (x for _, x in crossings(t, v, -20.0, True) if 0.0 <= x <= peak_time),
            None,
        )
        captured = amplitude >= 100.0 and onset is not None
        apd80 = None
        apd90 = None
        if captured:
            durs = []
            for frac in (0.8, 0.9):
                target = peak - frac * amplitude
                dur = None
                for idx, x in crossings(t, v, target, False):
                    if x > peak_time and max(v[idx:]) <= target:
                        dur = x - onset
                        break
                durs.append(dur)
            apd80, apd90 = durs
        complete = captured and apd80 is not None and apd90 is not None
        cells[cid] = {
            "captured": captured,
            "complete": complete,
            "amplitude_mv": amplitude,
            "peak_mv": peak,
            "peak_time_ms": peak_time,
            "onset_ms": onset,
            "apd80_ms": apd80,
            "apd90_ms": apd90,
        }

    summary = {
        "captured_count": sum(1 for c in cells.values() if c["captured"]),
        "uncaptured_cells": sorted(
            cid for cid, c in cells.items() if not c["captured"]
        ),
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
        "apd90_span_at_gna1p0_ms": (
            cells["cell_GNa1.0_Gsi2.0"]["apd90_ms"]
            - cells["cell_GNa1.0_Gsi0.5"]["apd90_ms"]
        ),
        "onset_slows_with_lower_gna_at_gsi2p0": (
            cells["cell_GNa1.0_Gsi2.0"]["onset_ms"]
            < cells["cell_GNa0.5_Gsi2.0"]["onset_ms"]
            < cells["cell_GNa0.1_Gsi2.0"]["onset_ms"]
        ),
    }
    return {"cells": cells, "summary": summary}


def reference(task):
    folder = PUBLIC / task
    if {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in folder.iterdir()
        if p.is_file() and not p.is_symlink()
    } != PINS[task]:
        raise ValueError("Original public packet changed")
    return {"mapping": mapping, "population": population}[task](folder)


def unique(items):
    obj = dict(items)
    if len(items) != len(obj):
        raise ValueError("duplicate key")
    return obj


def finite(token):
    number = float(token)
    if not math.isfinite(number):
        raise ValueError("nonfinite number")
    return number


def compare(actual, expected):
    if type(expected) is dict:
        return (
            isinstance(actual, dict)
            and actual.keys() == expected.keys()
            and all(compare(actual[k], v) for k, v in expected.items())
        )
    if type(expected) is list:
        return (
            isinstance(actual, list)
            and len(actual) == len(expected)
            and all(compare(a, b) for a, b in zip(actual, expected))
        )
    if type(expected) in (int, float):
        return type(actual) in (int, float) and (
            actual == expected
            if type(expected) is int
            else abs(actual - expected) <= 0.001
        )
    return type(actual) is type(expected) and actual == expected


def grade(task, workspace):
    expected = reference(task)
    path = Path(workspace) / "answer.json"
    if path.is_symlink() or not path.is_file():
        return False
    try:
        value = json.loads(
            path.read_text(encoding="utf-8"),
            parse_float=finite,
            parse_constant=finite,
            object_pairs_hook=unique,
        )
        return isinstance(value, dict) and all(
            k in value and compare(value[k], target) for k, target in expected.items()
        )
    except (ValueError, OSError, RecursionError, OverflowError):
        return False
