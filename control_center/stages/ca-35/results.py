"""Render complete host blocks separately from the CA-32 gate."""

import csv
from pathlib import Path

STAGE = Path(__file__).resolve().parent
CENTER = STAGE.parents[1]
SOURCE = CENTER / "lab-notes/ca35-attempts.csv"
ARMS = {"c": "Current", "r": "Revised", "g": "Guided"}
HOSTS = {"ana": ("Glimmer 1.5", 0, "crgrgc"), "mac": ("GPT-OSS 120B", 6, "grccgr")}


def load(
    path, *, hosts_by_slot=HOSTS, arms=ARMS, attribution_name="ca35-attribution.csv"
):
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    hosts = {r["host"] for r in rows}
    if not hosts or not hosts <= hosts_by_slot.keys():
        raise ValueError("Unknown host")
    expected = {}
    for host in hosts:
        _, start, order = hosts_by_slot[host]
        for i, key in enumerate(order):
            expected[f"{i + start:03}"] = (
                host,
                arms[key].lower(),
                "pacing" if i < len(arms) else "contrast",
                "2" if i < len(arms) else "3",
            )
    if len(rows) != len(expected) or {r["slot"] for r in rows} != set(expected):
        raise ValueError("Incomplete or duplicate slots")
    for r in rows:
        if tuple(r[k] for k in ("host", "arm", "task", "tier")) != expected[r["slot"]]:
            raise ValueError("Schedule mismatch")
        if r["integrity"] != "True" or r["tools_bytes"] != (
            "4569" if r["arm"] == "current" else "4520"
        ):
            raise ValueError("Integrity or exposure mismatch")
        if r["substantive_use"] == "True" and int(r["linked_calls"]) < 1:
            raise ValueError("Missing call evidence")
        if r["usage_complete"] == "True":
            if int(r["total_tokens"]) != int(r["input_tokens"]) + int(
                r["output_tokens"]
            ):
                raise ValueError("Token mismatch")
        elif r["total_tokens"]:
            raise ValueError("Incomplete total")
    with path.with_name(attribution_name).open(newline="") as f:
        attribution = list(csv.DictReader(f))
    if len(attribution) != len(rows):
        raise ValueError("Missing attribution")
    for a, r in zip(attribution, rows, strict=True):
        if (
            any(
                a[key] != r[key]
                for key in ("slot", "arm", "linked_calls", "accepted", "decision")
            )
            or a["output_used_in_answer"] != r["substantive_use"]
        ):
            raise ValueError("Attribution mismatch")
        r["route"] = {"direct": "bench", "pace": "pace", "none": "None"}.get(
            a["first_simulation_route"], "Unclear"
        )
    return rows


def score(rows, key):
    return f"{sum(r[key] == 'True' for r in rows)}/{len(rows)}"


def table(rows, *, hosts=HOSTS, arms=ARMS, campaign=35):
    total_slots = sum(len(order) for _, _, order in hosts.values())
    guided_only = campaign == 36
    heading = (
        "Does a short startup hint help?"
        if guided_only
        else "Does clearer wording change tool use?"
    )
    intro = (
        "Both modes offer the same pace tool and direct bench access. Guided adds a short startup hint about reusing beat measurements."
        if guided_only
        else "All modes offer pace and direct bench access. The revised description names the raw files and shows how to specify conductances. Guided adds a startup hint. Each reported model tried each mode once per task."
    )
    comparison = "both modes" if guided_only else "all three modes"
    use_heading = "Used in answer file" if guided_only else "Used pace"
    coverage = (
        {"mac": "Mac only", "ana": "Ana only"}.get(rows[0]["host"], "")
        if len(rows) != total_slots
        else "Both hosts"
    )
    lines = [
        f'<p class="eyebrow">CA-{campaign} · {coverage} · {len(rows)} of {total_slots} attempts · Development pilot</p>',
        f"<h2>{heading}</h2>",
        f"<p>{intro}</p>",
    ]
    matched = {(r["host"], r["task"]) for r in rows}
    for r in rows:
        if r["accepted"] != "True" or r["usage_complete"] != "True":
            matched.discard((r["host"], r["task"]))
    lines.append(
        f'<div style="overflow:auto"><table style="min-width:540px;table-layout:auto"><thead><tr><th>Mode</th><th>Passed</th><th>{use_heading}</th><th>Passed using pace</th><th>Matched tokens</th></tr></thead><tbody>'
    )
    for mode in arms.values():
        group = [r for r in rows if r["arm"] == mode.lower()]
        both = sum(r["accepted"] == r["substantive_use"] == "True" for r in group)
        tokens = sum(
            int(r["total_tokens"]) for r in group if (r["host"], r["task"]) in matched
        )
        total = f"{tokens:,}" if matched else "—"
        lines.append(
            f"""<tr><th>{mode}</th><td>{score(group, "accepted")}</td><td>{score(group, "substantive_use")}</td><td>{both}/{len(group)}</td><td>{total}</td></tr>"""
        )
    lines.append("</tbody></table></div>")
    lines.append(
        f"<p>Pass and use counts include every attempt. Matched tokens sum the {len(matched)} of {len(rows) // len(arms)} model–task combinations where {comparison} passed with complete usage. Guided use includes explicit advice.</p>"
    )
    for tier, task in (("2", "Pacing"), ("3", "Conductance")):
        lines.extend(
            [
                f'<h3 id="ca{campaign}-tier{tier}">Tier {tier} · {task}</h3>',
                '<div style="overflow:auto"><table style="min-width:640px;table-layout:auto"><thead><tr><th>Model</th><th>Mode</th><th>First route</th><th>Calls</th><th>Used in answer</th><th>Outcome</th><th>Seconds</th><th>Tokens</th></tr></thead><tbody>',
            ]
        )
        for host, (model, _, _) in hosts.items():
            for arm in arms.values():
                for r in rows:
                    if (r["tier"], r["host"], r["arm"]) != (tier, host, arm.lower()):
                        continue
                    tokens = (
                        f"{int(r['total_tokens']):,}"
                        if r["total_tokens"]
                        else "Incomplete"
                    )
                    used = {"True": "Yes", "False": "No"}.get(
                        r["substantive_use"], "Unclear"
                    )
                    status = (
                        "Pass"
                        if r["accepted"] == "True"
                        else "Timeout"
                        if r["outcome"] == "time_limit"
                        else "Mismatch"
                        if r["outcome"] == "answer_mismatch"
                        else "Failed"
                    )
                    lines.append(
                        f'<tr><th scope="row">{model}</th><td>{arm}</td><td>{r["route"]}</td><td>{int(r["mcp_calls"])}</td><td>{used}</td><td>{status}</td><td>{float(r["seconds"]):.2f}</td><td>{tokens}</td></tr>'
                    )
        lines.append("</tbody></table></div>")
    lines.append(
        "<p>First route includes failed simulation requests. Calls count all pace attempts. Use requires evidence that an output contributed to the submitted answer. Tokens cover the whole attempt when available.</p>"
    )
    return "\n".join(lines)


def render(raw, rows, *, hosts=HOSTS, arms=ARMS, campaign=35):
    start = f"<!-- ca{campaign} results -->"
    end = f"<!-- /ca{campaign} results -->"
    if raw.count(start) != 1 or raw.count(end) != 1:
        raise ValueError("Missing results section")
    return (
        raw.split(start)[0]
        + start
        + "\n"
        + table(rows, hosts=hosts, arms=arms, campaign=campaign)
        + "\n"
        + end
        + raw.split(end)[1]
    )


if __name__ == "__main__":
    rows = load(SOURCE)
    for folder in (CENTER, STAGE):
        page = folder / "index.html"
        page.write_text(render(page.read_text(), rows))
