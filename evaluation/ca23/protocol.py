"""Design checks only. No model, simulator, plugin or prior verdict imports."""

import re
from .oracle import PINS

ANCHORS = (
    "t3-conductive-heterogeneity",
    "t3-extracellular-electrogram",
    "t3-voltage-clamp-iv",
)
FAMILIES = ("matched_contrast", "conflicting_signals")
CALIBRATORS = ("mistral", "glimmer")
OUTCOMES = {"pass", "decision", "measurement", "delivery", "timeout", "infrastructure"}


def validate_partition(rows):
    """Reviewer-only inventory. Never commit private records or manifests."""
    seen = set()
    expected = {
        (split, family, i)
        for split in ("calibration", "locked")
        for family in FAMILIES
        for i in range(3)
    }
    digests = {pin for pair in PINS.values() for pin in pair}
    for split, family, index, lineage, prompt, data in rows:
        key = (split, family, index)
        if type(index) is not int or key not in expected or key in seen:
            raise ValueError("unexpected or duplicate case")
        seen.add(key)
        for value in (lineage, prompt, data):
            if not re.fullmatch("[a-f0-9]{64}", value) or value in digests:
                raise ValueError("reused or invalid digest")
            digests.add(value)
    if seen != expected:
        raise ValueError("incomplete partition")


def calibration(rows):
    """One family's native calibration panel. Reject extras, retries and omissions."""
    expected = {
        (model, i, j) for model in CALIBRATORS for i in range(3) for j in (1, 2)
    }
    outcomes = {}
    for model, case, trial, arm, result in rows:
        key = (model, case, trial)
        if (
            arm != "native"
            or type(case) is not int
            or type(trial) is not int
            or key not in expected
            or key in outcomes
            or result not in OUTCOMES
        ):
            raise ValueError("unexpected calibration record")
        outcomes[key] = result
    if outcomes.keys() != expected:
        raise ValueError("incomplete calibration")
    passes = {
        m: sum(v == "pass" for k, v in outcomes.items() if k[0] == m)
        for m in CALIBRATORS
    }
    counts = {v: list(outcomes.values()).count(v) for v in sorted(OUTCOMES)}
    eligible = (
        3 <= counts["pass"] <= 9
        and all(1 <= n <= 5 for n in passes.values())
        and counts["timeout"] <= 2
        and counts["decision"] + counts["measurement"] >= 2
        and not counts["infrastructure"]
    )
    return dict(native=passes, counts=counts, eligible_for_review=eligible)
