"""Render a self-contained CA-38 dashboard from the validated public CSVs."""

import argparse
from decimal import InvalidOperation
from hashlib import sha256
from html import escape
import json
from pathlib import Path

from ca38_reporting import (
    ARMS, ATTEMPTS, DESIGN, INSTALLED, NATIVE, digest, read_csv, report,
    require, validate_attempts, validate_design,
)

GROUPS = (
    ("tier", "Tier"), ("family", "Workflow family"), ("task_id", "Task"),
    ("profile", "Model profile"), ("stratum", "Workload"), ("route_tag", "Route tag"),
)
METRICS = {
    "elapsed_s": "Actor seconds", "tools_observed": "Tool calls", "total_tokens": "Input + output tokens",
    "input_tokens": "Input tokens", "output_tokens": "Output tokens",
    "cache_read_tokens": "Cache reads", "cache_write_tokens": "Cache writes",
}
PAIR_COUNTS = ("both_pass", "installed_only", "native_only", "neither_pass", "unresolved")
ARM_NAMES = {NATIVE: "Native Pi", INSTALLED: "AutoCARP"}
MISSING = "—"
STYLE = """
:root{color-scheme:light dark;font:16px/1.55 system-ui,sans-serif}
body{max-width:1120px;margin:2.5rem auto;padding:0 1.2rem 3rem}
h1,h2,h3{line-height:1.2}h2{margin-top:2rem}
.status{border-inline-start:4px solid #5687b5;padding:.7rem 1rem;background:color-mix(in srgb,#5687b5 12%,transparent)}
.scroll{overflow:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:.45rem .65rem;border-bottom:1px solid #8886;text-align:right;vertical-align:top;white-space:nowrap}
th:first-child,td:first-child{text-align:left}caption{text-align:left;font-weight:600;margin-bottom:.5rem}
details{border-top:1px solid #8886;padding:.5rem 0}summary{cursor:pointer;font-weight:600}
code{overflow-wrap:anywhere}a{color:inherit}small{font-size:.85rem}
"""


def file_digest(path):
    return sha256(path.read_bytes()).hexdigest()


def audited_export(path, design_path, attempts_path, rows):
    """Bind the reviewed scope to exact public bytes. Sealed evidence is reviewed upstream."""
    value = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(value, dict), "expected an audit manifest object")
    require(value.get("design_sha256") == file_digest(design_path), "audit design digest does not match")
    require(value.get("attempts_sha256") == file_digest(attempts_path), "audit attempt digest does not match")
    audit_hash = value.get("audit_sha256", "")
    require(isinstance(audit_hash, str) and digest(audit_hash), "invalid independent audit digest")
    audited = value.get("audited_slots")
    require(isinstance(audited, list) and all(type(slot) is int and slot in rows for slot in audited),
            "invalid audited slot list")
    require(len(set(audited)) == len(audited), "duplicate audited slot")
    evidence_keys = set(ATTEMPTS[6:]) - {"usage_coverage"}
    observed = {
        slot for slot, row in rows.items()
        if row["evidence_state"] != "unobserved" or row["usage_coverage"] != "none"
        or any(row[key] not in ("", None) for key in evidence_keys)
    }
    require(observed <= set(audited), "export contains evidence outside the audited slot scope")
    return audit_hash, len(audited)


def cell(value):
    return escape(MISSING if value is None or value == "" else str(value))


def table(title, headers, rows):
    parts = ['<div class="scroll"><table><caption>', cell(title), '</caption><thead><tr>']
    parts.extend(f'<th scope="col">{cell(label)}</th>' for label in headers)
    parts.append('</tr></thead><tbody>')
    for label, *values in rows:
        parts.extend(('<tr>', f'<th scope="row">{cell(label)}</th>',
                      *(f'<td>{cell(value)}</td>' for value in values), '</tr>'))
    parts.append('</tbody></table></div>')
    return ''.join(parts)


def interval(bounds, decimals=False):
    low, high = (f"{n:+.2f}" if decimals else str(n) for n in bounds)
    return low if low == high else f"{low} to {high}"


def outcomes(title, groups):
    def rows():
        for label, group in groups.items():
            native, installed = (group["arms"][arm] for arm in ARMS)
            yield (label, group["assigned_pairs"], interval(native["pass_bounds"]),
                   interval(installed["pass_bounds"]),
                   *(group["pair_counts"][key] for key in PAIR_COUNTS),
                   interval(group["net_win_bounds"]), interval(group["delta_pp_bounds"], True))
    return table(title, ("Group", "Pairs", "Native passes", "AutoCARP passes", "Both pass",
                         "AutoCARP only", "Native only", "Neither", "Unresolved",
                         "Net wins", "Δ percentage points"), rows())


def resource_tables(group_name, group):
    def differences():
        for subset, key in (("All pairs", "paired_resources"), ("Joint passes", "joint_pass_resources")):
            for metric, label in METRICS.items():
                data = group[key][metric]
                yield (label, subset, f"{data['eligible']}/{data['pairs']}", display(data["mean"]),
                       display(data["median"]), data["lower"], data["tied"], data["higher"])

    def arms():
        for arm, label in ARM_NAMES.items():
            data = group["arms"][arm]
            count = data["assigned"]
            yield (label, f"{data['grades_observed']}/{count}", f"{data['timing_observed']}/{count}",
                   display(data["actor_seconds_observed"]), display(data["seconds_per_acceptance"]),
                   f"{data['tool_counts_observed']}/{count}", data["tools_observed_total"],
                   f"{data['usage_coverage'].get('complete', 0)}/{count}",
                   counts(data["outcomes"]), counts(data["first_routes"]), counts(data["helper_attributions"]))

    return (table(group_name + " differences", ("Metric", "Subset", "Eligible / pairs", "Mean", "Median",
                                               "Lower", "Tied", "Higher"), differences()) +
            table(group_name + " arm coverage", ("Arm", "Grades", "Timing", "Observed seconds",
                                                  "Seconds / pass", "Tools measured", "Observed tool calls",
                                                  "Complete usage", "Outcomes", "First routes",
                                                  "Helper attribution"), arms()))


def counts(values):
    return ", ".join(f"{name} {count}" for name, count in sorted(values.items()))


def display(value):
    return f"{value:,.2f}" if value is not None else None


def render(design, attempts, data, status):
    summary = data["summary"]
    suite = summary["suite"]
    grades = sum(a["grades_observed"] for a in suite["arms"].values())
    coverage = f"{grades} of {suite['assigned_attempts']} assigned attempts have observed grades."
    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>CA-38 paired benchmark</title><style>', STYLE, '</style></head><body><main>',
        '<h1>CA-38 paired benchmark</h1><p class="status">', cell(status), ' ', cell(coverage), '</p>',
        '<p>Differences are AutoCARP minus native Pi. Intervals cover feasible outcomes for missing grades. '
        'Each resource comparison uses pairs with both measurements. All-pair and joint-pass denominators appear below.</p>',
        '<h2>Paired outcomes</h2>', outcomes("All assigned pairs", {"Suite": suite}),
    ]
    for key, title in GROUPS:
        parts.extend(('<details open><summary>', cell(title), '</summary>', outcomes(title, summary[key]), '</details>'))
    for stratum, dimensions in summary["strata"].items():
        parts.extend(('<details><summary>', cell(f"{stratum} breakdown"), '</summary>'))
        for key, title in GROUPS[:4]:
            parts.append(outcomes(title, dimensions[key]))
        parts.append('</details>')
    parts.extend(('<h2>Resources</h2>', resource_tables("Suite", suite)))
    groups = [(title, summary[key]) for key, title in GROUPS]
    for stratum, dimensions in summary["strata"].items():
        groups.extend((f"{stratum} · {title}", dimensions[key]) for key, title in GROUPS[:4])
    for title, sections in groups:
        parts.extend(('<details><summary>', cell(title), '</summary>'))
        for label, group in sections.items():
            parts.append(resource_tables(label, group))
        parts.append('</details>')
    parts.append('<h2>Leave-one-out sensitivity</h2>')
    for key, title in (("task_id", "Omit one task"), ("family", "Omit one family")):
        parts.extend(('<details><summary>', cell(title), '</summary>',
                      outcomes(title, data["leave_one_out"][key]), '</details>'))
    parts.append('<h2>Assigned pairs</h2>')
    pair_ids = {row["pair_id"]: row for row in design}
    rows = []
    for result in data["pairs"]:
        row = pair_ids[result["pair_id"]]
        native = attempts[int(row["slot_native"])]
        installed = attempts[int(row["slot_installed"])]
        delta = result["differences"]
        rows.append((
            row["pair_id"], row["tier"], row["family"], row["task_id"], row["profile"],
            row["first_arm"], f'{native["slot"]} · {native["outcome"] or "unknown"}',
            f'{installed["slot"]} · {installed["outcome"] or "unknown"}',
            interval(result["net_win_bounds"]), display(delta["elapsed_s"]),
            delta["tools_observed"], delta["total_tokens"],
        ))
    parts.append(table("One row per assigned pair",
                       ("Pair", "Tier", "Family", "Task", "Profile", "First arm",
                        "Native slot / outcome", "AutoCARP slot / outcome", "Net-win bounds",
                        "Δ seconds", "Δ tools", "Δ tokens"), rows))
    parts.append('</main></body></html>\n')
    return ''.join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design_csv", type=Path)
    parser.add_argument("attempts_csv", type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--synthetic", action="store_true", help="label the page as a synthetic fixture")
    source.add_argument("--audit-manifest", type=Path, help="manifest identifying the independently audited export")
    args = parser.parse_args()
    try:
        design = read_csv(args.design_csv, DESIGN)
        attempts = validate_attempts(read_csv(args.attempts_csv, ATTEMPTS), validate_design(design))
        if args.synthetic:
            status = "Synthetic preview. Values are fixture data."
        else:
            audit_hash, covered = audited_export(args.audit_manifest, args.design_csv, args.attempts_csv, attempts)
            status = f"Independent audit {audit_hash}. Reviewed slot scope {covered}/{len(attempts)}."
        print(render(design, attempts, report(design, attempts), status), end="")
    except (OSError, ValueError, InvalidOperation) as exc:
        parser.exit(1, f"CA-38 dashboard validation failed: {exc}\n")


if __name__ == "__main__":
    main()
