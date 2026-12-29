"""Synthetic irregular CSV and independent scalar fields."""
import json
from pathlib import Path
import struct
import tempfile
import unittest

from autocarp.mcp_server import analyze_output as tool, AnalyzeOutputInput
from autocarp.science import ScienceError
from autocarp.science_api import analyze_output


class BatchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.opts = dict(time="t", time_unit="s", signals={"y": "V"}, thresholds={"y": 0})
        self.out = self.root / "results.json"

    def test_interleaved_clocks(self):
        file = self.root / "signals.csv"
        file.write_text("id,run,t,y\nx,1,10,-2\nx,2,1,0\nx,1,11,2\nx,2,3,0\nx,1,14,-2\n")
        opts = dict(self.opts, group_by=["id", "run"])
        result = tool(AnalyzeOutputInput(operation="trace-batch", path=str(file), options=opts))
        first, second = result["records"]
        self.assertEqual(first["group"], {"id": "x", "run": "1"})
        self.assertEqual(first["measurements"]["y"], dict(min=-2, max=2, min_time=10,
                         max_time=11, integral=0, mean=0, rising=[10.5], falling=[12.5]))
        self.assertEqual(second["measurements"]["y"]["rising"], [])

    def test_files_and_fresh_output(self):
        files = ["a.csv", "b.csv"]
        for name in files:
            (self.root / name).write_text("t,y\n-1,0\n0,2\n3,2\n")
        opts = dict(self.opts, files=files, output=str(self.out))
        receipt = analyze_output("trace-batch", self.root, opts)
        self.assertEqual(receipt["record_count"], 2)
        records = json.loads(self.out.read_text())["records"]
        self.assertEqual(records[1]["measurements"]["y"]["mean"], 1.75)
        with self.assertRaises(ScienceError):
            analyze_output("trace-batch", self.root, opts)

    def test_bad_clock_label_and_units(self):
        file = self.root / "signals.csv"
        for data, options in [("t,y\n1,1\n1,2", {}), ("t,y\n1,0\n2,nan", {}),
                              ("t,y\n1,0\n2,1", dict(time_unit="")),
                              ("t,y,l\n1,0,\n2,1,a", dict(group_by=["l"]))]:
            file.write_text(data)
            with self.assertRaises(ScienceError):
                analyze_output("trace-batch", file, {**self.opts, **options})

    def test_independent_fields(self):
        files = ["a.igb", "b.igb"]
        for start, name in enumerate(files):
            header = f"x:2 y:1 z:1 t:2 type:float systeme:little_endian org_t:{start} inc_t:2 unites_t:ms unites:mV"
            (self.root / name).write_bytes(header.encode().ljust(1024) + struct.pack("<4f", -3, 2, 1, 2))
        opts = dict(files=files, output=str(self.out), threshold_mv=0)
        result = analyze_output("activation-batch", self.root, opts)
        self.assertNotIn("records", result)
        self.assertEqual([r["activation_ms"] for r in json.loads(self.out.read_text())["records"]],
                         [[1.5, None], [2.5, None]])
