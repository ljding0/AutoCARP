"""CA-24 public artifact decisions. No plugin, model or simulator dependencies."""

import csv
import hashlib
import json
import math
import struct
from collections import defaultdict
from pathlib import Path
from statistics import median

PUBLIC = Path(__file__).resolve().parent / "public"
PINS = {
    "restitution": {
        "recordings.csv": "54522d51337ffeeb27feabc2e2bc7830e090d4f0ebde7eb3e8453a529da0bdd3",
        "task.md": "e8425d2b445ea335b48ba87ae73125b10940a91bce12b2666734ca1d9b27fcee",
    },
    "transfer": {
        "A_cai.igb": "4bd87e29977d38cfe941fe392ed0fe4abdae8b896acc107b0ce2c57d4b3f5b2e",
        "A_vm.igb": "b489fbce6d9754c51ac94fd58f743c32ded83f8e00b1e05177a92cfa6e6d3844",
        "B_cai.igb": "8e818b57d76870c92aa98c7e21e05541d4d15fa816bbc28d46fa80e3862fc5ff",
        "B_vm.igb": "e6d86d67d85dc3647d1b89d85c66cc5065b318e8f4fee0174eb99175e908bc63",
        "task.md": "8998b3856d3aeeca20981f1b4935b09a8449c0086a1ee2b03a8bdf067ef3cf2d",
    },
}


def crossing(t, v, level, start=0, end=None, down=False):
    for j in range(start + 1, len(t) if end is None else end + 1):
        a, b = v[j - 1], v[j]
        if down:
            if not (a > level >= b and max(v[j:]) <= level):
                continue
        elif not a < level <= b:
            continue
        return t[j - 1] + (level - a) * (t[j] - t[j - 1]) / (b - a)
    return None


def transfer(folder):
    def frames(letter, field):
        data = (folder / f"{letter}_{field}.igb").read_bytes()
        return list(struct.iter_unpack("<2601f", data[1024:]))

    def times(signal, level):
        return [crossing(range(51), node, level) for node in zip(*signal)]

    def spread(values):
        ordered = sorted(values)
        return ordered[2340] - ordered[260]

    vm = {k: frames(k, "vm") for k in "AB"}
    ca = {k: frames(k, "cai") for k in "AB"}
    pv = min(vm, key=lambda k: abs(median(vm[k][0]) + 85.7103))
    pc = min(ca, key=lambda k: abs(median(ca[k][0]) - 0.172033))
    change, shift, delay = [], [], []
    for level in (-30, -10):
        default, paced = [
            times(vm[k], level) for k in sorted(vm, key=lambda k: k == pv)
        ]
        change.append(spread(paced) - spread(default))
        shift.append(median(b - a for a, b in zip(default, paced)))
        if level == -30:
            for key, activation in zip(
                sorted(ca, key=lambda k: k == pc), (default, paced)
            ):
                delay.append(
                    median(c - v for c, v in zip(times(ca[key], 0.5), activation))
                )
    return dict(
        paced_vm=pv,
        paced_cai=pc,
        vm0_mV=[median(f[0]) for f in vm.values()],
        cai0_uM=[median(f[0]) for f in ca.values()],
        spread_change_ms=change,
        activation_shift_ms=shift,
        calcium_delay_ms=delay,
        supports_narrowing=max(change) <= -0.2,
    )


def durations(samples):
    t, v = zip(*sorted(samples))
    peak = max((j for j, x in enumerate(t) if 0 <= x <= 30), key=v.__getitem__)
    base = sum(v[: t.index(0)]) / t.index(0)
    onset = crossing(t, v, -20, t.index(0), peak)
    if onset is None or v[peak] - base < 70:
        return "capture"
    apds = []
    for fraction in (0.9, 0.8):
        level = v[peak] - fraction * (v[peak] - base)
        end = crossing(t, v, level, peak, down=True)
        if end is None:
            return "recovery"
        apds.append(end - onset)
    return apds


def restitution(folder):
    traces = defaultdict(list)
    with (folder / "recordings.csv").open() as stream:
        for r in csv.DictReader(stream):
            key = r["preparation"], int(r["cycle_ms"])
            traces[key].append(
                (float(r["time_ms"]) - float(r["stimulus_ms"]), float(r["Vm_mV"]))
            )
    excluded, delta = {}, {}
    for label in sorted({k[0] for k in traces}):
        pair = [durations(traces[label, cl]) for cl in (400, 600)]
        if any(isinstance(x, str) for x in pair):
            excluded[label] = "capture" if "capture" in pair else "recovery"
        else:
            delta[label] = [a - b for a, b in zip(*pair)]
    full, worst = [], []
    for values in zip(*delta.values()):
        full.append(median(values))
        worst.append(
            max(median(values[:i] + values[i + 1 :]) for i in range(len(values)))
        )
    return dict(
        excluded=excluded,
        delta_ms=delta,
        median_ms=full,
        worst_loo_ms=worst,
        supports_shortening=max(full + worst) <= -15,
    )


def reference(task):
    folder = PUBLIC / task
    for name, pin in PINS[task].items():
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != pin:
            raise ValueError(f"Changed packet {task}/{name}")
    return {"transfer": transfer, "restitution": restitution}[task](folder)


def matches(value, target):
    if isinstance(target, dict):
        return (
            isinstance(value, dict)
            and value.keys() == target.keys()
            and all(matches(value[k], v) for k, v in target.items())
        )
    if isinstance(target, list):
        return (
            isinstance(value, list)
            and len(value) == len(target)
            and all(matches(x, y) for x, y in zip(value, target))
        )
    if type(target) in (int, float):
        return (
            type(value) in (int, float)
            and math.isfinite(value)
            and abs(value - target) <= 1e-4
        )
    return type(value) is type(target) and value == target


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate key")
    return result


def grade(task, workspace):
    target = reference(task)
    path = Path(workspace) / "answer.json"
    if path.is_symlink() or not path.is_file():
        return False
    try:
        answer = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
        return isinstance(answer, dict) and all(
            matches(answer.get(k), v) for k, v in target.items()
        )
    except (OSError, ValueError, OverflowError, RecursionError):
        return False
