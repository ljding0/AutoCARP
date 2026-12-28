import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from autocarp import cli, mcp_server
from autocarp.completion import complete_study
from autocarp.protocol_guard import inspect_state, require_explicit
from autocarp.science import ScienceError
from autocarp.submission import check_artifacts, route_study
from autocarp.workflows import _create


class ProtocolGuardTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        deny = patch(
            "subprocess.Popen", side_effect=AssertionError("unexpected process")
        )
        deny.start()
        self.addCleanup(deny.stop)

    def test_require_explicit_before_defaults(self):
        for supplied, required in [
            ({}, {"duration_ms": 2000}),
            ({"dx_um": 300}, {"dx_um": 200}),
            ({"converge": 0}, {"converge": False}),
            ({"duration_ms": 10}, {"amplitude": 1}),
        ]:
            with self.assertRaisesRegex(ScienceError, "protocol mismatch"):
                complete_study(
                    str(self.root),
                    "cell-pacing",
                    supplied,
                    required_parameters=required,
                )
        self.assertEqual(list(self.root.iterdir()), [])
        require_explicit({"dx_um": 200.0}, {"dx_um": 200})

    def test_optional_exploratory_defaults_and_unsupported(self):
        self.assertIn("dx_um", route_study("niederer")["defaulted"])
        self.assertNotIn("dx_um", route_study("niederer", {"dx_um": 400})["defaulted"])
        self.assertEqual(
            route_study(
                "cell-pacing",
                {"pulse_width": 2},
                required_parameters={"pulse_width": 2},
            )["route"],
            "review",
        )

    def test_workflow_checks_every_component_before_writing(self):
        plan = dict(
            schema_version=1,
            title="Paired studies",
            components=[
                dict(id="one", study_id="niederer"),
                dict(
                    id="two",
                    study_id="niederer",
                    parameters={},
                    required_parameters={"dt_us": 20},
                ),
            ],
        )
        with self.assertRaisesRegex(ScienceError, "Missing"):
            _create(self.root, plan)
        self.assertEqual(list(self.root.iterdir()), [])
        plan["components"][1]["parameters"] = {"dt_us": 20}
        self.assertEqual(len(_create(self.root, plan, dry_run=True)["components"]), 2)

    def test_resume_carries_constraints(self):
        req = {"dt_us": 25}
        with patch(
            "autocarp.completion._complete_study",
            return_value={
                "state": "running",
                "next_action": {"tool": "complete_study", "arguments": {}},
            },
        ):
            result = complete_study(self.root, "niederer", req, required_parameters=req)
        self.assertEqual(result["next_action"]["arguments"]["required_parameters"], req)
        self.assertEqual(result["protocol"]["configured"]["dt_us"], 25)

    def test_state_identity_is_not_an_execution(self):
        state = self.root / "source.sv"
        state.write_text("SourceModel\n-82 # Vm\n")
        self.assertTrue(inspect_state(state, "SourceModel")["model_matches"])
        result = mcp_server.inspect_state(str(state), "OtherModel")
        self.assertFalse(result["model_matches"])
        self.assertEqual(result["observed_model"], "SourceModel")
        self.assertEqual(
            route_study("organ-pacing", {"initial_state": str(state)})["route"],
            "blocked",
        )
        self.assertEqual(list(self.root.iterdir()), [state])
        for bad in [
            "MissingFields\n",
            "-82 # Vm\n",
            "A\nB\n-82 # Vm\n",
            "A\n1 # Vm\n2 # Vm\n",
        ]:
            state.write_text(bad)
            self.assertFalse(mcp_server.inspect_state(str(state), "A")["ok"])

    def test_failed_and_replay_records_block_no_run_claim(self):
        (self.root / "values.json").write_text('{"value":0}')
        opts = dict(workspace=str(self.root), answer="values.json", no_execution=True)
        self.assertEqual(check_artifacts(**opts)["execution"]["records"], [])
        for folder, status in [("original", "failed"), ("replay", "succeeded")]:
            p = self.root / folder / "component"
            p.mkdir(parents=True)
            (p / "study.json").write_text(
                json.dumps(dict(execution_status=status, study_id="cell-pacing"))
            )
        result = mcp_server.check_artifacts(**opts)
        self.assertFalse(result["ok"])
        self.assertEqual(
            [r["status"] for r in result["execution"]["records"]],
            ["failed", "succeeded"],
        )
        self.assertTrue(check_artifacts(self.root, answer="values.json")["ok"])

    def test_adapters_preserve_requirements(self):
        required = {"bcl_ms": 650}
        self.assertFalse(
            mcp_server.complete_study(
                str(self.root), "cell-pacing", required_parameters=required
            )["ok"]
        )
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(
                cli.main(
                    [
                        "complete",
                        str(self.root),
                        "--study-id",
                        "cell-pacing",
                        "--required-parameters",
                        json.dumps(required),
                        "--json",
                    ]
                ),
                1,
            )
        self.assertIn("Missing", out.getvalue())
        self.assertEqual(list(self.root.iterdir()), [])
