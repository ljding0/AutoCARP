"""Independent CA-26 public decisions using only the distributed data."""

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
    "bridge": {
        "A0.igb": "52062301296c34031a10f2ec915a88b9697cb2228807911f6986cc33c2a420ab",
        "A1.igb": "b75ef96d858d0e38c8d0af6c5c3b54e72a8a1692f7a97dde6ec5b99612ad74c4",
        "A2.igb": "ac17e0fb24fa73a7826c422189adf75cc8cc5d71c01afb36d9faaace4046ccb9",
        "B0.igb": "4ca921f944a4079cf363342fbff2b6145be02d75299d8706788707b179cf0838",
        "B1.igb": "f78e7fbc0fe6412b0191af3c39ef0456d9e25b2d6281190612120e9469a906ed",
        "B2.igb": "6dd8b8c7128452519403410b8ff8acb45014fdb946d18b1dc0ce2d1ae2d494b8",
        "C0.igb": "35ebcbd13ac60e3546d27a8cb6dcdafa53796e49ee0d3e1759ef66c9fa03ea68",
        "C1.igb": "e3b6bb68caeae4c41a65c5797cf35381282c36ad9f790c4e0c9ebf7a38faba99",
        "C2.igb": "2ea3d48eda378686536968cc055f7ed90bc056ed27f12e2650c46765469f908c",
        "D0.igb": "a4648f2ec119f4b5d9a98c6a8c2ffd9aa121aa750b8a977145791ea505433d35",
        "D1.igb": "221475c92111784c8df7d0291ecc58e47719cb403089f9174b366a8cc0b6e9aa",
        "D2.igb": "89b080a42ddf8f2f2f1f0f3de6da8531d6efecc37fba09c9db1b4c4580c74984",
        "manifest.csv": "9d0fabfcdab814ae132af5654c5787d96b2d2450d5b05b3b7c6c97d78df3b325",
        "task.md": "0cc0cc6c9e59516cc189a10f47905c79ac3e4f73eb8d1ce0e40c8b21c7f5e007",
    },
    "phase": {
        "beats.csv": "043319645ecfdc41c29298ca5ad3aebbb0eb2f2f1b292c8834b14182569469f4",
        "task.md": "661aa03cba8a30817cfb773c74cfaa61e3c034ac85f7777deff7b8b3c283f502",
    },
}


def crossings(t, v, level, up):
    for i, (a, b) in enumerate(zip(v, v[1:])):
        if a < level <= b if up else a > level >= b:
            yield i + 1, t[i] + (t[i + 1] - t[i]) * (level - a) / (b - a)


def bridge(folder):
    stations = {}
    runs = defaultdict(dict)
    with (folder / "manifest.csv").open() as f:
        for row in csv.DictReader(f):
            data = (folder / row["file"]).read_bytes()
            fields = dict(
                item.split(":", 1) for item in data[:1024].decode("ascii").split()
            )
            clock = [
                float(fields["org_t"]) + k * float(fields["inc_t"])
                for k in range(int(fields["t"]))
            ]
            frames = list(struct.iter_unpack("<27f", data[1024:]))
            if len(frames) != len(clock):
                raise ValueError("Truncated recording")
            values = []
            for signal in zip(*frames):
                values.append(
                    next((x for _, x in crossings(clock, signal, -25, True)), None)
                )
            groups = [
                [x for x in values[i : i + 9] if x is not None] for i in (0, 9, 18)
            ]
            med = [median(group) if len(group) >= 6 else None for group in groups]
            stations[row["id"]] = dict(counts=list(map(len, groups)), median_ms=med)
            runs[row["preparation"]][row["condition"]] = (
                med,
                float(row["stimulus_ms"]),
            )
    decisions = {}
    shifts = {}
    extra = {}
    for key, traces in runs.items():
        ref, _ = traces["reference"]
        early, s0 = traces["early"]
        late, s1 = traces["late"]
        if (
            None in ref + early + late
            or not ref[0] < ref[1] < ref[2]
            or abs(late[0] - early[0] - (s1 - s0)) > 1
        ):
            decisions[key] = "insufficient"
            shifts[key] = extra[key] = None
            continue
        shifts[key] = [b - a for a, b in zip(early, late)]
        follows = all(abs(x - (s1 - s0)) <= 1 for x in shifts[key]) and all(
            a < b < c for a, b, c in [early, late]
        )
        decisions[key] = "follows" if follows else "discordant"
        extra[key] = (early[2] - early[0]) - (ref[2] - ref[0])
    return dict(
        stations=stations,
        decisions=decisions,
        shifts_ms=shifts,
        extra_delay_ms=extra,
        supported=list(decisions.values()).count("follows") >= 3,
    )


def duration(group):
    t, v = zip(*sorted(group))
    baseline = sum(y for x, y in zip(t, v) if x < 0) / sum(x < 0 for x in t)
    p = max((i for i, x in enumerate(t) if 0 <= x <= 30), key=v.__getitem__)
    if v[p] - baseline < 70:
        return None
    onset = next((x for _, x in crossings(t, v, -20, True) if 0 <= x <= t[p]), None)
    if onset is None:
        return None
    level = v[p] - 0.8 * (v[p] - baseline)
    for i, x in crossings(t, v, level, False):
        if x > t[p] and max(v[i:]) <= level:
            return x - onset
    return None


def phase(folder):
    groups = defaultdict(list)
    with (folder / "beats.csv").open() as f:
        for row in csv.DictReader(f):
            groups[row["preparation"], row["site"], int(row["beat"])].append(
                (float(row["time_ms"]) - float(row["stimulus_ms"]), float(row["Vm_mV"]))
            )
    apd = {k: duration(g) for k, g in groups.items()}

    def decide(values):
        a, b = [median(y) for y in zip(*values)]
        return [a, b], "weak" if min(
            abs(a), abs(b)
        ) < 10 else "discordant" if a * b < 0 else "concordant"

    out = {}
    for prep in "ABCD":
        contrasts = {}
        for c in (2, 4, 6, 8):
            window = [[apd[prep, site, k] for k in (c - 1, c, c + 1)] for site in "LR"]
            if not any(None in row for row in window):
                contrasts[c] = [b - (a + d) / 2 for a, b, d in window]
        center = list(contrasts)
        values = list(contrasts.values())
        m, call = decide(values) if len(center) >= 3 else (None, "insufficient")
        stable = call == "discordant" and all(
            decide(values[:i] + values[i + 1 :])[1] == "discordant"
            for i in range(len(values))
        )
        out[prep] = dict(
            usable_centers=center,
            contrast_ms=m,
            decision=call,
            stable_discordant=stable,
        )
    return dict(
        preparations=out,
        supported=sum(x["stable_discordant"] for x in out.values()) >= 2,
    )


def reference(task):
    folder = PUBLIC / task
    if {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in folder.iterdir()
        if p.is_file() and not p.is_symlink()
    } != PINS[task]:
        raise ValueError("Original public packet changed")
    return {"bridge": bridge, "phase": phase}[task](folder)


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
