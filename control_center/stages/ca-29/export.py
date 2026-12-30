"""Build the offline viewer from the public recordings. No plugin or solver needed."""

import csv
import json
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parents[2] / "evaluation/ca29/public"


def activation(path, rising):
    with path.open("rb") as source:
        header = source.read(1024).split()
        for field in (
            b"x:2601",
            b"t:301",
            b"type:float",
            b"systeme:little_endian",
            b"inc_t:1",
            b"unites_t:ms",
            b"unites:mV",
        ):
            if field not in header:
                raise ValueError(field)
        frames = struct.iter_unpack("<2601f", source.read())
    result = [None] * 2601
    last = next(frames)
    for k, frame in enumerate(frames):
        for i, (a, b) in enumerate(zip(last, frame)):
            crossed = a < -10 <= b if rising else a > -10 >= b
            if crossed and result[i] is None:
                result[i] = round(k + (-10 - a) / (b - a), 4)
        last = frame
    if k != 299:
        raise ValueError("Unexpected sample count")
    return result


def export(public=PUBLIC):
    sheet = public / "mapping"
    with (sheet / "nodes.csv").open() as f:
        points = list(csv.DictReader(f))
    for i, p in enumerate(points):
        if (int(p["node"]), float(p["x_um"]), float(p["y_um"])) != (
            i,
            i % 51 * 200,
            i // 51 * 200,
        ):
            raise ValueError("Unexpected node order")
    fields = [
        activation(sheet / name, rising)
        for name, rising in (("vm.igb", True), ("phie.igb", False))
    ]
    traces = {}
    with (public / "population/population_beats.csv").open() as f:
        for row in csv.DictReader(f):
            key = row["cell_id"]
            trace = traces.setdefault(
                key,
                dict(gna=float(row["gna_scale"]), gsi=float(row["gsi_scale"]), vm=[]),
            )
            if float(row["time_ms"]) != len(trace["vm"]):
                raise ValueError("Expected 1 ms samples")
            trace["vm"].append(float(row["Vm_mV"]))
    data = dict(fields=fields, cells=list(traces.values()))
    return (
        "const recordings = "
        + json.dumps(data, allow_nan=False, separators=(",", ":"))
        + ";\n"
    )


if __name__ == "__main__":
    (HERE / "recordings.js").write_text(export())
