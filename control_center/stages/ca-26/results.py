"""Generate the public paired tables from the sanitized notebook CSV."""

import argparse
import csv
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "lab-notes" / "ca26-attempts.csv"
MODELS = {
    "ana": ("mistral-5-flash", "Mistral 5 Flash", "Ana"),
    "mac": ("gemma-4-31b-it-nvfp4", "Gemma 4", "Mac"),
}
PAIRS = {
    "2": ("bridge", "Pacing delay", {"ana": (0, 1), "mac": (5, 4)}),
    "3": ("phase", "Opposite phases", {"ana": (3, 2), "mac": (6, 7)}),
}
ARMS = ("native", "measurements")


def load(path, assignments=PAIRS, models=MODELS):
    with path.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    keys = sorted(r["slot"] for r in rows)
    if keys not in [[f"{n:03}" for n in range(i, 8)] for i in (0, 4)]:
        raise ValueError(
            "Expected one complete Mac block, with or without one complete Ana block"
        )
    records = {int(r["slot"]): r for r in rows}
    for tier, (task, _, pairs) in assignments.items():
        for host, slots in pairs.items():
            for arm, slot in zip(ARMS, slots, strict=True):
                if slot not in records:
                    continue
                r = records[slot]
                if (
                    r["host"],
                    r["model"],
                    r["trial"],
                    r["tier"],
                    r["task"],
                    r["arm"],
                ) != (host, models[host][0], "1", tier, task, arm):
                    raise ValueError(f"Assignment mismatch in {slot}")
                validate(r)
    return records


def validate(r):
    for flag in (
        "accepted",
        "artifact_correct",
        "finished",
        "first_usage_complete",
        "usage_complete",
    ):
        if r[flag] not in ("True", "False"):
            raise ValueError(f"Missing {flag}")
    if r["accepted"] == "True" and any(
        r[k] != "True" for k in ("artifact_correct", "finished", "integrity")
    ):
        raise ValueError("Acceptance without a finished, correct, verified attempt")
    if r["outcome"] in ("time_limit", "timeout") and r["finished"] == "True":
        raise ValueError("Timeout marked finished")
    for group, cols in (
        ("first_usage_complete", ["first_input_tokens", "first_output_tokens"]),
        ("usage_complete", ["input_tokens", "output_tokens", "total_tokens"]),
    ):
        for k in cols:
            if bool(r[k]) != (r[group] == "True") or (r[k] and int(r[k]) < 0):
                raise ValueError(f"Unexpected {k} for stated coverage")
    if r["total_tokens"] and int(r["total_tokens"]) != int(r["input_tokens"]) + int(
        r["output_tokens"]
    ):
        raise ValueError("Token total mismatch")
    linked, mcp, tools = (int(r[k]) for k in ("linked_calls", "mcp_calls", "tools"))
    elapsed = Decimal(r["seconds"])
    if not elapsed.is_finite() or elapsed <= 0 or not 0 <= linked <= mcp <= tools:
        raise ValueError("Invalid resource count")
    if r["substantive_use"] == "True" and not linked:
        raise ValueError("Use requires a source-linked measurement")
    if r["arm"] == "native":
        if mcp or r["decision"] != "comparator":
            raise ValueError("Native assignment mismatch")
    else:
        checks = [r[k] for k in ("accepted", "substantive_use", "integrity")]
        expected = (
            "blocked"
            if "False" in checks
            else "qualified"
            if checks == ["True"] * 3
            else "unresolved"
        )
        if r["decision"] != expected:
            raise ValueError("Decision inconsistent with evidence")


def outcome(r):
    if r["accepted"] == "True":
        return "Pass"
    if r["outcome"] in ("time_limit", "timeout"):
        return "Timeout"
    return "Miss" if r["finished"] == "True" else "Incomplete"


def call_note(r):
    if not int(r["mcp_calls"]):
        return "No call"
    if r["substantive_use"] == "True":
        return "Used in answer"
    return "Use unconfirmed" if int(r["linked_calls"]) else "No linked result"


def table(rows, tier, task_name, pairs, usage=call_note, models=MODELS):
    yield f'<div class="pair"><h3>Tier {tier} · {task_name}</h3>'
    yield "<table><thead><tr><th>Model</th><th>Native Pi</th><th>AutoCARP</th><th>Tool use</th></tr></thead><tbody>"
    for host, (native, treatment) in pairs.items():
        if native not in rows:
            continue
        _, model, machine = models[host]
        yield f'<tr><th scope="row">{model}<small>{machine}</small></th>'
        for slot in (native, treatment):
            r = rows[slot]
            status = "pass" if r["accepted"] == "True" else "miss"
            yield f'<td class="{status}">{outcome(r)}<small>{Decimal(r["seconds"]):.2f} s</small></td>'
        yield f"<td>{usage(rows[treatment])}</td></tr>"
    totals = [
        [rows[slots[i]] for slots in pairs.values() if slots[i] in rows]
        for i in range(2)
    ]
    scores = [
        f"{sum(r['accepted'] == 'True' for r in arm)}/{len(arm)}" for arm in totals
    ]
    used = sum(r["substantive_use"] == "True" for r in totals[1])
    yield (
        '</tbody><tfoot><tr><th scope="row">Accepted</th>'
        f"<td>{scores[0]}</td><td>{scores[1]}</td>"
        f"<td>{used}/{len(totals[1])} used</td></tr></tfoot></table></div>"
    )


def resources(rows, models=MODELS):
    yield '<details class="resources"><summary>Answers, tool calls and token coverage</summary>'
    yield '<div class="scroll" tabindex="0" role="region" aria-label="Resources by attempt">'
    yield "<table><thead><tr><th>Slot</th><th>Tier</th><th>Model</th><th>Mode</th><th>File correct</th><th>Calls</th><th>Failed</th><th>Linked</th><th>First input</th><th>First output</th><th>Total tokens</th></tr></thead><tbody>"
    for i, r in sorted(rows.items()):
        mode = "Native Pi" if r["arm"] == "native" else "AutoCARP"
        fields = [
            r["tier"],
            models[r["host"]][1],
            mode,
            "Yes" if r["artifact_correct"] == "True" else "No",
            str(int(r["tools"])),
            str(int(r["failed_calls"])),
            str(int(r["linked_calls"])) if r["arm"] != "native" else "—",
            *[
                f"{int(r[k]):,}" if r[k] else "Unknown"
                for k in ("first_input_tokens", "first_output_tokens", "total_tokens")
            ],
        ]
        yield (
            f'<tr><th scope="row">{i:03}</th>'
            + "".join(f"<td>{x}</td>" for x in fields)
            + "</tr>"
        )
    yield "</tbody></table></div>"
    yield "<p>Calls include shell and file operations. Linked counts successful measurement calls tied to the assigned data. Evidence that a value entered the answer is a separate check. Unknown totals reflect incomplete usage.</p></details>"


def render(
    page, rows, assignments=PAIRS, campaign="ca26", usage=call_note, models=MODELS
):
    before, tail = page.split("<!-- results -->")
    _, after = tail.split("<!-- /results -->")
    coverage = (
        "Mac only · 4 of 8 attempts"
        if len(rows) == 4
        else "Both hosts · 8 of 8 attempts"
    )
    block = [f'<p class="eyebrow">{coverage}</p>', '<div class="pairs">']
    for tier, (_, name, pairs) in assignments.items():
        block.extend(table(rows, tier, name, pairs, usage, models))
    block.append("</div>")
    block.extend(resources(rows, models))
    block.append(
        f'<p><a href="../../lab-notes/{campaign}-attempts.csv">Download the attempt records</a></p>'
    )
    return (
        before
        + "<!-- results -->\n"
        + "\n".join(block)
        + "\n  <!-- /results -->"
        + after
    )


def dashboard(
    page, rows, assignments=PAIRS, title="CA-26", marker="pilot table", models=MODELS
):
    before, tail = page.split(f"<!-- {marker} -->")
    _, after = tail.split(f"<!-- /{marker} -->")
    lines = [
        f'<table aria-label="{title} paired outcomes and elapsed seconds">',
        "<thead><tr><th>Model</th><th>Task</th><th>Native Pi</th><th>AutoCARP</th></tr></thead><tbody>",
    ]
    for tier, (_, name, pairs) in assignments.items():
        for host, slots in pairs.items():
            _, model, machine = models[host]
            cells = [
                f'<th scope="row">{model}<small>{machine}</small></th>',
                f"<td>Tier {tier}<small>{name}</small></td>",
            ]
            for slot in slots:
                r = rows[slot]
                label = "passed" if r["accepted"] == "True" else "failed"
                cells.append(
                    f'<td><strong class="{label}">{outcome(r)}</strong>'
                    f"<small>{Decimal(r['seconds']):.2f} s</small></td>"
                )
            lines.append("<tr>" + "".join(cells) + "</tr>")
    lines.append("</tbody></table>")
    return (
        before
        + f"<!-- {marker} -->\n        "
        + "\n        ".join(lines)
        + f"\n        <!-- /{marker} -->"
        + after
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows = load(SOURCE)
    for index, generate in [
        (HERE / "index.html", render),
        (HERE.parents[1] / "index.html", dashboard),
    ]:
        page = index.read_text(encoding="utf-8")
        output = generate(page, rows)
        if args.check:
            if output != page:
                raise SystemExit(f"Run results.py to refresh {index}.")
        else:
            index.write_text(output, encoding="utf-8")
