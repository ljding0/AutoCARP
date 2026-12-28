"""CA-22 developmental gate only. No historical campaign registration."""

import argparse
import fcntl
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
import subprocess

from evaluation.ca21 import launcher as previous
from evaluation.ca22.contract import pdf_preflight, supplement
from evaluation.unseen import five_model as ledger, mac
from evaluation.unseen.five_model import digest, load, require, save, sha
from evaluation.unseen.design import TRACK_TIER2, TRACK_CONTROL, designs

REPO = previous.REPO
MAC = REPO / "runs/mac"
ROOT = MAC / "phases/dev"
OLD = REPO.parent / "ca-21-rerun/runs/mac"
CANDIDATE = "2df0429fbe4da228e95f651a15514553549f0645"
WHEEL = "07b565564540134f54770db308fe12567bfac396aea7d8a4e9c7abc87c46e049"
BASE = "4279225595cb20c2ecc8e3f82b83bc82c5dcf069ed321c52d20a3adf2d8bfe2e"
MODELS = ("mistral-local/mistral-5-flash", "gemma-local/gemma-4-31b-it-nvfp4")
PROFILES = {m: ledger.PROFILES[m] for m in MODELS}
SUPPLIED = "t2-supplied-two-probe-cv"
WEAK = "ctrl-subthreshold-capture"
IDS = (SUPPLIED, WEAK)
TRACKS = (TRACK_TIER2, TRACK_CONTROL)
ARMS = ("native", "autocarp")
RULE = "All four AutoCARP attempts independently pass and each has successful relevant helper evidence. No automatic breadth."
CAMPAIGN = "CA-22-dev"


def inventory():
    tasks = {t["id"]: t for t in designs(TRACKS)}
    return [
        dict(
            model=m,
            task_id=t,
            track=tasks[t]["track"],
            trial=1,
            arm=arm,
            seconds=tasks[t]["seconds"],
            tools=120,
            repeated_calls=8,
        )
        for i, m in enumerate(MODELS)
        for j, t in enumerate(IDS)
        for arm in (ARMS if i == j else ARMS[::-1])
    ]


def baseline():
    path = OLD / "config.json"
    require(sha(path) == BASE, "CA-21 configuration drift")
    return load(path)


def denial_paths():
    # Outside the allowlist by construction. Also demand actual sandbox denials.
    targets = list(map(Path, baseline()["specs"][MODELS[0]]["additional_denials"]))
    targets.extend(
        [
            OLD / "config.json",
            OLD / "parallel21/parallel.py",
            OLD / "runtime/opencarp/bin/bench",
            REPO / "evaluation/ca22/gate.py",
            Path(baseline()["references"]) / "expected.json",
        ]
    )
    targets.extend(OLD / "phases" / phase / "plan.json" for phase in ledger.PHASES)
    targets.extend(
        OLD / "phases" / phase / "complete.json" for phase in ("smoke", "controls")
    )
    targets.extend(Path(baseline()["specs"][m]["pi"]["models"]) for m in MODELS)
    targets.extend(
        sorted(
            p for p in (REPO / "control_center/stages/ca-21").rglob("*") if p.is_file()
        )
    )
    return list(dict.fromkeys(map(str, targets)))


def configuration(candidate, wheel_path, wheel):
    config = baseline()
    config.pop("ca21")
    path = Path(wheel_path)
    require(
        path.parent == MAC / "candidate"
        and path.resolve(strict=True) == path
        and candidate == CANDIDATE
        and wheel == WHEEL,
        "fresh candidate required",
    )
    require(
        sha(path) == wheel
        and len(candidate) == 40
        and all(c in "0123456789abcdef" for c in candidate),
        "candidate pin",
    )
    config["ca22"] = dict(candidate=candidate, wheel_path=str(path), wheel=wheel)
    config["references"] = str(MAC / "references")
    config["specs"] = {m: config["specs"][m] for m in MODELS}
    denied = denial_paths()
    for m, s in config["specs"].items():
        for k in ("mcp_server", "shared_runtime_paths"):
            s[k] = json.loads(
                json.dumps(s[k]).replace(str(OLD / "runtime"), str(MAC / "runtime"))
            )
        s["pi"]["models"] = str(MAC / "profiles" / (m.split("/")[0] + ".json"))
        s.update(
            source_commit=candidate,
            wheel=str(path),
            skill_source=str(MAC / ".agents"),
            additional_denials=denied,
        )
    return config


def tasks_for(config):
    rows = ledger.catalog.build(
        config["references"], config["mesh"], config["examples"], tracks=TRACKS
    )
    selected = []
    for key in IDS:
        (task,) = [t for t in rows if t["id"] == key]
        task["prompt"] += "\n\nCA-22 developmental clarification\n" + supplement(key)
        if key == SUPPLIED:
            task["prompt"] += (
                "\nUse t[i] = org_t + i * inc_t ms from the supplied header, including the first and last saved frames. Export all samples at node_b at the workspace root. No new simulation, including fallback."
            )
        else:
            task["prompt"] += (
                "\nUse exactly the stated stimulus, including when capture fails. Never run a stronger substitute or report a full-trace peak."
            )
        selected.append(task)
    return selected


def freeze(config):
    require(
        sys.platform == "darwin"
        and Path.cwd() == REPO
        and Path(sys.prefix) == MAC / "supervisor"
        and sys.flags.dont_write_bytecode
        and not sys.flags.optimize,
        "use private Mac supervisor -B",
    )
    pins = config["ca22"]
    require(config == configuration(**pins), "configuration drift")
    for dep in (
        (REPO / "evaluation/unseen/supervisor-requirements.txt")
        .read_text()
        .splitlines()
    ):
        name, pin = dep.split("==")
        require(version(name) == pin, "dependency " + name)
    pdf_preflight()
    tasks = tasks_for(config)
    refs = MAC / "references"
    from evaluation.unseen.compare_reference import compare

    parity = compare(refs)
    require(
        all(all(group.values()) for group in parity["exact_matches"].values()),
        "reference mismatch",
    )
    skills = MAC / ".agents/skills"
    expected = subprocess.check_output(
        ["git", "ls-tree", "-r", CANDIDATE, ".agents/skills"], text=True
    )
    manifest = {line.split("\t")[1]: line.split()[2] for line in expected.splitlines()}
    files = sorted((p for p in skills.rglob("*") if p.is_file()), key=str)
    require(
        all(p.resolve() == p for p in files)
        and [str(p.relative_to(MAC)) for p in files] == sorted(manifest),
        "skill set",
    )
    hashes = subprocess.check_output(
        ["git", "hash-object", *files], text=True
    ).splitlines()
    require(hashes == [manifest[k] for k in sorted(manifest)], "candidate skill bytes")
    inputs = ledger.input_hashes(tasks)
    require(
        len(inputs) == 3
        and "<MISSING>" not in inputs.values()
        and all(Path(p).is_relative_to(refs / "tasks" / SUPPLIED) for p in inputs),
        "input scope",
    )
    runtime = {}
    protected = {}
    plugins = {}
    for model, spec in config["specs"].items():
        runtime[model] = ledger.profile(spec, model, pins["candidate"], pins["wheel"])
        plugin = ledger.resolve_plugin_probe_file(spec)
        plugins[model] = str(plugin)
        protected[model] = {}
        for arm in ARMS:
            for p in mac.paths(spec, arm):
                require(
                    not REPO.parents[1].is_relative_to(p)
                    and (
                        not p.is_relative_to(REPO.parents[1])
                        or p.is_relative_to(MAC / "runtime")
                    ),
                    "prior campaign exposure",
                )
            denied = ledger.protected_paths(spec, refs, arm, plugin)
            require(all(p.resolve(strict=True) == p for p in denied), "aliased denial")
            protected[model][arm] = list(map(str, denied))
    inv = mac.measure(config)
    old = previous.prior("smoke")["inventory"]
    for key in (
        "system",
        "tools",
        "sandbox",
        "links",
        "machine",
        "os_build",
        "raw_references",
        "policy_source",
    ):
        require(inv[key] == old[key], key + " drift")
    for s in config["specs"].values():
        for path in s["shared_runtime_paths"]:
            source = path.replace(str(MAC), str(previous.OLD))
            if path == str(MAC / "runtime/settings.yaml"):
                require(
                    Path(path).read_text()
                    == Path(source).read_text().replace(str(previous.OLD), str(MAC)),
                    "settings",
                )
            else:
                require(
                    inv["mounts"][path] == old["mounts"][source], "runtime mount drift"
                )
    hashes = {
        str(refs / k): sha(refs / k) for k in ("expected.json", "provenance.json")
    }
    return dict(
        campaign=CAMPAIGN,
        phase="dev",
        scored=False,
        automatic_retries=False,
        breadth_authorized=False,
        rule=RULE,
        slots=inventory(),
        profiles=PROFILES,
        candidate=pins["candidate"],
        wheel=pins["wheel"],
        config_digest=digest(config),
        runtime=runtime,
        inventory=inv,
        plugin_files=plugins,
        protected=protected,
        task_hashes={t["id"]: digest([t]) for t in tasks},
        task_inputs={t["id"]: ledger.input_hashes([t]) for t in tasks},
        inputs=inputs,
        reference_hashes=hashes,
        parity=parity,
        technical_scripts={k: sha(MAC / k) for k in ("check22.py", "review22.py")},
        source={
            str(p.relative_to(REPO)): sha(p)
            for p in (REPO / "evaluation").rglob("*.py")
        },
    ), tasks


def technical(rows):
    require(
        len(rows) == 4
        and {(r["model"], r["arm"]) for r in rows}
        == {(m, a) for m in MODELS for a in ARMS}
        and len({r["root"] for r in rows}) == 4,
        "four distinct technical probes required",
    )
    for r in rows:
        root = Path(r["root"])
        require(
            root.parent == MAC
            and root.resolve() == root
            and root.name.startswith("tech-"),
            "probe location",
        )
        case = root / "pi/probe/trial-1" / r["arm"]
        files = {
            "config/models.json",
            "actor.sb",
            "events.jsonl",
            "isolation-probes.json",
            "actor-network.jsonl",
            "descendants.jsonl",
            "termination.json",
            "cleanup.json",
        }
        if r["arm"] == "autocarp":
            files.add("config/mcp.json")
        expected = {name: sha(case / name) for name in files}
        log = MAC / "final-live" / f"{sorted(MODELS).index(r['model'])}-{r['arm']}.log"
        expected["log"] = sha(log)
        original = MAC / "profiles" / (r["model"].split("/")[0] + ".json")
        profile = load(original)
        port = load(case / "isolation-probes.json")[-1]["relay_port"]
        profile["providers"][r["model"].split("/")[0]].update(
            baseUrl=f"http://127.0.0.1:{port}/v1", apiKey="local-only"
        )
        require(
            sha(original) == PROFILES[r["model"]]
            and load(case / "config/models.json") == profile,
            "relay profile",
        )
        require(
            expected == r["proof"] and log.read_text().splitlines()[0] == str(root),
            "technical evidence drift",
        )


def binding(plan, pin):
    paths = [ROOT / name for name in ("plan.json", "release.json", "live22.json")]
    require(
        all(p.is_file() and p.resolve() == p for p in paths),
        "gate evidence missing or aliased",
    )
    plan_file, release, live = paths
    require(
        sha(release) == pin
        and load(plan_file) == plan
        and plan["slots"] == inventory(),
        "gate binding",
    )
    data = load(release)
    require(
        data["campaign"] == CAMPAIGN
        and data["approved"] is True
        and data["plan_sha256"] == sha(plan_file)
        and data["live_sha256"] == sha(live)
        and data["technical_verified"] is True
        and data["ca21_verified"] is True,
        "approval",
    )
    terminal = OLD / "phases/scored/complete.json"
    require(
        terminal.resolve() == terminal
        and sha(terminal) == data["ca21_complete_sha256"],
        "CA-21 receipt",
    )
    prior = load(terminal)
    require(
        prior["slots"] == len(prior["receipts"]) == len(set(prior["receipts"])) == 240
        and prior["release"]
        == "325fb0849105bdab26161c06a3e50d2b7ff7921af8f6d07711694aef0c569c34",
        "CA-21 incomplete",
    )
    technical(load(live))
    return dict(plan=sha(plan_file), release=pin, inventory=digest(plan["inventory"]))


def prefix(plan, identity):
    folders = sorted(ROOT.glob("slot-*"))
    require(len(folders) <= 8, "extra attempts")
    chain = []
    for i, folder in enumerate(folders):
        require(
            folder == ROOT / f"slot-{i:03d}" and folder.resolve() == folder,
            "gap or alias",
        )
        start = ledger.start_record(identity, i, plan["slots"][i], chain)
        chain.append(ledger.verify_slot(folder, start, plan))
    return chain


def execute(config, plan, tasks, pin):
    identity = binding(plan, pin)
    chain = prefix(plan, identity)
    require(not (ROOT / "complete.json").exists(), "gate closed")
    for i, slot in enumerate(plan["slots"][len(chain) :], len(chain)):
        spec = config["specs"][slot["model"]]
        if (ROOT / "STOP").exists():
            return
        require(freeze(config)[0] == plan, "pre-run drift")
        mac.readiness(spec)
        require(binding(plan, pin) == identity, "approval drift")
        if (ROOT / "STOP").exists():
            return
        folder = ROOT / f"slot-{i:03d}"
        folder.mkdir()
        start = ledger.start_record(identity, i, slot, chain)
        save(folder / "started.json", start)
        (task,) = [t for t in tasks if t["id"] == slot["task_id"]]
        ledger.run_cohort(
            folder / "cohort", spec, [task], trials=1, arms=(slot["arm"],), slot_trial=1
        )
        ledger.seal_workspace(folder, slot)
        require(
            freeze(config)[0] == plan and binding(plan, pin) == identity,
            "post-run drift",
        )
        save(folder / "receipt.json", ledger.inspect_slot(folder, start, plan))
        chain.append(ledger.verify_slot(folder, start, plan))
        print("sealed", i, chain[-1], flush=True)
    require(len(chain) == 8 and prefix(plan, identity) == chain, "final verification")
    save(
        ROOT / "complete.json",
        dict(**identity, campaign=CAMPAIGN, receipts=chain, slots=8),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--run", metavar="RELEASE_SHA256")
    mode.add_argument("--report", metavar="RELEASE_SHA256")
    args = parser.parse_args()
    os.umask(0o077)
    require(ROOT.resolve() == ROOT and Path.cwd() == REPO, "gate path")
    with (ROOT.parent / ".ca22.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        config = load(MAC / "config.json")
        plan, tasks = freeze(config)
        if args.freeze:
            ROOT.mkdir()
            save(ROOT / "plan.json", plan)
            print(sha(ROOT / "plan.json"))
        elif args.report:
            from evaluation.ca22.report import report

            identity = binding(plan, args.report)
            chain = prefix(plan, identity)
            require(
                len(chain) == 8
                and load(ROOT / "complete.json")
                == dict(**identity, campaign=CAMPAIGN, receipts=chain, slots=8),
                "incomplete gate",
            )
            print(
                json.dumps(
                    report(ROOT, inventory(), chain, identity),
                    indent=2,
                    allow_nan=False,
                )
            )
        elif args.run:
            execute(config, plan, tasks, args.run)


if __name__ == "__main__":
    main()
