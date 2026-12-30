"""Build the end-to-end pilot tables from the verified host exports."""

import argparse
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
CENTER = HERE.parents[1]
SOURCE = CENTER / "lab-notes/ca32-attempts.csv"
PREVIOUS = run_path(str(HERE.parent / "ca-29/results.py"))
SHARED = PREVIOUS["SHARED"]
MODELS = PREVIOUS["MODELS"]
PAIRS = {
    "2": ("pacing", "Ventricular pacing", {"ana": (0, 1), "mac": (5, 4)}),
    "3": ("contrast", "Ventricular conductance", {"ana": (3, 2), "mac": (6, 7)}),
}


def load(source):
    rows = SHARED["load"](source, PAIRS, MODELS)
    for row in rows.values():
        if int(row["tools_bytes"]) != (2841 if row["arm"] == "native" else 4569):
            raise ValueError("Unexpected pacing schema")
    return rows


def usage(row):
    if row["substantive_use"] == "True":
        return "Used pace"
    if not int(row["mcp_calls"]):
        return "No call"
    return "Use unconfirmed" if int(row["linked_calls"]) else "No linked result"


def render(index, page, rows):
    groups = {
        tier: (
            task,
            title,
            {host: pair for host, pair in pairs.items() if pair[0] in rows},
        )
        for tier, (task, title, pairs) in PAIRS.items()
    }
    for tier in groups:
        index = PREVIOUS["tier_rows"](
            index, rows, tier, pairs_by_tier=groups, number=32, describe=usage
        )
    page = SHARED["render"](page, rows, groups, "ca32", usage=usage, models=MODELS)
    page = page.replace(
        "Linked counts successful measurement calls tied to the assigned data. Evidence that a value entered the answer is a separate check.",
        "Linked counts verified pacing calls. File correctness covers both the raw traces and the answer. A correct file alone does not qualify a timed-out run.",
    )
    return SHARED["dashboard"](
        index, rows, groups, "CA-32", "ventricular pairs", MODELS
    ), page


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
