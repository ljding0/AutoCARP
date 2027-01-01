import copy
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from autocarp.apd_conventions import PACED_APD
from autocarp.bench_workflow import execute
from autocarp.paced_analysis import PacedAnalysis
from autocarp.pacing import digest, traces


class BenchWorkflowTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.arguments = {
            "output": "answer.json", "convention": PACED_APD, "sources": {},
            "answer": {"delta": {"minus": [self.ref("short"), self.ref("long")]}},
        }
        for name, end in (("short", 20), ("long", 40)):
            folder = self.root / name
            folder.mkdir()
            params = PacedAnalysis(
                output_dir=name, model="OHara", bcl_ms=60, numstim=1, duration_ms=60,
                dt_ms=1, dt_out_ms=1, stim_start_ms=10, stim_curr=50, stim_dur_ms=1,
                required_measurement_convention=PACED_APD,
            )
            times = range(61)
            voltages = [-80 if t < 11 or t >= end else 20 for t in times]
            (folder / "cell_header.txt").write_text("0\ncell.t.bin Real 8 61\ncell.Vm.bin Real 8 61\n")
            for field, values in (("t", times), ("Vm", voltages)):
                (folder / f"cell.{field}.bin").write_bytes(struct.pack("<61d", *values))
            receipt = {
                "flags": params.flags(), "parameters": params.model_dump(exclude_none=True),
                "trace": traces(folder, params, analyze=True),
            }
            data = json.dumps(receipt).encode()
            (folder / "receipt.json").write_bytes(data)
            self.arguments["sources"][name] = {
                "receipt": name + "/receipt.json", "sha256": digest(data), "parameters": receipt["parameters"],
            }

    @staticmethod
    def ref(source, unit="ms"):
        return {"source": source, "beat": 1, "metric": "apd90_ms", "unit": unit}

    def deliver(self, arguments=None):
        return execute(self.root, "deliver_measurements", arguments or self.arguments)

    def test_atomic_derived_delivery_and_no_overwrite(self):
        args = self.arguments
        args["answer"]["checks"] = [
            {"less_than": [args["answer"]["delta"], {"threshold": -1, "unit": "ms"}]},
            {"opposite_sign": [
                args["answer"]["delta"], {"minus": [self.ref("long"), self.ref("short")]},
            ]},
        ]
        result = self.deliver()
        self.assertTrue(result["ok"], result)
        answer = self.root / "answer.json"
        observed = json.loads(answer.read_bytes())
        self.assertAlmostEqual(observed["delta"], -20)
        self.assertEqual(observed["checks"], [True, True])
        self.assertEqual(result["sha256"], digest(answer.read_bytes()))
        self.assertEqual(set(result["sources"]["short"]["raw_sha256"]), {
            "cell_header.txt", "cell.t.bin", "cell.Vm.bin",
        })
        self.assertFalse(self.deliver()["ok"])
        self.assertEqual(result["sha256"], digest(answer.read_bytes()))

    def test_rejects_wrong_settings_convention_units_sign_schema_and_missing_hash(self):
        variants = (
            (lambda a: a["sources"]["short"]["parameters"].update(stim_curr=52), "settings"),
            (lambda a: a.update(convention="different"), "convention"),
            (lambda a: a["answer"]["delta"]["minus"][0].update(unit="mV"), "uses ms"),
            (lambda a: a["answer"]["delta"].update(expected=20), "left minus right"),
            (lambda a: a.update(answer_schema={"required": ["quantity"]}), "schema"),
            (lambda a: a["sources"]["short"].pop("sha256"), "sha256"),
            (lambda a: a.update(answer={"only": self.ref("short")}), "unused sources"),
        )
        for mutate, reason in variants:
            with self.subTest(reason=reason):
                args = copy.deepcopy(self.arguments)
                mutate(args)
                result = self.deliver(args)
                self.assertFalse(result["ok"], result)
                self.assertIn(reason, result["error"])
                self.assertFalse((self.root / "answer.json").exists())
        self.assertFalse(list(self.root.glob(".autocarp-answer-*")))

    def test_recomputed_trace_rejects_stale_raw_and_rehashed_stale_measurements(self):
        receipt = self.root / "short/receipt.json"
        record = json.loads(receipt.read_bytes())
        record["trace"]["beats"][0]["apd90_ms"] += 1
        receipt.write_text(json.dumps(record))
        self.assertIn("receipt hash changed", self.deliver()["error"])
        self.arguments["sources"]["short"]["sha256"] = digest(receipt.read_bytes())
        self.assertIn("verified raw trace", self.deliver()["error"])
        vm = self.root / "short/cell.Vm.bin"
        data = bytearray(vm.read_bytes())
        data[:8] = struct.pack("<d", -81)
        vm.write_bytes(data)
        self.assertIn("Raw bench trace hashes", self.deliver()["error"])

    def test_route_reuses_pace_validation_and_returns_exact_native_clamp(self):
        options = self.arguments["sources"]["short"]["parameters"]
        self.assertEqual(execute(self.root, "bench_route", {"protocol": "pacing", "options": options})["route"], "pace")
        result = execute(self.root, "bench_route", {"protocol": "pacing", "options": dict(options, dt_out_ms=0.5)})
        self.assertFalse(result["ok"])
        clamp = dict(model="tenTusscherPanfilov", voltage_mv=-40, clamp_start_ms=10,
                     clamp_duration_ms=100, duration_ms=120, dt_ms=0.01, dt_out_ms=0.1,
                     output_dir="step", output_stem="clamp")
        result = execute(self.root, "bench_route", {"protocol": "voltage-clamp", "options": clamp})
        self.assertEqual(result["route"], "native")
        self.assertEqual(result["argv"][-1], "--fout=clamp")
        self.assertFalse((self.root / "step").exists())
        with patch.dict("os.environ", {"AUTOCARP_BENCH": "/nonexistent"}):
            self.assertIn("AUTOCARP_BENCH", execute(self.root, "bench_route", {})["error"])

    def test_probes_native_and_broker_help_inside_workspace(self):
        for text in (b"bench 1.1\n", b"bench 1.1 (openCARP v20.0, brokered)\n",
                     b"openCARP v20.0 bench (brokered)\n"):
            with self.subTest(version=text), patch("autocarp.bench_device.bench_executable",
                                                  return_value=Path("/trusted/bench")):
                def shim(argv, *, cwd, **kwargs):
                    self.assertEqual(Path(cwd).parent, self.root)
                    self.assertIn(argv[-1], ("--version", "--help"))
                    stdout = text if argv[-1] == "--version" else b"--imp --clamp https://secret.invalid"
                    return SimpleNamespace(stdout=stdout, returncode=0)

                with patch("autocarp.bench_device.subprocess.run", side_effect=shim):
                    result = execute(self.root, "bench_route", {})
                self.assertTrue(result["ok"], result)
                self.assertEqual(result["options"], ["clamp", "imp"])
                self.assertNotIn("secret", str(result))

    def test_delivery_keeps_source_directory_immutable_even_with_case_alias(self):
        source = self.root / "short"
        aliases = [source]
        if (self.root / "SHORT").exists():
            aliases.append(self.root / "SHORT")
        for alias in aliases:
            with self.subTest(path=alias.name):
                args = dict(self.arguments, output=f"{alias.name}/derived.json")
                self.assertIn("outside source", self.deliver(args)["error"])
                self.assertFalse((source / "derived.json").exists())

    def test_scale_order_in_normalized_receipt_does_not_invalidate_delivery(self):
        source = self.arguments["sources"]["short"]
        receipt = self.root / source["receipt"]
        record = json.loads(receipt.read_bytes())
        original = dict(source["parameters"], scales={"GKr": 0.8, "GNa": 1.2})
        record["flags"] = PacedAnalysis.model_validate(original).flags()
        record["parameters"] = dict(original, scales={"GNa": 1.2, "GKr": 0.8})
        receipt.write_text(json.dumps(record, sort_keys=True))
        source.update(parameters=record["parameters"], sha256=digest(receipt.read_bytes()))
        result = self.deliver()
        self.assertTrue(result["ok"], result)
