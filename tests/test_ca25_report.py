"""Keep the offline CA-25 comparison and the public attempt ledger in sync."""

import csv
import tempfile
import unittest
from pathlib import Path
from runpy import run_path

STAGE = Path(__file__).resolve().parents[1] / "control_center/stages/ca-25"
REPORT = run_path(str(STAGE / "build.py"))


class RecordingPilotReportTests(unittest.TestCase):
    def test_public_comparison(self):
        data = REPORT["load"](REPORT["SOURCE"])
        page = (STAGE / "index.html").read_text(encoding="utf-8")
        self.assertEqual(page, REPORT["render"](page, data))
        self.assertEqual(page.count('class="bar"'), 12)
        self.assertEqual(page.count('class="chart"'), 4)
        for slot, row in data.items():
            self.assertEqual(page.count(f'data-slot="{slot:03}"'), 1)
            if row["usage_complete"] == "False":
                self.assertEqual(row["total_tokens"], "")

    def test_refuse_missing_duplicated_or_relabeled_attempt(self):
        with REPORT["SOURCE"].open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for altered in (
            rows[:-1],
            [rows[0], *rows[:-1]],
            [{**rows[0], "arm": "lightweight"}, *rows[1:]],
        ):
            with self.assertRaises(ValueError):
                self.check_rows(altered)

    def test_refuse_false_precision_and_false_passes(self):
        with REPORT["SOURCE"].open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for update in (
            {"usage_complete": "False", "total_tokens": "0"},
            {"first_usage_complete": "False", "first_input_tokens": "0"},
            {"accepted": "True", "finished": "False"},
            {"accepted": "True", "artifact_correct": "False"},
        ):
            with self.subTest(update=update), self.assertRaises(ValueError):
                self.check_rows([{**rows[0], **update}, *rows[1:]])

    def check_rows(self, rows):
        with tempfile.TemporaryDirectory() as temp:
            f = Path(temp) / "attempts.csv"
            with f.open("w", newline="", encoding="utf-8") as out:
                writer = csv.DictWriter(out, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            REPORT["load"](f)
