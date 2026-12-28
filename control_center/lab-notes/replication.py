"""CA-21 descriptive tables from frozen, sanitized records only."""
import csv
import hashlib
import io
from collections import Counter
from html import escape
from statistics import mean, median

PINS = {
    2: "bb1cfd6eb09d091c15d1cd19a9a8adbd78c4124c6c6fda4b9f8aefdd913e9ec2",
    3: "3f448a82b9d53268ac94814dc60f7850a023fd1890bcf4337ecf21dd4031d665",
    "baseline": "2526d8cb314b21d0506ee14cda90cde0d6a7896b3b736c96874bdb3cdeefe4aa",
}
MODELS = ("Mistral", "Glimmer", "GPT-OSS", "Gemma", "Nemotron")
ARMS = ("native", "autocarp")


def load(data, pin):
    if hashlib.sha256(data).hexdigest() != PINS[pin]:
        raise ValueError(f"CA-21 input changed: {pin}")
    return list(csv.DictReader(io.StringIO(data.decode())))


def table(headers, rows):
    def row(values, tag):
        cells = "".join(f"<{tag}>{escape(str(v))}</{tag}>" for v in values[1:])
        return f"<tr><th>{escape(str(values[0]))}</th>{cells}</tr>"

    return ('<div class="wrap"><table><thead>' + row(headers, "th") +
            "</thead><tbody>" + "".join(row(r, "td") for r in rows) + "</tbody></table></div>")


def arm_summary(group, model, arm, cases):
    n = len(cases)
    counts = Counter(r["outcome"] for r in cases)
    passes = counts["accepted"]
    secs = sum(float(r["actor_seconds"]) for r in cases)
    complete = [r for r in cases if r["usage_complete"] == "1"]
    tokens = sum(int(r[k]) for r in complete for k in ("input", "output", "cacheRead", "cacheWrite"))
    fields = ("tool_calls", "model_messages", "requests", "raw_pass", "skill_reads", "cli_calls",
              "mcp_calls", "mcp_ends", "mcp_error_events", "mcp_flagged", "mcp_ok_false")
    totals = {k: sum(int(r[k]) for r in cases) for k in fields}
    old = sum(r["baseline"] for r in cases)
    return dict(group=group, model=model, arm=arm, attempts=n, accepted=passes,
                pct=round(100*passes/n, 2), timeouts=counts["timed_out"],
                timeout_pct=round(100*counts["timed_out"]/n, 2),
                mismatch=counts["scientific_or_deliverable_mismatch"],
                incomplete=counts["agent_incomplete"],
                timeout_raw_pass=sum(r["outcome"] == "timed_out" and r["raw_pass"] == "1" for r in cases),
                actor_seconds=round(secs, 2), seconds_per_pass=round(secs/passes, 2) if passes else "",
                tools_per_attempt=round(totals["tool_calls"]/n, 2), **totals,
                usage_complete=len(complete), tokens_complete_only=tokens,
                extra_request_cases=sum(r["requests"] != r["model_messages"] for r in complete),
                ca20_corrected=old, gained=sum(not r["baseline"] and r["pass"] for r in cases),
                lost=sum(r["baseline"] and not r["pass"] for r in cases))


def summarize(pairs, group, model):
    n = len(pairs)
    both = [p for p in pairs if p["native_pass"] and p["autocarp_pass"]]
    wins = [p for p in pairs if p["delta"] == 1]
    losses = [p for p in pairs if p["delta"] == -1]
    net = len(wins) - len(losses)
    result = dict(group=group, model=model, pairs=n, native_only=len(losses), autocarp_only=len(wins),
                  both=len(both), neither=n-len(both)-len(losses)-len(wins), net=net,
                  delta_pp=round(100*net/n, 2),
                  native_only_with_timeout=sum(p["autocarp_outcome"] == "timed_out" for p in losses),
                  autocarp_only_with_timeout=sum(p["native_outcome"] == "timed_out" for p in wins))
    for field in ("seconds", "tools"):
        diff = [p[field+"_delta"] for p in both]
        stats = {arm+"_mean": mean(p[arm+"_"+field] for p in both) if both else None for arm in ARMS}
        stats.update(usable=len(diff), missing=len(both)-len(diff),
                     mean_delta=mean(diff) if diff else None, median_delta=median(diff) if diff else None,
                     lower=sum(v < 0 for v in diff), tied=diff.count(0), higher=sum(v > 0 for v in diff))
        for k, v in stats.items():
            result[field+"_"+k] = "" if v is None else round(v, 3)
    return result


def render(tier, evidence, exports, csv_text):
    prefix = f"ca21-tier{tier}"
    rows = load(evidence(f"lab-notes/{prefix}-attempts.csv"), tier)
    base = load(evidence("stages/ca-20/failures/attempts.csv"), "baseline")
    old = {r["slot"]: r for r in base if int(r["tier"]) == tier}
    cases = {}
    for r in rows:
        prior = old[r["slot"]]
        key = tuple(r[k] for k in ("model", "task", "trial", "arm"))
        if key != tuple(prior[k] for k in ("model", "task", "trial", "arm")) or key in cases:
            raise ValueError(f"Invalid CA-21 match at {r['slot']}")
        r["baseline"] = int(prior["diagnostic_pass"])
        r["pass"] = int(r["passed"])
        cases[key] = r
    if len(cases) != 120:
        raise ValueError("Incomplete CA-21 tier")

    pairs, tasks, arms, summaries = [], [], [], []
    for model in MODELS:
        for task in sorted({r["task"] for r in rows}):
            trials = []
            for trial in ("1", "2"):
                a, b = (cases[model, task, trial, arm] for arm in ARMS)
                pair = dict(model=model, task=task, trial=trial, delta=b["pass"]-a["pass"])
                for r in (a, b):
                    arm = r["arm"]
                    for name, field in (("slot", "slot"), ("outcome", "outcome"), ("pass", "pass"),
                                        ("ca20", "baseline")):
                        pair[arm+"_"+name] = r[field]
                    pair[arm+"_seconds"] = float(r["actor_seconds"])
                    pair[arm+"_tools"] = int(r["tool_calls"])
                for field in ("seconds", "tools"):
                    pair[field+"_delta"] = pair["autocarp_"+field] - pair["native_"+field]
                pairs.append(pair)
                trials.append(pair)
            native, plugin = (sum(p[arm+"_pass"] for p in trials) for arm in ARMS)
            delta = [p["delta"] for p in trials]
            tasks.append(dict(model=model, task=task, native=native, autocarp=plugin,
                              native_ceiling=int(native == 2), headroom=2-native,
                              native_only=delta.count(-1), autocarp_only=delta.count(1),
                              reversal=int(set(delta) == {-1, 1})))

    for model in (*MODELS, "All"):
        selected = [p for p in pairs if model in ("All", p["model"])]
        groups = [("Primary", selected)]
        if tier == 2 and model in ("Nemotron", "All"):
            groups.append(("Sensitivity", [p for p in selected if p["native_slot"] != "114"]))
        for group, subset in groups:
            summaries.append(summarize(subset, group, model))
            for arm in ARMS:
                items = [cases[p["model"], p["task"], p["trial"], arm] for p in subset]
                arms.append(arm_summary(group, model, arm, items))
    for name, data in (("pairs", pairs), ("tasks", tasks), ("arms", arms), ("summary", summaries)):
        exports[f"{prefix}-{name}.csv"] = csv_text(data)
    primary = [s for s in summaries if s["group"] == "Primary"]
    body = table(["Model", "Native Pi", "AutoCARP", "Native only", "AutoCARP only", "Both", "Neither", "Δ pp"],
                 [[s["model"], f"{s['both']+s['native_only']}/{s['pairs']}",
                   f"{s['both']+s['autocarp_only']}/{s['pairs']}", s["native_only"], s["autocarp_only"],
                   s["both"], s["neither"], f"{s['delta_pp']:+.1f}"] for s in primary])
    body += '<details><summary>Native ceiling by task · Mistral and Glimmer</summary>'
    body += table(["Task", "Mistral N → A", "Glimmer N → A"],
                  [[task[3:]] + [f"{r['native']} → {r['autocarp']}" for r in tasks
                                 if r["model"] in MODELS[:2] and r["task"] == task]
                   for task in sorted({r["task"] for r in rows})])
    body += '<p>Native → AutoCARP passes out of two. Two native passes leave no room for an additional pass on that task.</p></details>'
    body += '<details><summary>All attempts · time, tools and coverage</summary>'
    body += table(["Model", "Arm", "Timeout", "Mismatch", "Incomplete", "Seconds", "Seconds/pass", "Tools", "Usage"],
                  [[r["model"], r["arm"], r["timeouts"], r["mismatch"], r["incomplete"],
                    r["actor_seconds"], r["seconds_per_pass"] or "—", r["tool_calls"],
                    f"{r['usage_complete']}/{r['attempts']}"] for r in arms if r["group"] == "Primary"])
    body += '<p>Seconds per pass includes time spent on failures. A dash means no passes.</p></details>'
    body += '<details><summary>Joint passes · AutoCARP minus native Pi</summary>'
    body += table(["Model", "Pairs", "Mean Δ seconds", "Median Δ seconds", "Mean Δ tools", "Median Δ tools"],
                  [[r["model"], r["both"]] + [r[k] if r["both"] else "—" for k in
                    ("seconds_mean_delta", "seconds_median_delta", "tools_mean_delta", "tools_median_delta")]
                   for r in primary])
    body += '<p>Negative values indicate lower use with AutoCARP among pairs where both passed. This subset excludes failures.</p></details>'
    return body + '<p>Download · ' + ' · '.join(f'<a href="{prefix}-{name}.csv">{name.title()}</a>'
        for name in ("attempts", "pairs", "tasks", "arms", "summary")) + '</p>'
