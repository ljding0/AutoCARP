"""Render a self-contained CA-38 dashboard from the validated public CSVs."""

import argparse
from decimal import InvalidOperation
from html import escape
import json
from pathlib import Path

from ca38_reconcile import hash_bytes, valid_digest, validate_export_audit
from ca38_reporting import (
    ARMS, ATTEMPTS, DESIGN, INSTALLED, NATIVE, parse_csv, report, require, validate_attempts,
    validate_design,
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


def terminal_incident(raw, audits, assignments, rows):
    provenance = json.loads(raw)
    require(isinstance(provenance, dict) and provenance.get("host") == "ana",
            "expected Ana terminal runtime provenance")
    require(len(audits) == 2, "terminal incident requires both host audit statements")
    ana = next(audit for audit in audits if audit["host"] == "ana")
    require(hash_bytes(raw) == ana.get("runtime_segments_sha256"),
            "Ana runtime provenance digest does not match the independent audit")
    require(provenance.get("attempts_sha256") == ana["attempts_sha256"],
            "runtime provenance does not bind the audited Ana attempt bytes")
    require(all(valid_digest(provenance.get(key)) for key in ("plan", "incident")),
            "runtime provenance needs plan and incident digests")
    require(provenance["plan"] == ana.get("plan") and provenance["incident"] == ana.get("incident_sha256"),
            "Ana plan or incident does not match the independent audit")
    slot = provenance.get("interrupted_slot")
    require(type(slot) is int and slot in assignments and assignments[slot][0]["host"] == "ana",
            "runtime provenance has an invalid interrupted slot")
    require(provenance.get("interrupted_state") == "no_frozen_verdict",
            "runtime provenance needs an unresolved incident disposition")
    require({number for number, row in rows.items() if not row["grade"]} == {slot},
            "the interrupted slot must be the sole unresolved grade")
    segments = provenance.get("source_segments")
    require(isinstance(segments, list) and len(segments) == 2, "expected two Ana runtime segments")
    covered = set()
    for segment in segments:
        require(isinstance(segment, dict) and all(valid_digest(segment.get(key)) for key in
                                                 ("inventory", "admission", "release")),
                "invalid Ana runtime segment pins")
        slots, observed = segment.get("slots"), segment.get("observed")
        require(isinstance(slots, list) and isinstance(observed, list)
                and all(type(number) is int and number in assignments for number in slots + observed),
                "invalid Ana runtime segment slots")
        require(len(slots) == len(set(slots)) and not covered.intersection(slots),
                "overlapping Ana runtime segments")
        require(observed == [number for number in slots if number != slot],
                "runtime segment grade scope differs from the incident disposition")
        covered.update(slots)
    require(covered == {number for number, (pair, _) in assignments.items() if pair["host"] == "ana"},
            "runtime segments do not cover the assigned Ana slots")
    require(segments[0]["slots"] == sorted(number for number in covered if number <= slot)
            and segments[1]["slots"] == sorted(number for number in covered if number > slot),
            "runtime segment cutover differs from the incident boundary")
    return slot


def audit_status(path, design_bytes, attempt_bytes, assignments, rows, runtime_path=None):
    value = json.loads(path.read_text(encoding="utf-8"))
    scope = validate_export_audit(value, hash_bytes(design_bytes), hash_bytes(attempt_bytes), assignments, rows)
    coverage = f"Reviewed slot scope {len(scope)}/{len(rows)}."
    if "source_audits" not in value:
        require(runtime_path is None, "terminal runtime provenance requires a reconciled export")
        return f"Independent audit {value['audit_sha256']}. {coverage}", False, None
    hosts = ", ".join(source["host"] for source in value["source_audits"])
    status = f"Reconciled host audits ({hosts}). {coverage} Reconciliation SHA-256 {value['reconciliation_sha256']}."
    if runtime_path is None:
        return status, len(scope) == len(rows) and len(value["source_audits"]) == 2, None
    raw = runtime_path.read_bytes()
    unknown = terminal_incident(raw, value["source_audits"], assignments, rows)
    status += (f" Terminal coverage includes unresolved slot {unknown:03}. "
               f"Ana runtime provenance SHA-256 {hash_bytes(raw)}.")
    return status, True, unknown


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


def grade_coverage(suite):
    return sum(arm["grades_observed"] for arm in suite["arms"].values())


TARGET_HEADERS = ("Criterion", "Target", "Observed or feasible range", "Status")
TARGET_NOTE = (
    "Targets are evaluated against the fixed assigned denominators. A positive difference "
    "requires at least one net win. Scientific and provenance findings remain part of the independent audit."
)


def target_rows(summary):
    def positive_bounds(groups):
        lower, upper = zip(*(row["net_win_bounds"] for row in groups.values()), strict=True)
        return sum(value > 0 for value in lower), sum(value > 0 for value in upper)

    def evaluation(bounds, target):
        lower, upper = bounds
        if lower >= target:
            return "Met"
        if upper < target:
            return "Below target"
        return "Unresolved"

    overall = summary["suite"]
    execution = summary["stratum"]["execution"]
    measures = (
        ("Net wins across all pairs", 4, overall["net_win_bounds"], ""),
        ("Families with a positive difference", 3, positive_bounds(summary["family"]), ""),
        ("Profiles with a positive difference", 2, positive_bounds(summary["profile"]), ""),
        ("Execution acceptance difference", 10, execution["delta_pp_bounds"], " pp"),
        ("Execution families with a positive difference", 2,
         positive_bounds(summary["strata"]["execution"]["family"]), ""),
    )
    return [
        (label, f"At least {target}{unit}", interval(bounds, decimals=bool(unit)) + unit,
         evaluation(bounds, target))
        for label, target, bounds, unit in measures
    ]


def family_review(summary):
    confirmed, possible = [], []
    for family, group in summary["family"].items():
        lower, upper = group["net_win_bounds"]
        if upper <= -2:
            confirmed.append(family)
        elif lower <= -2:
            possible.append(family)
    parts = ["The family review threshold is two net losses or more."]
    parts.append(f"Families at this threshold include {', '.join(confirmed)}." if confirmed
                 else "No family is confirmed at this threshold.")
    if possible:
        parts.append(f"Missing grades leave {', '.join(possible)} able to reach this threshold.")
    return " ".join(parts)


def render(design, attempts, data, status, *, complete_audit=False, terminal_unresolved=None):
    summary = data["summary"]
    suite = summary["suite"]
    grades = grade_coverage(suite)
    coverage = f"{grades} of {suite['assigned_attempts']} assigned attempts have observed grades."
    if terminal_unresolved is not None:
        title = "CA-38 terminal paired benchmark · One unresolved grade"
    else:
        title = "CA-38 partial paired benchmark" if grades < suite["assigned_attempts"] else "CA-38 paired benchmark"
    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>', cell(title), '</title><style>', STYLE, '</style></head><body><main>',
        '<h1>', cell(title), '</h1><p class="status">', cell(status), ' ', cell(coverage), '</p>',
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
    if complete_audit:
        parts.extend(('<h2>Prospective release evidence targets</h2><p>', cell(TARGET_NOTE), '</p>',
                      table("Targets from the release plan", TARGET_HEADERS, target_rows(summary)),
                      '<p>', cell(family_review(summary)), '</p>'))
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


def markdown_table(headers, rows):
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(value).replace("|", r"\|") for value in row) + " |")
    return lines


def render_markdown(design, attempts, data, status, *, synthetic=False, complete_audit=False,
                    terminal_unresolved=None):
    summary = data["summary"]
    suite = summary["suite"]
    grades = grade_coverage(suite)
    assigned = suite["assigned_attempts"]
    if terminal_unresolved is not None:
        title = "CA-38 terminal results · One unresolved grade"
    else:
        title = "CA-38 partial results" if grades < assigned else "CA-38 results"
    if synthetic:
        title += " · Synthetic preview"
    host_slots = {}
    for pair in design:
        host_slots.setdefault(pair["host"], []).extend((int(pair["slot_native"]), int(pair["slot_installed"])))
    host_coverage = []
    for host, slots in sorted(host_slots.items()):
        observed = sum(bool(attempts[slot]["grade"]) for slot in slots)
        host_coverage.append(f"{host} {observed}/{len(slots)}")
    lines = [
        f"# {title}", "", status, "",
        f"{grades}/{assigned} assigned attempts have observed grades across {suite['assigned_pairs']} assigned pairs.",
        f"Observed grades by host ({', '.join(host_coverage)}).", "",
        "## Paired outcomes", "",
        "Arm cells give observed passes / observed grades. Bounds keep every assigned pair in the denominator.",
        "",
    ]
    groups = [
        ("Overall", suite),
        *((f"Tier {label}", group) for label, group in summary["tier"].items()),
        *((label, group) for label, group in summary["profile"].items()),
    ]
    if complete_audit:
        groups.extend((label, group) for key in ("task_id", "family", "stratum")
                      for label, group in summary[key].items())
    outcomes = []
    contrasts = []
    for label, group in groups:
        native, installed = (group["arms"][arm] for arm in ARMS)
        outcomes.append((
            label, group["assigned_pairs"], f"{native['passes']}/{native['grades_observed']}",
            f"{installed['passes']}/{installed['grades_observed']}",
            *(group["pair_counts"][key] for key in PAIR_COUNTS),
            interval(group["net_win_bounds"]), interval(group["delta_pp_bounds"], True),
        ))
        for name, key in (("All pairs", "paired_resources"), ("Joint passes", "joint_pass_resources")):
            metrics = []
            for metric in ("elapsed_s", "total_tokens"):
                stats = group[key][metric]
                metrics.extend((
                    f"{stats['eligible']}/{stats['pairs']}", display(stats["mean"]) or MISSING,
                    display(stats["median"]) or MISSING,
                ))
            contrasts.append((label, name, *metrics))
    lines.extend(markdown_table(
        ("Group", "Assigned pairs", "Native pass / grade", "AutoCARP pass / grade",
         "Both pass", "AutoCARP only", "Native only", "Neither", "Unresolved",
         "Net wins", "Δ percentage points"), outcomes,
    ))
    lines.extend((
        "", "## Paired resource contrasts", "",
        "Differences are AutoCARP minus native Pi. Eligibility requires both measurements. "
        "Token totals use complete input plus output records. A dash denotes an unavailable estimate.",
        "",
    ))
    lines.extend(markdown_table(
        ("Group", "Pairs", "Seconds eligible", "Mean Δ s", "Median Δ s",
         "Tokens eligible", "Mean Δ tokens", "Median Δ tokens"), contrasts,
    ))
    if complete_audit:
        lines.extend(("", "## Prospective release evidence targets", "", TARGET_NOTE, ""))
        lines.extend(markdown_table(TARGET_HEADERS, target_rows(summary)))
        lines.extend(("", family_review(summary)))
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design_csv", type=Path)
    parser.add_argument("attempts_csv", type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--synthetic", action="store_true", help="label the page as a synthetic fixture")
    source.add_argument("--audit-manifest", type=Path, help="manifest identifying the independently audited export")
    parser.add_argument("--format", choices=("html", "markdown"), default="html")
    parser.add_argument("--ana-runtime-segments", type=Path,
                        help="reviewed terminal Ana provenance for an unresolved incident")
    args = parser.parse_args()
    try:
        design_bytes = args.design_csv.read_bytes()
        attempt_bytes = args.attempts_csv.read_bytes()
        design = parse_csv(design_bytes, DESIGN, args.design_csv.name)
        assignments = validate_design(design)
        attempts = validate_attempts(parse_csv(attempt_bytes, ATTEMPTS, args.attempts_csv.name), assignments)
        complete_audit = False
        terminal_unresolved = None
        if args.synthetic:
            require(args.ana_runtime_segments is None, "terminal runtime provenance requires an audit manifest")
            status = "Synthetic preview. Values are fixture data."
        else:
            status, complete_audit, terminal_unresolved = audit_status(
                args.audit_manifest, design_bytes, attempt_bytes, assignments, attempts, args.ana_runtime_segments
            )
        data = report(design, attempts)
        if args.format == "markdown":
            print(render_markdown(design, attempts, data, status, synthetic=args.synthetic,
                                  complete_audit=complete_audit, terminal_unresolved=terminal_unresolved), end="")
        else:
            print(render(design, attempts, data, status, complete_audit=complete_audit,
                         terminal_unresolved=terminal_unresolved), end="")
    except (OSError, ValueError, InvalidOperation) as exc:
        parser.exit(1, f"CA-38 dashboard validation failed: {exc}\n")


if __name__ == "__main__":
    main()
