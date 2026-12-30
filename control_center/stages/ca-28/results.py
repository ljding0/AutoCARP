"""Render the matched tutorial pilot from the verified eight-attempt export."""

import argparse
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
CENTER = HERE.parents[1]
SOURCE = CENTER / "lab-notes/ca28-attempts.csv"
SHARED = run_path(str(HERE.parent / "ca-26/results.py"))
PAIRS = {
    "2": ("gradient", "Tissue gradient", {"ana": (0, 1), "mac": (5, 4)}),
    "3": ("stretch", "Cell stretch", {"ana": (3, 2), "mac": (6, 7)}),
}


def load(source):
    rows = SHARED["load"](source, PAIRS)
    if set(rows) != set(range(8)):
        raise ValueError("Tutorial report requires both hosts")
    for r in rows.values():
        if int(r["tools_bytes"]) != (2841 if r["arm"] == "native" else 5987):
            raise ValueError("Tool exposure differs from the frozen configuration")
    return rows


def usage(row):
    if row["substantive_use"] == "True":
        if row["slot"] == "002":
            return "Cross-check"
        if row["slot"] in {"001", "004", "007"}:
            return "Calculation"
    return SHARED["call_note"](row)


def render(index, page, rows):
    return (
        SHARED["dashboard"](index, rows, PAIRS, "CA-28", "tutorial table"),
        SHARED["render"](page, rows, PAIRS, "ca28", usage),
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
