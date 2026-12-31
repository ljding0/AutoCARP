"""Keep the two-condition dashboard tied to complete, matched host records."""

import csv
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import unittest

CENTER = Path(__file__).resolve().parents[1] / "control_center"
REPORT = run_path(str(CENTER / "stages/ca-36/results.py"))


class GuidanceReportTests(unittest.TestCase):
    def test_partial_host_and_token_coverage(self):
        rows = []
        evidence = []
        for index, arm in enumerate(("guided", "revised", "revised", "guided"), 4):
            row = dict(
                host="mac",
                arm=arm,
                slot=f"{index:03}",
                task="pacing" if index < 6 else "contrast",
                tier="2" if index < 6 else "3",
                accepted="True" if index != 7 else "False",
                integrity="True",
                tools_bytes="4520",
                linked_calls="2",
                usage_complete="True" if index != 7 else "False",
                substantive_use="True",
                input_tokens=str(index * 1000),
                output_tokens="200",
                total_tokens=str(index * 1000 + 200) if index != 7 else "",
                decision="assisted" if arm == "guided" else "voluntary",
                outcome="accepted" if index != 7 else "time_limit",
                seconds="24",
                mcp_calls="2",
            )
            rows.append(row)
            evidence.append(
                dict(
                    **{
                        key: row[key]
                        for key in (
                            "slot",
                            "arm",
                            "linked_calls",
                            "accepted",
                            "decision",
                        )
                    },
                    first_simulation_route="pace",
                    output_used_in_answer="True",
                )
            )
        with TemporaryDirectory() as directory:
            attempts = Path(directory) / "ca36-attempts.csv"
            attribution = attempts.with_name("ca36-attribution.csv")
            for path, records in ((attempts, rows), (attribution, evidence)):
                with path.open("w", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(records[0]))
                    writer.writeheader()
                    writer.writerows(records)
            page = REPORT["render"](
                "<!-- ca36 results --><!-- /ca36 results -->", REPORT["load"](attempts)
            )
            self.assertIn("Mac only · 4 of 8 attempts", page)
            self.assertIn("the 1 of 2 model–task combinations", page)
            self.assertIn(
                "<th>Guided</th><td>1/2</td><td>2/2</td><td>1/2</td><td>4,200</td>",
                page,
            )
            self.assertIn(
                "<th>Revised</th><td>2/2</td><td>2/2</td><td>2/2</td><td>5,200</td>",
                page,
            )
            self.assertIn("Incomplete", page)
            attempts.write_text(
                "\n".join(attempts.read_text().splitlines()[:-1]) + "\n"
            )
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                REPORT["load"](attempts)
