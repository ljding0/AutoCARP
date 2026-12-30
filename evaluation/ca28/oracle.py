"""Independent CA-28 public oracle using only the Python standard library."""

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
    "gradient": {
        "gradient_vm.igb": "b0d1fb3ed315e7a6a4b166abe1f19e45ec5c209d15533f3385b5254830c57680",
        "nodes.csv": "6dc75a83b4a8084472f4a23cc8a8214363108894c1064cf365183c02f01053b3",
        "region_vm.igb": "d4eb86b0df014b377c8419ba97a09ed9d5edfe47f6a90dc96845d92c7d09f680",
        "task.md": "4db69017b8ecdf5aa7bd521a88decb341970439e08ee9762f8cfb45028b0ab42",
    },
    "stretch": {
        "em_beats.csv": "66bab4275d9db01e96436b51b47680c79278ecda15864a54bab7c0a4e5b5706b",
        "task.md": "9d254733bb2f17b3f625d132919a662dfb3eb669d4d28cbca341b6bf1be454cd",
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
    nx = int(fields["x"])
    ny = int(fields.get("y", "1"))
    nz = int(fields.get("z", "1"))
    nt = int(fields["t"])
    n_nodes = nx * ny * nz
    org_t = float(fields.get("org_t", "0"))
    inc_t = float(fields["inc_t"])
    clock = [org_t + k * inc_t for k in range(nt)]
    frames = list(struct.iter_unpack(f"<{n_nodes}f", data[1024:]))
    if len(frames) != nt:
        raise ValueError("Truncated IGB recording")
    return clock, frames


def gradient(folder):
    bands = defaultdict(list)
    with (folder / "nodes.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["direct_stimulus"].strip().lower() == "false":
                bands[row["band"]].append(int(row["node"]))

    reg_clock, reg_frames = _read_igb(folder / "region_vm.igb")
    grad_clock, grad_frames = _read_igb(folder / "gradient_vm.igb")
    reg_signals = list(zip(*reg_frames))
    grad_signals = list(zip(*grad_frames))

    def first_cross(clock, signals, level, up):
        return [
            next((x for _, x in crossings(clock, sig, level, up)), None)
            for sig in signals
        ]

    reg_dep = first_cross(reg_clock, reg_signals, -75.0, True)
    reg_rep = first_cross(reg_clock, reg_signals, -75.0, False)
    grad_dep = first_cross(grad_clock, grad_signals, -75.0, True)
    grad_rep = first_cross(grad_clock, grad_signals, -75.0, False)

    out_bands = {}
    for name in ("band_0", "band_1", "band_2", "band_3"):
        nodes = bands[name]
        n = len(nodes)
        r_d = [reg_dep[i] for i in nodes if reg_dep[i] is not None]
        g_d = [grad_dep[i] for i in nodes if grad_dep[i] is not None]
        r_r = [reg_rep[i] for i in nodes if reg_rep[i] is not None]
        g_r = [grad_rep[i] for i in nodes if grad_rep[i] is not None]

        r_dep_med = median(r_d) if len(r_d) == n else None
        g_dep_med = median(g_d) if len(g_d) == n else None
        r_rep_med = median(r_r) if len(r_r) == n else None
        g_rep_med = median(g_r) if len(g_r) == n else None

        r_dur = [
            reg_rep[i] - reg_dep[i]
            for i in nodes
            if reg_rep[i] is not None and reg_dep[i] is not None
        ]
        g_dur = [
            grad_rep[i] - grad_dep[i]
            for i in nodes
            if grad_rep[i] is not None and grad_dep[i] is not None
        ]
        r_dur_med = median(r_dur) if len(r_dur) == n else None
        g_dur_med = median(g_dur) if len(g_dur) == n else None
        diff_of_meds = (
            g_dur_med - r_dur_med
            if g_dur_med is not None and r_dur_med is not None
            else None
        )
        diffs = [
            (grad_rep[i] - grad_dep[i]) - (reg_rep[i] - reg_dep[i])
            for i in nodes
            if None not in (grad_rep[i], grad_dep[i], reg_rep[i], reg_dep[i])
        ]
        med_of_diffs = median(diffs) if len(diffs) == n else None

        out_bands[name] = {
            "node_count": n,
            "region_depol_median_ms": r_dep_med,
            "gradient_depol_median_ms": g_dep_med,
            "region_repol_median_ms": r_rep_med,
            "gradient_repol_median_ms": g_rep_med,
            "region_duration_median_ms": r_dur_med,
            "gradient_duration_median_ms": g_dur_med,
            "diff_of_medians_ms": diff_of_meds,
            "median_of_diffs_ms": med_of_diffs,
        }

    reg_disp = (
        out_bands["band_0"]["region_duration_median_ms"]
        - out_bands["band_3"]["region_duration_median_ms"]
    )
    grad_disp = (
        out_bands["band_0"]["gradient_duration_median_ms"]
        - out_bands["band_3"]["gradient_duration_median_ms"]
    )
    return {
        "bands": out_bands,
        "region_dispersion_ms": reg_disp,
        "gradient_dispersion_ms": grad_disp,
        "gradient_reduces_dispersion": grad_disp < reg_disp,
        "sign_reversal": (
            out_bands["band_0"]["median_of_diffs_ms"] < 0
            and out_bands["band_3"]["median_of_diffs_ms"] > 0
        ),
    }


def _measure_beat(samples, peak_end, onset_level, min_amplitude, fractions):
    ordered = sorted(samples, key=lambda x: x[0])
    t, v = zip(*ordered)
    base_vals = [y for x, y in zip(t, v) if -10.0 <= x < 0.0]
    baseline = sum(base_vals) / len(base_vals)
    peak_idx = max(
        (i for i, x in enumerate(t) if 0.0 <= x <= peak_end),
        key=lambda i: (v[i], -i),
    )
    peak_time = t[peak_idx]
    peak = v[peak_idx]
    amplitude = peak - baseline
    if amplitude < min_amplitude:
        return {
            "baseline": baseline,
            "amplitude": amplitude,
            "peak_time": peak_time,
            "onset": None,
            "durations": [None for _ in fractions],
        }
    onset = next(
        (x for _, x in crossings(t, v, onset_level, True) if 0.0 <= x <= peak_time),
        None,
    )
    if onset is None:
        return {
            "baseline": baseline,
            "amplitude": amplitude,
            "peak_time": peak_time,
            "onset": None,
            "durations": [None for _ in fractions],
        }
    durations = []
    for frac in fractions:
        target = peak - frac * amplitude
        dur = None
        for idx, x in crossings(t, v, target, False):
            if x > peak_time and max(v[idx:]) <= target:
                dur = x - onset
                break
        durations.append(dur)
    return {
        "baseline": baseline,
        "amplitude": amplitude,
        "peak_time": peak_time,
        "onset": onset,
        "durations": durations,
    }


def stretch(folder):
    vm_groups = defaultdict(list)
    ten_groups = defaultdict(list)
    with (folder / "em_beats.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = (row["stress_model"], row["stretch"])
            t_rel = float(row["time_ms"]) - float(row["stimulus_ms"])
            vm_groups[key].append((t_rel, float(row["Vm_mV"])))
            ten_groups[key].append((t_rel, float(row["Tension_kPa"])))

    models = {}
    all_apd80 = []
    all_apd90 = []
    for model_name in ("stress_niederer11", "stress_land17"):
        models[model_name] = {}
        for lam in ("0.85", "1.00", "1.15"):
            vm = _measure_beat(
                vm_groups[model_name, lam],
                peak_end=30.0,
                onset_level=-20.0,
                min_amplitude=70.0,
                fractions=(0.8, 0.9),
            )
            ten = _measure_beat(
                ten_groups[model_name, lam],
                peak_end=300.0,
                onset_level=10.0,
                min_amplitude=10.0,
                fractions=(0.5, 0.8),
            )
            all_apd80.append(vm["durations"][0])
            all_apd90.append(vm["durations"][1])
            models[model_name][lam] = {
                "vm_apd80_ms": vm["durations"][0],
                "vm_apd90_ms": vm["durations"][1],
                "tension_baseline_kpa": ten["baseline"],
                "tension_amplitude_kpa": ten["amplitude"],
                "tension_peak_time_ms": ten["peak_time"],
                "tension_onset_ms": ten["onset"],
                "tension_dur50_ms": ten["durations"][0],
                "tension_dur80_ms": ten["durations"][1],
            }

    shifts = {
        m: models[m]["1.15"]["tension_peak_time_ms"]
        - models[m]["0.85"]["tension_peak_time_ms"]
        for m in ("stress_niederer11", "stress_land17")
    }
    summary = {
        "vm_stretch_invariant": (
            max(all_apd80) - min(all_apd80) <= 0.01
            and max(all_apd90) - min(all_apd90) <= 0.01
        ),
        "both_frank_starling": all(
            models[m]["0.85"]["tension_amplitude_kpa"]
            < models[m]["1.00"]["tension_amplitude_kpa"]
            < models[m]["1.15"]["tension_amplitude_kpa"]
            for m in ("stress_niederer11", "stress_land17")
        ),
        "peak_time_shift_ms": shifts,
        "opposite_peak_time_trend": (
            shifts["stress_niederer11"] * shifts["stress_land17"] < 0
        ),
        "land17_elevated_diastolic_at_1p15": (
            models["stress_land17"]["1.15"]["tension_baseline_kpa"]
            - models["stress_niederer11"]["1.15"]["tension_baseline_kpa"]
            >= 5.0
        ),
    }
    return {"models": models, "summary": summary}


def reference(task):
    folder = PUBLIC / task
    if {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in folder.iterdir()
        if p.is_file() and not p.is_symlink()
    } != PINS[task]:
        raise ValueError("Original public packet changed")
    return {"gradient": gradient, "stretch": stretch}[task](folder)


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
