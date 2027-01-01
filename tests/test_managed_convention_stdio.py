"""Exercise managed APD routing through the installed CLI and stdio MCP."""

import asyncio
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sysconfig
import tempfile
import unittest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from autocarp.apd_conventions import MANAGED_APD, PACED_APD


REFERENCE = Path(__file__).resolve().parents[1] / "evaluation/ca32/references/fast"


class ManagedConventionStdioTests(unittest.TestCase):
    def test_explicit_convention_parity_and_preservation(self):
        scripts = sysconfig.get_path("scripts")
        cli = shutil.which("autocarp", path=scripts)
        server = shutil.which("autocarp-mcp", path=scripts)
        self.assertIsNotNone(cli)
        self.assertIsNotNone(server)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp).resolve()
            raw = shutil.copytree(REFERENCE, work / "raw")
            header = raw / "cell_header.txt"

            def inventory():
                return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in raw.iterdir()}

            before = inventory()
            asyncio.run(self.exercise(cli, server, env, work, header))
            self.assertEqual(before, inventory())
            self.assertEqual({p.name for p in work.iterdir()}, {"raw"})

    async def exercise(self, cli, server, env, work, header):
        params = StdioServerParameters(command=server, cwd=work, env=env)
        async with stdio_client(params) as (rx, tx):
            async with ClientSession(rx, tx) as session:
                await session.initialize()
                for operation in ("cell-metrics", "cell-summary"):
                    default = None
                    cases = [
                        ("default", {}, None),
                        ("compatible", {"required_measurement_convention": MANAGED_APD}, None),
                        ("incompatible", {"required_measurement_convention": PACED_APD}, "unavailable"),
                        ("unknown", {"required_measurement_convention": "other-v9"}, "unavailable"),
                        ("null", {"required_measurement_convention": None}, "nonempty convention ID"),
                    ]
                    if operation == "cell-metrics":
                        cases.append(("calcium", {
                            "quantity": "Cai", "required_measurement_convention": MANAGED_APD,
                        }, "requires quantity Vm"))
                    for label, explicit, error in cases:
                        with self.subTest(operation=operation, case=label):
                            options = {"bcl_ms": 400, **explicit}
                            if error and operation == "cell-summary":
                                options["output"] = str(work / "invalid.json")
                            process = subprocess.run(
                                [cli, "science", operation, str(header), "--options",
                                 json.dumps(options), "--json"],
                                env=env, cwd=work, capture_output=True, timeout=15, check=False,
                            )
                            cli_data = json.loads(process.stdout)
                            mcp = await session.call_tool("analyze_output", {"params": {
                                "operation": operation, "path": str(header), "options": options,
                            }})
                            self.assertFalse(mcp.isError)
                            data = mcp.structuredContent
                            if error:
                                self.assertEqual(process.returncode, 1)
                                self.assertIs(data["ok"], False)
                                self.assertEqual(cli_data["error"], data["error"])
                                self.assertIn(error, data["error"]["message"])
                                if error == "unavailable":
                                    self.assertIn(MANAGED_APD, data["error"]["message"])
                                self.assertNotIn("beats", data)
                                self.assertNotIn("last_apd90_ms", data)
                            else:
                                self.assertEqual(process.returncode, 0)
                                self.assertIs(data["ok"], True)
                                self.assertEqual(cli_data, {k: v for k, v in data.items() if k != "ok"})
                                self.assertEqual(cli_data["measurement_convention"]["id"], MANAGED_APD)
                                value = (cli_data["last_beat"]["apd90_ms"] if operation == "cell-metrics"
                                         else cli_data["last_apd90_ms"])
                                self.assertAlmostEqual(value, 252.611, places=3)
                                if label == "default":
                                    default = cli_data
                                else:
                                    self.assertEqual(default, cli_data)


if __name__ == "__main__":
    unittest.main()
