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
import ca38_render as dashboard
import ca38_reconcile as reconciliation


def fixture(*, profile_major=False):
    design, attempts = [], []
    minor_count = 12 if profile_major else 3
    for major in range(36 // minor_count):
        for minor in range(minor_count):
            profile, task = (major, minor) if profile_major else (minor, major)
            index = major * minor_count + minor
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


def write_fixture(directory, design, attempts):
    paths = []
    for name, header, rows in (
        ("design", reporting.DESIGN, design),
        ("attempts", reporting.ATTEMPTS, attempts),
    ):
        path = directory / f"{name}.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, header)
            writer.writeheader()
            writer.writerows(rows)
        paths.append(path)
    return paths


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

    def test_prospective_targets_use_fixed_denominators_and_bounds(self):
        for slot in (0, 12, 24):
            self.attempts[slot].update(grade="fail", outcome="answer_mismatch")
        rows = dashboard.target_rows(self.analyze()["summary"])
        self.assertEqual([row[3] for row in rows],
                         ["Below target", "Met", "Below target", "Met", "Met"])
        self.assertEqual(rows[3][2], "+10.00 pp")
        unobserve(self.attempts[0])
        rows = dashboard.target_rows(self.analyze()["summary"])
        self.assertEqual([row[3] for row in rows],
                         ["Below target", "Unresolved", "Below target", "Unresolved", "Met"])
        self.assertEqual(rows[3][2], "+6.67 to +10.00 pp")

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
            ("invalid route", lambda d, a: a[0].update(first_sim_route="bash_/private/shim")),
        )
        for label, mutate in cases:
            with self.subTest(label=label):
                design, attempts = fixture()
                mutate(design, attempts)
                with self.assertRaises(ValueError):
                    reporting.validate_attempts(attempts, reporting.validate_design(design))

    def test_route_does_not_impute_helper_attribution(self):
        self.attempts[0].update(first_sim_route="bash_mesher", helper_attribution="")
        self.attempts[1].update(first_sim_route="mcp_workflow_run", helper_attribution="", mcp_calls_started="1")
        suite = self.analyze()["summary"]["suite"]
        self.assertEqual(suite["arms"][reporting.NATIVE]["first_routes"]["bash_mesher"], 1)
        self.assertEqual(suite["arms"][reporting.INSTALLED]["first_routes"]["mcp_workflow_run"], 1)
        self.assertEqual(suite["arms"][reporting.INSTALLED]["helper_attributions"]["unknown"], 1)

    def test_command_line_round_trip_and_incorrect_header(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = write_fixture(Path(directory), self.design, self.attempts)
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

    def test_dashboard_requires_audit_scope_or_explicit_fixture_mode(self):
        for row in self.attempts[1:]:
            unobserve(row)
        self.attempts[1]["elapsed_s"] = "300"
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            paths = write_fixture(folder, self.design, self.attempts)
            command = [sys.executable, "-B", dashboard.__file__, *map(str, paths)]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            preview = subprocess.check_output([*command, "--synthetic"], text=True)
            self.assertIn("Synthetic preview.", preview)
            self.assertIn("1 of 72 assigned attempts", preview)
            self.assertIn("P35", preview)
            self.assertIn("Unresolved", preview)
            self.assertIn("Joint passes", preview)

            audit = folder / "audit.json"
            manifest = dict(audit_sha256="c" * 64, design_sha256=reconciliation.hash_bytes(paths[0].read_bytes()),
                            attempts_sha256=reconciliation.hash_bytes(paths[1].read_bytes()), audited_slots=[0])
            command += ["--audit-manifest", str(audit)]
            audit.write_text(json.dumps(manifest), encoding="utf-8")
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("outside the audited slot scope", result.stderr)
            self.assertEqual(result.stdout, "")
            manifest["audited_slots"].append(1)
            audit.write_text(json.dumps(manifest), encoding="utf-8")
            reviewed = subprocess.check_output(command, text=True)
            self.assertIn("Reviewed slot scope 2/72", reviewed)
            self.assertNotIn("Synthetic preview", reviewed)
            with paths[1].open("a", encoding="utf-8") as handle:
                handle.write("\n")
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("digest does not match", result.stderr)
            self.assertEqual(result.stdout, "")


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.set_fixture()

    def set_fixture(self, *, profile_major=False):
        self.design, self.observed = fixture(profile_major=profile_major)
        self.assignments = reporting.validate_design(self.design)
        self.host_slots = {
            host: {slot for slot, (pair, _) in self.assignments.items() if pair["host"] == host}
            for host in ("ana", "mac")
        }

    def export(self, host, name=None, *, unknown=(), scope=None, change=None):
        folder = self.directory / (name or host)
        folder.mkdir()
        rows = [row.copy() for row in self.observed]
        for slot, row in enumerate(rows):
            if slot not in self.host_slots[host] or slot in unknown:
                unobserve(row)
        if change:
            change(rows)
        paths = write_fixture(folder, self.design, rows)
        manifest = {
            "host": host, "audit_sha256": ("a" if host == "ana" else "b") * 64,
            "design_sha256": reconciliation.hash_bytes(paths[0].read_bytes()),
            "attempts_sha256": reconciliation.hash_bytes(paths[1].read_bytes()),
            "audited_slots": sorted(self.host_slots[host] - set(unknown) if scope is None else scope),
        }
        (folder / reconciliation.AUDIT_NAME).write_bytes(reconciliation.canonical_json(manifest))
        return folder, rows, manifest

    def render_bundle(self, paths, *options):
        command = [sys.executable, "-B", dashboard.__file__, str(paths/"design.csv"),
                   str(paths/"attempts.csv"), "--audit-manifest", str(paths/reconciliation.AUDIT_NAME), *options]
        return subprocess.check_output(command, text=True)

    def test_both_host_exports_reconcile_in_either_order_and_render(self):
        mac, _, _ = self.export("mac")
        ana, _, _ = self.export("ana")
        self.assertEqual([len(self.host_slots[h]) for h in ("mac", "ana")], [48, 24])
        bundle = reconciliation.reconcile([mac, ana])
        self.assertEqual(bundle, reconciliation.reconcile([ana, mac]))
        self.assertEqual(bundle[0], (mac/"design.csv").read_bytes())
        rows = reporting.parse_csv(bundle[1], reporting.ATTEMPTS, "combined")
        self.assertEqual(rows, self.observed)
        self.assertEqual(bundle[2]["audited_slots"], list(range(72)))
        output = self.directory/"combined"
        reconciliation.write_bundle(output, *bundle)
        page = self.render_bundle(output)
        self.assertIn("Reviewed slot scope 72/72", page)
        self.assertIn("72 of 72 assigned attempts", page)
        self.assertIn("P35", page)
        self.assertIn("Prospective release evidence targets", page)
        markdown = self.render_bundle(output, "--format", "markdown")
        self.assertTrue(markdown.startswith("# CA-38 results\n"))
        self.assertIn("| Overall | All pairs | 36/36 | -3.25 | -3.25 | 36/36 | -20.00 | -20.00 |", markdown)
        self.assertIn("| T12 | 3 | 3/3 | 3/3 | 3 |", markdown)
        self.assertIn("| T12 | All pairs | 3/3 | -3.25 |", markdown)
        self.assertIn("| Net wins across all pairs | At least 4 | 0 | Below target |", markdown)

    def test_mac_only_preserves_denominator_and_unknown_slots(self):
        def incomplete_usage(rows):
            rows[2].update(usage_coverage="partial")
            rows[2].update(dict.fromkeys(reporting.USAGE_FIELDS, ""))
        mac, placeholders, _ = self.export("mac", change=incomplete_usage)
        bundle = reconciliation.reconcile([mac])
        rows = reporting.parse_csv(bundle[1], reporting.ATTEMPTS, "Mac only")
        self.assertEqual(rows, placeholders)
        attempts = reporting.validate_attempts(rows, self.assignments)
        summary = reporting.report(self.design, attempts)["summary"]["suite"]
        self.assertEqual(summary["assigned_attempts"], 72)
        self.assertEqual(summary["assigned_pairs"], 36)
        self.assertEqual(summary["pair_counts"]["unresolved"], 12)
        self.assertEqual(summary["net_win_bounds"], [-12, 12])
        output = self.directory/"mac-only"
        command = [sys.executable, "-B", reconciliation.__file__, "--export", str(mac),
                   "--output-dir", str(output)]
        subprocess.run(command, check=True, capture_output=True, text=True)
        page = self.render_bundle(output)
        self.assertIn("Reconciled host audits (mac)", page)
        self.assertIn("Reviewed slot scope 48/72", page)
        self.assertIn("48 of 72 assigned attempts", page)
        self.assertIn("CA-38 partial paired benchmark", page)
        self.assertNotIn("Prospective release evidence targets", page)
        markdown = self.render_bundle(output, "--format", "markdown")
        self.assertTrue(markdown.startswith("# CA-38 partial results\n"))
        self.assertIn("ana 0/24, mac 48/48", markdown)
        self.assertIn("| Overall | 36 | 24/24 | 24/24 | 24 | 0 | 0 | 0 | 12 | -12 to 12 | -33.33 to +33.33 |", markdown)
        self.assertIn("| Overall | All pairs | 24/36 | -3.25 | -3.25 | 23/36 | -20.00 | -20.00 |", markdown)
        self.assertIn("| Overall | Joint passes | 24/24 | -3.25 | -3.25 | 23/24 | -20.00 | -20.00 |", markdown)
        self.assertIn("| fixture-model-0 | All pairs | 0/12 | — | — | 0/12 | — | — |", markdown)
        self.assertIn("| Tier 2 | All pairs |", markdown)
        self.assertIn("| Tier 3 | All pairs |", markdown)
        self.assertNotIn("Prospective release evidence targets", markdown)

    def test_unfinished_host_rows_are_preserved(self):
        mac, _, _ = self.export("mac")
        unknown = self.host_slots["ana"] - {0, 1}
        ana, _, _ = self.export("ana", unknown=unknown)
        _, raw, audit = reconciliation.reconcile([ana, mac])
        rows = reporting.parse_csv(raw, reporting.ATTEMPTS, "combined")
        self.assertEqual(len(rows), 72)
        self.assertEqual({int(row["slot"]) for row in rows if row["evidence_state"] == "unobserved"}, unknown)
        self.assertEqual(len(audit["audited_slots"]), 50)

    def test_admitted_unscored_slot_stays_distinct_from_untouched_slots(self):
        self.set_fixture(profile_major=True)
        self.assertEqual(self.host_slots["ana"], set(range(24)))
        mac, _, _ = self.export("mac")

        def admitted_incomplete(rows):
            rows[4].update(failure_reason="supervisor_infrastructure", normal_exit="false")

        ana, _, _ = self.export(
            "ana", unknown=range(4, 24), scope=range(5), change=admitted_incomplete,
        )
        bundle = reconciliation.reconcile([mac, ana])
        data = reporting.parse_csv(bundle[1], reporting.ATTEMPTS, "combined")
        self.assertEqual(len(data), 72)
        self.assertEqual(data[4]["evidence_state"], "unobserved")
        self.assertEqual(data[4]["grade"], "")
        self.assertEqual(data[4]["outcome"], "")
        self.assertEqual(data[4]["failure_reason"], "supervisor_infrastructure")
        self.assertEqual(data[4]["normal_exit"], "false")
        for slot in range(5, 24):
            self.assertEqual(data[slot]["evidence_state"], "unobserved")
            self.assertEqual(data[slot]["failure_reason"], "")
            self.assertEqual(data[slot]["grade"], "")
        attempts = reporting.validate_attempts(data, self.assignments)
        self.assertEqual(reconciliation.observed_slots(attempts), set(range(5)) | set(range(24, 72)))
        suite = reporting.report(self.design, attempts)["summary"]["suite"]
        self.assertEqual(suite["assigned_pairs"], 36)
        self.assertEqual(suite["pair_counts"]["unresolved"], 10)
        self.assertEqual(suite["net_win_bounds"], [-10, 10])
        output = self.directory/"partial-ana"
        reconciliation.write_bundle(output, *bundle)
        markdown = self.render_bundle(output, "--format", "markdown")
        self.assertIn("Reviewed slot scope 53/72", markdown)
        self.assertIn("52/72 assigned attempts have observed grades", markdown)
        self.assertIn("ana 4/24, mac 48/48", markdown)
        self.assertNotIn("Prospective release evidence targets", markdown)

    def test_terminal_audits_with_one_unknown_render_targets_and_both_runtime_segments(self):
        self.set_fixture(profile_major=True)
        mac, _, _ = self.export("mac")
        ana, _, manifest = self.export("ana", unknown={4})
        output = self.directory/"terminal"
        segments = self.directory/"runtime-segments.json"
        first, second = list(range(5)), list(range(5, 24))
        provenance = {
            "host": "ana", "plan": "1" * 64, "incident": "2" * 64,
            "interrupted_slot": 4, "interrupted_state": "no_frozen_verdict",
            "attempts_sha256": manifest["attempts_sha256"],
            "source_segments": [
                dict(slots=first, observed=first[:-1], inventory="3"*64, admission="4"*64, release="5"*64),
                dict(slots=second, observed=second, inventory="6"*64, admission="7"*64, release="8"*64),
            ],
        }
        segments.write_bytes(reconciliation.canonical_json(provenance))
        manifest.update(plan=provenance["plan"], incident_sha256=provenance["incident"],
                        runtime_segments_sha256=reconciliation.hash_bytes(segments.read_bytes()))
        (ana/reconciliation.AUDIT_NAME).write_bytes(reconciliation.canonical_json(manifest))
        reconciliation.write_bundle(output, *reconciliation.reconcile([mac, ana]))
        args = ("--ana-runtime-segments", str(segments))
        page = self.render_bundle(output, *args)
        self.assertIn("CA-38 terminal paired benchmark · One unresolved grade", page)
        self.assertIn("Reviewed slot scope 71/72", page)
        self.assertIn("Prospective release evidence targets", page)
        markdown = self.render_bundle(output, *args, "--format", "markdown")
        self.assertTrue(markdown.startswith("# CA-38 terminal results · One unresolved grade\n"))
        self.assertIn("ana 23/24, mac 48/48", markdown)
        self.assertIn("| T12 | 3 | 3/3 | 3/3 | 3 |", markdown)
        self.assertIn("| Overall | 36 | 35/35 | 36/36 | 35 | 0 | 0 | 0 | 1 | 0 to 1 | +0.00 to +2.78 |", markdown)
        self.assertIn("| Net wins across all pairs | At least 4 | 0 to 1 | Below target |", markdown)
        provenance["attempts_sha256"] = "0" * 64
        segments.write_bytes(reconciliation.canonical_json(provenance))
        with self.assertRaises(ValueError):
            dashboard.audit_status(output/reconciliation.AUDIT_NAME, (output/"design.csv").read_bytes(),
                                   (output/"attempts.csv").read_bytes(), self.assignments,
                                   reporting.validate_attempts(
                                       reporting.read_csv(output/"attempts.csv", reporting.ATTEMPTS),
                                       self.assignments), segments)

    def test_conflicting_host_exports_and_design_are_rejected(self):
        mac, _, _ = self.export("mac")
        conflicting, _, _ = self.export(
            "mac", "conflicting", change=lambda rows: rows[2].update(elapsed_s="99"))
        with self.assertRaisesRegex(ValueError, "one independent export per host"):
            reconciliation.reconcile([mac, conflicting])
        ana, _, manifest = self.export("ana")
        path = ana/"design.csv"
        changed = path.read_bytes().replace(b"fixture-model-0", b"fixture-model-x")
        path.write_bytes(changed)
        manifest["design_sha256"] = reconciliation.hash_bytes(changed)
        (ana/reconciliation.AUDIT_NAME).write_bytes(reconciliation.canonical_json(manifest))
        with self.assertRaisesRegex(ValueError, "different design CSV bytes"):
            reconciliation.reconcile([mac, ana])

    def test_evidence_outside_host_and_audit_scope_is_rejected(self):
        mac, _, _ = self.export(
            "mac", change=lambda rows: rows[0].update(elapsed_s="10"))
        with self.assertRaisesRegex(ValueError, "evidence in another host"):
            reconciliation.reconcile([mac])
        ana, _, _ = self.export("ana", scope=self.host_slots["ana"] | {2})
        with self.assertRaisesRegex(ValueError, "audit covers slots assigned to another host"):
            reconciliation.reconcile([ana])
        mac, _, _ = self.export("mac", "under_audited", scope=self.host_slots["mac"] - {2})
        with self.assertRaisesRegex(ValueError, "outside the audited slot scope"):
            reconciliation.reconcile([mac])

    def test_digest_mismatch_writes_no_bundle(self):
        mac, _, _ = self.export("mac")
        with (mac/"attempts.csv").open("ab") as handle:
            handle.write(b"\n")
        target = self.directory/"invalid"
        result = subprocess.run(
            [sys.executable, "-B", reconciliation.__file__, "--export", str(mac), "--output-dir", str(target)],
            capture_output=True, text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("audit attempt digest does not match", result.stderr)
        self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
