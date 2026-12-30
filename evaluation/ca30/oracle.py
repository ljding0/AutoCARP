"""Independent CA-30 end-to-end oracle using only the Python standard library."""

import hashlib
import json
import math
from pathlib import Path
import struct

PUBLIC = Path(__file__).resolve().parent / "public"
REFERENCES = Path(__file__).resolve().parent / "references"

PINS = {
    "pacing": {
        "task.md": "b016053d3e6a3cb980507262fcdbda3178da55487056d1ee703027447942275f",
    },
    "contrast": {
        "task.md": "d99f9234464968bc568ca060a2b7aca92edb8f93285ced0317acedc484fb66c0",
    },
}

REF_PINS = {
    "pacing": {
        "pacing": {
            "cell.Vm.bin": "86fdc28cb6f43b8c1bb1a083705a5d60fe30504a1cb5237b6f2937a689727ae8",
            "cell.t.bin": "06dbdf42a0fe3350cd8141defa5ca92990d4844f3bf533d6f1ee5df766e19efa",
            "cell_header.txt": "d3faba6d70e816680713a492f1e99f2b7fa9863e88eb1493cfb57a42a71ae0b5",
        },
    },
    "contrast": {
        "control": {
            "cell.Vm.bin": "60de89209cbee3e90d55dc1617ced0e101ec77700001478b3f58e5cad360c11a",
            "cell.t.bin": "5e0924ec4ae801801cc5f532c4439777a9a810c1883ec4e8cd38848d8d43f2dc",
            "cell_header.txt": "18247e60885b0b2d4c12d8f631372c0a2858253d79d5ee26dd1e489894ee3d44",
        },
        "perturbed": {
            "cell.Vm.bin": "17a86fcf2e684460e87d0b60d814c26dc8d1bc9cbd22ed0af9b480bd6904bd21",
            "cell.t.bin": "5e0924ec4ae801801cc5f532c4439777a9a810c1883ec4e8cd38848d8d43f2dc",
            "cell_header.txt": "18247e60885b0b2d4c12d8f631372c0a2858253d79d5ee26dd1e489894ee3d44",
        },
    },
}


def crossings(t, v, level, up):
    for i, (a, b) in enumerate(zip(v, v[1:])):
        if a < level <= b if up else a > level >= b:
            yield i + 1, t[i] + (t[i + 1] - t[i]) * (level - a) / (b - a)


def _read_bench_trace(folder):
    folder = Path(folder)
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Missing trace directory")
    hdr_path = folder / "cell_header.txt"
    t_path = folder / "cell.t.bin"
    v_path = folder / "cell.Vm.bin"
    for p in (hdr_path, t_path, v_path):
        if p.is_symlink() or not p.is_file():
            raise ValueError(f"Missing required trace file: {p.name}")

    lines = [l.strip() for l in hdr_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not lines:
        raise ValueError("Empty cell_header.txt")
    endian = int(lines[0].split()[0])
    if endian not in (0, 1):
        raise ValueError("Invalid endianness flag")
    prefix = ">" if endian else "<"

    counts = {}
    for line in lines[1:]:
        parts = line.split()
        if len(parts) >= 4:
            counts[parts[0]] = (int(parts[2]), int(parts[3]))
    for name in ("cell.t.bin", "cell.Vm.bin"):
        if name not in counts or counts[name][0] != 8:
            raise ValueError(f"Invalid header entry for {name}")
    n = counts["cell.t.bin"][1]
    if counts["cell.Vm.bin"][1] != n or n <= 0:
        raise ValueError("Mismatched sample counts in header")

    t_bytes = t_path.read_bytes()
    v_bytes = v_path.read_bytes()
    if len(t_bytes) != 8 * n or len(v_bytes) != 8 * n:
        raise ValueError("Truncated or oversized binary trace")
    t = struct.unpack(f"{prefix}{n}d", t_bytes)
    v = struct.unpack(f"{prefix}{n}d", v_bytes)
    if not (all(math.isfinite(x) for x in t) and all(math.isfinite(x) for x in v)):
        raise ValueError("Nonfinite trace value")
    return t, v


def _measure_beat(t_all, v_all, stimulus_ms):
    t = []
    v = []
    for ti, vi in zip(t_all, v_all):
        tr = ti - stimulus_ms
        if -10.0 <= tr <= 490.0:
            t.append(tr)
            v.append(vi)
    base_vals = [vi for ti, vi in zip(t, v) if -10.0 <= ti < 0.0]
    baseline = sum(base_vals) / len(base_vals)
    p_idx = max(
        (i for i, ti in enumerate(t) if 0.0 <= ti <= 30.0),
        key=lambda i: (v[i], -i),
    )
    peak_time = t[p_idx]
    peak = v[p_idx]
    amplitude = peak - baseline
    onset = (
        next((x for _, x in crossings(t, v, -20.0, True) if 0.0 <= x <= peak_time), None)
        if amplitude >= 70.0
        else None
    )
    apd80 = apd90 = None
    if onset is not None:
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
    return {
        "baseline_mv": baseline,
        "peak_mv": peak,
        "amplitude_mv": amplitude,
        "onset_ms": onset,
        "apd80_ms": apd80,
        "apd90_ms": apd90,
    }


def _compute_pacing(root):
    t, v = _read_bench_trace(root / "pacing")
    beats = {
        str(k): _measure_beat(t, v, stim)
        for k, stim in ((1, 10.0), (2, 510.0), (3, 1010.0))
    }
    all_cap = all(b["amplitude_mv"] >= 70.0 and b["onset_ms"] is not None for b in beats.values())
    all_comp = all_cap and all(b["apd80_ms"] is not None and b["apd90_ms"] is not None for b in beats.values())
    diff_3_1 = beats["3"]["apd90_ms"] - beats["1"]["apd90_ms"]
    return {
        "beats": beats,
        "summary": {
            "all_captured": all_cap,
            "all_complete": all_comp,
            "apd90_beat3_minus_beat1_ms": diff_3_1,
            "apd90_beat3_exceeds_beat1": diff_3_1 > 0,
            "apd90_non_monotonic": (
                beats["2"]["apd90_ms"] > beats["1"]["apd90_ms"]
                and beats["2"]["apd90_ms"] > beats["3"]["apd90_ms"]
            ),
        },
    }


def _compute_contrast(root):
    ct, cv = _read_bench_trace(root / "control")
    pt, pv = _read_bench_trace(root / "perturbed")
    c = _measure_beat(ct, cv, 510.0)
    p = _measure_beat(pt, pv, 510.0)
    d_pk = p["peak_mv"] - c["peak_mv"]
    d_on = p["onset_ms"] - c["onset_ms"]
    d_80 = p["apd80_ms"] - c["apd80_ms"]
    d_90 = p["apd90_ms"] - c["apd90_ms"]
    return {
        "conditions": {"control": c, "perturbed": p},
        "contrast": {
            "delta_peak_mv": d_pk,
            "delta_onset_ms": d_on,
            "delta_apd80_ms": d_80,
            "delta_apd90_ms": d_90,
            "peak_reduced": d_pk < 0,
            "onset_delayed": d_on > 0,
            "apd90_prolonged": d_90 > 0,
        },
    }


def _check_pins(task):
    pub_folder = PUBLIC / task
    if {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in pub_folder.iterdir()
        if p.is_file() and not p.is_symlink()
    } != PINS[task]:
        raise ValueError("Original public packet changed")
    for sub, expected_hashes in REF_PINS[task].items():
        ref_folder = REFERENCES / sub
        if {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in ref_folder.iterdir()
            if p.is_file() and not p.is_symlink()
        } != expected_hashes:
            raise ValueError(f"Pinned reference traces changed: {sub}")


def reference(task):
    _check_pins(task)
    return {"pacing": _compute_pacing, "contrast": _compute_contrast}[task](REFERENCES)


def verify_traces(task, workspace):
    _check_pins(task)
    ws = Path(workspace)
    for sub in REF_PINS[task]:
        try:
            ref_t, ref_v = _read_bench_trace(REFERENCES / sub)
            got_t, got_v = _read_bench_trace(ws / sub)
        except (ValueError, OSError):
            return False
        if len(got_t) != len(ref_t):
            return False
        if any(abs(a - b) > 1e-9 for a, b in zip(got_t, ref_t)):
            return False
        if any(abs(a - b) > 1e-4 for a, b in zip(got_v, ref_v)):
            return False
    return True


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
    if not verify_traces(task, workspace):
        return False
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
