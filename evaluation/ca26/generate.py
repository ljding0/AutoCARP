"""Generate original, deterministic public teaching data. Uses only the Python standard library."""

from pathlib import Path
import csv
import struct

PUBLIC = Path(__file__).resolve().parent / "public"


def bridge(folder):
    # Times for the three stations relative to the early pacing pulse.
    arrivals = {
        "A": [(2.25, 6.5, 10.75), (2.5, 10.75, 19.25), (10.75, 18.5, 27.75)],
        "B": [(1.75, 5.75, 9.5), (2.0, 6.5, 18.25), (10.0, 14.5, 18.25)],
        "C": [(2.25, 7, 11.75), (2.5, 10.5, 19), (10.5, 18.5, 27)],
        "D": [(2.5, 6.25, 10.75), (2.75, 8.25, 15.5), (10.25, 16.625, 23.25)],
    }
    # Number of unresponsive sensors per station, applied in spatial order.
    losses = {
        "A1": (0, 1, 1),
        "A2": (0, 1, 1),
        "B2": (0, 0, 2),
        "C2": (0, 1, 4),
        "D0": (0, 2, 0),
        "D1": (1, 0, 3),
        "D2": (1, 0, 3),
    }
    offsets = [2.0, -0.75, 0.25, -0.5, 0.375, 0.0, -0.25, 0.75, 0.125]
    with (folder / "manifest.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "preparation", "condition", "file", "stimulus_ms"])
        for n, (label, series) in enumerate(arrivals.items()):
            pulse = 50 + 7 * n
            for j, times in enumerate(series):
                ident = f"{label}{j}"
                file = ident + ".igb"
                stim = pulse + (8 if j == 2 else 0)
                w.writerow(
                    [ident, label, ("reference", "early", "late")[j], file, stim]
                )
                origin = stim - (4.25, 3.5, 6.125)[j]
                dt = (0.5, 1.0, 0.75)[(n + j) % 3]
                count = int(37 / dt) + 1
                header = (
                    f"x:27 y:1 z:1 t:{count} type:float systeme:little_endian "
                    f"org_t:{origin} inc_t:{dt} unites_t:ms unites:mV\r\n"
                ).encode()
                payload = bytearray(header.ljust(1023) + b"\x0c")
                for frame in range(count):
                    trace = []
                    for station, arrival in enumerate(times):
                        for k, offset in enumerate(offsets):
                            if k < losses.get(ident, (0, 0, 0))[station]:
                                v = -85
                            else:
                                # Linear upstroke of 40 mV/ms, then an early plateau.
                                age = origin + frame * dt - (pulse + arrival + offset)
                                v = max(
                                    -85,
                                    min(-25 + 40 * age, 35 - max(0, age - 1.5) * 0.45),
                                )
                            trace.append(v)
                    payload.extend(struct.pack("<27f", *trace))
                (folder / file).write_bytes(payload)


def phase(folder):
    # Paired response durations with slow linear adaptation and local deviations.
    extra = {
        "A": ([21, 24, 20, 23], [-18, -16, -19, -21]),
        "B": ([8, 9, 12, 18], [-18, -16, -19, -21]),
        "C": ([20, 17, 19, 14], [8, 16, 21, 18]),
        "D": ([21, 25, 22, 23], [-18, -16, -19, -21]),
    }
    groups = []
    for j, (label, sites) in enumerate(extra.items()):
        for side, values in enumerate(sites):
            for beat in range(1, 10):
                site = "LR"[side]
                stim = 1000 * j + beat * 450 + 31
                h = 5 + (j + beat + side) % 3
                length = 205 + 7 * side + 3 * j + (3 if side else -3) * beat
                if beat % 2 == 0:
                    length += values[beat // 2 - 1]
                end = length + h * 0.6
                # Dips before final recovery, with a subsequent above-threshold sample.
                dip = (
                    12
                    if (label, site, beat)
                    in [("A", "L", 4), ("A", "L", 8), ("B", "R", 3)]
                    else 52
                )
                samples = [
                    (-18, -1),
                    (-9, 1),
                    (-3, 0),
                    (0, 0),
                    (h, 100),
                    (18, 95),
                    (43, 80),
                    (end - 34, dip),
                    (end - 20, 38),
                    (end - 6, 32),
                    (end + 3, 14),
                    (end + 25, 1),
                    (380, 0),
                ]
                rows = []
                for t, amp in samples:
                    if (label, site, beat) == ("C", "L", 2) and t > 0:
                        amp *= 0.45
                    if (label, site, beat) == ("D", "R", 5) and t > end:
                        amp = 28
                    rows.append(
                        [
                            label,
                            site,
                            beat,
                            stim,
                            round(stim + t, 3),
                            round(amp - 80, 3),
                        ]
                    )
                groups.append(rows)
    with (folder / "beats.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["preparation", "site", "beat", "stimulus_ms", "time_ms", "Vm_mV"])
        for block in zip(*groups, strict=True):
            w.writerows(block)


def build(folder):
    for fn in (bridge, phase):
        destination = folder / fn.__name__
        destination.mkdir(parents=True, exist_ok=True)
        fn(destination)


if __name__ == "__main__":
    build(PUBLIC)
