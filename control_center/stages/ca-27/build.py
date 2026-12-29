"""Check CA-27's optional regions against the unchanged public CA-26 data.

Invoke from the project root with --command /path/to/autocarp. This uses an
isolated temporary directory and never reads or changes a model submission.
"""

import argparse
import csv
import hashlib
from html import escape
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from evaluation.ca26 import oracle  # noqa: E402

LABELS = ("proximal", "middle", "distal")
PIN = "31aad3e8df147ab4e517a7c3b98133d6e2955cb1e17994e0d0db979ac8176297"
MINIMUM = 6


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def options(paths):
    return dict(
        paths=paths,
        unit="mV",
        levels=[-25],
        direction="rising",
        regions=[
            dict(name=name, nodes=list(range(i * 9, i * 9 + 9)), min_count=MINIMUM)
            for i, name in enumerate(LABELS)
        ],
        output="crossings.json",
    )


def check(data, field_ids):
    if sha(Path(oracle.__file__)) != PIN:
        raise ValueError("Unexpected CA-26 reference revision")
    expected = oracle.reference("bridge")["stations"]
    if set(field_ids.values()) != set(expected) or len(field_ids) != 12:
        raise ValueError("Unexpected field assignments")
    source_pins = oracle.PINS["bridge"]
    results = {}
    for source, record in zip(data["sources"], data["records"], strict=True):
        file = source["path"]
        key = field_ids[file]
        if source["sha256"] != source_pins[file] or key in results:
            raise ValueError(f"Changed or repeated input {key}")
        if record["unit"] != "mV" or record["nodes"] != 27:
            raise ValueError("Incorrect units or geometry")
        (level,) = record["crossings"]
        if level["level"] != -25 or set(level["regions"]) != set(LABELS):
            raise ValueError("Incorrect level or labels")
        rows = []
        for i, name in enumerate(LABELS):
            truth = expected[key]
            n = truth["counts"][i]
            median = truth["median_ms"][i]
            got = level["regions"][name]
            if got != {
                "count": n,
                "missing": 9 - n,
                "eligible": n >= MINIMUM,
                "median_ms": median,
            }:
                raise ValueError(f"Count or median discrepancy in {key}/{name}")
            if type(got["eligible"]) is not bool or type(got["count"]) is not int:
                raise ValueError("Invalid eligibility or count")
            rows.append(dict(name=name, **got))
        results[key] = rows
    if set(results) != set(expected):
        raise ValueError("Incomplete field coverage")
    return results


def build(command):
    public = oracle.PUBLIC / "bridge"
    with (public / "manifest.csv").open(newline="") as f:
        fields = {r["file"]: r["id"] for r in csv.DictReader(f)}
    opts = options(list(fields))
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder).resolve()
        for name in fields:
            if (
                Path(name).name != name
                or sha(public / name) != oracle.PINS["bridge"][name]
            ):
                raise ValueError("Input mismatch")
            shutil.copyfile(public / name, work / name)
        run = subprocess.run(
            [
                command.resolve(),
                "measure",
                "field-crossings",
                "--options",
                json.dumps(opts),
            ],
            cwd=work,
            capture_output=True,
            text=True,
            timeout=40,
            check=True,
        )
        result = json.loads(run.stdout)
        artifact = work / opts["output"]
        if not result["ok"] or result["measurement_artifact"]["sha256"] != sha(
            artifact
        ):
            raise ValueError("Artifact receipt mismatch")
        if any(sha(work / n) != oracle.PINS["bridge"][n] for n in fields):
            raise ValueError("Recording changed")
        data = json.loads(artifact.read_bytes())
        if data["parameters"] != {
            k: v for k, v in opts.items() if k not in {"paths", "output"}
        }:
            raise ValueError("Parameter mismatch")
        verified = check(data, fields)
        return dict(
            scope="Offline check on exposed CA-26 synthetic fields. No model attempts or changes of grade.",
            oracle_sha256=PIN,
            measurement_sha256=sha(artifact),
            parameters=data["parameters"],
            sources=data["sources"],
            summary=data["summary"],
            stations=verified,
            times_ms={
                fields[source["path"]]: record["crossings"][0]["times_ms"]
                for source, record in zip(data["sources"], data["records"], strict=True)
            },
        )


def render(data):
    """Generate an offline table with one expandable row per recording."""
    pieces = []
    for field, rows in sorted(data["stations"].items()):
        name = escape(field)
        values = data["times_ms"][field]
        cells = []
        for index, row in enumerate(rows):
            times = values[index * 9 : index * 9 + 9]
            n = row["count"]
            median = row["median_ms"]
            text = "Withheld"
            if median is not None:
                text = f"{median:.4f}".rstrip("0").rstrip(".") + " ms"
            tag = "withheld" if median is None else "available"
            detail = "".join(
                f'<li><span>{j}</span>{"—" if t is None else f"{t:g}"}</li>'
                for j, t in enumerate(times, start=index * 9)
            )
            cells.append(
                f'<div class="station {tag}"><h3>{row["name"].title()}</h3>'
                f'<strong>{text}</strong><span class="count">{n}/9 crossed</span>'
                f'<ul aria-label="Node and time in milliseconds">{detail}</ul></div>'
            )
        opened = " open" if field in {"C2", "D2"} else ""
        note = "Below minimum" if any(not r["eligible"] for r in rows) else "All eligible"
        label = ("Reference", "Early", "Late")[int(field[1])]
        pieces.append(
            f'<details{opened}><summary><b>{name}</b><span>{label}</span>'
            f'<span>{note}</span></summary><div class="stations">{"".join(cells)}</div></details>'
        )
    template = (HERE / "page.html.in").read_text(encoding="utf-8")
    # Put the two examples first. All other fields retain the manifest order.
    examples = [p for p in pieces if p.startswith("<details open>")]
    others = [p for p in pieces if p not in examples]
    return template.replace("<!-- examples -->", "\n".join(examples)).replace(
        "<!-- fields -->", "\n".join(others)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--command", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = build(args.command)
    for name, raw in {
        "stations.json": json.dumps(data, allow_nan=False, indent=2) + "\n",
        "index.html": render(data),
    }.items():
        output = HERE / name
        if args.check:
            if raw != output.read_text(encoding="utf-8"):
                raise SystemExit(f"Station evidence differs in {name}.")
        else:
            output.write_text(raw, encoding="utf-8")
