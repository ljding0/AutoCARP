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
        self.assertEqual(index.count("<tfoot>"), 2)
        self.assertIn("Both hosts · 8 of 8", index)
        self.assertEqual(index.count('<th scope="row">Mistral'), 2)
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

    def test_ana_validation_against_original_beats(self):
        from collections import defaultdict
        import hashlib
        from evaluation.ca26 import oracle

        data = json.loads((STAGE / "slot-002.json").read_bytes())
        source = oracle.PUBLIC / "phase" / "beats.csv"
        self.assertEqual(
            hashlib.sha256(source.read_bytes()).hexdigest(), data["input_sha256"]
        )
        groups = defaultdict(list)
        with source.open(newline="") as f:
            for row in csv.DictReader(f):
                key = row["preparation"] + row["site"], row["beat"]
                groups[key].append(
                    (
                        float(row["time_ms"]) - float(row["stimulus_ms"]),
                        float(row["Vm_mV"]),
                    )
                )
        values = {
            (k, b): t
            for k, beats in data["durations_ms"].items()
            for b, t in beats.items()
        }
        self.assertEqual(set(groups), set(values))
        self.assertEqual(len(values), 72)
        self.assertEqual(
            {k for k, v in values.items() if v is None}, {("CL", "2"), ("DR", "5")}
        )
        for key, samples in groups.items():
            expected = oracle.duration(samples)
            if expected is None:
                self.assertIsNone(values[key])
            else:
                self.assertAlmostEqual(values[key], expected, delta=1e-9)

    def test_dashboard_displays_both_hosts_and_all_eight_attempts(self):
        page = (STAGE.parents[1] / "index.html").read_text(encoding="utf-8")
        rows = REPORT["load"](REPORT["SOURCE"])
        self.assertEqual(page, REPORT["dashboard"](page, rows))
        table = page.split("<!-- pilot table -->")[1].split("<!-- /pilot table -->")[0]
        self.assertEqual(table.count('scope="row"'), 4)
        for r in rows.values():
            self.assertIn(f"{float(r['seconds']):.2f} s", table)
