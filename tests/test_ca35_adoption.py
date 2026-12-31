"""Check adoption reporting against the archived condition order."""

import csv
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import unittest

CENTER = Path(__file__).resolve().parents[1] / "control_center"
STAGE = CENTER / "stages/ca-35"
REPORT = run_path(str(STAGE / "results.py"))


class AdoptionTests(unittest.TestCase):
    def test_published_blocks(self):
        rows = REPORT["load"](REPORT["SOURCE"])
        for folder in (CENTER, STAGE):
            page = (folder / "index.html").read_text()
            self.assertEqual(REPORT["render"](page, rows), page)
        order = {0: "crgrgc", 6: "grccgr"}
        for start, block in order.items():
            actual = [r for r in rows if start <= int(r["slot"]) < start + 6]
            if not actual:
                continue
            self.assertEqual("".join(r["arm"][0] for r in actual), block)
            html = REPORT["table"](actual)
            self.assertEqual(html.count('scope="row"'), 6)
            self.assertEqual(
                html.count("Incomplete"),
                sum(r["usage_complete"] != "True" for r in actual),
            )
            self.assertEqual(
                html.count("<td>Pass</td>"),
                sum(r["accepted"] == "True" for r in actual),
            )

    def test_reject_bad_data(self):
        rows = REPORT["load"](REPORT["SOURCE"])
        with TemporaryDirectory() as folder:
            f = Path(folder) / "bad.csv"
            for bad in (
                rows[:-1],
                rows + [rows[0]],
                [dict(rows[0], tools_bytes="2841"), *rows[1:]],
                [dict(rows[0], substantive_use="True", linked_calls="0"), *rows[1:]],
            ):
                with f.open("w") as stream:
                    w = csv.DictWriter(stream, fieldnames=list(rows[0]))
                    w.writeheader()
                    w.writerows(bad)
                with self.assertRaises(ValueError):
                    REPORT["load"](f)

    def test_combined_adoption_and_usage(self):
        rows = REPORT["load"](REPORT["SOURCE"])
        self.assertEqual(len(rows), 12)
        html = REPORT["table"](rows)
        # Both Ana tasks and Mac pacing have complete, successful triples.
        expected = {
            "Current": (3, 3, 2, 101723 + 165955 + 23409),
            "Revised": (4, 2, 2, 85528 + 106073 + 33657),
            "Guided": (3, 4, 3, 72420 + 67358 + 38156),
        }
        for arm, (passed, used, both, tokens) in expected.items():
            self.assertIn(
                f"<th>{arm}</th><td>{passed}/4</td><td>{used}/4</td>"
                f"<td>{both}/4</td><td>{tokens:,}</td>",
                html,
            )
        with (CENTER / "lab-notes/ca35-execution.csv").open(newline="") as f:
            executions = list(csv.DictReader(f))
        self.assertEqual(len(executions), 24)
        for row in rows:
            jobs = [e for e in executions if e["slot"] == row["slot"]]
            self.assertEqual(len(jobs), 2)
            self.assertTrue(all(e["execution_verified"] == "True" for e in jobs))
            self.assertEqual({e["arm"] for e in jobs}, {row["arm"]})
