import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from pypdf import PdfWriter

from autocarp import cli, mcp_server
from autocarp.submission import check_artifacts, route_study


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.args = dict(
            workspace=str(self.root),
            answer="values.json",
            fields=["peak"],
            figures=["curve.png"],
            report="paper.pdf",
        )

    def test_routes_without_processes(self):
        with patch("subprocess.Popen", side_effect=AssertionError):
            self.assertEqual(route_study("cell-pacing")["route"], "complete_study")
            self.assertEqual(
                route_study("cell-pacing", workflow=True)["route"], "complete_workflow"
            )
            self.assertEqual(route_study(recording=True)["route"], "analyze_recording")
            self.assertEqual(route_study("unlisted")["route"], "native")
            self.assertIn("run.py", route_study("unlisted")["guidance"])
            self.assertEqual(
                route_study("cell-pacing", {"duration_ms": -1})["route"], "review"
            )
            self.assertNotIn(
                "parameters", route_study("cell-pacing", {"model": "unknown"})
            )
            self.assertFalse(
                mcp_server.route_study("cell-pacing", recording=True)["ok"]
            )

    def test_missing_files_all_reported_and_nothing_written(self):
        result = mcp_server.check_artifacts(**self.args)
        self.assertFalse(result["ok"])
        self.assertEqual(
            [a["kind"] for a in result["artifacts"]], ["answer", "figure", "report"]
        )
        self.assertTrue(all(a["action"] for a in result["artifacts"]))
        self.assertFalse(list(self.root.iterdir()))

    def test_valid_structures_and_missing_key(self):
        (self.root / "values.json").write_text('{"peak":0}')
        Image.new("RGB", (10, 10)).save(self.root / "curve.png")
        pdf = PdfWriter()
        pdf.add_blank_page(width=70, height=90)
        pdf.write(self.root / "paper.pdf")
        self.assertTrue(check_artifacts(**self.args)["ok"])
        self.args["fields"] = ["missing"]
        result = check_artifacts(**self.args)
        self.assertFalse(result["ok"])
        self.assertIn("missing", result["artifacts"][0]["reason"])

    def test_corrupt_files_and_nonfinite_answers(self):
        for name in ("paper.pdf", "curve.png", "values.json"):
            (self.root / name).write_text('{"peak":1e999}')
        self.assertFalse(
            any(a["ok"] for a in check_artifacts(**self.args)["artifacts"])
        )

    def test_alias_escape_and_duplicate_keys(self):
        (self.root / "a.json").write_text('{"v":1,"v":2}')
        (self.root / "link").symlink_to(self.root / "a.json")
        for name in ("a.json", "link", "../outside.json", "/etc/hosts"):
            self.assertFalse(check_artifacts(self.root, answer=name)["ok"])

    def test_cli_exit_and_parity(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(
                cli.main(
                    ["check-artifacts", str(self.root), "--answer", "absent.json"]
                ),
                1,
            )
        self.assertEqual(
            json.loads(out.getvalue()),
            mcp_server.check_artifacts(str(self.root), answer="absent.json"),
        )
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.main(["route", "niederer"]), 0)
        self.assertEqual(json.loads(out.getvalue()), mcp_server.route_study("niederer"))

    def test_exact_answer_bytes_and_optional_schema(self):
        from hashlib import sha256

        schema = {
            "type": "object",
            "required": ["apd_ms"],
            "properties": {"apd_ms": {"$ref": "#/$defs/duration"}},
            "$defs": {"duration": {"type": "number"}},
            "additionalProperties": False,
        }
        p = self.root / "answer.json"
        kwargs = dict(workspace=str(self.root), answer=p.name, answer_schema=schema)
        self.assertIn("Missing required answer file: answer.json",
                      check_artifacts(**kwargs)["artifacts"][0]["reason"])
        for raw in (b'{"apd_ms":', b'{"apd_ms":"251"}'):
            p.write_bytes(raw)
            self.assertFalse(check_artifacts(**kwargs)["ok"])
        raw = b'{"apd_ms": 251}\n'
        p.write_bytes(raw)
        result = check_artifacts(**kwargs)
        self.assertTrue(result["ok"])
        self.assertEqual(result["artifacts"][0]["sha256"], sha256(raw).hexdigest())
        self.assertEqual(result["artifacts"][0]["bytes"], len(raw))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.main(["check-artifacts", str(self.root), "--answer",
                                       p.name, "--answer-schema", json.dumps(schema)]), 0)
        self.assertEqual(json.loads(out.getvalue()), mcp_server.check_artifacts(**kwargs))
        external = kwargs | {"answer_schema": {"$ref": "https://example.invalid/schema"}}
        self.assertIn("self-contained", check_artifacts(**external)["artifacts"][0]["reason"])
