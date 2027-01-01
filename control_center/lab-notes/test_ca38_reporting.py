"""Exercise the public reporting contract with entirely synthetic records."""

import csv
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import ca38_reporting as reporting


def fixture():
    design, attempts = [], []
    for task in range(12):
        for profile in range(3):
            index = task * 3 + profile
            pair = dict(
                pair_id=f"P{index:02}", tier=str(2 + task % 2),
                family=f"F{1 + task // 2}_fixture", task_id=f"T{task + 1:02}",
                profile=f"fixture-model-{profile}", profile_sha256=str(profile + 1) * 64,
                host="ana" if profile == 0 else "mac",
                lane="ana_serial_0" if profile == 0 else "mac_serial_0",
                budget_seconds="300", budget_tools="120", budget_repeated_calls="8",
                stratum="supplied_data" if task in {3, 7} else "execution",
                route_tag="exact_native_fallback" if task in {0, 2} else "supported_capability",
                slot_native=str(2 * index), slot_installed=str(2 * index + 1),
                first_arm=reporting.ARMS[index % 2],
            )
            design.append(pair)
            for offset, arm in enumerate(reporting.ARMS):
                installed = arm == reporting.INSTALLED
                observed = dict.fromkeys(reporting.ATTEMPTS, "")
                observed.update(
                    slot=str(2 * index + offset), pair_id=pair["pair_id"], task_id=pair["task_id"], arm=arm,
                    order_position=str(int(arm != pair["first_arm"])), evidence_state="sealed",
                    grade="pass", outcome="accepted", normal_exit="true", sealed_before_deadline="true",
                    elapsed_s="9.25" if installed else "12.5", sealed_observed_s="8.9",
                    tools_observed="3" if installed else "4", usage_coverage="complete",
                    input_tokens="80" if installed else "100", output_tokens="20",
                    cache_read_tokens="2", cache_write_tokens="0", first_sim_route="bash_bench",
                    mcp_calls_started="0", mcp_calls_bound="0", broker_invocations="1",
                    helper_attribution="native_only", receipt_sha256="a" * 64, events_sha256="b" * 64,
                )
                attempts.append(observed)
    return design, attempts


def unobserve(row):
    for field in reporting.ATTEMPTS[5:]:
        row[field] = ""
    row.update(evidence_state="unobserved", usage_coverage="none")


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.design, self.attempts = fixture()

    def analyze(self):
        assignments = reporting.validate_design(self.design)
        attempts = reporting.validate_attempts(self.attempts, assignments)
        return reporting.report(self.design, attempts)

    def test_full_grid_and_pair_resources(self):
        report = self.analyze()
        summary = report["summary"]
        suite = summary["suite"]
        self.assertEqual(suite["pair_counts"]["both_pass"], 36)
        self.assertEqual(suite["net_win_bounds"], [0, 0])
        self.assertEqual(suite["paired_resources"]["elapsed_s"]["mean"], Decimal("-3.25"))
        self.assertEqual(suite["paired_resources"]["total_tokens"]["median"], -20)
        self.assertEqual(suite["paired_resources"]["total_tokens"]["lower"], 36)
        self.assertEqual(suite["arms"][reporting.NATIVE]["assigned"], 36)
        self.assertEqual(suite["arms"][reporting.NATIVE]["seconds_per_acceptance"], Decimal("12.5"))
        self.assertEqual({s["assigned_pairs"] for s in summary["family"].values()}, {6})
        self.assertEqual({s["assigned_pairs"] for s in summary["task_id"].values()}, {3})
        self.assertEqual({s["assigned_pairs"] for s in summary["profile"].values()}, {12})
        self.assertEqual(summary["stratum"]["execution"]["assigned_pairs"], 30)
        self.assertEqual(summary["stratum"]["supplied_data"]["assigned_pairs"], 6)
        self.assertEqual(report["leave_one_out"]["task_id"]["T01"]["assigned_pairs"], 33)
        self.assertEqual(report["leave_one_out"]["family"]["F1_fixture"]["assigned_pairs"], 30)

    def test_timeouts_are_failures_and_missing_tokens_are_not_zero(self):
        failed = self.attempts[1]
        failed.update(grade="fail", outcome="time_limit", failure_reason="timeout",
                      elapsed_s="300.125", sealed_before_deadline="false", sealed_observed_s="",
                      normal_exit="false", usage_coverage="partial")
        failed.update(dict.fromkeys(reporting.USAGE_FIELDS, ""))
        suite = self.analyze()["summary"]["suite"]
        self.assertEqual(suite["pair_counts"]["native_only"], 1)
        self.assertEqual(suite["arms"][reporting.INSTALLED]["outcomes"]["time_limit"], 1)
        self.assertEqual(suite["net_win_bounds"], [-1, -1])
        self.assertEqual(suite["paired_resources"]["elapsed_s"]["eligible"], 36)
        self.assertEqual(suite["paired_resources"]["total_tokens"]["eligible"], 35)
        self.assertEqual(suite["joint_pass_resources"]["total_tokens"]["pairs"], 35)
        self.assertEqual(suite["arms"][reporting.INSTALLED]["seconds_per_acceptance"],
                         (Decimal("300.125") + 35 * Decimal("9.25")) / 35)

    def test_unknown_grades_produce_sharp_bounds_on_assigned_pairs(self):
        # One missing native with installed pass, one missing installed with
        # native pass, one pair wholly missing. Every other pair is a joint pass.
        for slot in (0, 3, 4, 5):
            unobserve(self.attempts[slot])
        suite = self.analyze()["summary"]["suite"]
        self.assertEqual(suite["assigned_pairs"], 36)
        self.assertEqual(suite["pair_counts"]["unresolved"], 3)
        self.assertEqual(suite["net_win_bounds"], [-2, 2])
        self.assertEqual(suite["delta_pp_bounds"], [-Decimal(200) / 36, Decimal(200) / 36])
        self.assertIsNone(suite["net_wins"])
        self.assertIsNone(suite["arms"][reporting.NATIVE]["seconds_per_acceptance"])
        self.assertEqual(suite["arms"][reporting.NATIVE]["pass_bounds"], [34, 36])
        self.assertEqual(suite["paired_resources"]["elapsed_s"]["eligible"], 33)

    def test_entirely_unobserved_export_still_has_assigned_denominators(self):
        for row in self.attempts:
            unobserve(row)
        suite = self.analyze()["summary"]["suite"]
        self.assertEqual(suite["pair_counts"]["unresolved"], 36)
        self.assertEqual(suite["delta_pp_bounds"], [-100, 100])
        timing = suite["paired_resources"]["elapsed_s"]
        self.assertEqual((timing["eligible"], timing["pairs"]), (0, 36))
        self.assertIsNone(timing["mean"])
        self.assertIsNone(suite["arms"][reporting.INSTALLED]["actor_seconds_observed"])

    def test_invalid_exports_fail_closed(self):
        cases = (
            ("missing attempt", lambda d, a: a.pop()),
            ("duplicate slot", lambda d, a: a[1].update(slot="0")),
            ("wrong design join", lambda d, a: a[0].update(pair_id="P01")),
            ("wrong order", lambda d, a: a[0].update(order_position="1")),
            ("changed profile pin", lambda d, a: d[3].update(profile_sha256="0" * 64)),
            ("pass after deadline", lambda d, a: a[0].update(sealed_observed_s="301")),
            ("missing provenance", lambda d, a: a[0].update(events_sha256="")),
            ("unknown grade promoted", lambda d, a: a[0].update(evidence_state="unobserved")),
            ("partial usage given totals", lambda d, a: a[0].update(usage_coverage="partial")),
            ("unsafe label", lambda d, a: a[0].update(failure_reason="=8+2")),
        )
        for label, mutate in cases:
            with self.subTest(label=label):
                design, attempts = fixture()
                mutate(design, attempts)
                with self.assertRaises(ValueError):
                    reporting.validate_attempts(attempts, reporting.validate_design(design))

    def test_command_line_round_trip_and_incorrect_header(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for name, header, rows in (
                ("design", reporting.DESIGN, self.design),
                ("attempts", reporting.ATTEMPTS, self.attempts),
            ):
                path = Path(directory) / f"{name}.csv"
                with path.open("w", encoding="utf-8", newline="") as handle:
                    writer = csv.DictWriter(handle, header)
                    writer.writeheader()
                    writer.writerows(rows)
                paths.append(path)
            cmd = [sys.executable, "-B", reporting.__file__, *map(str, paths)]
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["summary"]["suite"]["assigned_attempts"], 72)
            self.assertEqual(len(payload["pairs"]), 36)
            paths[0].write_text("wrong_header\n", encoding="utf-8")
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("unexpected header", result.stderr)
            self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
