"""Audit corrected checks against the closed Mac campaign. Run from repair checkout."""

import argparse
import json
import sys
from contextlib import chdir
from importlib.metadata import version
from pathlib import Path

from evaluation.unseen import five_model as f, mounts, verify

COMPLETE = "c3c4a38b1bdfb9f17d199756c228098480114cf4cd00d8abb00fe9731426b57c"
CHECKS = {
    "t2-equilibration-workflow": {"report_evidence_and_structure"},
    "t3-voltage-clamp-iv": {
        "independent_raw_science",
        "raw_protocol_arrays",
        "plot_clock_and_values",
    },
}


def replay(root):
    verify.grading_ready()
    here = Path(__file__).resolve().parent
    deps = here / "supervisor-requirements.txt"
    versions = {}
    for line in deps.read_text().splitlines():
        package, pin = line.split("==")
        versions[package] = version(package)
        f.require(versions[package] == pin, package)
    f.require(f.sha(root / "complete.json") == COMPLETE, "completion pin")
    closed = f.load(root / "complete.json")
    identity = {k: closed[k] for k in ("plan", "release", "inventory")}
    for k in ("plan", "release"):
        f.require(f.sha(root / f"{k}.json") == closed[k], k)
    plan = f.load(root / "plan.json")
    f.require(len(closed["receipts"]) == len(plan["slots"]) == 240, "inventory")
    rows = []
    references = Path(next(iter(plan["reference_hashes"]))).parent

    def check_refs():
        f.require(
            mounts.tree(references) == plan["inventory"]["raw_references"],
            "reference drift",
        )

    check_refs()
    # The historical Mac policy verifier resolves installed tools relative to its checkout.
    with chdir(root.parents[3]):
        for i, slot in enumerate(plan["slots"]):
            task_id = slot["task_id"]
            if task_id not in CHECKS:
                continue
            folder = root / f"slot-{i:03d}"
            start = f.start_record(identity, i, slot, closed["receipts"][:i])
            receipt = closed["receipts"][i]
            f.require(f.verify_slot(folder, start, plan) == receipt, "slot drift")
            cohort = folder / "cohort"
            (task,) = f.load(cohort / "protocol.json")["tasks"]
            (old,) = f.load(cohort / "summary.json")["cases"]
            workspace = cohort / old["case_path"] / "workspace"
            result = verify.grade(task, workspace)
            original = old["checks"]
            revised = {**original, **result["checks"]}
            changed = sorted(k for k in revised if original[k] != revised[k])
            f.require(set(changed) <= CHECKS[task_id], "unexpected check change")
            f.require(
                f.verify_slot(folder, start, plan) == receipt, "post-replay drift"
            )
            rows.append(
                dict(
                    index=i,
                    slot=slot,
                    receipt=receipt,
                    original=original,
                    corrected=revised,
                    changed=changed,
                    passed_before=old["passed"],
                    passed_after=all(revised.values()),
                )
            )
    check_refs()
    f.require(
        all(sum(r["slot"]["task_id"] == k for r in rows) == 20 for k in CHECKS), "scope"
    )
    return dict(
        schema="ca20-grader-v2",
        complete=COMPLETE,
        **identity,
        python=sys.version,
        packages=versions,
        source={p.name: f.sha(p) for p in [deps, *here.glob("*.py")]},
        rows=rows,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scored", type=Path)
    args = parser.parse_args()
    root = args.scored.resolve(strict=True)
    out = Path("runs/ca20-grader-v2").resolve()
    f.require(not out.is_relative_to(root.parents[3]), "output inside frozen checkout")
    data = replay(root)
    out.mkdir(parents=True, exist_ok=False)
    with (out / "comparison.json").open("x") as file:
        json.dump(data, file, indent=2, sort_keys=True)
    print(out, f.sha(out / "comparison.json"))
