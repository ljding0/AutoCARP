"""Rebuild the offline paper notebook from public records, without querying agents."""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from html import escape
from itertools import product
from pathlib import Path
from runpy import run_path
from string import Template

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TIER = "stages/ca-19/tier1/"
MODELS = {
    "mistral-full": "Mistral 5 Flash",
    "tier1-gemma": "Gemma 4 31B",
    "tier1-glimmer": "Muse Glimmer 1.5",
    "fleet-full": "GPT-OSS 120B",
    "tier1-spark-nemotron": "Nemotron 3.5 Super VL",
}


def csv_text(rows):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


SCORED = {
    2: ("36e22071e4ab7d6f7101e4d858e6c519a48eec46564f93194faa0f4009f9df84", (17, 35, 3, 5)),
    3: ("cfb7f71ee1553727e6129fb77360a5f51d287cbd11d4ad75e448d2d37fbac244", (23, 27, 5, 5)),
}


def scored_tables(tier, data, exports):
    digest, expected = SCORED[tier]
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Tier {tier} differs from the reviewed ledger")
    rows = list(csv.DictReader(io.StringIO(data.decode())))
    models = ("Mistral", "Gemma", "Glimmer", "GPT-OSS", "Nemotron")
    tasks = sorted({r["task"] for r in rows})
    keys = {(r["model"], r["task"], r["trial"], r["arm"]): r for r in rows}
    arms = ("native", "autocarp")
    if len(rows) != 120 or len(tasks) != 6 or set(keys) != set(product(models, tasks, ("1", "2"), arms)):
        raise ValueError(f"Incomplete Tier {tier} pairs")
    pairs = []
    for model, task, trial in product(models, tasks, ("1", "2")):
        n, p = (keys[model, task, trial, arm] for arm in arms)
        pairs.append(dict(model=model, task=task, trial=trial, native_slot=n["slot"],
                          autocarp_slot=p["slot"], native_pass=int(n["passed"]),
                          autocarp_pass=int(p["passed"])))
    exports[f"tier{tier}-pairs.csv"] = csv_text(pairs)
    comparisons, resources, totals = [], [], []
    for model in (*models, "All models"):
        overall = model == "All models"
        subset = [p for p in pairs if overall or p["model"] == model]
        counts = Counter((p["native_pass"], p["autocarp_pass"]) for p in subset)
        both, neither, native, plugin = (counts[k] for k in ((1, 1), (0, 0), (1, 0), (0, 1)))
        if overall and (both, neither, native, plugin) != expected:
            raise ValueError(f"Tier {tier} discordance differs from the independent review")
        size = len(subset)
        comparisons.append(f"<tr><th>{model}</th><td>{both+native}/{size}</td>"
                           f"<td>{both+plugin}/{size}</td><td>{native}</td><td>{plugin}</td>"
                           f"<td>{both}</td><td>{neither}</td></tr>")
        for arm, label in zip(arms, ("Native Pi", "AutoCARP")):
            cases = [r for r in rows if r["arm"] == arm and (overall or r["model"] == model)]
            outcomes = Counter(r["outcome"] for r in cases)
            fields = ("tool_calls", "model_messages", "requests", "usage_complete", "skill_reads",
                      "cli_calls", "mcp_calls", "mcp_error_events", "unique_failed_mcp_calls")
            sums = {k: sum(int(r[k]) for r in cases) for k in fields}
            tokens = sum(int(r[k]) for r in cases if r["usage_complete"] == "1"
                         for k in ("input", "output", "cacheRead", "cacheWrite"))
            seconds = round(sum(float(r["actor_seconds"]) for r in cases), 2)
            timeout, mismatch, incomplete = (outcomes[k] for k in (
                "timed_out", "scientific_or_deliverable_mismatch", "agent_incomplete"))
            record = dict(model=model, arm=arm, attempts=size, accepted=outcomes["accepted"],
                          timeout=timeout, mismatch=mismatch, incomplete=incomplete,
                          actor_seconds=seconds, **sums, tokens_complete_cases_only=tokens)
            if overall:
                totals.append(f"<tr><th>{label}</th><td>{timeout}</td><td>{mismatch}</td>"
                              f"<td>{incomplete}</td><td>{seconds:,.2f}</td><td>{sums['tool_calls']:,}</td>"
                              f"<td>{sums['model_messages']:,}</td><td>{sums['requests']:,}</td>"
                              f"<td>{sums['usage_complete']}/{size}</td><td>{tokens:,}</td></tr>")
            else:
                resources.append(record)
    exports[f"tier{tier}-arms.csv"] = csv_text(resources)
    return ("""<div class="wrap"><table><thead><tr><th>Model</th><th>Native Pi</th><th>AutoCARP</th>
<th>Native only</th><th>AutoCARP only</th><th>Both</th><th>Neither</th></tr></thead><tbody>"""
            + "".join(comparisons[:-1]) + "</tbody><tfoot>" + comparisons[-1] + """</tfoot></table></div>
<div class="wrap"><table><thead><tr><th>Arm</th><th>Timeout</th><th>Mismatch</th><th>Incomplete</th>
<th>Actor seconds</th><th>Tools</th><th>Messages</th><th>Requests</th><th>Coverage</th>
<th>Tokens · complete cases</th></tr></thead><tbody>""" + "".join(totals) + "</tbody></table></div>"
            + f'<p>Tier {tier} downloads · <a href="tier{tier}-attempts.csv">Attempts</a> · '
            + f'<a href="tier{tier}-pairs.csv">Pairs</a> · <a href="tier{tier}-arms.csv">Model resources</a></p>')


def generate():
    sources = {}

    def evidence(name):
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError(name)
        data = path.read_bytes()
        sources[name] = hashlib.sha256(data).hexdigest()
        return data

    raw = json.loads(evidence(TIER + "comparison.json"))
    plan = json.loads(evidence(TIER + "pilot/spark-plan.json"))
    # Both sources determine the exported Tier 1 rows at 129fa79.
    frozen = {
        "comparison.json": "7a72aeba55a5174e259c7ce26f7810608d6b84de7cdcfd2f27715479a2cec8e4",
        "pilot/spark-plan.json": "fff3aca6e618d55586f36a7615d92d5dee4b0287c8288c6f1e91dbe568380af5",
    }
    for name, digest in frozen.items():
        if sources[TIER + name] != digest:
            raise ValueError(f"{name} differs from 129fa79. Record corrections separately.")
    tasks = list(plan["task_sha256"])
    expected = {(task, trial) for task in tasks for trial in range(1, 4)}
    if len(expected) != 54 or {k for k, v in raw.items() if v["state"] == "complete"} != set(MODELS):
        raise ValueError("Review the frozen Tier 1 cohort before changing the notebook")
    pairs, arms, comparisons, resources = [], [], [], []
    for key, model in MODELS.items():
        run = raw[key]
        rows = run["outcomes"]
        if (run["recorded"] != 108 or run["pairs"] != 54 or len(rows) != 54
                or {(r["task"], r["trial"]) for r in rows} != expected):
            raise ValueError(f"Missing or duplicate pair in {key}")
        groups = [0] * 4
        for row in rows:
            a, b = row["native"], row["plugin"]
            if type(a) is not bool or type(b) is not bool:
                raise ValueError("Unknown outcome")
            groups[2 * a + b] += 1
            pairs.append(dict(model=model, task=row["task"], trial=row["trial"],
                              native_pass=int(a), autocarp_pass=int(b), source_key=key))
        neither, plugin_only, native_only, both = groups
        n, p = both + native_only, both + plugin_only
        for arm, passes in (("native", n), ("revised_plugin", p)):
            data = run[arm]
            if data["passed"] != passes:
                raise ValueError(f"Pass count mismatch in {key}")
            arms.append(dict(model=model, arm=arm, attempts=54, pass_pct=round(100*passes/54, 3),
                             **data, plugin_revision=plan["candidate_commit"] if arm != "native" else "",
                             source_key=key))
        comparisons.append(f'<tr><th>{model}</th><td>{n}/54</td><td>{p}/54</td>'
                           f'<td>{100*(p-n)/54:+.1f}</td><td>{plugin_only}</td>'
                           f'<td>{native_only}</td><td>{both}</td><td>{neither}</td></tr>')
        fields = ("minutes", "calls", "timeout", "usage_complete")
        cells = "".join(f'<td>{arms[-2][k]:,} → {arms[-1][k]:,}</td>' for k in fields)
        resources.append(f'<tr><th>{model}</th>{cells}</tr>')
    if [sum(a["passed"] for a in arms[i::2]) for i in range(2)] != [90, 156]:
        raise ValueError("Reconcile results with the dated interpretation")
    matrix = []
    for task in tasks:
        cells = []
        for model in MODELS.values():
            matches = sorted((r for r in pairs if r["model"] == model and r["task"] == task),
                             key=lambda r: r["trial"])
            n, p = (sum(r[k] for r in matches) for k in ("native_pass", "autocarp_pass"))
            shade = "up" if p > n else "down" if p < n else ""
            cells.append(f'<td class="{shade}">{n} → {p}</td>')
        matrix.append(f'<tr><th>{escape(task)}</th>{"".join(cells)}</tr>')

    entries = json.loads(evidence("lab-notes/history.json"))
    supplements = {
        "Initial multiscale evaluation": "stages/ca-09/interrupted-cohort.json",
        "Review of CA-16 AutoCARP failures": "stages/ca-18/failure-inventory.json",
        "Mistral and Gemma development check": "stages/ca-19/fleet-full/results/results.json",
        "Nemotron cell and slab on Spark": "stages/ca-19/tier1/pilot/pilot.json",
    }
    records = []
    for item in entries:
        if set(item) != {"stage", "study", "kind", "result", "caveat", "source"}:
            raise ValueError("Incomplete historical record")

        source = item["source"]
        evidence(source)
        extra = item["supplement"] = supplements.pop(item["study"], "")
        link = ""
        if extra:
            evidence(extra)
            label = "JSON · gate.records" if extra.endswith("/results.json") else "Source JSON"
            link = f' · <a href="../{escape(extra)}">{label} ↗</a>'
        fields = [escape(item[k]) for k in ("stage", "study", "kind", "result", "caveat")]
        stage, study, kind, result, caveat = fields
        records.append(f'<article><small>{stage} · {kind}</small><h3>{study}</h3>'
                       f'<p>{result}</p><p class="muted">{caveat}</p>'
                       f'<a href="../{escape(source)}">View evidence ↗</a>{link}</article>')
    if supplements:
        raise ValueError("Unmatched supplemental citations")
    for source in ("stages/ca-20/spark-parity.json", "stages/ca-20/reference-summary.json"):
        evidence(source)
    def diagnostic_table(track, tasks, campaign="ca20"):
        data = evidence(f"lab-notes/{campaign}-{track}.csv").decode()
        rows = list(csv.DictReader(io.StringIO(data)))
        expected = {(model, task) for model in ("Mistral", "GPT-OSS", "Gemma", "Glimmer", "Nemotron")
                    for task in tasks}
        n = len(expected)
        if [r["slot"] for r in rows] != [f"{i:03}" for i in range(2 * n)]:
            raise ValueError(f"Incomplete {campaign} {track} record")
        table = []
        for arm, label in (("native", "Native Pi"), ("autocarp", "Pi with AutoCARP")):
            cases = [r for r in rows if r["arm"] == arm]
            outcomes = ("accepted", "timed_out", "scientific_or_deliverable_mismatch")
            if (len(cases) != n or {(r["model"], r["task"]) for r in cases} != expected
                    or any(r["outcome"] not in outcomes for r in cases)):
                raise ValueError(f"Review {track} assignments and outcomes for {arm}")
            passed, timeout, mismatch = (sum(r["outcome"] == k for r in cases) for k in outcomes)
            seconds = sum(float(r["actor_seconds"]) for r in cases)
            messages = "model_messages" if campaign == "ca21" else "model_calls"
            tools, calls, coverage = (sum(int(r[k]) for r in cases)
                                      for k in ("tool_calls", messages, "usage_complete"))
            table.append(f"<tr><th>{label}</th><td>{passed}/{n}</td><td>{timeout}</td>"
                         f"<td>{mismatch}</td><td>{seconds:,.2f}</td><td>{tools}</td>"
                         f"<td>{calls}</td><td>{coverage}/{n}</td></tr>")
        return "".join(table)

    smoke_tasks = ("smoke-cell-rate", "smoke-vclamp-pair")
    control_tasks = ("ctrl-state-mismatch", "ctrl-subthreshold-capture", "ctrl-unsupported-model")
    smoke = diagnostic_table("smoke", smoke_tasks)
    controls = diagnostic_table("controls", control_tasks)
    smoke21 = diagnostic_table("smoke", smoke_tasks, "ca21")
    controls21 = diagnostic_table("controls", control_tasks, "ca21")
    exports = {}
    scored = {f"tier{t}": scored_tables(t, evidence(f"lab-notes/tier{t}-attempts.csv"), exports)
              for t in SCORED}
    render = run_path(str(HERE / "replication.py"))["render"]
    for tier in (2, 3):
        scored[f"replication{tier}"] = render(tier, evidence, exports, csv_text)
    page = Template((HERE / "template.html").read_text()).substitute(
        **scored, smoke21=smoke21, controls21=controls21, smoke=smoke, controls=controls, results="".join(comparisons), resources="".join(resources),
        matrix="".join(matrix), history="\n".join(records))
    return {**exports, "index.html": page, "tier1-pairs.csv": csv_text(pairs),
            "tier1-arms.csv": csv_text(arms), "history.csv": csv_text(entries),
            "sources.json": json.dumps(sources, indent=2, sort_keys=True) + "\n"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for filename, content in generate().items():
        target = HERE / filename
        if args.check:
            if target.read_bytes() != content.encode():
                raise SystemExit(f"Stale notebook file: {filename}")
        else:
            target.write_bytes(content.encode())
