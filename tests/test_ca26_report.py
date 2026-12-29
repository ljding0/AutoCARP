"""Keep public CA-26 comparisons tied to approved slots, usage and evidence."""

import csv
import json
import tempfile
import unittest
from pathlib import Path
from runpy import run_path

STAGE = Path(__file__).resolve().parents[1] / "control_center/stages/ca-26"
REPORT = run_path(str(STAGE / "results.py"))
DEMO = run_path(str(STAGE / "build.py"))


class MeasurementPageTests(unittest.TestCase):
    def test_every_displayed_duration(self):
        js = (STAGE / "traces.js").read_text(encoding="utf-8")
        traces = json.loads(
            js.removeprefix("const recordingDemo = ").strip().removesuffix(";")
        )
        self.assertEqual(traces["input"], DEMO["PIN"])
        self.assertEqual(traces["options"], DEMO["OPTIONS"])
        for prep in "ABCDEF":
            for cycle in (400, 600):
                rec = traces["traces"][f"{prep}-{cycle}"]
                for mode in ("first", "sustained"):
                    with self.subTest(prep=prep, cycle=cycle, mode=mode):
                        DEMO["verify_record"](rec[mode], rec["points"], mode)

    def test_report_reflects_the_entire_csv(self):
        index = (STAGE / "index.html").read_text(encoding="utf-8")
        rows = REPORT["load"](REPORT["SOURCE"])
        self.assertEqual(index, REPORT["render"](index, rows))
        self.assertEqual(index.count('class="pair"'), 2)
        self.assertEqual(
            index.count("Used in answer"),
            sum(r["substantive_use"] == "True" for r in rows.values()),
        )
        for slot in rows:
            self.assertEqual(index.count(f'<th scope="row">{slot:03}</th>'), 1)
        mac = {k: v for k, v in rows.items() if k >= 4}
        reduced = REPORT["render"](index, mac)
        self.assertIn("Mac only · 4 of 8", reduced)
        self.assertNotIn('<th scope="row">Mistral', reduced)

    def test_reject_changed_labels_duplicates_and_imputed_usage(self):
        with REPORT["SOURCE"].open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))

        def load(data):
            with tempfile.TemporaryDirectory() as temp:
                file = Path(temp) / "test.csv"
                with file.open("w", newline="", encoding="utf-8") as out:
                    writer = csv.DictWriter(out, fieldnames=list(data[0]))
                    writer.writeheader()
                    writer.writerows(data)
                REPORT["load"](file)

        with self.assertRaises(ValueError):
            load(rows[:-1])
        with self.assertRaises(ValueError):
            load([rows[0], *rows])
        for changes in [
            dict(arm="unexpected"),
            dict(accepted="True", finished="False"),
            dict(substantive_use="True", linked_calls="0"),
            dict(usage_complete="False", total_tokens="0"),
            dict(decision="unknown"),
            dict(seconds="NaN"),
        ]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                load([{**rows[0], **changes}, *rows[1:]])
