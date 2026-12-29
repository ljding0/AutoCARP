"""Reproduce the interactive public example with an installed measurements profile."""

import argparse
import csv
import hashlib
import json
import math
import shutil
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path("evaluation/ca24/public/restitution/recordings.csv")
PIN = "54522d51337ffeeb27feabc2e2bc7830e090d4f0ebde7eb3e8453a529da0bdd3"
OPTIONS = dict(
    path=DATA.name,
    time="time_ms",
    signal="Vm_mV",
    unit="mV",
    time_unit="ms",
    group_by=["preparation", "cycle_ms"],
    reference="stimulus_ms",
    direction="rising",
    baseline_window=[-100, 0],
    peak_window=[0, 30],
    onset_level=-20,
    onset_start=0,
    min_amplitude=70,
    fractions=[0.9, 0.8],
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure(directory, command, mode):
    opts = dict(OPTIONS, recovery=mode, output=f"{mode}.json")
    result = subprocess.run(
        [command, "measure", "beat-measurements", "--options", json.dumps(opts)],
        cwd=directory,
        capture_output=True,
        check=True,
        text=True,
    )
    info = json.loads(result.stdout)
    output = directory / opts["output"]
    if not info["ok"] or info["measurement_artifact"]["sha256"] != sha(output):
        raise ValueError(f"Unexpected {mode} measurement")
    data = json.loads(output.read_bytes())
    if data["sources"][0]["sha256"] != PIN or data["method"] != "beat_measurements-v1":
        raise ValueError("Recording or method changed")
    return data


def verify_record(record, points, mode):
    # Independent interpolation at the requested levels on the pinned traces.
    t, v = zip(*points)
    baseline = sum(y for x, y in points if x < 0) / sum(x < 0 for x in t)
    peak = max((i for i, x in enumerate(t) if 0 <= x <= 30), key=v.__getitem__)

    def cross(j, target):
        return t[j - 1] + (target - v[j - 1]) * (t[j] - t[j - 1]) / (v[j] - v[j - 1])

    def same(a, b):
        if a is None and b is None:
            return
        if a is None or b is None or not math.isclose(a, b, rel_tol=0, abs_tol=1e-10):
            raise ValueError(f"Incorrect measurement {a} against {b}")

    same(record["baseline"], baseline)
    same(record["peak_time"], t[peak])
    onset = next(
        (
            cross(j, -20)
            for j in range(1, peak + 1)
            if v[j - 1] < -20 <= v[j] and cross(j, -20) >= 0
        ),
        None,
    )
    same(record["onset"], onset)
    captured = onset is not None and v[peak] - baseline >= 70
    if record["captured"] != captured:
        raise ValueError("Unexpected capture flag")
    for rec, fraction in zip(
        record["recoveries"], OPTIONS["fractions"] if captured else [], strict=True
    ):
        level = v[peak] - fraction * (v[peak] - baseline)
        time = next(
            (
                cross(j, level)
                for j in range(peak + 1, len(t))
                if v[j - 1] > level >= v[j]
                and (mode == "first" or all(z <= level for z in v[j:]))
            ),
            None,
        )
        same(rec["fraction"], fraction)
        same(rec["level"], level)
        same(rec["time"], time)
        same(rec["duration"], None if time is None else time - onset)


def build(command):
    if sha(DATA) != PIN:
        raise ValueError("Public recording changed")
    series = defaultdict(list)
    with DATA.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            key = row["preparation"] + "-" + row["cycle_ms"]
            series[key].append(
                [float(row["time_ms"]) - float(row["stimulus_ms"]), float(row["Vm_mV"])]
            )
    summary = {key: dict(points=points) for key, points in series.items()}
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp).resolve()
        shutil.copyfile(DATA, directory / DATA.name)
        results = {}
        for mode in ("first", "sustained"):
            data = measure(directory, command, mode)
            results[mode] = sha(directory / f"{mode}.json")
            for r in data["records"]:
                group = r["group"]
                key = group["preparation"] + "-" + group["cycle_ms"]
                if mode in summary[key]:
                    raise ValueError(f"Repeated group {key}")
                verify_record(r, series[key], mode)
                summary[key][mode] = {
                    k: r[k]
                    for k in (
                        "baseline",
                        "onset",
                        "captured",
                        "peak_time",
                        "peak",
                        "recoveries",
                    )
                }
        if (
            sha(directory / DATA.name) != PIN
            or len(summary) != 12
            or any(len(m) != 3 for m in summary.values())
        ):
            raise ValueError("Incomplete measurement")
    return {"input": PIN, "options": OPTIONS, "hashes": results, "traces": summary}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--command", type=Path, required=True, help="Installed autocarp executable"
    )
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    dest = HERE / "traces.js"
    content = (
        "const recordingDemo = "
        + json.dumps(
            build(args.command.resolve()), allow_nan=False, separators=(",", ":")
        )
        + ";\n"
    )
    if args.check:
        if dest.read_text(encoding="utf-8") != content:
            raise SystemExit("Rebuilt measurements differ")
    else:
        dest.write_text(content, encoding="utf-8")
