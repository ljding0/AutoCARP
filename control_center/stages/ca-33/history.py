"""Reconcile the last full benchmark before the planned replication."""

import csv
from html import escape
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
NOTES = HERE.parents[1] / "lab-notes"
ARMS = ("native", "autocarp")


def read(tier, name):
    with (NOTES / f"ca21-tier{tier}-{name}.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def tier_table(tier):
    source = read(tier, "attempts")
    keys = ("model", "task", "trial", "arm")
    data = {tuple(r[k] for k in keys): r for r in source if r["tier"] == str(tier)}
    models = sorted({k[0] for k in data})
    tasks = sorted({k[1] for k in data})
    trials = ("1", "2")
    if (len(models), len(tasks), len(source)) != (5, 6, 120) or set(data) != set(
        product(models, tasks, trials, ARMS)
    ):
        raise ValueError("Missing or duplicate assignment")
    scores = read(tier, "tasks")
    expected = {(r["model"], r["task"]): [int(r[a]) for a in ARMS] for r in scores}
    if len(scores) != 30 or len(expected) != 30:
        raise ValueError("Missing or duplicate score")
    title = f'<section class="architecture" id="tier{tier}"><h2>Tier {tier}</h2>'
    parts = [
        title,
        f'<a href="../../lab-notes/ca21-tier{tier}-attempts.csv">Download 120 attempts</a>',
    ]
    for model in models:
        parts.append(
            f'<h3>{escape(model)}</h3><div class="scroll"><table><thead><tr><th>Task</th><th>Native passes</th><th>AutoCARP passes</th><th>Complete pairs</th><th>Native tokens</th><th>AutoCARP tokens</th></tr></thead><tbody>'
        )
        for task in [*tasks, None]:
            pairs = [
                [data[model, t, i, a] for a in ARMS]
                for t in tasks
                if task in (None, t)
                for i in trials
            ]
            passes = [sum(int(p[j]["passed"]) for p in pairs) for j in range(2)]
            if task and passes != expected[model, task]:
                raise ValueError("Score disagreement")
            complete = [p for p in pairs if all(r["usage_complete"] == "1" for r in p)]
            tokens = [
                sum(
                    int(p[j][k])
                    for p in complete
                    for k in ("input", "output", "cacheRead", "cacheWrite")
                )
                for j in range(2)
            ]
            label = (
                escape(task[3:].replace("-", " ").capitalize()) if task else "All tasks"
            )
            label = {
                "t3-ohara-herg-block": "O’Hara hERG block",
                "t3-voltage-clamp-iv": "Voltage clamp I–V",
                "t2-supplied-two-probe-cv": "Supplied two-probe CV",
                "t3-cellular-repol-dispersion": "Cellular repolarization dispersion",
            }.get(task, label)
            cells = [f"{n}/{len(pairs)}" for n in (*passes, len(complete))]
            cells += [f"{n:,}" if complete else "Unavailable" for n in tokens]
            parts.append(
                f'<tr><th scope="row">{label}</th>'
                + "".join(f"<td>{c}</td>" for c in cells)
                + "</tr>"
            )
        parts.append("</tbody></table></div>")
    return "\n".join(parts) + "</section>"


def render():
    return (
        """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Last full benchmark · CA-21</title><link rel="stylesheet" href="../../styles.css">
<style>.scroll{overflow:auto}table{width:100%;min-width:740px;border-collapse:collapse}th,td{padding:10px;text-align:right;border-bottom:1px solid #ddd;font-variant-numeric:tabular-nums}th:first-child{text-align:left}tbody tr:last-child{font-weight:700;background:#e6f4ee;color:#173637}h3{margin-top:2rem}</style></head>
<body><main class="frame"><section class="architecture">
<a href="../../index.html#latest-results">← Control Center</a>
<p class="eyebrow">CA-21 · Historical results · 240 attempts</p>
<h1>Last full benchmark</h1><p>Five models, twelve tasks and two trials per mode. The planned CA-33 replication has not started.</p>
<p>Pass counts include every attempt. Token totals include only trials with complete usage on both sides, including failures. Totals sum input, output and cache reads and writes. Reasoning is already included in output.</p>
<p><a href="#tier2">Tier 2</a> · <a href="#tier3">Tier 3</a> · <a href="../../lab-notes/ca21-results.md">Original analysis</a></p></section>
"""
        + tier_table(2)
        + tier_table(3)
        + "</main></body></html>\n"
    )


if __name__ == "__main__":
    (HERE / "index.html").write_text(render())
