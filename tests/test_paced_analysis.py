import unittest
from types import SimpleNamespace

from autocarp.paced_analysis import beats


class PacedAnalysisTests(unittest.TestCase):
    def analyze(self, t, v, start=10, count=1):
        return beats(
            t, v, SimpleNamespace(stim_start_ms=start, bcl_ms=60, numstim=count)
        )

    def test_sustained_recovery_and_endpoint(self):
        trace = self.analyze(
            [0, 10, 11, 14, 30, 35, 40, 50, 60],
            [-80, -20, 20, 20, -80, -40, -60, -70, -80],
        )[0]
        self.assertTrue(trace["complete"])
        self.assertEqual(trace["onset_ms"], 0)
        self.assertEqual(trace["apd80_ms"], 30)
        self.assertEqual(trace["apd90_ms"], 40)

    def test_distinct_beats_and_missing_recovery(self):
        a, b = self.analyze(
            [0, 10, 12, 20, 60, 70, 72, 83],
            [-80, -80, 40, -80, -80, -80, 40, -10],
            count=2,
        )
        self.assertTrue(a["complete"])
        self.assertTrue(b["clipped"])
        self.assertTrue(b["captured"])
        self.assertFalse(b["complete"])
        self.assertEqual(b["onset_ms"], 1)
        self.assertIsNone(b["apd90_ms"])

    def test_uncaptured_and_no_baseline(self):
        row = self.analyze([0, 10, 20, 60], [-80, -80, -15, -80])[0]
        self.assertFalse(row["captured"])
        self.assertIsNone(row["onset_ms"])
        self.assertIsNone(row["apd80_ms"])
        missing = self.analyze([0, 10, 20], [-80, 40, -80], start=0)[0]
        self.assertIsNone(missing["captured"])
        self.assertEqual(missing["reason"], "missing_baseline")


class ScaleTests(unittest.TestCase):
    def test_model_specific_flags(self):
        from autocarp.paced_analysis import PacedAnalysis

        params = dict(
            output_dir="demo",
            bcl_ms=250,
            numstim=1,
            duration_ms=250,
            dt_ms=0.01,
            dt_out_ms=1,
            stim_start_ms=20,
            stim_curr=60,
            stim_dur_ms=1,
        )
        for model, target in (
            ("Courtemanche", "GCaL"),
            ("OHara", "GNaL"),
            ("tenTusscherPanfilov", "GKr"),
            ("DrouhardRoberge", "Gsi"),
        ):
            args = dict(params, model=model, scales={target: 0.85})
            self.assertIn(target + "*0.85", PacedAnalysis(**args).flags())
            with self.assertRaises(ValueError):
                PacedAnalysis(**args, gna_scale=1).flags()
        for values in (
            {},
            {"GCaL": 1},
            {"GNa": True},
            {"GKr": float("nan")},
            {"GKr": 0},
            {"GKr": 11},
            {"GNa,foo": 1},
        ):
            with self.assertRaises(ValueError):
                PacedAnalysis(**params, model="OHara", scales=values).flags()

    def test_discovery_example_maps_to_bench(self):
        from autocarp.paced_analysis import PacedAnalysis

        description = " ".join(PacedAnalysis.__doc__.split())
        for name in ("cell_header.txt", "cell.t.bin", "cell.Vm.bin", "receipt.json"):
            self.assertIn(name, description)
        self.assertIn('--imp-par GKr*0.8 use scales={"GKr":0.8}', description)
        example = PacedAnalysis(
            output_dir="demo", model="OHara", bcl_ms=500, numstim=1,
            duration_ms=500, dt_ms=0.01, dt_out_ms=1, stim_start_ms=10,
            stim_curr=60, stim_dur_ms=1, scales={"GKr": 0.8},
        )
        flags = example.flags()
        self.assertEqual(flags[flags.index("--imp-par")+1], "GKr*0.8")


class ConventionTests(unittest.TestCase):
    def test_real_reference_retains_raw_on_incompatible_measurement(self):
        from hashlib import sha256
        from pathlib import Path
        from autocarp.apd_conventions import MANAGED_APD, PACED_APD
        from autocarp.paced_analysis import PacedAnalysis
        from autocarp.pacing import traces
        from autocarp.science import cell_metrics, cell_summary

        raw = Path(__file__).resolve().parents[1] / "evaluation/ca32/references/fast"
        before = {p.name: sha256(p.read_bytes()).hexdigest() for p in raw.iterdir()}
        opts = dict(
            output_dir="fast", model="tenTusscherPanfilov", bcl_ms=400, numstim=4,
            duration_ms=1620, dt_ms=0.01, dt_out_ms=1, stim_start_ms=20,
            stim_curr=52, stim_dur_ms=1,
        )
        old = PacedAnalysis(**opts)
        same = PacedAnalysis(**opts, required_measurement_convention=PACED_APD)
        other = PacedAnalysis(**opts, required_measurement_convention=MANAGED_APD)
        self.assertEqual(old.flags(), same.flags())
        self.assertEqual(old.flags(), other.flags())
        a, b, c = [traces(raw, p, analyze=True) for p in (old, same, other)]
        self.assertEqual(a["beats"], b["beats"])
        self.assertEqual(b["measurement_compatibility"]["status"], "match")
        self.assertEqual(c["measurement_compatibility"]["status"], "unresolved")
        self.assertNotIn("beats", c)
        for key in ("sha256", "time_ms", "vm_mV", "samples"):
            self.assertEqual(c[key], b[key])
        self.assertEqual(c["sha256"], before)
        managed = cell_metrics(raw / "cell_header.txt", 400)
        self.assertEqual(managed["measurement_convention"]["id"], MANAGED_APD)
        self.assertEqual(cell_summary(raw / "cell_header.txt", 400)["measurement_convention"],
                         managed["measurement_convention"])
        self.assertAlmostEqual(managed["last_beat"]["apd90_ms"], 252.611, places=3)
        self.assertAlmostEqual(b["beats"][-1]["apd90_ms"], 252.484, places=3)
