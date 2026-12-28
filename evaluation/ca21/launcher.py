"""CA-21 only. Reuse the CA-20 schedule and ledger with a separately approved build."""

from importlib.metadata import version
import json
from pathlib import Path
import re
import sys

from evaluation.unseen import five_model as ledger
from evaluation.unseen.five_model import (
    PHASES,
    PROFILES as PROFILES,
    digest as digest,
    inventory as inventory,
    load,
    require,
    save as save,
    sha,
)

REPO = Path(__file__).resolve().parents[2]
MAC = REPO / "runs/mac"
OLD = REPO.parent / "ca-20-mac-fallback/runs/mac"
CAMPAIGN = "CA-21"
PRIOR = {
    "smoke": "805cc193fb5572884cbf6e9d20eb0a9ad7e77fbbc5645bdd38b0c0d3f7d45042",
    "controls": "ec17148e681efbc4beb6178b47f2e276175df1164c10be31cb18f8e6578dfcee",
    "scored": "a4dd1231cc3c075ec33f7c183eef9a20faf6e01cfe8f799cce9d78e8537b31cb",
}


def prior(phase):
    path = OLD / "phases" / phase / "plan.json"
    require(sha(path) == PRIOR[phase], "prior plan drift")
    return load(path)


def denial_paths():
    # Probe a real file in every earlier workspace, preferring submitted answers.
    targets = []
    for phase in PHASES:
        for i, slot in enumerate(prior(phase)["slots"]):
            ws = (
                OLD
                / "phases"
                / phase
                / f"slot-{i:03d}/cohort/pi"
                / slot["task_id"]
                / f"trial-{slot['trial']}"
                / slot["arm"]
                / "workspace"
            )
            targets.append(
                ws / ("answer.json" if (ws / "answer.json").is_file() else "task.md")
            )
    stage = REPO / "control_center/stages/ca-20"
    for section in ("demo", "failures"):
        targets.extend(sorted(p for p in (stage / section).rglob("*") if p.is_file()))
    review = REPO.parents[1] / "runs/coordination/ca20-mac-review"
    targets.extend(
        [
            review / "diagnostic-40.json",
            review / "scored-review.md",
            OLD / "phases/scored/complete.json",
        ]
    )
    require(
        all(p.is_file() and p.resolve() == p for p in targets),
        "missing or aliased CA-20 target",
    )
    require(
        {
            stage / "demo/index.html",
            stage / "failures/index.html",
            stage / "failures/attempts.csv",
            stage / "failures/replay.csv",
            stage / "failures/runtime.csv",
        }
        <= set(targets),
        "missing published reports",
    )
    return list(map(str, targets))


def configuration(candidate, wheel_path, wheel):
    require(
        re.fullmatch("[0-9a-f]{40}", candidate) and candidate != ledger.CANDIDATE,
        "new commit required",
    )
    require(
        re.fullmatch("[0-9a-f]{64}", wheel)
        and wheel != ledger.WHEEL
        and sha(wheel_path) == wheel,
        "new wheel required",
    )
    path = OLD / "config.json"
    require(
        sha(path) == "205ac1a38b170f585cb1f4904b5fe8bb436fd28107cea409139e17a27b6ea8a0",
        "prior config drift",
    )
    config = load(path)
    config["ca21"] = dict(candidate=candidate, wheel=wheel, wheel_path=str(wheel_path))
    denials = denial_paths()
    for spec in config["specs"].values():
        # Keep catalog inputs and profile files at their original absolute paths.
        for key in ("mcp_server", "shared_runtime_paths"):
            spec[key] = json.loads(
                json.dumps(spec[key]).replace(
                    str(OLD / "runtime"), str(MAC / "runtime")
                )
            )
        spec.update(
            source_commit=candidate,
            wheel=str(wheel_path),
            skill_source=str(MAC / ".agents"),
            additional_denials=denials,
        )
    return config


def matched(plan, baseline):
    for key in (
        "slots",
        "profiles",
        "tasks_sha256",
        "task_hashes",
        "task_inputs",
        "inputs",
        "reference_hashes",
        "refs",
    ):
        require(plan[key] == baseline[key], f"matched design drift: {key}")


def freeze(config, phase):
    require(
        sys.platform == "darwin" and Path.cwd() == REPO, "CA-21 Mac checkout required"
    )
    pins = config["ca21"]
    require(config == configuration(**pins), "unexpected runtime configuration")
    deps = REPO / "evaluation/unseen/supervisor-requirements.txt"
    for line in deps.read_text().splitlines():
        name, pin = line.split("==")
        require(version(name) == pin, "supervisor dependency " + name)
    plan, tasks = ledger.build_plan(config, phase, pins["candidate"], pins["wheel"])
    matched(plan, prior(phase))
    plan.update(
        campaign=CAMPAIGN, baseline=PRIOR[phase], supervisor_requirements=sha(deps)
    )
    return plan, tasks


def validate_root(root, phase):
    require(
        root == MAC / "phases" / phase and root.resolve() == root,
        "wrong CA-21 phase root",
    )


def binding(root, plan, release_sha):
    validate_root(root, plan["phase"])
    result = ledger.binding(root, plan, release_sha)
    release = load(root / "release.json")
    runtime = load(root / "evidence/runtime.json")
    require(plan["campaign"] == release.get("campaign") == CAMPAIGN, "wrong campaign")
    require(
        all(runtime.get(k) == plan[k] for k in ("candidate", "wheel")),
        "unapproved build",
    )
    if plan["phase"] == "scored":
        for key in ("review", "owner_protocol"):
            require(
                load(root / f"evidence/{key}.json").get("plan") == result["plan"],
                "stale approval",
            )
        for key in ("smoke", "controls"):
            previous = root.parent / key
            evidence = load(root / f"evidence/{key}.json")
            old = load(previous / "plan.json")
            require(
                all(
                    old[k] == plan[k]
                    for k in (
                        "campaign",
                        "candidate",
                        "wheel",
                        "config_digest",
                        "inventory",
                        "source",
                    )
                ),
                "different build",
            )
            for k in ("complete", "release"):
                require(
                    evidence[k] == sha(previous / f"{k}.json"), "phase evidence drift"
                )
    return result


def prefix(root, slots, release_sha):
    binding(root, load(root / "plan.json"), release_sha)
    return ledger.prefix(root, slots, release_sha)


if __name__ == "__main__":
    ledger.launch(freeze, binding, validate_root)
