"""Offline selected-probe regressions on generated IGB fields."""
import asyncio
import contextlib
import csv
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest

from PIL import Image

from autocarp.cli import main
from autocarp.mcp_server import mcp
from autocarp.probes import probe_recording
from autocarp.science import ScienceError, activation_times


class ProbeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "vm.igb"
        self.out = self.root / "new"
        header = b"x:3 y:1 z:1 t:3 type:double systeme:big_endian org_t:7 inc_t:0.5 unites_t:ms unites:mV"
        self.original = header.ljust(1024) + struct.pack(">9d", -3, 5, -5, 1, 5, -3, 3, 5, 1)
        self.source.write_bytes(self.original)
        self.xyz = [[0, 0, 0], [300, 400, 0]]

    def test_cli_clock_interpolation_and_exports(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(main(["probe-recording", str(self.source), str(self.out), "--nodes", "0", "2",
                                   "--threshold-mv", "-1", "--xyz", "0", "0", "0", "--xyz", "300", "400", "0",
                                   "--coordinate-unit", "um"]), 0)
        result = json.loads(buf.getvalue())
        self.assertEqual(result, json.loads((self.out / "probes.json").read_text()))
        self.assertEqual(result["activation_ms"], [7.25, 7.75])
        self.assertEqual(result["activation_ms"], activation_times(self.source, -1)["activation_ms"][::2])
        self.assertEqual(result["segments"][0]["speed_m_per_s"], 1)
        with (self.out / "traces.csv").open() as stream:
            self.assertEqual(list(csv.reader(stream)), [["time_ms", "node_0_mV", "node_2_mV"],
                             ["7.0", "-3.0", "-5.0"], ["7.5", "1.0", "-3.0"], ["8.0", "3.0", "1.0"]])
        with Image.open(self.out / "traces.png") as image:
            image.verify()
        self.assertEqual(self.original, self.source.read_bytes())

    def test_mcp_mesh_and_missing_capture(self):
        mesh = self.root / "mesh.pts"
        mesh.write_text("3\n0 0 0\n1 0 0\n0 0 2\n")
        args = dict(recording_path=str(self.source), output_dir=str(self.out), nodes=[0, 2],
                    points_path=str(mesh), coordinate_unit="mm", threshold_mv=2)
        _, failed = asyncio.run(mcp.call_tool("probe_recording", args))
        self.assertFalse(failed["ok"])
        self.assertIn("node 2", failed["error"]["message"])
        self.assertFalse(self.out.exists())
        args["threshold_mv"] = 1
        _, result = asyncio.run(mcp.call_tool("probe_recording", args))
        self.assertTrue(result["ok"])
        self.assertEqual(result["activation_ms"], [7.5, 8])
        self.assertEqual(result["segments"][0]["speed_m_per_s"], 4)

    def test_traces_only_no_inferred_activation_or_overwrite(self):
        result = probe_recording(self.source, self.out, [1])
        self.assertNotIn("activation_ms", result)
        with self.assertRaises(ScienceError):
            probe_recording(self.source, self.out, [0])
        with self.assertRaises(ScienceError):
            probe_recording(self.source, self.source, [0])
        (self.root / ".autocarp-seal.json").touch()
        with self.assertRaisesRegex(ScienceError, "Sealed"):
            probe_recording(self.source, self.root / "other", [0])
        self.assertEqual(self.original, self.source.read_bytes())

    def test_invalid_probes(self):
        for args in [([1], 0), ([0, 0], 0), ([3], 0), ([0], float("nan")),
                     ([0, 2], 0, self.xyz), ([0, 2], 0, self.xyz, "unknown"),
                     ([0, 2], 0, [[0, 0, 0]] * 2, "mm"), ([2, 0], 0, self.xyz, "mm"),
                     ([0, 2], 0, [[1, 2]], "mm"), ([0, 2], None, self.xyz, "mm")]:
            with self.subTest(args=args), self.assertRaises(ScienceError):
                probe_recording(self.source, self.out, *args)
        self.assertFalse(self.out.exists())

    def test_conflicting_units_and_scaling(self):
        for field in (b"unites:V ", b"unites_t:s ", b"zero:2 ", b"facteur:2 "):
            self.source.write_bytes((field + self.original[:1024])[:1024] + self.original[1024:])
            with self.assertRaises(ScienceError):
                probe_recording(self.source, self.out, [0])

    def test_ambiguous_input(self):
        for old, new in [(b"mV", b"uV"), (b"ms", b"us")]:
            self.source.write_bytes(self.original.replace(old, new))
            with self.assertRaises(ScienceError):
                probe_recording(self.source, self.out, [0])
