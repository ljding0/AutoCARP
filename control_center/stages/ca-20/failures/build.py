"""Reproduce diagnostic counts from public records without executing a grader."""
import csv
import io
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
NOTES = HERE.parents[2] / "lab-notes"
MODELS = ("Mistral", "GPT-OSS", "Gemma", "Glimmer", "Nemotron")
ARMS = ("native", "autocarp")
CHECKS = ("independent_raw_science", "answer_artifact", "reported_measurements",
          "plot_clock_and_values", "report_evidence_and_structure", "agent_finished")


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def derive():
    replay = {r["slot"]: r for r in read(HERE / "replay.csv")}
    require(len(replay) == 40, "Expected 40 rechecked slots")
    results = {m: [[0, 0] for _ in range(5)] for m in MODELS}
    for r in read(NOTES / "tier1-arms.csv"):
        m = next(name for name in MODELS if name in r["model"])
        results[m][0][int(r["arm"] == "revised_plugin")] = int(r["passed"])
    losses = []
    seen = set()
    for tier in (2, 3):
        pairs = defaultdict(dict)
        for r in read(NOTES / f"tier{tier}-attempts.csv"):
            slot, arm, model = r["slot"], r["arm"], r["model"]
            require(slot not in seen and int(r["tier"]) == tier, slot)
            seen.add(slot)
            failed = set(filter(None, r["failed_checks"].split("|")))
            passed = int(r["passed"])
            require(passed == int(not failed), slot)
            rr = replay.pop(slot, None)
            require(bool(rr) == (r["task"] in {"t2-equilibration-workflow", "t3-voltage-clamp-iv"}), slot)
            if rr:
                require((rr["task"], rr["arm"], int(rr["original_pass"])) == (r["task"], arm, passed), slot)
                changes = set(filter(None, rr["now_passing"].split("|")))
                require(changes <= failed and changes <= set(rr["rechecked"].split("|")), slot)
                failed -= changes
                require(failed == set(filter(None, rr["still_failing"].split("|"))), slot)
                require(int(not failed) == int(rr["diagnostic_pass"]), slot)
            results[model][tier-1][ARMS.index(arm)] += passed
            results[model][tier+1][ARMS.index(arm)] += int(not failed)
            category = next((c for c in CHECKS if c in failed), "accepted")
            require((category == "accepted") == (not failed), slot)
            losses.append(dict(slot=slot, tier=tier, model=model, task=r["task"], trial=r["trial"],
                               arm=arm, original_pass=passed, diagnostic_pass=int(not failed),
                               primary_check=category, timeout=int(r["outcome"] == "timed_out"),
                               remaining_checks="|".join(sorted(failed))))
            pairs[model, r["task"], r["trial"]][arm] = int(not failed)
        require(len(pairs) == 60 and all(set(p) == set(ARMS) for p in pairs.values()), tier)
        print(tier, Counter((p["native"], p["autocarp"]) for p in pairs.values()))
    require(not replay and len(seen) == 240, "Missing records")
    return results, losses


def render():
    results, losses = derive()
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(losses[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(losses)
    return {"attempts.csv": out.getvalue(),
            "counts.js": "const counts = " + json.dumps(results, indent=2) + ";\n"}


if __name__ == "__main__":
    for name, text in render().items():
        path = HERE / name
        if "--check" in sys.argv:
            require(path.read_text() == text, f"Regenerate {name}")
        else:
            path.write_text(text)
