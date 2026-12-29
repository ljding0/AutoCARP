"""Rebuild the public synthetic restitution exercise using no simulator."""

import csv
from pathlib import Path


def generate(path):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["preparation", "cycle_ms", "stimulus_ms", "time_ms", "Vm_mV"])
        for i, shift in enumerate([-32, -24, -19, -6, -50, -40]):
            for cycle in (400, 600):
                fast = cycle == 400
                stim = cycle * 3 + 7 * i
                base = -82 + i
                amplitude = 100 + 2 * i
                end = 230 + 4 * i + (shift if fast else 0)
                tail = 32 if fast and i in (1, 2) else 20
                samples = [
                    (-20, -1),
                    (-10, 1),
                    (0, 0),
                    (8 if fast and i in (0, 1) else 6, 80),
                    (12, amplitude),
                    (24, amplitude - 6),
                    (40, 55),
                    (80, 6 if i == 0 else 48),
                    (95, 45),
                    (end - 30, 30),
                    (end, 15),
                    (end + tail, 4),
                    (360, 0),
                ]
                for t, dv in samples:
                    if fast and i == 4 and t >= 0:
                        dv /= 3
                    if not fast and i == 5 and t >= end:
                        dv = 16
                    writer.writerow([chr(65 + i), cycle, stim, stim + t, base + dv])


if __name__ == "__main__":
    generate(Path(__file__).parent / "public/restitution/recordings.csv")
