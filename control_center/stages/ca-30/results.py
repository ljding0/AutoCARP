"""Build the end-to-end pilot tables from the complete verified export."""

import argparse
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
CENTER = HERE.parents[1]
SOURCE = CENTER / "lab-notes/ca30-attempts.csv"
PREVIOUS = run_path(str(HERE.parent / "ca-29/results.py"))
SHARED = PREVIOUS["SHARED"]
MODELS = PREVIOUS["MODELS"]
PAIRS = {
    "2": ("pacing", "Three paced beats", {"ana": (0, 1), "mac": (5, 4)}),
    "3": ("contrast", "Conductance contrast", {"ana": (3, 2), "mac": (6, 7)}),
}


def load(source):
    rows = SHARED["load"](source, PAIRS, MODELS)
    if set(rows) != set(range(8)):
        raise ValueError("Missing attempts")
    for row in rows.values():
        if int(row["tools_bytes"]) != (2841 if row["arm"] == "native" else 4083):
            raise ValueError("Unexpected pacing schema")
    return rows


def usage(row):
    if row["substantive_use"] == "True":
        return "Used pace"
    if not int(row["mcp_calls"]):
        return "No call"
    return "Use unconfirmed" if int(row["linked_calls"]) else "No linked result"


def render(index, page, rows):
    for tier in PAIRS:
        index = PREVIOUS["tier_rows"](
            index, rows, tier, pairs_by_tier=PAIRS, number=30, describe=usage
        )
    page = SHARED["render"](page, rows, PAIRS, "ca30", usage=usage, models=MODELS)
    page = page.replace(
        "Linked counts successful measurement calls tied to the assigned data. Evidence that a value entered the answer is a separate check.",
        "Linked counts verified pacing calls. File correctness covers both the raw traces and the answer. A correct file alone does not qualify a timed-out run.",
    )
    return SHARED["dashboard"](index, rows, PAIRS, "CA-30", "bench pairs", MODELS), page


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
