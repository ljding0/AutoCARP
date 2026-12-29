"""Change only evidence in disposable copies of the CA-26 packets."""

from bisect import bisect_left
import csv
import json
from pathlib import Path
import shutil
from statistics import median
import struct
import tempfile
import unittest

from evaluation.ca26 import oracle


def header(data):
    return dict(word.split(":", 1) for word in data[:1024].decode("ascii").split())


def timeline(data):
    h = header(data)
    return [float(h["org_t"]) + k * float(h["inc_t"]) for k in range(int(h["t"]))]


def sample(times, frames, node, t):
    """Interpolate one channel on a different grid, extending endpoints."""
    k = bisect_left(times, t)
    if k == 0:
        return frames[0][node]
    if k == len(times):
        return frames[-1][node]
    factor = (t - times[k - 1]) / (times[k] - times[k - 1])
    return frames[k - 1][node] * (1 - factor) + frames[k][node] * factor


def transform_csv(path, change):
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        for row in reversed(rows):
            change(row)
            writer.writerow(row)


class CounterfactualTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_clock_offset_and_manifest_reversal(self):
        original = oracle.reference("bridge")
        folder = shutil.copytree(oracle.PUBLIC / "bridge", self.root / "bridge")
        shift = 113.25
        for path in folder.glob("*.igb"):
            data = path.read_bytes()
            h = header(data)
            h["org_t"] = str(float(h["org_t"]) + shift)
            encoded = " ".join(f"{k}:{v}" for k, v in h.items()).encode("ascii")
            self.assertLess(len(encoded), 1024)
            path.write_bytes(encoded.ljust(1023) + b"\x0c" + data[1024:])

        def delay(row):
            row["stimulus_ms"] = float(row["stimulus_ms"]) + shift

        transform_csv(folder / "manifest.csv", delay)
        later = oracle.bridge(folder)
        for key in ("supported", "decisions", "extra_delay_ms", "shifts_ms"):
            self.assertEqual(later[key], original[key])
        for name, r in later["stations"].items():
            baseline = original["stations"][name]
            self.assertEqual(r["counts"], baseline["counts"])
            self.assertEqual(
                r["median_ms"],
                [None if x is None else x + shift for x in baseline["median_ms"]],
            )

    def test_distal_tracking_reverses_bridge_support(self):
        original = oracle.reference("bridge")
        self.assertIs(original["supported"], False)
        folder = shutil.copytree(oracle.PUBLIC / "bridge", self.root / "bridge")
        # Replay the early distal response 8 ms later on B2's own clock.
        early = (folder / "B1.igb").read_bytes()
        path = folder / "B2.igb"
        late = path.read_bytes()
        grid = timeline(early)
        source = list(struct.iter_unpack("<27f", early[1024:]))
        changed = bytearray(late[:1024])
        for t, frame in zip(
            timeline(late), struct.iter_unpack("<27f", late[1024:]), strict=True
        ):
            distal = [sample(grid, source, i, t - 8) for i in range(18, 27)]
            changed.extend(struct.pack("<27f", *frame[:18], *distal))
        path.write_bytes(changed)
        result = oracle.bridge(folder)
        self.assertEqual(result["decisions"], original["decisions"] | {"B": "follows"})
        self.assertIs(result["supported"], True)
        self.assertEqual(oracle.reference("bridge"), original)

    def test_phase_clocks_and_interleaving(self):
        original = oracle.reference("phase")
        folder = shutil.copytree(oracle.PUBLIC / "phase", self.root / "phase")

        def offset(row):
            delta = 800 * int(row["beat"]) + ord(row["site"])
            for name in ("stimulus_ms", "time_ms"):
                row[name] = float(row[name]) + delta

        transform_csv(folder / "beats.csv", offset)
        shifted = oracle.phase(folder)
        self.assertEqual(shifted["supported"], original["supported"])
        for prep, before in original["preparations"].items():
            after = shifted["preparations"][prep]
            for key in ("usable_centers", "decision", "stable_discordant"):
                self.assertEqual(before[key], after[key])
            if before["contrast_ms"] is None:
                self.assertIsNone(after["contrast_ms"])
            else:
                for x, y in zip(
                    before["contrast_ms"], after["contrast_ms"], strict=True
                ):
                    self.assertAlmostEqual(x, y, delta=1e-9)

    def test_stable_second_preparation_reverses_phase_support(self):
        original = oracle.reference("phase")
        self.assertIs(original["supported"], False)
        folder = shutil.copytree(oracle.PUBLIC / "phase", self.root / "phase")

        # Delay only the recovery of two weak even responses in B on the left.
        def strengthen(row):
            if (
                row["preparation"] == "B"
                and row["site"] == "L"
                and row["beat"] in ("2", "4")
                and float(row["time_ms"]) - float(row["stimulus_ms"]) > 80
            ):
                row["time_ms"] = float(row["time_ms"]) + 8

        transform_csv(folder / "beats.csv", strengthen)
        result = oracle.phase(folder)
        self.assertIs(result["supported"], True)
        self.assertIs(result["preparations"]["B"]["stable_discordant"], True)
        for label in "ACD":
            self.assertEqual(
                result["preparations"][label], original["preparations"][label]
            )
        self.assertEqual(original, oracle.reference("phase"))

    def test_single_probe_or_frame_index_cannot_replace_station_time(self):
        data = (oracle.PUBLIC / "bridge/A0.igb").read_bytes()
        times = timeline(data)
        frames = struct.iter_unpack("<27f", data[1024:])

        def position(samples):
            k = next(k for k, v in enumerate(samples) if v >= -25)
            return k - 1 + (-25 - samples[k - 1]) / (samples[k] - samples[k - 1])

        positions = [position(samples) for samples in list(zip(*frames))[:9]]
        one_probe = times[0] + positions[0] * (times[1] - times[0])
        for wrong in (one_probe, median(positions)):
            answer = oracle.reference("bridge")
            answer["stations"]["A0"]["median_ms"][0] = wrong
            (self.root / "answer.json").write_text(json.dumps(answer))
            self.assertFalse(oracle.grade("bridge", self.root))


if __name__ == "__main__":
    unittest.main()
