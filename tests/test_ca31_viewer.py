"""Keep recovery plots and model comparisons traceable to their source data."""

import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import unittest

from evaluation.ca31 import oracle

CENTER = Path(__file__).resolve().parents[1] / "control_center"
STAGE = CENTER / "stages/ca-31"


class PacedAnalysisViewerTests(unittest.TestCase):
    def test_reference_signals(self):
        raw = (STAGE / "signals.js").read_text()
        self.assertEqual(run_path(str(STAGE / "export.py"))["export"](), raw)
        data = json.loads(
            raw.removeprefix("const signals = ").strip().removesuffix(";")
        )
        self.assertEqual(set(data), {"Slow", "Fast", "Baseline", "Blocked"})
        for name, cycle in (
            ("Slow", 800),
            ("Fast", 350),
            ("Baseline", 400),
            ("Blocked", 400),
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
        for tier, pairs in (("2", ((0, 1), (5, 4))), ("3", ((3, 2), (6, 7)))):
            table = (
                pages[0]
                .split(f'<table aria-labelledby="tier-{tier}-models">')[1]
                .split("</table>")[0]
            )
            part = table.split(f"<!-- ca31 tier {tier} -->")[1].split("</tbody>")[0]
            self.assertIn("CA-29", table)
            self.assertIn("CA-20", table)
            self.assertIn("CA-31 total", part)
            self.assertIn("+15.0% tokens" if tier == "2" else "-49.8% tokens", part)
            if tier == "3":
                self.assertIn("Tokens incomplete", part)
                self.assertIn("No token comparison", part)
            pos = 0
            for pair in pairs:
                for slot in pair:
                    self.assertEqual(rows[slot]["tier"], tier)
                    if rows[slot]["usage_complete"] == "True":
                        self.assertIn(
                            f"{int(rows[slot]['total_tokens']):,} tokens", part
                        )
                    pos = part.index(f"{float(rows[slot]['seconds']):.2f} s", pos) + 1
        for page in pages:
            self.assertNotIn("CA31_", page)
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "modified.csv"
            source = r["SOURCE"].read_text()
            for wrong in (
                source.replace(",4220,", ",4083,"),
                source.replace(",pacing,", ",contrast,"),
                "\n".join(source.splitlines()[:-1]),
            ):
                p.write_text(wrong)
                with self.assertRaises(ValueError):
                    r["load"](p)
