"""Reconcile the historical matched comparison. This module never admits a run."""

from collections import Counter
import hashlib
import json
from pathlib import Path

PINS = (
    "a4dd1231cc3c075ec33f7c183eef9a20faf6e01cfe8f799cce9d78e8537b31cb",
    "6c0dff155574d996f6db5eec59b007e70f164eebf49a5646aab96316013d62c5",
)
LOCKED = (
    "slots",
    "profiles",
    "tasks_sha256",
    "task_hashes",
    "reference_hashes",
    "inputs",
    "refs",
    "task_inputs",
    "automatic_retries",
)


def original(first, second):
    plans = []
    for path, pin in zip((first, second), PINS, strict=True):
        data = Path(path).read_bytes()
        if hashlib.sha256(data).hexdigest() != pin:
            raise ValueError("Historical plan changed")
        plans.append(json.loads(data))
    expected = {key: plans[0][key] for key in LOCKED}
    compare(expected, plans[1])
    return expected


def compare(expected, actual):
    for key in LOCKED:
        if key not in actual or json.dumps(expected[key], sort_keys=True) != json.dumps(
            actual[key], sort_keys=True
        ):
            raise ValueError(f"Matched comparison changed: {key}")
    rows = actual["slots"]
    if len(rows) != 240 or actual["automatic_retries"]:
        raise ValueError("Expected 240 original assignments without retries")
    for start, track in [(0, "tier2_in_scope"), (120, "tier3_out_of_catalog")]:
        block = rows[start : start + 120]
        tasks = {r["task_id"] for r in block}
        keys = Counter((r["model"], r["task_id"], r["trial"], r["arm"]) for r in block)
        if (
            len(tasks) != 6
            or len(actual["profiles"]) != 5
            or any(r["track"] != track for r in block)
            or keys
            != Counter(
                (m, t, i, a)
                for m in actual["profiles"]
                for t in tasks
                for i in (1, 2)
                for a in ("native", "autocarp")
            )
        ):
            raise ValueError("Missing or duplicate model, task, trial or arm")
    return len(rows)
