"""Read reference openCARP bench recordings and export aligned beat windows."""

from pathlib import Path
from statistics import mean
import json
import struct
import math

HERE = Path(__file__).resolve().parent
REF = HERE.parents[2] / "evaluation/ca30/references"


def samples(folder, name, n):
    values = struct.unpack(f"<{n}d", (folder / f"cell.{name}.bin").read_bytes())
    if not all(map(math.isfinite, values)):
        raise ValueError("Invalid samples")
    return values


def beat(vm):
    peak = max(vm[10:41])
    top = vm.index(peak, 10, 41)
    amplitude = peak - mean(vm[:10])
    if amplitude < 70:
        raise ValueError("Insufficient signal")

    def time(i, target):
        return i - 10 + (target - vm[i]) / (vm[i + 1] - vm[i])

    onset = time(next(i for i in range(10, top) if vm[i] < -20 <= vm[i + 1]), -20)
    recoveries = {}
    for percent in (80, 90):
        target = peak - amplitude * percent / 100
        i = next(
            i for i in range(top, len(vm) - 1) if vm[i] > target >= max(vm[i + 1 :])
        )
        recoveries[percent] = dict(
            level=target, time=time(i, target), duration=time(i, target) - onset
        )
    return dict(vm=vm, peak=peak, onset=onset, recovery=recoveries)


def export(ref=REF):
    data = {}
    for name, count in (("pacing", 3), ("control", 2), ("perturbed", 2)):
        n = count * 500 + 1
        if samples(ref / name, "t", n) != tuple(range(n)):
            raise ValueError("Unexpected bench clock")
        vm = samples(ref / name, "Vm", n)
        for j in range(count) if name == "pacing" else [1]:
            data[f"Beat {j + 1}" if name == "pacing" else name.title()] = beat(
                vm[500 * j : 500 * j + 501]
            )
    return (
        "const signals = "
        + json.dumps(data, allow_nan=False, separators=(",", ":"))
        + ";\n"
    )


if __name__ == "__main__":
    (HERE / "signals.js").write_text(export())
