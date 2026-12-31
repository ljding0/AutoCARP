"""Publish verified host blocks for the lightweight guidance comparison."""

from pathlib import Path
from runpy import run_path

STAGE = Path(__file__).resolve().parent
CENTER = STAGE.parents[1]
SOURCE = CENTER / "lab-notes/ca36-attempts.csv"
ADOPTION = run_path(str(STAGE.parent / "ca-35/results.py"))
HOSTS = {"ana": ("Glimmer 1.5", 0, "rggr"), "mac": ("GPT-OSS 120B", 4, "grrg")}
ARMS = {"r": "Revised", "g": "Guided"}


def load(path):
    return ADOPTION["load"](
        path, hosts_by_slot=HOSTS, arms=ARMS, attribution_name="ca36-attribution.csv"
    )


def render(page, rows):
    return ADOPTION["render"](page, rows, hosts=HOSTS, arms=ARMS, campaign=36)


if __name__ == "__main__":
    rows = load(SOURCE)
    for folder in (CENTER, STAGE):
        page = folder / "index.html"
        page.write_text(render(page.read_text(), rows))
