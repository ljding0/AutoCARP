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

    def test_terminal_evidence(self):
        import csv

        def read(name):
            with (CENTER / f"lab-notes/ca32-{name}.csv").open(newline="") as f:
                return list(csv.DictReader(f))

        attempts = read("attempts")
        executions = read("execution")
        uses = read("attribution")
        self.assertEqual([a["slot"] for a in attempts], [f"{i:03}" for i in range(8)])
        self.assertEqual(len(executions), 16)
        self.assertEqual([int(a["slot"]) for a in uses], [1, 2, 4, 7])
        for a in attempts:
            slot = a["slot"]
            jobs = [e for e in executions if e["slot"] == slot]
            names = {"slow", "fast"} if a["tier"] == "2" else {"baseline", "perturbed"}
            self.assertEqual({e["simulation"] for e in jobs}, names)
            for e in jobs:
                self.assertEqual((a["task"], a["arm"]), (e["task"], e["arm"]))
                if a["accepted"] == "True":
                    self.assertEqual(e["execution_verified"], "True")
                if e["execution_verified"] == "True":
                    for key in (
                        "process_ok",
                        "parameters_match",
                        "hashes_match",
                        "raw_verified",
                    ):
                        self.assertEqual(e[key], "True")
                    self.assertEqual(e["endian"], "0")
            if a["usage_complete"] == "True":
                self.assertEqual(
                    int(a["total_tokens"]),
                    int(a["input_tokens"]) + int(a["output_tokens"]),
                )
            else:
                self.assertEqual(a["total_tokens"], "")
            if a["arm"] == "measurements":
                (use,) = (u for u in uses if u["slot"] == slot)
                for key in ("accepted", "decision", "linked_calls"):
                    self.assertEqual(a[key], use[key])
                if a["decision"] == "qualified":
                    self.assertTrue(
                        all(
                            a[k] == "True"
                            for k in ("accepted", "integrity", "substantive_use")
                        )
                    )
                    self.assertGreater(int(a["linked_calls"]), 0)
