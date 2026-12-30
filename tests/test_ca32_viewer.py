"""Keep recovery plots and model comparisons traceable to their source data."""

import json
from pathlib import Path
from runpy import run_path
import unittest

from evaluation.ca32 import oracle

CENTER = Path(__file__).resolve().parents[1] / "control_center"
STAGE = CENTER / "stages/ca-32"


class PacedAnalysisViewerTests(unittest.TestCase):
    def test_reference_signals(self):
        raw = (STAGE / "signals.js").read_text()
        self.assertEqual(run_path(str(STAGE / "export.py"))["export"](), raw)
        data = json.loads(
            raw.removeprefix("const signals = ").strip().removesuffix(";")
        )
        self.assertEqual(set(data), {"Slow", "Fast", "Baseline", "Perturbed"})
        for name, cycle in (
            ("Slow", 1000),
            ("Fast", 400),
            ("Baseline", 1000),
            ("Perturbed", 1000),
        ):
            t, vm = oracle._read_bench_trace(oracle.REFERENCES / name.lower())
            self.assertEqual(len(data[name]), 4)
            for i, value in enumerate(data[name]):
                with self.subTest(name=name, beat=i + 1):
                    beat = oracle._measure_beat(t, vm, 20 + i * cycle, cycle)
                    self.assertEqual(len(value["vm"]), cycle + 1)
                    self.assertAlmostEqual(value["onset"], beat["onset_ms"], places=9)
                    for f in ("80", "90"):
                        self.assertAlmostEqual(
                            value["recovery"][f]["duration"],
                            beat[f"apd{f}_ms"],
                            places=9,
                        )

    def test_report(self):
        r = run_path(str(STAGE / "results.py"))
        rows = r["load"](r["SOURCE"])
        pages = tuple((d / "index.html").read_text() for d in (CENTER, STAGE))
        self.assertEqual(r["render"](*pages, rows), pages)
        self.assertIn("CA-31 paired outcomes", pages[0])
        self.assertIn("23,054 tokens", pages[0])
        for tier in (2, 3):
            table = (
                pages[0]
                .split(f"<!-- ca32 tier {tier} -->")[1]
                .split(f"<!-- /ca32 tier {tier} -->")[0]
            )
            self.assertEqual(table.count("GPT-OSS 120B"), 1)
            self.assertEqual(table.count("Glimmer"), int(len(rows) == 8))
            self.assertIn("Tokens incomplete", table)
            self.assertIn("76.01 s" if tier == 2 else "300.38 s", table)

    def test_history(self):
        history = CENTER / "stages/ca-33"
        page = run_path(str(history / "history.py"))["render"]()
        self.assertEqual(page, (history / "index.html").read_text())
        self.assertEqual(page.count('<th scope="row">'), 70)
