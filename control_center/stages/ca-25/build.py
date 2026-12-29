"""Embed the CA-25 public comparison in the offline page. No run logs required."""

import argparse
import csv
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "lab-notes" / "ca25-attempts.csv"
ARMS = {"native": "Native Pi", "autocarp": "Full", "lightweight": "Lightweight"}
TIERS = {"2": "State transfer", "3": "Restitution"}
MODELS = {"ana": "Mistral 5 Flash", "mac": "Gemma 4"}
HOSTS = {"ana": "Ana", "mac": "Mac"}
ORDER = {
    ("2", "ana"): (0, 1, 2),
    ("2", "mac"): (8, 7, 6),
    ("3", "ana"): (4, 5, 3),
    ("3", "mac"): (10, 9, 11),
}


def load(source):
    with source.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if sorted(r["slot"] for r in rows) != [f"{s:03}" for s in range(12)]:
        raise ValueError("Expected one record per assignment")
    indexed = {int(r["slot"]): r for r in rows}
    for (tier, host), slots in ORDER.items():
        for slot, arm in zip(slots, ARMS, strict=True):
            row = indexed[slot]
            task = {"2": "transfer", "3": "restitution"}[tier]
            model = {"ana": "mistral-5-flash", "mac": "gemma-4-31b-it-nvfp4"}[host]
            if (
                row["tier"],
                row["host"],
                row["task"],
                row["model"],
                row["arm"],
                row["trial"],
            ) != (tier, host, task, model, arm, "1"):
                raise ValueError(f"Assignment changed for {slot}")
            for key in (
                "accepted",
                "finished",
                "usage_complete",
                "first_usage_complete",
            ):
                if row[key] not in ("True", "False"):
                    raise ValueError(f"Unknown {key} for {slot}")
            for key, flag in (
                ("total_tokens", "usage_complete"),
                ("first_input_tokens", "first_usage_complete"),
            ):
                if (row[flag] == "True") != bool(row[key]):
                    raise ValueError(f"Missing or imputed {key} for {slot}")
            if row["total_tokens"] and int(row["total_tokens"]) != int(
                row["input_tokens"]
            ) + int(row["output_tokens"]):
                raise ValueError(f"Unexpected token count for {slot}")
            if row["accepted"] == "True" and (
                row["finished"] != "True" or row["artifact_correct"] != "True"
            ):
                raise ValueError(f"Unfinished or incorrect pass for {slot}")
    return indexed


def outcome(row):
    if row["accepted"] == "True":
        return "Pass"
    if row["outcome"] in {"time_limit", "timeout"}:
        return "Timeout"
    return "Miss" if row["finished"] == "True" else "Incomplete"


def tables(rows):
    for tier, name in TIERS.items():
        yield f'<div><h3 id="tier-{tier}">Tier {tier} · {name}</h3>'
        yield f'<table aria-labelledby="tier-{tier}"><thead><tr><th scope="col">Model</th>'
        yield (
            "".join(f'<th scope="col">{label}</th>' for label in ARMS.values())
            + "</tr></thead><tbody>"
        )
        for host, model in MODELS.items():
            yield f'<tr><th scope="row">{model}<small>{HOSTS[host]}</small></th>'
            for slot in ORDER[tier, host]:
                r = rows[slot]
                yield f'<td data-passed="{r["accepted"].lower()}">{outcome(r)}</td>'
            yield "</tr>"
        yield '</tbody><tfoot><tr><th scope="row">Accepted</th>'
        for arm in ARMS:
            n = sum(
                r["accepted"] == "True"
                for r in rows.values()
                if r["tier"] == tier and r["arm"] == arm
            )
            yield f"<td>{n}/2</td>"
        yield "</tr></tfoot></table></div>"


def charts(rows):
    for (tier, host), slots in ORDER.items():
        finished = all(rows[i]["finished"] == "True" for i in slots)
        yield f'<div class="chart" data-all-finished="{str(finished).lower()}">'
        yield f"<h3>Tier {tier} · {MODELS[host]} <span>on {HOSTS[host]}</span></h3>"
        for i in slots:
            row = rows[i]
            arm = row["arm"]
            attrs = {
                "time": Decimal(row["seconds"]),
                "tools": int(row["tools"]),
                "bytes": int(row["tools_bytes"]),
            }
            for key, col in (
                ("first", "first_input_tokens"),
                ("total", "total_tokens"),
            ):
                attrs[key] = int(row[col]) if row[col] else ""
            data = " ".join(f'data-{k}="{v}"' for k, v in attrs.items())
            first = f"{attrs['first']:,}" if attrs["first"] != "" else "Unknown"
            yield f'<div class="bar" data-arm="{arm}" data-slot="{i:03}" {data}>'
            yield f'<span>{ARMS[arm]}</span><span class="track" aria-hidden="true"><span class="fill"></span></span>'
            yield f"<strong>{first}</strong></div>"
        yield "<small></small></div>"


def render(html, rows):
    for group, values in (("outcomes", tables(rows)), ("resources", charts(rows))):
        start, end = f"<!-- {group} -->", f"<!-- /{group} -->"
        before, rest = html.split(start)
        _, after = rest.split(end)
        html = before + start + "\n" + "\n".join(values) + "\n" + end + after
    return html


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    page = HERE / "index.html"
    text = page.read_text(encoding="utf-8")
    fresh = render(text, load(SOURCE))
    if args.check:
        if text != fresh:
            raise SystemExit("CA-25 comparison is stale. Run build.py to refresh it.")
    else:
        page.write_text(fresh, encoding="utf-8")
