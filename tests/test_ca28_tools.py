"""Exercise the unmodified plugin on copies, independently of agent scoring."""

import csv
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from autocarp.measurements import measure
from evaluation.ca28 import oracle


class TutorialToolTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def run_measurement(self, operation, **kwargs):
        path = self.root / kwargs["output"]
        result = measure(self.root, operation, kwargs)
        self.assertTrue(result["ok"], result)
        return json.loads(path.read_bytes())["records"]

    def test_band_measurements(self):
        folder = oracle.PUBLIC / "gradient"
        reference = oracle.reference("gradient")["bands"]
        with (folder / "nodes.csv").open(newline="") as f:
            rows = list(csv.DictReader(f))
        regions = []
        for name in reference:
            nodes = [
                int(r["node"])
                for r in rows
                if r["band"] == name and r["direct_stimulus"] == "false"
            ]
            self.assertEqual(len(nodes), reference[name]["node_count"])
            regions.append(dict(name=name, nodes=nodes, min_count=len(nodes)))
        paths = ["region_vm.igb", "gradient_vm.igb"]
        for p in paths:
            shutil.copyfile(folder / p, self.root / p)
        for direction, label in [("rising", "depol"), ("falling", "repol")]:
            records = self.run_measurement(
                "field_crossings",
                paths=paths,
                levels=[-75],
                unit="mV",
                direction=direction,
                regions=regions,
                output=direction + ".json",
            )
            for record, model in zip(records, ("region", "gradient"), strict=True):
                for name, r in reference.items():
                    stats = record["crossings"][0]["regions"][name]
                    self.assertEqual(stats["count"], r["node_count"])
                    self.assertAlmostEqual(
                        stats["median_ms"], r[f"{model}_{label}_median_ms"], delta=1e-9
                    )

    def test_stretch_measurements(self):
        filename = "em_beats.csv"
        shutil.copyfile(oracle.PUBLIC / "stretch" / filename, self.root / filename)
        reference = oracle.reference("stretch")["models"]
        for signal, unit, end, onset, amp, fractions in [
            ("Vm_mV", "mV", 30, -20, 70, [0.8, 0.9]),
            ("Tension_kPa", "kPa", 300, 10, 10, [0.5, 0.8]),
        ]:
            records = self.run_measurement(
                "beat_measurements",
                path=filename,
                time="time_ms",
                signal=signal,
                group_by=["stress_model", "stretch"],
                time_unit="ms",
                unit=unit,
                reference="stimulus_ms",
                baseline_window=[-10, 0],
                peak_window=[0, end],
                direction="rising",
                onset_level=onset,
                onset_start=0,
                min_amplitude=amp,
                fractions=fractions,
                recovery="sustained",
                output=signal + ".json",
            )
            self.assertEqual(len(records), 6)
            for r in records:
                truth = reference[r["group"]["stress_model"]][r["group"]["stretch"]]
                keys = (
                    ["vm_apd80_ms", "vm_apd90_ms"]
                    if unit == "mV"
                    else ["tension_dur50_ms", "tension_dur80_ms"]
                )
                for k, recovery in zip(keys, r["recoveries"], strict=True):
                    self.assertAlmostEqual(truth[k], recovery["duration"], delta=1e-9)
                if unit == "kPa":
                    for key, suffix in [
                        ("baseline", "baseline_kpa"),
                        ("amplitude", "amplitude_kpa"),
                        ("peak_time", "peak_time_ms"),
                        ("onset", "onset_ms"),
                    ]:
                        self.assertAlmostEqual(
                            r[key], truth["tension_" + suffix], delta=1e-9
                        )
