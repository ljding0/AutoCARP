"""Validate CA-38 public CSVs and compute descriptive summaries offline."""

import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal, InvalidOperation
import io
from itertools import product
import json
from pathlib import Path
import re
from statistics import median


DESIGN = (
    "pair_id tier family task_id profile profile_sha256 host lane budget_seconds "
    "budget_tools budget_repeated_calls stratum route_tag slot_native slot_installed first_arm"
).split()
ATTEMPTS = (
    "slot pair_id task_id arm order_position evidence_state grade outcome normal_exit "
    "sealed_before_deadline failure_reason elapsed_s sealed_observed_s tools_observed "
    "usage_coverage input_tokens output_tokens cache_read_tokens cache_write_tokens "
    "first_sim_route mcp_calls_started mcp_calls_bound broker_invocations helper_attribution "
    "receipt_sha256 events_sha256"
).split()
NATIVE, INSTALLED = ARMS = ("native_pi", "installed_autocarp")
ROUTES = {"supported_capability", "exact_native_fallback", "helper_applicable"}
OUTCOMES = {
    "accepted", "answer_mismatch", "time_limit", "tool_limit",
    "agent_incomplete", "infrastructure",
}
USAGE_FIELDS = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens")
COUNTS = ("tools_observed", "mcp_calls_started", "mcp_calls_bound", "broker_invocations")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path, header):
    return parse_csv(path.read_bytes(), header, path.name)


def parse_csv(raw, header, name):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""))
    require(reader.fieldnames == header, f"{name}: unexpected header")
    rows = list(reader)
    require(all(None not in row and None not in row.values() for row in rows),
            f"{name}: irregular row width")
    return rows


def identifier(value):
    return re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./-]*", value) and ".." not in value


def digest(value):
    return re.fullmatch(r"[a-f0-9]{64}", value)


def simulator_route(value):
    return value in {"", "none"} or re.fullmatch(r"(mcp|bash)_[a-z][a-z0-9_]{0,63}", value)


def natural(value):
    require(re.fullmatch(r"[0-9]+", value), f"expected a nonnegative integer: {value!r}")
    return int(value)


def seconds(value):
    require(re.fullmatch(r"[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?", value),
            f"expected a nonnegative decimal: {value!r}")
    parsed = Decimal(value)
    require(parsed.is_finite(), f"expected finite seconds: {value!r}")
    return parsed


def validate_design(rows):
    require(len(rows) == 36, "design must contain 36 pairs")
    assignments, tasks, profiles = {}, {}, {}
    pair_ids, cells = set(), set()
    for pair in rows:
        pid, task, profile = (pair[k] for k in ("pair_id", "task_id", "profile"))
        require(re.fullmatch(r"P[0-9]{2}", pid) and pid not in pair_ids, f"invalid or duplicate pair {pid}")
        require(re.fullmatch(r"T[0-9]{2}", task), f"{pid}: invalid public task ID")
        require(all(identifier(pair[k]) for k in ("family", "profile", "host", "lane")),
                f"{pid}: invalid public identifier")
        require(digest(pair["profile_sha256"]), f"{pid}: invalid profile SHA-256")
        require(pair["tier"] in {"2", "3"}, f"{pid}: invalid tier")
        require(pair["stratum"] in {"execution", "supplied_data"}, f"{pid}: invalid stratum")
        require(pair["route_tag"] in ROUTES, f"{pid}: invalid route tag")
        require(pair["first_arm"] in ARMS, f"{pid}: invalid first arm")
        limits = (seconds(pair["budget_seconds"]), natural(pair["budget_tools"]),
                  natural(pair["budget_repeated_calls"]))
        require(all(limit > 0 for limit in limits), f"{pid}: nonpositive budget")
        task_spec = tuple(pair[k] for k in ("tier", "family", "stratum", "route_tag"))
        profile_spec = (pair["profile_sha256"], pair["host"])
        require(tasks.setdefault(task, task_spec) == task_spec, f"{task}: inconsistent task tags")
        require(profiles.setdefault(profile, profile_spec) == profile_spec, f"{profile}: inconsistent profile pin or host")
        require((task, profile) not in cells, f"{pid}: overlapping task/profile assignments")
        pair_ids.add(pid)
        cells.add((task, profile))
        for slot_field, arm in zip(("slot_native", "slot_installed"), ARMS, strict=True):
            slot = natural(pair[slot_field])
            require(slot not in assignments, f"{pid}: slot {slot} is assigned twice")
            assignments[slot] = (pair, arm)
    require(pair_ids == {f"P{i:02}" for i in range(36)}, "expected pair IDs P00–P35")
    require(set(assignments) == set(range(72)), "expected slots 0–71")
    require(set(tasks) == {f"T{i:02}" for i in range(1, 13)} and len(profiles) == 3,
            "expected 12 tasks and three profiles")
    require(cells == set(product(tasks, profiles)), "incomplete task/profile grid")
    family_tasks = Counter(spec[1] for spec in tasks.values())
    execution = [spec for spec in tasks.values() if spec[2] == "execution"]
    fallback = [spec for spec in tasks.values() if spec[3] == "exact_native_fallback"]
    require(len(family_tasks) == 6 and set(family_tasks.values()) == {2}, "expected two tasks in each of six families")
    require(len(execution) >= 8 and {spec[1] for spec in execution} == set(family_tasks),
            "expected at least eight execution tasks and one per family")
    require(len(fallback) == 2 and all(spec[2] == "execution" for spec in fallback)
            and len({spec[1] for spec in fallback}) == 2, "expected two execution fallback tasks in distinct families")
    return assignments


def validate_attempts(rows, assignments):
    require(len(rows) == len(assignments), "expected a row for every assigned slot")
    attempts = {}
    for row in rows:
        slot = natural(row["slot"])
        require(slot in assignments and slot not in attempts, f"invalid or duplicate attempt slot {slot}")
        pair, arm = assignments[slot]
        expected = (pair["pair_id"], pair["task_id"], arm, str(int(pair["first_arm"] != arm)))
        actual = tuple(row[field] for field in ("pair_id", "task_id", "arm", "order_position"))
        require(actual == expected, f"slot {slot}: attempt differs from frozen assignment")
        state, grade, outcome = (row[k] for k in ("evidence_state", "grade", "outcome"))
        require(state in {"sealed", "reconciled", "unobserved"}, f"slot {slot}: invalid evidence state")
        if state == "unobserved":
            require(grade == outcome == "", f"slot {slot}: unobserved grade and outcome must be blank")
        else:
            require(grade in {"pass", "fail"} and outcome in OUTCOMES,
                    f"slot {slot}: observed record needs a grade and outcome")
            require((grade == "pass") == (outcome == "accepted"), f"slot {slot}: contradictory grade and outcome")
            require(digest(row["receipt_sha256"]), f"slot {slot}: observed grade needs a receipt hash")
        if state == "sealed":
            require(digest(row["events_sha256"]), f"slot {slot}: sealed grade needs an event hash")
        for key in ("receipt_sha256", "events_sha256"):
            require(not row[key] or digest(row[key]), f"slot {slot}: invalid {key}")
        for key in ("normal_exit", "sealed_before_deadline"):
            require(row[key] in {"", "true", "false"}, f"slot {slot}: invalid {key}")
        require(not row["failure_reason"] or re.fullmatch(r"[a-z][a-z0-9_]{0,63}", row["failure_reason"]),
                f"slot {slot}: failure reason must be a public code")
        require(simulator_route(row["first_sim_route"]),
                f"slot {slot}: invalid first simulation route")
        require(row["helper_attribution"] in {"", "sole_source", "mixed", "native_only", "none"},
                f"slot {slot}: invalid helper attribution")
        coverage = row["usage_coverage"]
        require(coverage in {"complete", "partial", "none"}, f"slot {slot}: invalid usage coverage")
        if coverage == "complete":
            require(all(row[field] != "" for field in USAGE_FIELDS), f"slot {slot}: missing complete usage fields")
        else:
            require(not any(row[field] for field in USAGE_FIELDS), f"slot {slot}: incomplete usage totals must be blank")
        numbers = {key: natural(row[key]) if row[key] else None for key in USAGE_FIELDS + COUNTS}
        elapsed, seal_time = (seconds(row[k]) if row[k] else None for k in ("elapsed_s", "sealed_observed_s"))
        if grade == "pass":
            require(row["sealed_before_deadline"] == "true" and seal_time is not None,
                    f"slot {slot}: pass requires a timed, on-deadline seal")
        if row["sealed_before_deadline"] == "true" and seal_time is not None:
            require(seal_time <= seconds(pair["budget_seconds"]), f"slot {slot}: seal is after the budget")
        bound, started = numbers["mcp_calls_bound"], numbers["mcp_calls_started"]
        if bound is not None and started is not None:
            require(bound <= started, f"slot {slot}: linked calls exceed starts")
        attempts[slot] = dict(row, **numbers, elapsed_s=elapsed, sealed_observed_s=seal_time)
    return attempts


def grade_bounds(grade):
    return {"pass": (1, 1), "fail": (0, 0), "": (0, 1)}[grade]


def arm_summary(rows):
    passed = sum(row["grade"] == "pass" for row in rows)
    unknown = sum(not row["grade"] for row in rows)
    timed = [row["elapsed_s"] for row in rows if row["elapsed_s"] is not None]
    tools = [row["tools_observed"] for row in rows if row["tools_observed"] is not None]
    complete = [row for row in rows if row["usage_coverage"] == "complete"]
    return {
        "assigned": len(rows), "passes": passed, "failures": len(rows) - passed - unknown,
        "unknown": unknown, "pass_bounds": [passed, passed + unknown],
        "grades_observed": len(rows) - unknown,
        "outcomes": dict(Counter(row["outcome"] or "unknown" for row in rows)),
        "failure_reasons": dict(Counter(row["failure_reason"] for row in rows if row["failure_reason"])),
        "first_routes": dict(Counter(row["first_sim_route"] or "unknown" for row in rows)),
        "helper_attributions": dict(Counter(row["helper_attribution"] or "unknown" for row in rows)),
        "timing_observed": len(timed), "actor_seconds_observed": sum(timed) if timed else None,
        "seconds_per_acceptance": sum(timed) / passed if len(timed) == len(rows) and passed and not unknown else None,
        "tool_counts_observed": len(tools), "tools_observed_total": sum(tools) if tools else None,
        "usage_coverage": dict(Counter(row["usage_coverage"] for row in rows)),
        "complete_usage_totals": {key: sum(row[key] for row in complete) for key in USAGE_FIELDS} if complete else None,
    }


def resource_value(row, resource):
    if resource == "total_tokens":
        if row["usage_coverage"] == "complete":
            return row["input_tokens"] + row["output_tokens"]
        return None
    return row[resource]


def resource_difference(native, installed, resource):
    left = resource_value(native, resource)
    right = resource_value(installed, resource)
    return right - left if left is not None and right is not None else None


def paired_resources(pairs):
    result = {}
    for key in ("elapsed_s", "tools_observed", "total_tokens", *USAGE_FIELDS):
        differences = []
        for _, native, installed in pairs:
            difference = resource_difference(native, installed, key)
            if difference is not None:
                differences.append(difference)
        result[key] = {
            "eligible": len(differences), "pairs": len(pairs),
            "mean": sum(map(Decimal, differences)) / len(differences) if differences else None,
            "median": median(list(map(Decimal, differences))) if differences else None,
            "lower": sum(n < 0 for n in differences), "tied": differences.count(0),
            "higher": sum(n > 0 for n in differences),
        }
    return result


def pair_state(native, installed):
    if not (native["grade"] and installed["grade"]):
        return "unresolved"
    outcomes = {("pass", "pass"): "both_pass", ("fail", "pass"): "installed_only",
                ("pass", "fail"): "native_only", ("fail", "fail"): "neither_pass"}
    return outcomes[native["grade"], installed["grade"]]


def pair_bounds(native, installed):
    n_min, n_max = grade_bounds(native["grade"])
    i_min, i_max = grade_bounds(installed["grade"])
    return i_min - n_max, i_max - n_min


def summarize(pairs):
    n = len(pairs)
    states = Counter(pair_state(native, installed) for _, native, installed in pairs)
    bounds = [pair_bounds(native, installed) for _, native, installed in pairs]
    lower = sum(value[0] for value in bounds)
    upper = sum(value[1] for value in bounds)
    joint = [pair for pair in pairs if pair_state(*pair[1:]) == "both_pass"]
    return {
        "assigned_pairs": n, "assigned_attempts": 2*n,
        "pair_counts": {key: states[key] for key in ("both_pass", "installed_only", "native_only", "neither_pass", "unresolved")},
        "net_win_bounds": [lower, upper],
        "delta_pp_bounds": [Decimal(100 * bound) / n for bound in (lower, upper)],
        "net_wins": lower if lower == upper else None,
        "delta_pp": Decimal(100 * lower) / n if lower == upper else None,
        "first_arm_counts": dict(Counter(pair["first_arm"] for pair, _, _ in pairs)),
        "arms": {arm: arm_summary([pair[index] for pair in pairs]) for index, arm in enumerate(ARMS, 1)},
        "paired_resources": paired_resources(pairs),
        "joint_pass_resources": paired_resources(joint),
    }


def report(design, attempts):
    rows = [(p, attempts[int(p["slot_native"])], attempts[int(p["slot_installed"])])
            for p in sorted(design, key=lambda p: p["pair_id"])]
    summary = {"suite": summarize(rows)}
    for dimension in ("tier", "family", "task_id", "profile", "stratum", "route_tag"):
        groups = defaultdict(list)
        for row in rows:
            groups[row[0][dimension]].append(row)
        summary[dimension] = {label: summarize(group) for label, group in sorted(groups.items())}
    summary["strata"] = {}
    sensitivity = {}
    for stratum in sorted({row[0]["stratum"] for row in rows}):
        population = [row for row in rows if row[0]["stratum"] == stratum]
        summary["strata"][stratum] = {}
        for dim in ("tier", "family", "task_id", "profile"):
            labels = {row[0][dim] for row in population}
            summary["strata"][stratum][dim] = {
                label: summarize([row for row in population if row[0][dim] == label])
                for label in sorted(labels)
            }
    for dim in ("family", "task_id"):
        sensitivity[dim] = {
            label: summarize([row for row in rows if row[0][dim] != label])
            for label in summary[dim]
        }
    return {
        "summary": summary, "leave_one_out": sensitivity,
        "pairs": [
            {"pair_id": pair["pair_id"], "state": pair_state(native, installed),
             "net_win_bounds": pair_bounds(native, installed),
             "differences": {
                 key: resource_difference(native, installed, key)
                 for key in ("elapsed_s", "tools_observed", "total_tokens")
             }}
            for pair, native, installed in rows
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design_csv", type=Path)
    parser.add_argument("attempts_csv", type=Path)
    args = parser.parse_args()
    try:
        design = read_csv(args.design_csv, DESIGN)
        attempts = validate_attempts(read_csv(args.attempts_csv, ATTEMPTS), validate_design(design))
        output = report(design, attempts)
    except (OSError, ValueError, InvalidOperation) as exc:
        parser.exit(1, f"CA-38 validation failed: {exc}\n")
    print(json.dumps(output, default=str, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
