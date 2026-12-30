"""Render the matched tutorial pilot from the verified eight-attempt export."""

import argparse
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
CENTER = HERE.parents[1]
SOURCE = CENTER / "lab-notes/ca29-attempts.csv"
SHARED = run_path(str(HERE.parent / "ca-26/results.py"))
MODELS = {
    "ana": ("glimmer-1.5-30b", "Muse Glimmer 1.5", "Ana"),
    "mac": ("gpt-oss-120b-mxfp4", "GPT-OSS 120B", "Mac"),
}
PAIRS = {
    "2": ("mapping", "Electrical mapping", {"ana": (0, 1), "mac": (5, 4)}),
    "3": ("population", "Cell population", {"ana": (3, 2), "mac": (6, 7)}),
}


def load(source):
    rows = SHARED["load"](source, PAIRS, MODELS)
    if set(rows) != set(range(8)):
        raise ValueError("Tutorial report requires both hosts")
    for r in rows.values():
        if int(r["tools_bytes"]) != (2841 if r["arm"] == "native" else 5987):
            raise ValueError("Tool exposure differs from the frozen configuration")
    return rows


def tier_rows(page, rows, tier, *, pairs_by_tier=PAIRS, number=29, describe=None):
    """Keep the single matched pairs separate from the original 12-attempt groups."""
    task, name, pairs = pairs_by_tier[tier]
    describe = describe or usage
    coverage = " · Mac only" if len(pairs) == 1 else ""
    marker = f"ca{number} tier {tier}"
    before, tail = page.split(f"<!-- {marker} -->")
    _, after = tail.split(f"<!-- /{marker} -->")
    lines = [
        '<tbody class="new-pairs">',
        f'<tr class="cohort"><th colspan="4" scope="rowgroup"><a href="stages/ca-{number}/index.html#{task}">CA-{number} · {name}</a> · One attempt per mode{coverage}</th></tr>',
    ]
    for host, slots in pairs.items():
        _, model, machine = MODELS[host]
        cells = [f'<th scope="row">{model}<small>{machine}</small></th>']
        passed = []
        tokens = []
        for slot in slots:
            row = rows[slot]
            passed.append(int(row["accepted"] == "True"))
            label = SHARED["outcome"](row)
            note = (
                f"<small>{describe(row)}</small>"
                if row["arm"] == "measurements"
                else ""
            )
            count = (
                int(row["total_tokens"]) if row["usage_complete"] == "True" else None
            )
            tokens.append(count)
            cost = f"{count:,} tokens" if count is not None else "Tokens incomplete"
            cells.append(
                f"<td>{passed[-1]}/1<small>{label} · {float(row['seconds']):.2f} s</small><small>{cost}</small>{note}</td>"
            )
        diff = {0: "Tie", 1: "Plugin +1", -1: "Native +1"}[passed[1] - passed[0]]
        if all(passed) and None not in tokens and tokens[0]:
            change = (tokens[1] - tokens[0]) / tokens[0]
            diff += f"<small>{change:+.1%} tokens</small>"
        else:
            diff += "<small>No token comparison</small>"
        lines.append("<tr>" + "".join(cells) + f"<td>{diff}</td></tr>")
    native, plugin = (
        sum(rows[slot]["accepted"] == "True" for slot in slots)
        for slots in zip(*pairs.values(), strict=True)
    )
    difference = plugin - native
    label = (
        "Tie"
        if not difference
        else f"{'Plugin' if difference > 0 else 'Native'} +{abs(difference)}"
    )
    lines.append(
        f'<tr class="pilot-total"><th scope="row">CA-{number} total</th><td>{native}/{len(pairs)}</td><td>{plugin}/{len(pairs)}</td><td>{label}</td></tr>'
    )
    lines.append("</tbody>")
    group = "\n        ".join(lines)
    return (
        before
        + f"<!-- {marker} -->\n        {group}\n        <!-- /{marker} -->"
        + after
    )


def usage(row):
    if row["substantive_use"] == "True":
        if row["slot"] == "002":
            return "Cross-check"
        if row["slot"] == "001":
            return "Calculation"
    if row["substantive_use"] == "False" and int(row["linked_calls"]):
        return "No downstream use"
    return SHARED["call_note"](row)


def render(index, page, rows):
    for tier in PAIRS:
        index = tier_rows(index, rows, tier)
    return (
        SHARED["dashboard"](index, rows, PAIRS, "CA-29", "additional models", MODELS),
        SHARED["render"](page, rows, PAIRS, "ca29", usage=usage, models=MODELS),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = (CENTER / "index.html", HERE / "index.html")
    pages = [file.read_text(encoding="utf-8") for file in files]
    for path, raw, new in zip(files, pages, render(*pages, load(SOURCE)), strict=True):
        if args.check:
            if raw != new:
                raise SystemExit(f"Rebuild {path.name} from the verified CSV.")
        else:
            path.write_text(new, encoding="utf-8")
