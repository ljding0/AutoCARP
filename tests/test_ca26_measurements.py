"""Compare the two opt-in measurements against the frozen public reference.

Direct checks exercise the Python core only. They are independent of live agent
behavior and never write into a participant's workspace.
"""

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
import struct
import tempfile
import unittest

from autocarp.measurements import measure
from evaluation.ca26 import oracle


class PublicMeasurementTests(unittest.TestCase):
    def run_measurement(self, task, tool, **options):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pins = oracle.PINS[task]
            for name, pin in pins.items():
                data = (oracle.PUBLIC / task / name).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), pin)
                (root / name).write_bytes(data)
            result = measure(root, tool, dict(options, output="measurement.json"))
            self.assertTrue(result["ok"], result)
            buf = (root / "measurement.json").read_bytes()
            self.assertEqual(
                hashlib.sha256(buf).hexdigest(),
                result["measurement_artifact"]["sha256"],
            )
            values = json.loads(buf)
            for src in values["sources"]:
                self.assertEqual(src["sha256"], pins[src["path"]])
            for name, pin in pins.items():
                self.assertEqual(
                    hashlib.sha256((root / name).read_bytes()).hexdigest(), pin
                )
            return values

    def test_bridge_every_node_and_clock(self):
        files = sorted(name for name in oracle.PINS["bridge"] if name.endswith(".igb"))
        result = self.run_measurement(
            "bridge",
            "field_crossings",
            paths=files,
            levels=[-25],
            unit="mV",
            direction="rising",
        )
        self.assertEqual(len(result["records"]), 12)
        observed = []
        for row in result["records"]:
            name = result["sources"][row["source_index"]]["path"]
            observed.append(name)
            data = (oracle.PUBLIC / "bridge" / name).read_bytes()
            h = dict(kv.split(":") for kv in data[:1024].decode("ascii").split())
            clock = [
                float(h["org_t"]) + i * float(h["inc_t"]) for i in range(int(h["t"]))
            ]
            signals = zip(*struct.iter_unpack("<27f", data[1024:]))
            got = row["crossings"][0]["times_ms"]
            self.assertEqual(len(got), 27)
            for sample, voltage in zip(got, signals, strict=True):
                point = next(oracle.crossings(clock, voltage, -25, True), None)
                if point is None:
                    self.assertIsNone(sample)
                else:
                    self.assertAlmostEqual(sample, point[1], delta=1e-10)
        self.assertEqual(observed, files)

    def test_phase_every_group_including_absent_responses(self):
        traces = defaultdict(list)
        with (oracle.PUBLIC / "phase" / "beats.csv").open() as f:
            for r in csv.DictReader(f):
                key = r["preparation"], r["site"], r["beat"]
                rel = float(r["time_ms"]) - float(r["stimulus_ms"])
                traces[key].append((rel, float(r["Vm_mV"])))
        result = self.run_measurement(
            "phase",
            "beat_measurements",
            path="beats.csv",
            time="time_ms",
            signal="Vm_mV",
            group_by=["preparation", "site", "beat"],
            time_unit="ms",
            unit="mV",
            reference="stimulus_ms",
            baseline_window=[-100, 0],
            peak_window=[0, 30],
            direction="rising",
            onset_level=-20,
            onset_start=0,
            min_amplitude=70,
            fractions=[0.8],
            recovery="sustained",
        )
        self.assertEqual(len(traces), 72)
        for row in result["records"]:
            group = row["group"]
            key = group["preparation"], group["site"], group["beat"]
            trace = traces.pop(key)
            self.assertGreaterEqual(min(t for t, _ in trace), -100)
            expected = oracle.duration(trace)
            if expected is None:
                self.assertFalse(row["complete"])
                self.assertFalse(
                    any(v["duration"] is not None for v in row["recoveries"])
                )
            else:
                self.assertTrue(row["complete"])
                self.assertAlmostEqual(
                    row["recoveries"][0]["duration"], expected, delta=1e-10
                )
        self.assertEqual(traces, {})
