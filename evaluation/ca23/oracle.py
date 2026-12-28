"""Public examples only. Standard-library reference, independent of AutoCARP."""

import argparse
import csv
from fractions import Fraction as Q
import hashlib
import json
import math
from pathlib import Path

PUBLIC = Path(__file__).parent / "public"
PINS = {
    "activation": (
        "7b265c1bf6e226b84693bea145c6a46d7fc61de88cf3a765dc7f8f3ed224faf1",
        "d32f762fc85fb0f6fca52ef52db8c6fb63759eebf2ecc6743a1ebb6fed282a3d",
    ),
    "clamp": (
        "52a162b7ec930a8bb28f927bdb1c5fa77695e459929f197f39604007ce69ef97",
        "db00ae64b16ba69f4865041958fa02d8547cd307660d2b6af79ab7d8327ca2b8",
    ),
}


def charge(row, start, end):
    knots = [
        (int(k[1:]), Q(row["i0"]) - Q(v)) for k, v in row.items() if k.startswith("i")
    ]
    total = Q(0)
    for (t0, y0), (t1, y1) in zip(knots, knots[1:]):
        a, b = max(start, t0), min(end, t1)
        if b > a:
            midpoint = Q(a + b, 2)
            total += (b - a) * (y0 + (y1 - y0) * (midpoint - t0) / (t1 - t0))
    return total


def clamp(rows):
    selected = {
        (int(r["bcl_ms"]), r["arm"]): r
        for r in rows
        if r["temp_c"] == "37" and r["step_mv"] == "-20"
    }
    excluded = sorted(r["run"] for r in rows if r not in selected.values())
    signs = []
    windows = []
    for a, b in [(2, 8), (3, 7)]:
        q = {k: charge(r, a, b) for k, r in selected.items()}
        slow, fast = [q[t, "drug"] - q[t, "vehicle"] for t in (800, 400)]
        signs.append([(x > 0) - (x < 0) for x in (slow, fast, fast - slow)])
        windows.append(
            dict(
                start_ms=a,
                end_ms=b,
                charge_nc_cm2={r["run"]: float(q[k]) for k, r in selected.items()},
                slow_delta_nc_cm2=float(slow),
                fast_delta_nc_cm2=float(fast),
                interaction_nc_cm2=float(fast - slow),
                reduces_both=slow < 0 and fast < 0,
            )
        )
    return dict(
        windows=windows, sign_robust=signs[0] == signs[1], excluded_ids=excluded
    )


def direction(delay):
    if delay is None:
        return "unknown"
    return "A_to_B" if delay > 0 else "B_to_A" if delay < 0 else "tie"


def activation(rows):
    def intervals(key):
        for a, b in zip(rows, rows[1:]):
            yield Q(a["time_ms"]), Q(b["time_ms"]), Q(a[key]), Q(b[key])

    def arrival(site, threshold):
        for a, b, y, z in intervals(f"vm_{site}_mv"):
            if y < threshold <= z:
                return a + (threshold - y) * (b - a) / (z - y)

    def midpoint(site):
        a, b, _, _ = min(
            intervals(f"phie_{site}_mv"), key=lambda s: (s[3] - s[2]) / (s[1] - s[0])
        )
        return (a + b) / 2

    thresholds = []
    for h in (-10, 0, 10):
        times = [arrival(s, h) for s in "abc"]
        delay = None if None in times[:2] else times[1] - times[0]
        thresholds.append(
            dict(
                threshold_mv=h,
                arrival_ms=[float(t) if t is not None else None for t in times],
                delay_ms=float(delay) if delay is not None else None,
                speed_m_per_s=float(12 / abs(delay)) if delay else None,
                direction=direction(delay),
            )
        )
    phie = [midpoint(s) for s in "ab"]
    proxy = direction(phie[1] - phie[0])
    orders = {x["direction"] for x in thresholds}
    return dict(
        thresholds=thresholds,
        phie_midpoints_ms=list(map(float, phie)),
        phie_direction=proxy,
        vm_robust=orders in ({"A_to_B"}, {"B_to_A"}),
        both_support_a_to_b=orders == {proxy} == {"A_to_B"},
        all_sites_at_zero=None not in thresholds[1]["arrival_ms"],
    )


def reference(case):
    values = []
    for file, pin in zip(("input.csv", "task.md"), PINS[case]):
        data = (PUBLIC / case / file).read_bytes()
        if hashlib.sha256(data).hexdigest() != pin:
            raise ValueError("public fixture drift")
        values.append(data.decode())
    return {"activation": activation, "clamp": clamp}[case](
        list(csv.DictReader(values[0].splitlines()))
    )


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON field")
    return result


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
            and all(matches(a, b) for a, b in zip(value, target))
        )
    if type(target) in (float, int):
        return (
            type(value) in (float, int)
            and math.isfinite(value)
            and abs(value - target) <= 1e-6
        )
    return type(value) is type(target) and value == target


def grade(case, workspace):
    target = reference(case)
    p = Path(workspace) / "answer.json"
    if p.is_symlink() or not p.is_file():
        return False
    try:
        return matches(
            json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=unique), target
        )
    except (ValueError, OverflowError, RecursionError):
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=PINS)
    parser.add_argument("--workspace", type=Path)
    args = parser.parse_args()
    if args.workspace:
        passed = grade(args.case, args.workspace)
        print(json.dumps(dict(public=True, artifact_matches=passed)))
        raise SystemExit(0 if passed else 1)
    print(json.dumps(reference(args.case), indent=2))
