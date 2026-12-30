"""Independent CA-31 end-to-end oracle using only the Python standard library."""

import hashlib
import json
import math
from pathlib import Path
import struct

PUBLIC = Path(__file__).resolve().parent / "public"
REFERENCES = Path(__file__).resolve().parent / "references"

PINS = {
    "pacing": {
        "task.md": "50de07e5fcd68bc6c187d6967a629ded0e914ae932f167494360a9113f167bc5",
    },
    "contrast": {
        "task.md": "ce83fc782305507f5738f74cc9b44fd1ac969ede170b32fbabe0b3692f31af2d",
    },
}

REF_PINS = {
    "pacing": {
        "slow": {
            "cell.Vm.bin": "455f02a73dc76d4642646b6dea4594074be3de6412dfc11c69efb9adc52fafb7",
            "cell.t.bin": "7eb08a44ea8036ae857fc5a27fc0a3b57233a8b02edc8f6e9a6144a9f61477de",
            "cell_header.txt": "70a2e7e2dc5e1d5a888eb53f9a9e8a1f34e4fbcf0a7a0a207cc3b4dd4c3803cf",
        },
        "fast": {
            "cell.Vm.bin": "0cd4e6e9bc177be074898e70538c64af46e6796bf2887a71ce75ceb83a856a70",
            "cell.t.bin": "7ea7e380b23be7c7f9951e1ed945e446a41a4bd95df7a38505227a6a56bf9c72",
            "cell_header.txt": "a9f60e637e198e09be16099adfa1b1a8146f7bb6d0711a906dd4d0ba81aaaea4",
        },
    },
    "contrast": {
        "baseline": {
            "cell.Vm.bin": "01e824729b0d9e0ae35443bcc58c041ded07700a930f80a44929deddc42ada49",
            "cell.t.bin": "ff99f953fe835007cef1d494e43ee4939a8eca06b19b0c18a884f62fd6ba9174",
            "cell_header.txt": "f65cfebc675ed59c8caa03b7c957a2bd590d6f1c9120f0e62e8720519b72eabd",
        },
        "blocked": {
            "cell.Vm.bin": "0e19dc1044def31a50c1ddabe6f93a01c84ee67bf919b168151b2309d47a4a1b",
            "cell.t.bin": "ff99f953fe835007cef1d494e43ee4939a8eca06b19b0c18a884f62fd6ba9174",
            "cell_header.txt": "f65cfebc675ed59c8caa03b7c957a2bd590d6f1c9120f0e62e8720519b72eabd",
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


def _measure_beat(t_all, v_all, stimulus_ms, bcl_ms):
    hi = bcl_ms - 10.0
    t = []
    v = []
    for ti, vi in zip(t_all, v_all):
        tr = ti - stimulus_ms
        if -10.0 <= tr <= hi:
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
    trains = {}
    for name, bcl in (("slow", 800.0), ("fast", 350.0)):
        t, v = _read_bench_trace(root / name)
        b1 = _measure_beat(t, v, 20.0, bcl)
        b4 = _measure_beat(t, v, 20.0 + 3.0 * bcl, bcl)
        trains[name] = {
            "beat1": b1,
            "beat4": b4,
            "apd90_beat4_minus_beat1_ms": b4["apd90_ms"] - b1["apd90_ms"],
        }
    s4 = trains["slow"]["beat4"]
    f4 = trains["fast"]["beat4"]
    d_90 = f4["apd90_ms"] - s4["apd90_ms"]
    return {
        "trains": trains,
        "restitution": {
            "delta_baseline_mv": f4["baseline_mv"] - s4["baseline_mv"],
            "delta_apd80_ms": f4["apd80_ms"] - s4["apd80_ms"],
            "delta_apd90_ms": d_90,
            "fast_shortens_apd90": d_90 < 0,
            "opposite_train_adaptation": (
                trains["slow"]["apd90_beat4_minus_beat1_ms"]
                * trains["fast"]["apd90_beat4_minus_beat1_ms"]
                < 0
            ),
        },
    }


def _compute_contrast(root):
    conditions = {}
    for name in ("baseline", "blocked"):
        t, v = _read_bench_trace(root / name)
        b1 = _measure_beat(t, v, 20.0, 400.0)
        b4 = _measure_beat(t, v, 1220.0, 400.0)
        conditions[name] = {
            "beat1_apd90_ms": b1["apd90_ms"],
            "beat4": b4,
            "apd90_beat4_minus_beat1_ms": b4["apd90_ms"] - b1["apd90_ms"],
        }
    base4 = conditions["baseline"]["beat4"]
    blk4 = conditions["blocked"]["beat4"]
    d_pk = blk4["peak_mv"] - base4["peak_mv"]
    d_on = blk4["onset_ms"] - base4["onset_ms"]
    d_80 = blk4["apd80_ms"] - base4["apd80_ms"]
    d_90 = blk4["apd90_ms"] - base4["apd90_ms"]
    return {
        "conditions": conditions,
        "contrast": {
            "delta_peak_mv": d_pk,
            "delta_onset_ms": d_on,
            "delta_apd80_ms": d_80,
            "delta_apd90_ms": d_90,
            "peak_reduced": d_pk < 0,
            "onset_delayed": d_on > 0,
            "apd90_shortened": d_90 < 0,
            "opposite_train_adaptation": (
                conditions["baseline"]["apd90_beat4_minus_beat1_ms"]
                * conditions["blocked"]["apd90_beat4_minus_beat1_ms"]
                < 0
            ),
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
