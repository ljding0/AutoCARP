"""Generated scalar fields and interleaved waveforms only. No simulator."""

import asyncio
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from autocarp.measurements import measure
from autocarp.study_contract import SEAL_NAME


def field(path, frames, *, unit="uM", endian=">", kind="d", extra="", origin=4.25, step=0.125):
    order = "big_endian" if endian == ">" else "little_endian"
    scalar = "double" if kind == "d" else "float"
    header = (
        f"x:{len(frames[0])} y:1 z:1 t:{len(frames)} type:{scalar} systeme:{order} "
        f"org_t:{origin} inc_t:{step} unites_t:ms unites:{unit} {extra}"
    )
    values = [v for frame in frames for v in frame]
    path.write_bytes(header.encode().ljust(1024) + struct.pack(f"{endian}{len(values)}{kind}", *values))


def beats(path, sign=1):
    # The first group has a plateau at its peak, a transient return and a later sustained return.
    times = [-4, -2, -1, 1, 2, 3, 5, 6, 8, 10]
    waves = {
        "north": (27, [1, 3, 2, 6, 10, 10, 5, 8, 6, 3]),
        "south": (-9, [1, 3, 2, 6, 10, 9, 8, 8, 7, 6]),
        "east": (5, [1, 3, 2, 6, 7, 7, 7, 7, 3, 2]),
    }
    lines = ["site,epoch,offset,t,y"]
    for i, t in enumerate(times):
        for site, (ref, values) in waves.items():
            lines.append(f"{site},01,{ref},{ref + t},{sign * values[i]}")
    path.write_text("\n".join(lines) + "\n")


class MeasurementTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "work"
        self.root.mkdir()
        self.igb = self.root / "pulse.igb"
        field(self.igb, [[0, 2, 4, 1], [1, 3, 2, 1], [3, 4, 1, 2], [1, 5, 3, 2]])
        self.csv = self.root / "waves.csv"
        beats(self.csv)
        self.fields = dict(
            paths=[self.igb.name], unit="uM", direction="rising", levels=[1, 2], output="field.json"
        )
        self.beats = dict(
            path=self.csv.name,
            time="t",
            signal="y",
            group_by=["site", "epoch"],
            time_unit="s",
            unit="a.u.",
            reference="offset",
            baseline_window=[-4, -1],
            peak_window=[1, 3],
            direction="rising",
            onset_level=4,
            onset_start=0,
            min_amplitude=8,
            fractions=[0.5, 0.75, 1],
            recovery="sustained",
            output="report.json",
        )

    def checked(self, op, opts):
        result = measure(self.root, op, opts)
        self.assertTrue(result["ok"], result)
        self.assertNotIn("records", result)
        data = (self.root / opts["output"]).read_bytes()
        self.assertEqual(result["measurement_artifact"]["sha256"], hashlib.sha256(data).hexdigest())
        artifact = json.loads(data)
        self.assertEqual(artifact["summary"], result["summary"])
        return artifact

    def test_multilevel_and_equality(self):
        # Left endpoint equality is not a crossing. Right equality counts exactly once.
        field(self.root / "other.igb", [[-1], [3]], endian="<", kind="f", origin=-8, step=0.5)
        before = self.igb.read_bytes()
        data = self.checked("field_crossings", self.fields | {"paths": ["pulse.igb", "other.igb"]})
        first, second = data["records"]
        self.assertEqual(first["initial_median"], 1.5)
        self.assertEqual(first["crossings"][0]["times_ms"], [4.375, None, None, None])
        self.assertEqual(first["crossings"][1]["times_ms"], [4.4375, None, 4.5625, 4.5])
        self.assertEqual(second["crossings"][0]["times_ms"], [-7.75])
        self.assertEqual(second["clock"], dict(origin_ms=-8, step_ms=0.5, frames=2))
        self.assertEqual(second["source_index"], 1)
        self.assertEqual(data["sources"][1]["path"], "other.igb")
        self.assertEqual(data["sources"][0]["sha256"], hashlib.sha256(before).hexdigest())
        self.assertEqual(self.igb.read_bytes(), before)
        self.assertEqual(data["parameters"]["levels"], [1, 2])
        self.assertEqual(first["clock"], dict(origin_ms=4.25, step_ms=0.125, frames=4))

    def test_falling_field_and_negative_levels(self):
        field(self.igb, [[-2, -1], [-3, -4], [-4, -4]], unit="mV", kind="f", endian="<")
        data = self.checked(
            "field_crossings", self.fields | dict(unit="mV", direction="falling", levels=[-2, -3])
        )
        crossings = data["records"][0]["crossings"]
        self.assertIsNone(crossings[0]["times_ms"][0])
        self.assertEqual(crossings[1]["times_ms"][0], 4.375)
        self.assertAlmostEqual(crossings[0]["times_ms"][1], 4.25 + 0.125 / 3)

    def test_regional_coverage_is_per_level_and_field(self):
        # A synthetic pressure pulse. The crossing at zero is a valid sample.
        frames = [[0] * 5, [8, 4, 2, 1, 0], [8, 8, 4, 2, 0]]
        for name, origin in [("left.igb", -2), ("right.igb", 8)]:
            field(self.root / name, frames, unit="kPa", origin=origin, step=2)
        opts = dict(
            paths=["left.igb", "right.igb"], direction="rising", unit="kPa",
            levels=[2, 4, 8, 9], output="raw.json",
        )
        regions = [
            dict(name="wide", nodes=[3, 0, 1, 2, 4], min_count=3),
            dict(name="tip", nodes=[1, 4, 0], min_count=2),
        ]
        raw = self.checked("field_crossings", opts)
        self.assertNotIn("regions", raw["parameters"])
        self.assertNotIn("regions", raw["rules"])
        self.assertEqual(raw["summary"], dict(fields=2, levels=4, missing=22))
        data = self.checked("field_crossings", opts | dict(regions=regions, output="regions.json"))
        self.assertEqual(data["parameters"]["regions"], regions)
        self.assertEqual(data["sources"], raw["sources"])
        self.assertEqual(data["summary"], raw["summary"] | dict(regions=2, ineligible=6))
        for i, shift in enumerate((0, 10)):
            rows = data["records"][i]["crossings"]
            stats = [row.pop("regions") for row in rows]
            self.assertEqual(data["records"][i], raw["records"][i])
            self.assertEqual(
                stats[0]["wide"], dict(count=4, missing=1, eligible=True, median_ms=shift - 0.5)
            )
            self.assertEqual(
                stats[1]["wide"], dict(count=3, missing=2, eligible=True, median_ms=shift)
            )
            self.assertEqual(
                stats[2]["wide"], dict(count=2, missing=3, eligible=False, median_ms=None)
            )
            self.assertEqual(
                stats[2]["tip"], dict(count=2, missing=1, eligible=True, median_ms=shift + 1)
            )
            self.assertEqual(
                stats[3]["tip"], dict(count=0, missing=3, eligible=False, median_ms=None)
            )

    def test_invalid_regions_rejected_before_output(self):
        region = dict(name="band", nodes=[0, 2], min_count=2)
        for bad in (
            None, [], [None], [region, region], {"band": [0, 2]}, "[]",
            [{k: v for k, v in region.items() if k != "min_count"}],
            [{"nodes": [1], "min_count": 1}], [{"name": "band", "min_count": 1}],
        ):
            self.reject("field_crossings", self.fields | dict(regions=bad))
        for key, values in {
            "name": ["", "   ", " band", "band ", 10],
            "nodes": [[], [0, 0], [0, -1], [0, 4], [0, 1.0], [0, True], [0, "1"], "0,1"],
            "min_count": [None, 0, -1, 3, True, 1.0, "2"],
            "minimum": [1],
        }.items():
            for value in values:
                with self.subTest(key=key, value=value):
                    self.reject("field_crossings", self.fields | dict(regions=[region | {key: value}]))
        self.reject("field_crossings", self.fields | dict(min_count=2))
        field(self.root / "short.igb", [[0, 1], [1, 2]])
        self.reject("field_crossings", self.fields | dict(
            regions=[region], paths=[self.igb.name, "short.igb"]
        ))

    def test_cli_rejects_conflicting_minimums(self):
        opts = self.fields | dict(regions=[dict(name="one", nodes=[0, 2], min_count=1)])
        raw = json.dumps(opts).replace('"min_count": 1', '"min_count": 2, "min_count": 1')
        result = subprocess.run(
            [sys.executable, "-IB", "-m", "autocarp.cli", "measure", "field-crossings",
             "--options", raw],
            cwd=self.root, capture_output=True, text=True, timeout=10,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Duplicate measurement option: min_count", result.stderr)
        self.assertFalse((self.root / opts["output"]).exists())

    def test_sustained_recovery_capture_and_references(self):
        result = self.checked("beat_measurements", self.beats)
        self.assertEqual(result["summary"], dict(groups=3, captured=2, complete=0))
        north, south, east = result["records"]
        self.assertEqual(north["group"], dict(site="north", epoch="01"))
        self.assertEqual([r["reference"] for r in result["records"]], [27, -9, 5])
        self.assertEqual(north["peak_time"], 2)
        self.assertEqual(north["baseline"], 2)
        self.assertEqual(north["amplitude"], 8)
        self.assertEqual(north["onset"], 0)
        self.assertEqual(south["onset"], 0)
        self.assertEqual(north["recoveries"][0], dict(level=6, time=8, duration=8, fraction=0.5))
        self.assertAlmostEqual(north["recoveries"][1]["duration"], 8 + 4 / 3)
        self.assertIsNone(north["recoveries"][2]["duration"])
        self.assertEqual(south["recoveries"][0]["duration"], 10)
        self.assertFalse(east["captured"])
        self.assertEqual(east["recoveries"], [])
        self.assertEqual(east["capture_failures"], ["insufficient_amplitude"])

    def test_first_recovery_and_negative_polarity(self):
        beats(self.csv, sign=-1)
        opts = self.beats | dict(direction="falling", onset_level=-4, fractions=[0.5], recovery="first")
        data = self.checked("beat_measurements", opts)
        row = data["records"][0]
        self.assertEqual(row["onset"], 0)
        self.assertEqual(row["peak"], -10)
        self.assertEqual(row["recoveries"][0]["level"], -6)
        self.assertAlmostEqual(row["recoveries"][0]["duration"], 4.6)
        self.assertEqual(data["summary"]["complete"], 2)
        late = self.checked("beat_measurements", opts | dict(recovery="sustained", output="late.json"))
        self.assertEqual(late["records"][0]["recoveries"][0]["duration"], 8)

    def test_explicit_constant_missing_onset_and_endpoints(self):
        self.csv.write_text("t,y\n9,-5\n10,-2\n11,4\n13,1\n14,0\n")
        opts = self.beats | dict(
            reference=10,
            baseline_window=[-1, 0],
            peak_window=[0, 1],
            group_by=[],
            onset_level=-2,
            fractions=[1 / 3],
        )
        row = self.checked("beat_measurements", opts)["records"][0]
        self.assertEqual(row["onset"], 0)
        self.assertEqual(row["baseline"], -5)
        self.assertEqual(row["recoveries"][0]["duration"], 3)
        missing = self.checked("beat_measurements", opts | dict(onset_start=0.01, output="miss.json"))
        self.assertEqual(missing["records"][0]["capture_failures"], ["missing_onset"])
        self.assertIsNone(missing["records"][0]["onset"])

    def test_fractional_offsets_and_complete_recovery(self):
        # Decimal clocks straddle the reference. Binary subtraction puts 1000.0 - 1000.1
        # just below the baseline window. Also 0.9 - (0.9 - 0.1) is just below baseline.
        self.csv.write_text(
            "t,y,offset\n1000.0,0.1,1000.1\n1000.1,0.4,1000.1\n1000.2,0.9,1000.1\n1000.3,0.1,1000.1\n"
        )
        for n, ref in enumerate(("offset", 1000.1)):
            opts = self.beats | dict(
                reference=ref,
                group_by=[],
                baseline_window=[-0.1, 0],
                peak_window=[0, 0.1],
                onset_level=0.4,
                min_amplitude=0.8,
                fractions=[1],
                output=f"offset-{n}.json",
            )
            row = self.checked("beat_measurements", opts)["records"][0]
            self.assertEqual(row["onset"], 0)
            self.assertEqual(row["peak_time"], 0.1)
            self.assertEqual(row["recoveries"][0], dict(level=0.1, time=0.2, duration=0.2, fraction=1))
            self.assertTrue(row["complete"])

    def test_onset_bracket_is_closed_at_start_without_tolerance(self):
        self.csv.write_text("t,y\n-1,0\n-0.1,0\n0.5,6\n1,0\n")
        opts = self.beats | dict(
            reference=0,
            group_by=[],
            baseline_window=[-1, -0.1],
            peak_window=[0, 1],
            onset_level=1,
            min_amplitude=6,
            fractions=[0.5],
        )
        # Binary -0.1 + (1/6) * 0.6 is slightly negative, but this onset is exactly zero.
        row = self.checked("beat_measurements", opts)["records"][0]
        self.assertEqual(row["onset"], 0)
        self.assertTrue(row["captured"])
        invalid = opts | dict(onset_level=math.nextafter(1, 0), output="early.json")
        early = self.checked("beat_measurements", invalid)["records"][0]
        self.assertFalse(early["captured"])
        self.assertIsNone(early["onset"])

    def test_equality_then_late_rebound(self):
        self.csv.write_text("t,y\n-2,0\n0,4\n1,8\n2,4\n4,4\n6,5\n")
        opts = self.beats | dict(
            group_by=[], reference=0, baseline_window=[-2, 0], peak_window=[1, 1], fractions=[0.5]
        )
        row = self.checked("beat_measurements", opts)["records"][0]
        self.assertTrue(row["captured"])
        self.assertFalse(row["complete"])
        self.assertIsNone(row["recoveries"][0]["duration"])
        first = self.checked("beat_measurements", opts | dict(recovery="first", output="first.json"))
        self.assertEqual(first["records"][0]["recoveries"][0]["duration"], 2)

    def test_source_drift_rejected_before_output(self):
        from autocarp.science import fingerprint

        def changed(path):
            path.write_bytes(path.read_bytes() + b" ")
            return fingerprint(path)

        with patch("autocarp.measurements.fingerprint", side_effect=changed):
            for op, opts in (("field_crossings", self.fields), ("beat_measurements", self.beats)):
                self.reject(op, opts)

    def reject(self, op, options):
        result = measure(self.root, op, options)
        self.assertFalse(result["ok"], options)
        self.assertTrue(0 < len(result["error"]) <= 240)
        self.assertFalse((self.root / options["output"]).exists())

    def test_invalid_field_metadata_and_requests(self):
        for opts in (
            dict(unit="mM"),
            dict(unit="µM"),
            dict(unit=""),
            dict(paths=[]),
            dict(levels=[]),
            dict(levels=[False]),
            dict(levels=["1"]),
            dict(levels=[1, 1]),
            dict(levels=[math.inf]),
            dict(paths=["pulse.igb", "./pulse.igb"]),
            dict(levels="[1]"),
            dict(direction="either"),
        ):
            self.reject("field_crossings", self.fields | opts)
        for extra in ("unites:mM", "facteur:2", "inc_t:1", "zero:-1", "unites_t:s"):
            field(self.igb, [[1], [2]], extra=extra)
            self.reject("field_crossings", self.fields)
        for key in (b"unites_t:ms", b"unites:uM", b"systeme:big_endian"):
            field(self.igb, [[1], [2]])
            self.igb.write_bytes(self.igb.read_bytes().replace(key, b" " * len(key)))
            self.reject("field_crossings", self.fields)
        field(self.igb, [[1], [2], [math.nan]])
        self.reject("field_crossings", self.fields)

    def test_invalid_beat_parameters_and_samples(self):
        for opts in (
            dict(fractions=[0]),
            dict(fractions=[1.1]),
            dict(fractions=[True]),
            dict(fractions=[0.1, 0.1]),
            dict(baseline_window=[-9, -8]),
            dict(peak_window=[4, 3]),
            dict(group_by=["site", "site"]),
            dict(reference="no_such_column"),
            dict(reference=True),
            dict(peak_window=[1]),
            dict(other=3),
        ):
            self.reject("beat_measurements", self.beats | opts)
        clean = self.csv.read_text()
        for bad in (
            "north,01,27,23,1",
            "north,01,27,50,inf",
            "north,01,28,50,0",
            ",01,27,50,1",
            "north,01,27",
        ):
            self.csv.write_text(clean + bad + "\n")
            self.reject("beat_measurements", self.beats)

    def test_no_escape_seals_or_overwrite(self):
        parent = self.root.parent
        other = parent / "copy.igb"
        other.write_bytes(self.igb.read_bytes())
        (self.root / "link").symlink_to(parent)
        (self.root / "sealed").mkdir()
        (self.root / "sealed" / SEAL_NAME).write_text("{}")
        for path in ("link/copy.igb", "../copy.igb", str(other)):
            self.reject("field_crossings", self.fields | dict(paths=[path]))
        for out in ("../away.json", "sealed/x.json", "link/x.json", SEAL_NAME):
            self.reject("field_crossings", self.fields | dict(output=out))
        self.checked("field_crossings", self.fields)
        before = (self.root / "field.json").read_bytes()
        self.assertFalse(measure(self.root, "field_crossings", self.fields)["ok"])
        self.assertEqual(before, (self.root / "field.json").read_bytes())
        self.assertFalse(measure(self.root, "run_study", self.fields)["ok"])

    def test_real_stdio_and_cli(self):
        server = StdioServerParameters(
            command=sys.executable,
            cwd=self.root,
            args=["-IB", "-m", "autocarp.mcp_server", "--measurements"],
        )

        async def check():
            async with stdio_client(server) as streams, ClientSession(*streams) as client:
                await client.initialize()
                tools = {t.name: t.inputSchema for t in (await client.list_tools()).tools}
                self.assertEqual(set(tools), {"beat_measurements", "field_crossings"})
                schema = tools["field_crossings"]
                self.assertNotIn("$ref", json.dumps(schema))
                self.assertNotIn("regions", schema["required"])
                region = schema["properties"]["regions"]["items"]
                self.assertEqual(set(region["required"]), {"name", "nodes", "min_count"})
                self.assertEqual(region["properties"]["nodes"]["items"]["type"], "integer")
                grouped = self.fields | dict(
                    output="regional.json", regions=[dict(name="band", nodes=[0, 2], min_count=2)]
                )
                for op, opts in [
                    ("beat_measurements", self.beats),
                    ("field_crossings", self.fields),
                    ("field_crossings", grouped),
                ]:
                    self.assertEqual(set(tools[op]["required"]), set(opts) - {"regions"})
                    for k, v in opts.items():
                        if isinstance(v, list):
                            self.assertEqual(tools[op]["properties"][k]["type"], "array")
                    r = await client.call_tool(op, opts)
                    self.assertTrue(r.structuredContent["ok"])
                    cli = opts | dict(output="cli-" + opts["output"])
                    p = subprocess.run(
                        [
                            sys.executable,
                            "-IB",
                            "-m",
                            "autocarp.cli",
                            "measure",
                            op.replace("_", "-"),
                            "--options",
                            json.dumps(cli),
                        ],
                        cwd=self.root,
                        text=True,
                        capture_output=True,
                        check=True,
                    )
                    self.assertEqual(
                        json.loads(p.stdout)["measurement_artifact"]["sha256"],
                        r.structuredContent["measurement_artifact"]["sha256"],
                    )
                for bad in (
                    dict(unit="nM"), dict(levels="[1]"), dict(paths=["../x.igb"]),
                    dict(regions=[dict(name="band", nodes=[1])]),
                    dict(regions=[dict(name="band", nodes=[-1], min_count=1)]),
                ):
                    opts = self.fields | bad | dict(output="invalid.json")
                    err = await client.call_tool("field_crossings", opts)
                    self.assertTrue(err.isError)
                    self.assertEqual(err.structuredContent, measure(self.root, "field_crossings", opts))
                    self.assertFalse((self.root / "invalid.json").exists())
                self.assertTrue((await client.call_tool("run_study", {})).isError)

        asyncio.run(check())
        conflict = subprocess.run(
            [sys.executable, "-IB", "-m", "autocarp.mcp_server", "--measurements", "--recording-only"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(conflict.returncode, 2)
