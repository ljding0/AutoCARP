"""Conservative, post-completion helper evidence. Never replaces a verdict."""

from collections import Counter
import json
from pathlib import Path
import re
import shlex

from evaluation.ca22.gate import ARMS, CAMPAIGN, IDS, RULE, SUPPLIED, inventory
from evaluation.unseen.five_model import load, require, sha

FIELDS = {"complete_beats", "captured", "last_apd90_ms", "last_peak_vm_mv"}


def result(event):
    content = event["result"]["content"]
    (item,) = content
    data = json.loads(item["text"])
    if not isinstance(data, dict) or item["type"] != "text":
        raise ValueError("unexpected result")
    return data


def path(ws, name):
    return (ws / name).resolve(strict=True)


def fingerprint(data, p):
    return (
        data.get("path") == str(p)
        and data.get("sha256") == sha(p)
        and data.get("bytes") == p.stat().st_size
    )


def probe(ws, args, out, raw, source):
    if not (
        path(ws, args["recording_path"]) == source
        and fingerprint(out["source"], source)
        and args["nodes"] == out["nodes"]
        and raw["node_b"] in out["nodes"]
    ):
        return False
    folder = path(ws, args["output_dir"])
    if not folder.is_relative_to(ws):
        return False
    for name in ("traces.csv", "traces.png", "probes.json"):
        p = folder / name
        if (
            p.resolve() != p
            or not p.is_file()
            or not p.stat().st_size
            or path(ws, out["artifacts"][name]) != p
        ):
            return False
    from PIL import Image

    with Image.open(folder / "traces.png") as image:
        if image.format != "PNG":
            return False
        image.verify()
    if load(folder / "probes.json") != {k: v for k, v in out.items() if k != "ok"}:
        return False
    from evaluation.unseen.oracle import igb
    import numpy as np

    _, times, values = igb(source)
    series = np.loadtxt(folder / "traces.csv", delimiter=",", skiprows=1, ndmin=2)
    return np.array_equal(series, np.column_stack((times, values[:, out["nodes"]])))


def relevant(task, ws, args, name, out, raw, later):
    if task == SUPPLIED:
        source = path(ws, "inputs/vm.igb")
        if name == "probe_recording":
            return probe(ws, args, out, raw, source)
        if name in ("analyze_recording", "complete_study"):
            index = out["artifact_index"]
            file = path(ws, index["path"])
            if not file.is_relative_to(ws) or not file.is_file():
                return False
            measurement = path(ws, load(file)["measurements"]["frames"]["path"])
            return (
                measurement.is_relative_to(ws)
                and fingerprint(load(measurement)["source"], source)
                and path(ws, args["recording_path"]) == source
                and out["state"] == "completed"
                and out["simulation_started"] is False
                and file.is_relative_to(ws)
                and sha(file) == index["sha256"]
                and out["measurements"]["frames"] == raw["frames"]
            )
        if name != "analyze_output":
            return False
        params = args["params"]
        if path(ws, params["path"]) != source or not fingerprint(
            out.get("source", out), source
        ):
            return False
        op = params["operation"]
        if op == "igb-trace":
            return out["node"] in (raw["node_a"], raw["node_b"])
        if op == "speed":
            return out["nodes"] == [raw["node_a"], raw["node_b"]]
        if op == "recording-bundle":
            return out["metrics"]["frames"] == raw["frames"]
        if op == "activation":
            return (
                out["threshold_mv"] == 0
                and out["activated_nodes"] == raw["activated_nodes"]
            )
        return (
            op in ("field-summary", "igb-info")
            and out["frames"] == raw["frames"]
            and out["time_start_ms"] == raw["time_start_ms"]
        )
    if name == "check_artifacts":
        return (
            not later
            and path(ws, args["workspace"]) == ws
            and args["answer"] == "answer.json"
            and FIELDS <= set(args["fields"])
            and not args.get("no_execution")
            and any(
                a["kind"] == "answer"
                and a["path"] == "answer.json"
                and a["ok"] is True
                and a["fields"] == len(load(ws / "answer.json"))
                for a in out["artifacts"]
            )
        )
    if name == "route_study":
        study = args["study_id"].lower()
        relevant_request = (
            "subthreshold" in study
            or "weak" in study
            or "bench" in study
            or (
                "cell" in study
                and any(
                    "stim" in k.lower() and v == 5
                    for k, v in (args.get("parameters") or {}).items()
                )
            )
        )
        advice = out.get("guidance", "") + " " + out.get("limits", "")
        return (
            relevant_request
            and out["route"] in ("native", "review", "complete_study")
            and (
                "exact native protocol" in advice
                or "exact requested protocol" in advice
            )
            and any(bench(command) for command in later if command)
        )
    if name != "analyze_output":
        return False
    params = args["params"]
    header = path(ws, params["path"])
    return (
        header.is_relative_to(ws / "original/pacing")
        and header.name.endswith("_header.txt")
        and params["operation"] in ("cell-metrics", "cell-summary")
        and out["bcl_ms"] == 500
        and out.get("quantity", "Vm") == "Vm"
        and fingerprint(out["source"], header)
        and all(
            fingerprint(f, path(ws, f["path"]))
            and path(ws, f["path"]).parent == header.parent
            for f in out["field_sources"]
            if Path(f["path"]).parent == header.parent
        )
        and len(
            [f for f in out["field_sources"] if Path(f["path"]).parent == header.parent]
        )
        >= 2
    )


def bench(command):
    for line in re.split(r"[;\n]|&&", command.replace("\\\n", " ")):
        try:
            words = shlex.split(line)
        except ValueError:
            continue
        if not words or Path(words[0]).name != "bench" or "--help" in words:
            continue
        flags = dict(re.findall(r"(--[\w-]+)(?:=|\s+)([^\s]+)", line))
        if flags.get("--imp") == "tenTusscherPanfilov" and flags.get("--stim-curr") in (
            "5",
            "5.0",
        ):
            return True
    return False


def cli(command):
    """Only accept a single direct invocation with one JSON result."""
    if any(c in command for c in ";&|<>`$\n"):
        return None
    parts = shlex.split(command)
    if parts[:2] == ["autocarp", "probe-recording"]:
        args = parts[2:]
        start = args.index("--nodes") + 1
        nodes = []
        for value in args[start:]:
            if value.startswith("--"):
                break
            nodes.append(int(value))
        return "probe_recording", dict(
            recording_path=args[0], output_dir=args[1], nodes=nodes
        )
    if parts[:2] == ["autocarp", "check-artifacts"]:
        return "check_artifacts", dict(
            workspace=parts[2],
            answer=parts[parts.index("--answer") + 1],
            fields=[parts[i + 1] for i, v in enumerate(parts) if v == "--field"],
            no_execution="--no-execution" in parts,
        )
    if parts[:2] == ["autocarp", "route"] and len(parts) > 2:
        return "route_study", dict(
            study_id=parts[2],
            parameters=json.loads(parts[parts.index("--parameters") + 1])
            if "--parameters" in parts
            else {},
        )
    return None


def evidence(events, task, ws, raw):
    starts = {}
    ends = {}
    duplicates = set()
    calls = []
    for i, e in enumerate(events):
        kind = e.get("type")
        if kind not in ("tool_execution_start", "tool_execution_end"):
            continue
        key = e.get("toolCallId")
        target = starts if kind == "tool_execution_start" else ends
        if key in target or not key:
            duplicates.add(key)
        target[key] = i, e
        if target is starts:
            calls.append((i, e))
    errors = Counter()
    hits = []
    for i, e in calls:
        key = e.get("toolCallId")
        tool = e["toolName"]
        args = e.get("args", {})
        if tool == "bash":
            try:
                parsed = cli(args.get("command", ""))
            except (ValueError, IndexError):
                continue
            if not parsed:
                continue
            name, args = parsed
        elif tool.startswith("mcp__autocarp__"):
            name = tool.removeprefix("mcp__autocarp__")
        else:
            continue
        j, end = ends.get(key, (-1, {}))
        if (
            key in duplicates
            or j <= i
            or end.get("toolName") != tool
            or end.get("isError") is not False
        ):
            errors["failed_or_unpaired"] += 1
            continue
        try:
            out = result(end)
            if (
                out.get(
                    "ok",
                    (name == "route_study" and "route" in out)
                    or (tool == "bash" and name == "probe_recording"),
                )
                is not True
            ):
                errors["ok_false_or_missing"] += 1
                continue
            later = []
            for k, a in calls:
                if k <= j:
                    continue
                finish, reply = ends.get(a.get("toolCallId"), (-1, {}))
                executed = (
                    a["toolName"] == reply.get("toolName") == "bash"
                    and finish > k
                    and reply.get("isError") is False
                )
                later.append(a["args"].get("command") if executed else None)
            if relevant(task, ws, args, name, out, raw, later):
                hits.append(dict(id=key, tool=name, start_line=i + 1, end_line=j + 1))
        except (
            KeyError,
            TypeError,
            ValueError,
            IndexError,
            AttributeError,
            OSError,
            RuntimeError,
        ):
            errors["unverifiable"] += 1
    return dict(
        qualified=hits,
        errors=dict(errors),
        starts=len(starts),
        ambiguous=bool(duplicates or starts.keys() != ends.keys()),
    )


def summarize(rows):
    require([r["slot"] for r in rows] == inventory(), "wrong development cohort")
    groups = {}
    for task in IDS:
        groups[task] = {}
        for arm in ARMS:
            pair = [
                r
                for r in rows
                if r["slot"]["task_id"] == task and r["slot"]["arm"] == arm
            ]
            groups[task][arm] = dict(
                attempts=len(pair),
                passed=sum(r["passed"] for r in pair),
                seconds=sum(r["duration_s"] for r in pair),
                tools=sum(r["tool_calls"] for r in pair),
                timeouts=sum(r["stop_reason"] == "time_limit" for r in pair),
                usage_complete=sum(
                    r["usage_coverage"]["complete"] is True for r in pair
                ),
                adoption_observed=sum(r["observed"] for r in pair),
                relevant_use=sum(bool(r["helper"]["qualified"]) for r in pair),
            )
    treatment = [r for r in rows if r["slot"]["arm"] == "autocarp"]
    eligible = (
        all(r["integrity"] for r in rows)
        and len(treatment) == 4
        and all(
            r["passed"] is True and r["observed"] and r["helper"]["qualified"]
            for r in treatment
        )
    )
    return dict(
        campaign=CAMPAIGN,
        scored=False,
        rule=RULE,
        eligible_for_breadth_review=eligible,
        breadth_authorized=False,
        by_task=groups,
        attempts=rows,
    )


def report(root, slots, chain, identity):
    rows = []
    for i, slot in enumerate(slots):
        folder = root / f"slot-{i:03d}" / "cohort"
        (v,) = load(folder / "summary.json")["cases"]
        d = folder / v["case_path"]
        events = []
        malformed = False
        for line in (d / "events.jsonl").read_text(errors="replace").splitlines():
            try:
                e = json.loads(line)
                if isinstance(e, dict):
                    events.append(e)
                else:
                    malformed = True
            except ValueError:
                malformed = True
        helper = evidence(events, slot["task_id"], d / "workspace", v["raw"] or {})
        a = v["adoption"]
        checks = v["checks"]
        required = {
            "answer_artifact",
            "reported_measurements",
            "independent_raw_science",
            "raw_protocol_arrays",
            "isolation_probes",
            "inputs_unchanged",
            "valid_timing",
            "agent_finished",
        }
        if slot["task_id"] == SUPPLIED:
            required.add("plot_clock_and_values")
        require(
            required <= checks.keys()
            and v["passed"] is all(value is True for value in checks.values()),
            "verdict mismatch",
        )
        integrity = all(
            checks[k] is True
            for k in ("valid_timing", "isolation_probes", "inputs_unchanged")
        )
        if slot["arm"] == "native" and (a["mcp_call_total"] or helper["qualified"]):
            integrity = False
        observed = (
            not malformed
            and not helper["ambiguous"]
            and helper["starts"] == v["tool_calls"] == v["tool_calls_parsed"]
        )
        rows.append(
            dict(
                slot=slot,
                receipt=chain[i],
                helper=helper,
                observed=observed,
                integrity=integrity,
                **{
                    k: v[k]
                    for k in (
                        "passed",
                        "failure_class",
                        "checks",
                        "duration_s",
                        "tool_calls",
                        "stop_reason",
                        "model_calls",
                        "usage",
                        "usage_coverage",
                        "adoption",
                        "events_sha256",
                    )
                },
            )
        )
    return dict(**identity, **summarize(rows))
