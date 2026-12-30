"""Check the tutorial viewer against the original inputs and session evidence."""

import csv
import hashlib
import json
import struct
import unittest
from pathlib import Path
from runpy import run_path

from evaluation.ca28 import oracle

STAGE = Path(__file__).resolve().parents[1] / "control_center/stages/ca-28"


class TutorialViewerTests(unittest.TestCase):
    def test_gradient_layout_diagnostic(self):
        """Reproduce the indexing difference on the shared input, without model code."""
        folder = oracle.PUBLIC / "gradient"
        with (folder / "nodes.csv").open() as stream:
            nodes = [
                int(r["node"])
                for r in csv.DictReader(stream)
                if r["direct_stimulus"] == "false"
            ]
        self.assertEqual(len(nodes), 315)
        raw = (folder / "region_vm.igb").read_bytes()
        values = struct.unpack("<132741f", raw[1024:])

        def upward(trace):
            return any(a < -75 <= b for a, b in zip(trace, trace[1:]))

        self.assertTrue(all(upward(values[i::441]) for i in nodes))
        missing = sum(not upward(values[i * 301 : (i + 1) * 301]) for i in nodes)
        self.assertEqual(missing, 260)

    def test_beats(self):
        build = run_path(str(STAGE / "export_beats.py"))
        self.assertEqual(
            (STAGE / "tension.js").read_text(),
            build["export"](oracle.PUBLIC / "stretch/em_beats.csv"),
        )

    def test_map(self):
        data = json.loads(
            (STAGE / "sheet.js")
            .read_text()
            .removeprefix("const tutorialSheet = ")
            .strip()
            .removesuffix(";")
        )
        for mode in ("Region", "Gradient"):
            folder = f"rg_500_{mode}Wise_0.10-2.00/"
            self.assertEqual(
                data["hashes"][folder + "vm.igb"],
                oracle.PINS["gradient"][mode.lower() + "_vm.igb"],
            )
            events = data["ms"][mode + "Wise"]
            self.assertEqual(len(events), 441)
            serialized = "".join(f"{t}\n" for t in events).encode()
            self.assertEqual(
                hashlib.sha256(serialized).hexdigest(),
                data["hashes"][folder + "APD.dat"],
            )

    def test_published_results(self):
        render = run_path(str(STAGE / "results.py"))
        pages = (
            (STAGE.parents[1] / "index.html").read_text(),
            (STAGE / "index.html").read_text(),
        )
        rows = render["load"](render["SOURCE"])
        self.assertEqual(render["render"](*pages, rows), pages)
        self.assertEqual(set(rows), set(range(8)))
        self.assertEqual(render["usage"](rows[1]), "Calculation")
        self.assertEqual(render["usage"](rows[2]), "Cross-check")
        self.assertEqual(render["usage"](rows[4]), "Calculation")
        self.assertEqual(rows[4]["decision"], "blocked")
        self.assertNotIn("SUMMARY_HERE", pages[0])
        self.assertNotIn("underway", pages[1])

    def test_reject_incomplete_or_changed_schedule(self):
        from tempfile import TemporaryDirectory

        render = run_path(str(STAGE / "results.py"))
        lines = render["SOURCE"].read_text().splitlines()
        with TemporaryDirectory() as folder:
            path = Path(folder) / "changed.csv"
            for edited in (
                lines[:1] + lines[5:],
                [line.replace(",gradient,", ",stretch,") for line in lines],
                [line.replace(",5987,", ",5552,") for line in lines],
            ):
                path.write_text("\n".join(edited) + "\n")
                with self.assertRaises(ValueError):
                    render["load"](path)
