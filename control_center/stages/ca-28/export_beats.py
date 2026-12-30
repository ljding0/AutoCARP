"""Make the upstream single-cell traces available to the offline viewer."""

import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def export(source):
    out = {}
    with source.open(newline="") as stream:
        for row in csv.DictReader(stream):
            group = out.setdefault(row["stress_model"], {}).setdefault(
                row["stretch"], dict(Vm_mV=[], Tension_kPa=[])
            )
            if (
                float(row["time_ms"]) - float(row["stimulus_ms"])
                != len(group["Vm_mV"]) - 10
            ):
                raise ValueError("Unexpected time axis")
            for k, v in group.items():
                v.append(float(row[k]))
    if (
        set(out) != {"stress_niederer11", "stress_land17"}
        or any(set(m) != {"0.85", "1.00", "1.15"} for m in out.values())
        or any(len(g["Vm_mV"]) != 501 for m in out.values() for g in m.values())
    ):
        raise ValueError("Missing group or sample")
    return "const tutorialBeats = " + json.dumps(out, allow_nan=False) + ";\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--source",
        type=Path,
        default=HERE.parents[2] / "evaluation/ca28/public/stretch/em_beats.csv",
    )
    args = parser.parse_args()
    raw = export(args.source)
    target = HERE / "tension.js"
    if args.check:
        if target.read_text() != raw:
            raise SystemExit("Check the source and rebuild tension.js")
    else:
        target.write_text(raw)
