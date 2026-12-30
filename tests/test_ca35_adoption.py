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
