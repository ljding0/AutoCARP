"""Offline recording-only CLI, transport and file boundaries."""
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from autocarp.recording_mcp import recording_server
from autocarp.study_contract import SEAL_NAME


class RecordingServerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "work"
        self.root.mkdir()
        self.file = self.root / "sample.csv"
        self.file.write_text("t,y\n0,-1\n2,3\n")
        self.server = recording_server(self.root)
        self.options = dict(time="t", time_unit="ms", signals={"y": "mV"})

    async def test_stdio_selection(self):
        for args in (["--recording-only"], []):
            params = StdioServerParameters(command=sys.executable, cwd=self.root,
                                           args=["-m", "autocarp.mcp_server", *args])
            async with stdio_client(params) as streams, ClientSession(*streams) as session:
                await session.initialize()
                tools = {t.name for t in (await session.list_tools()).tools}
                if not args:
                    self.assertIn("run_study", tools)
                    self.assertNotIn("measure", tools)
                    continue
                self.assertEqual(tools, {"measure"})
                data = dict(operation="trace-batch", path=str(self.file), options=self.options)
                result = await session.call_tool("measure", data)
                self.assertEqual(result.structuredContent["records"][0]["measurements"]["y"]["mean"], 1)
                data["operation"] = "run_study"
                self.assertTrue((await session.call_tool("measure", data)).isError)
                field = self.root / "field.igb"
                header = b"x:1 y:1 z:1 t:2 type:float systeme:little_endian org_t:3 inc_t:2 unites_t:ms unites:mV"
                field.write_bytes(header.ljust(1024) + struct.pack("<2f", -1, 3))
                output = self.root / "times.json"
                result = await session.call_tool("measure", dict(
                    operation="activation-batch", path=str(field),
                    options=dict(output=str(output), threshold_mv=0)))
                self.assertEqual(result.structuredContent["record_count"], 1)
                self.assertEqual(json.loads(output.read_text())["records"][0]["activation_ms"], [3.5])

    async def rejected(self, path, **opts):
        _, result = await self.server.call_tool("measure", dict(
            operation="trace-batch", path=str(path), options={**self.options, **opts}))
        self.assertFalse(result["ok"])
        self.assertTrue(0 < len(result["error"]) <= 240)

    async def test_input_boundaries(self):
        outside = self.root.parent / "other.csv"
        outside.write_bytes(self.file.read_bytes())
        link = self.root / "alias.csv"
        link.symlink_to(outside)
        for path in (link, outside, self.file.name, self.root / ".." / outside.name):
            await self.rejected(path)
        for name in ("../other.csv", "alias.csv"):
            await self.rejected(self.root, files=[name])
        self.file.write_text("t,y\n0," + "x" * 1000)
        await self.rejected(self.file)

    async def test_fresh_output_only(self):
        sealed = self.root / "sealed"
        sealed.mkdir()
        (sealed / SEAL_NAME).write_text("{}")
        alias = self.root / "alias"
        alias.symlink_to(self.root.parent)
        existing = self.root / "existing.json"
        existing.write_text("keep")
        original = self.file.read_bytes()
        for path in (self.file, existing, sealed / "x.json", self.root / SEAL_NAME,
                     self.root.parent / "x.json", alias / "x.json", "relative.json"):
            await self.rejected(self.file, output=str(path))
        self.assertEqual(existing.read_text(), "keep")
        self.assertEqual(original, self.file.read_bytes())
        self.assertFalse(list(self.root.parent.rglob("x.json")))
