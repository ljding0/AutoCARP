"""Independent CA-32 end-to-end oracle using only the Python standard library."""

import hashlib
import json
import math
from pathlib import Path
import struct

PUBLIC = Path(__file__).resolve().parent / "public"
REFERENCES = Path(__file__).resolve().parent / "references"

PINS = {
    "pacing": {
        "task.md": "1d66fd223d3db843c569782879567213400c7cc5639ddea703488ca41490d8cd",
    },
    "contrast": {
        "task.md": "335d0d31ac110a3d29c5efdedb3cf4f2c6d21b4e6f5a5d110dc843b470ca66c3",
    },
}

REF_PINS = {
    "pacing": {
        "slow": {
            "cell.Vm.bin": "b08e55021d75d5a7d8279f74c5bc76c0fc94e088ae2248e9304bdd2ef1cc80e3",
            "cell.t.bin": "25d1ef884d77e3eed56e584d18560a177ba39e0224385704a8bd8fba1fc45531",
            "cell_header.txt": "189dff3f5463248729ee0990c67c535e1b81b0ed056d3dd19de83f42352728e3",
        },
        "fast": {
            "cell.Vm.bin": "4991b1172cc8c892da854eb3f89dac564915ee131ed52f57781e0728ddacc9bd",
            "cell.t.bin": "ff99f953fe835007cef1d494e43ee4939a8eca06b19b0c18a884f62fd6ba9174",
            "cell_header.txt": "8408c086e8b96e5bec242b834987b39b8f00915709cd565944fde30869555794",
        },
    },
    "contrast": {
        "baseline": {
            "cell.Vm.bin": "018120d842a7a58811c32b412353fc863fb3849400b3d5e8cee7cfa4ddb23cb5",
            "cell.t.bin": "25d1ef884d77e3eed56e584d18560a177ba39e0224385704a8bd8fba1fc45531",
            "cell_header.txt": "10438a2e72b18d85cf3cc16256ed1d3a5a75a4d1b9d6dfe9ccb1136bf8cb0949",
        },
        "perturbed": {
            "cell.Vm.bin": "2c77fbea6979bae9796cfd3783ff3dac7e1a0b97d6c05f148b9b8ec88a6dc21a",
            "cell.t.bin": "25d1ef884d77e3eed56e584d18560a177ba39e0224385704a8bd8fba1fc45531",
            "cell_header.txt": "10438a2e72b18d85cf3cc16256ed1d3a5a75a4d1b9d6dfe9ccb1136bf8cb0949",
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
    for name, bcl in (("slow", 1000.0), ("fast", 400.0)):
        t, v = _read_bench_trace(root / name)
        beats = [_measure_beat(t, v, 20.0 + k * bcl, bcl) for k in range(4)]
        apd90s = [b["apd90_ms"] for b in beats]
        trains[name] = {
            "beat_apd90_ms": apd90s,
            "beat4": beats[3],
            "apd90_beat4_minus_beat1_ms": apd90s[3] - apd90s[0],
        }
    s4 = trains["slow"]["beat4"]
    f4 = trains["fast"]["beat4"]
    d_pk = f4["peak_mv"] - s4["peak_mv"]
    d_80 = f4["apd80_ms"] - s4["apd80_ms"]
    d_90 = f4["apd90_ms"] - s4["apd90_ms"]
    fb = trains["fast"]["beat_apd90_ms"]
    return {
        "trains": trains,
        "restitution": {
            "delta_peak_mv": d_pk,
            "delta_apd80_ms": d_80,
            "delta_apd90_ms": d_90,
            "fast_shortens_apd90": d_90 < -10.0,
            "fast_reduces_peak": d_pk < -1.0,
            "fast_alternates": (fb[1] < fb[0]) and (fb[2] > fb[1]) and (fb[3] < fb[2]),
            "opposite_train_adaptation": (
                trains["slow"]["apd90_beat4_minus_beat1_ms"]
                * trains["fast"]["apd90_beat4_minus_beat1_ms"]
                < 0
            ),
        },
    }


def _compute_contrast(root):
    conditions = {}
    for name in ("baseline", "perturbed"):
        t, v = _read_bench_trace(root / name)
        b1 = _measure_beat(t, v, 20.0, 1000.0)
        b4 = _measure_beat(t, v, 3020.0, 1000.0)
        b4_with_tri = dict(b4, triangulation_ms=b4["apd90_ms"] - b4["apd80_ms"])
        conditions[name] = {
            "beat1_apd90_ms": b1["apd90_ms"],
            "beat4": b4_with_tri,
            "apd90_beat4_minus_beat1_ms": b4["apd90_ms"] - b1["apd90_ms"],
        }
    base4 = conditions["baseline"]["beat4"]
    pert4 = conditions["perturbed"]["beat4"]
    d_on = pert4["onset_ms"] - base4["onset_ms"]
    d_80 = pert4["apd80_ms"] - base4["apd80_ms"]
    d_90 = pert4["apd90_ms"] - base4["apd90_ms"]
    d_tri = pert4["triangulation_ms"] - base4["triangulation_ms"]
    return {
        "conditions": conditions,
        "contrast": {
            "delta_onset_ms": d_on,
            "delta_apd80_ms": d_80,
            "delta_apd90_ms": d_90,
            "delta_triangulation_ms": d_tri,
            "apd90_prolonged": d_90 > 20.0,
            "triangulation_increased": d_tri > 1.0,
            "onset_delayed": d_on > 0.05,
            "stronger_train_shortening": (
                conditions["perturbed"]["apd90_beat4_minus_beat1_ms"]
                < conditions["baseline"]["apd90_beat4_minus_beat1_ms"] - 10.0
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
