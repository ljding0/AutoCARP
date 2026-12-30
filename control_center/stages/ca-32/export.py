"""Read reference openCARP bench recordings and export aligned beat windows."""

from pathlib import Path
from runpy import run_path
import json
import struct
import math

HERE = Path(__file__).resolve().parent
REF = HERE.parents[2] / "evaluation/ca32/references"


def samples(folder, name, n):
    values = struct.unpack(f"<{n}d", (folder / f"cell.{name}.bin").read_bytes())
    if not all(map(math.isfinite, values)):
        raise ValueError("Invalid samples")
    return values


def export(ref=REF):
    beat = run_path(str(HERE.parent / "ca-30/export.py"))["beat"]
    data = {}
    for name, cycle in (
        ("slow", 1000),
        ("fast", 400),
        ("baseline", 1000),
        ("perturbed", 1000),
    ):
        n = 20 + 4 * cycle + 1
        if samples(ref / name, "t", n) != tuple(range(n)):
            raise ValueError("Unexpected bench clock")
        vm = samples(ref / name, "Vm", n)
        data[name.title()] = [
            beat(vm[10 + i * cycle : 11 + (i + 1) * cycle]) for i in range(4)
        ]
    return (
        "const signals = "
        + json.dumps(data, allow_nan=False, separators=(",", ":"))
        + ";\n"
    )


if __name__ == "__main__":
    (HERE / "signals.js").write_text(export())
