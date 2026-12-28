"""Public checkpoint and exploratory protocol routing, without simulator calls."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from autocarp import mcp_server
from autocarp.science import ScienceError
from autocarp.study_contract import resolve_parameters
from autocarp.submission import check_artifacts, route_study


class NativeRoutingTests(unittest.TestCase):
    def test_native_is_advice_only(self):
        with patch("subprocess.Popen", side_effect=AssertionError):
            for study, params in [
                ("checkpoint", {"checkpoint_interval_ms": 50}),
                ("cell-pacing", {"model": "LuoRudy91"}),
                ("conduction-velocity", {"model": "custom"}),
            ]:
                result = route_study(study, params, workflow=True)
                self.assertEqual(result["route"], "native")
                self.assertNotIn("parameters", result)
                self.assertNotIn("list_studies", result["guidance"])
                self.assertIn("authorized", result["guidance"])
                self.assertEqual(mcp_server.route_study(study, params, workflow=True), result)
                with self.assertRaises(ScienceError):
                    resolve_parameters(study, params)

    def test_malformed_or_omitted_settings_do_not_suggest_execution(self):
        for params in [{"model": ""}, {"model": False}, {"model": "custom", "duration_ms": -1},
                       {"pulse_length_ms": 1}]:
            result = route_study("cell-pacing", params)
            self.assertEqual(result["route"], "review")
            self.assertIn("duration_ms", result["accepted_parameters"])
        with self.assertRaises(ScienceError):
            route_study("checkpoint", {}, required_parameters={"rate": 3})
        for model in ["DrouhardRoberge", "tenTusscherPanfilov"]:
            self.assertEqual(route_study("cell-pacing", {"model": model})["route"], "complete_study")

    def test_single_check_for_plot_and_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            Image.new("RGB", (30, 20)).save(root / "sweep.png")
            table = root / "sweep.csv"
            table.write_text('frequency_hz,"gain, normalized"\n2,0.5\n1,1\n')
            names = ["sweep.png", table.name]
            result = check_artifacts(root, figures=names)
            self.assertEqual(result, mcp_server.check_artifacts(str(root), figures=names))
            self.assertTrue(result["ok"])
            self.assertEqual(result["artifacts"][1]["rows"], 2)
            self.assertFalse(check_artifacts(root, figures=names + ["missing.png"])["ok"])
            (root / "alias.csv").symlink_to(table)
            self.assertFalse(check_artifacts(root, figures=["alias.csv"])["ok"])
            for bad in ["", "1,2\n3,4", "a,b\n", "a,a\n0,2", "a,b\n1", "a,b\n0,NaN",
                        "a,b\n1,inf", 'a,b\n1,"2', "a,b\n,0"]:
                table.write_text(bad)
                checked = check_artifacts(root, figures=names)
                self.assertFalse(checked["ok"], bad)
                self.assertEqual(checked["artifacts"][1]["kind"], "series")
                self.assertEqual(table.read_text(), bad)
