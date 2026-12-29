"""Replay the public CA-25 recording measurements without an evaluator or model."""
import argparse
import asyncio
import csv
import hashlib
import json
import struct
import sys
import tempfile
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]
RECEIPT = ROOT / "control_center/stages/ca-25/measurement-check.json"
RECEIPT_SHA = "43874e30329865b9e2ef8677bdb096f0dd97e8bf9641c5b2148b4a08b4dd0007"
TOL_MS = 1e-10
LABELS = ["preparation", "cycle_ms", "stimulus_ms"]

# Use the console entry point from the verified pure Python wheel, even in an editable checkout.
ENTRY = """
import sys
wheel = sys.argv.pop(1)
sys.path.insert(0, wheel)
from autocarp import mcp_server
if getattr(mcp_server.__loader__, 'archive', None) != wheel:
    raise RuntimeError('MCP did not load from the pinned wheel')
mcp_server.cli()
"""


def check(condition, message):
    if not condition:
        raise ValueError(message)


def pinned(path, expected):
    data = path.read_bytes()
    check(hashlib.sha256(data).hexdigest() == expected, f"SHA-256 mismatch for {path.name}")
    return data


def rising(samples, level):
    """Independent weighted interpolation using exact rational sample values."""
    for (t, a), (u, b) in zip(samples, samples[1:]):
        if a < level <= b:
            yield (t * (Fraction(b) - level) + u * (level - Fraction(a))) / (Fraction(b) - Fraction(a))


def errors(actual, expected):
    check(len(actual) == len(expected), "Crossing count mismatch")
    differences = [abs(a - b) for a, b in zip(actual, expected)]
    check(all(d <= TOL_MS for d in differences), "Crossing outside tolerance")
    return differences


def vector_hash(values):
    return hashlib.sha256(struct.pack(f"<{len(values)}d", *values)).hexdigest()


def field(raw, record, name, level, pin):
    # Only the pinned 51-frame, 2601-node float32 fixtures, sampled at t = 0..50 ms.
    values = struct.unpack_from("<132651f", raw, 1024)
    direct = [float(next(rising(list(enumerate(values[i::2601])), level))) for i in range(2601)]
    src = record["source"]
    check(src["sha256"] == pin and record["threshold_mv"] == level, "Wrong Vm source or level")
    check((src["time_start_ms"], src["time_step_ms"], src["time_end_ms"]) == (0, 1, 50), "Wrong IGB clock")
    measured = record["activation_ms"]
    diff = errors(measured, direct)
    return dict(file=name, threshold_mV=level, n=len(diff), exact=diff.count(0),
                max_abs_error_ms=max(diff), vector_sha256=vector_hash(measured),
                independent_sha256=vector_hash(direct))


def grouped(raw, records, pin):
    samples = defaultdict(list)
    for row in csv.DictReader(raw.decode().splitlines()):
        key = tuple(row[k] for k in LABELS)
        samples[key].append((Fraction(row["time_ms"]) - Fraction(key[2]), Fraction(row["Vm_mV"])))
    by_key = {tuple(r["group"][k] for k in LABELS): r for r in records}
    check(len(records) == len(samples) and by_key.keys() == samples.keys(), "Missing or duplicate group")
    audit = []
    for key, trace in sorted(samples.items()):
        row = by_key[key]
        check(row["sha256"] == pin and row["samples"] == len(trace), "Wrong CSV source or size")
        direct = list(rising(trace, -20))
        actual = row["measurements"]["Vm_mV"]["rising"]
        diff = errors([x - float(key[2]) for x in actual], list(map(float, direct)))
        peak_time, peak = max((p for p in trace if 0 <= p[0] <= 30), key=lambda p: p[1])
        baseline = [v for t, v in trace if t < 0]
        captured = peak - sum(baseline) / len(baseline) >= 70 and any(0 <= t <= peak_time for t in direct)
        audit.append(dict(group=key, n=len(trace), rising_ms=actual,
                          relative_first_ms=float(direct[0]) if direct else None,
                          first_abs_error_ms=diff[0] if diff else None, capture_after_manual_checks=captured))
    first = [a["first_abs_error_ms"] for a in audit if a["first_abs_error_ms"] is not None]
    absent = len(audit) - len(first)
    canonical = json.dumps(audit, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return dict(threshold_mV=-20, groups=len(audit), found=len(first), absent=absent,
                matched_absences=absent, max_first_error_ms=max(first), exact_first=first.count(0),
                all_rises=sum(len(a["rising_ms"]) for a in audit),
                passing_manual_capture=sum(a["capture_after_manual_checks"] for a in audit),
                comparison_sha256=hashlib.sha256(canonical.encode()).hexdigest())


async def measure(client, operation, source, dest, **options):
    args = dict(operation=operation, path=str(source), options=dict(output=str(dest), **options))
    reply = await client.call_tool("measure", args)
    data = reply.structuredContent
    check(not reply.isError and isinstance(data, dict), "MCP transport or tool error")
    if not data["ok"]:
        check(not dest.exists(), "Rejected measurement wrote output")
        return data["error"]
    artifact = data["measurement_artifact"]
    check(artifact["path"] == str(dest) and not dest.is_symlink(), "Unexpected output path")
    output = json.loads(pinned(dest, artifact["sha256"]))
    check(output["method"] == operation + "-v1" and len(output["records"]) == data["record_count"],
          "Wrong operation or record count")
    return output["records"]


async def verify(wheel, receipt=RECEIPT):
    reference = json.loads(pinned(receipt, RECEIPT_SHA))
    provenance = reference["provenance"]
    pinned(ROOT / provenance["source_record"], provenance["source_record_sha256"])
    pinned(ROOT / "evaluation/ca24/generate.py", provenance["generator_sha256"])
    raw = {}
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory).resolve()
        archive = work / "candidate.whl"
        archive.write_bytes(pinned(wheel, reference["wheel_sha256"]))
        for task, pins in reference["inputs"].items():
            (work / task).mkdir()
            for name, pin in pins.items():
                rel = Path(task) / name
                raw[rel] = pinned(ROOT / reference["input_root"] / rel, pin)
                (work / rel).write_bytes(raw[rel])
        server = StdioServerParameters(command=sys.executable, cwd=work,
            args=["-IB", "-c", ENTRY, str(archive), "--recording-only"],
            env={"PYTHONDONTWRITEBYTECODE": "1", "HOME": str(work)})
        async with stdio_client(server) as streams, ClientSession(*streams) as client:
            await client.initialize()
            check([t.name for t in (await client.list_tools()).tools] == ["measure"], "Wrong tool set")
            fields = []
            files = ["A_vm.igb", "B_vm.igb"]
            for level in (-30, -10):
                rows = await measure(client, "activation-batch", work / "transfer",
                                     work / f"vm{level}.json", files=files, threshold_mv=level)
                for name, row in zip(files, rows, strict=True):
                    fields.append(field(raw[Path("transfer") / name], row, name, level,
                                        reference["inputs"]["transfer"][name]))
            table = Path("restitution/recordings.csv")
            records = await measure(client, "trace-batch", work / table, work / "traces.json",
                                    group_by=LABELS, time="time_ms", time_unit="ms",
                                    signals={"Vm_mV": "mV"}, thresholds={"Vm_mV": -20})
            summary = grouped(raw[table], records, reference["inputs"]["restitution"][table.name])
            negative = reference["negative_control"]
            error = await measure(client, "activation-batch", work / "transfer" / negative["input"],
                                  work / "calcium.json", threshold_mv=0.5)
            check(error == negative["error"], "Expected rejection of non-mV input")
        check(all((work / rel).read_bytes() == data for rel, data in raw.items()), "Changed input")
    fields.sort(key=lambda r: (r["file"], r["threshold_mV"]))
    check(fields == reference["activation_batch"], "Vm vector digest or statistics drift")
    check(summary == reference["trace_batch"], "CSV digest or statistics drift")
    return {"activation_batch": fields, "trace_batch": summary, "negative_control": negative,
            "successful_operations": 3, "unexpected_failures": 0, "inputs_unchanged": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("--receipt", type=Path, default=RECEIPT)
    args = parser.parse_args()
    print(json.dumps(asyncio.run(verify(args.wheel, args.receipt)), indent=2))
