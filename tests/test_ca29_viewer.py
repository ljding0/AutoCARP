"""Verify CA-29 tables, matched assignments and the two recording views."""

import csv
import json
import unittest
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

CENTER = Path(__file__).resolve().parents[1] / "control_center"
STAGE = CENTER / "stages/ca-29"


class TutorialResultsTests(unittest.TestCase):
    def test_viewer_matches_source(self):
        export = run_path(str(STAGE / "export.py"))
        stored = (STAGE / "recordings.js").read_text()
        self.assertEqual(export["export"](), stored)
        data = json.loads(
            stored.removeprefix("const recordings = ").strip().removesuffix(";")
        )
        vm, phie = data["fields"]
        self.assertEqual(len(vm), 2601)
        self.assertTrue(all(v is not None for v in vm))
        with (export["PUBLIC"] / "mapping/nodes.csv").open() as stream:
            nodes = [
                int(row["node"])
                for row in csv.DictReader(stream)
                if row["zone"] == "zone_3"
            ]
        self.assertEqual(len(nodes), 663)
        self.assertEqual(sum(phie[n] is not None for n in nodes), 354)
        self.assertEqual(len(data["cells"]), 9)
        self.assertTrue(all(len(c["vm"]) == 501 for c in data["cells"]))

    def test_dashboard_and_stage(self):
        report = run_path(str(STAGE / "results.py"))
        rows = report["load"](report["SOURCE"])
        pages = tuple((p / "index.html").read_text() for p in (CENTER, STAGE))
        self.assertEqual(report["render"](*pages, rows), pages)
        for tier, hosts in (("2", ((0, 1), (5, 4))), ("3", ((3, 2), (6, 7)))):
            table = (
                pages[0]
                .split(f'<table aria-labelledby="tier-{tier}-models">')[1]
                .split("</table>")[0]
            )
            self.assertIn("CA-20", table)
            current = table.split(f"<!-- ca29 tier {tier} -->")[1].split("</tbody>")[0]
            self.assertIn("CA-29", current)
            for pair in hosts:
                pos = 0
                for slot in pair:
                    record = rows[slot]
                    self.assertEqual(record["tier"], tier)
                    pos = current.index(f"{float(record['seconds']):.2f} s", pos) + 1
        for page in pages:
            self.assertNotIn("CA29_", page)
            self.assertNotIn("Results pending", page)

    def test_invalid_history_rejected(self):
        report = run_path(str(STAGE / "results.py"))
        text = report["SOURCE"].read_text()
        with TemporaryDirectory() as folder:
            temp = Path(folder) / "attempts.csv"
            for invalid in (
                text.replace(",population,", ",mapping,"),
                text.replace(",5987,", ",5552,"),
                "\n".join(text.splitlines()[:-1]),
            ):
                temp.write_text(invalid)
                with self.assertRaises(ValueError):
                    report["load"](temp)
