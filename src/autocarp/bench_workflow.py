"""Focused bench routing and delivery from reproducible paced measurements."""
import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from autocarp.apd_conventions import PACED_APD
from autocarp.bench_device import probe_bench
from autocarp.paced_analysis import PacedAnalysis
from autocarp.pacing import digest, pace, read_file, traces
from autocarp.science import ScienceError
from autocarp.submission import _answer
from autocarp.workflow_export import output_path, parse_json, relative

NATIVE = "Use the exact native bench command if the configured host supports every flag. Keep all settings and use a fresh directory."
METRIC_UNITS = {
    "baseline_mv": "mV", "peak_mv": "mV", "amplitude_mv": "mV",
    "onset_ms": "ms", "stimulus_ms": "ms", "apd80_ms": "ms", "apd90_ms": "ms",
}


class Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)


class BenchRoute(Strict):
    """Probe bench or validate a focused protocol before running. Clamp routes to exact native bench."""

    protocol: Literal["readiness", "pacing", "voltage-clamp"] = "readiness"
    options: dict[str, Any] = Field(default_factory=dict, description=(
        "Pacing: exact pace arguments. Clamp: model, voltage_mv, clamp_start_ms, clamp_duration_ms, "
        "duration_ms, dt_ms, dt_out_ms, output_dir and output_stem. Readiness: omit options."
    ))


class VoltageClamp(Strict):
    model: Literal["DrouhardRoberge", "Courtemanche", "tenTusscherPanfilov", "OHara"]
    voltage_mv: float = Field(ge=-120, le=80)
    clamp_start_ms: float = Field(ge=0, le=1000)
    clamp_duration_ms: float = Field(ge=1, le=5000)
    duration_ms: float = Field(ge=10, le=10000)
    dt_ms: float = Field(ge=0.001, le=1)
    dt_out_ms: float = Field(ge=0.01, le=10)

    output_dir: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
    output_stem: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")

    def flags(self):
        if self.clamp_start_ms + self.clamp_duration_ms > self.duration_ms:
            raise ValueError("Duration must include the whole clamp pulse")
        ratio = self.dt_out_ms / self.dt_ms
        if ratio < 1 or not math.isclose(ratio, round(ratio), abs_tol=1e-10):
            raise ValueError("dt_out_ms must be a positive integer multiple of dt_ms")
        args = ["--imp", self.model]
        for flag, value in (
            ("clamp", self.voltage_mv), ("clamp-start", self.clamp_start_ms),
            ("clamp-dur", self.clamp_duration_ms), ("duration", self.duration_ms),
            ("dt", self.dt_ms), ("dt-out", self.dt_out_ms), ("stim-curr", 0.0),
        ):
            args.extend(["--" + flag, str(value)])
        return args + ["--bin", "--validate", "--no-trace", f"--fout={self.output_stem}"]


class Source(Strict):
    receipt: str = Field(min_length=1, max_length=128)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    parameters: dict[str, Any]


class Measurement(Strict):
    source: str = Field(min_length=1, max_length=64)
    beat: int = Field(ge=1, le=20)
    metric: Literal[
        "baseline_mv", "peak_mv", "amplitude_mv", "onset_ms", "stimulus_ms", "apd80_ms", "apd90_ms"
    ]
    unit: Literal["ms", "mV"]


class Delivery(Strict):
    """Atomically write a fresh answer from verified paced Vm sources. Use nested objects or arrays.
    See Deliver verified paced measurements in the autocarp-science scientific reference."""

    output: str = Field(min_length=1, max_length=256)
    convention: Literal[PACED_APD]
    sources: dict[str, dict[str, Any]] = Field(min_length=1, max_length=20, description=(
        "Name each used source with {receipt, sha256, parameters}. Parameters are the exact pace options."
    ))
    answer: dict[str, Any] = Field(min_length=1, description=(
        'Leaves use {source:"name",beat:1,metric:"apd90_ms",unit:"ms"}. '
        "Use {minus:[left,right]} for signed differences, {less_than:[left,right]} or "
        "{opposite_sign:[left,right]} for comparisons, and {all:[comparisons...]} for conjunction. "
        'A less_than operand may be {threshold:number,unit:"ms"}.'
    ))
    answer_schema: dict[str, Any] | None = None


def _route(root, arguments):
    request = BenchRoute.model_validate(arguments)
    if request.protocol == "readiness":
        if request.options:
            raise ValueError("Readiness does not take protocol options")
        return probe_bench(root)
    if request.protocol == "voltage-clamp":
        params = VoltageClamp.model_validate(request.options)
        flags = params.flags()
    else:
        params = PacedAnalysis.model_validate(request.options)
        flags = params.flags()
    if request.protocol == "voltage-clamp":
        directory = root / params.output_dir
        if directory.exists() or directory.is_symlink():
            raise ValueError("Use a fresh output_dir for the exact native clamp")
        return {"ok": True, "route": "native", "reason": "Focused pace does not run voltage clamp",
                "output_dir": params.output_dir, "argv": ["bench", *flags], "guidance": NATIVE}
    if params.required_measurement_convention not in (None, PACED_APD):
        return {"ok": True, "route": "pace_raw_then_analyze", "argv": ["bench", *flags],
                "reason": "Focused APD convention differs. Preserve raw traces and analyze the requested convention."}
    return {"ok": True, "route": "pace", "argv": ["bench", *flags], "convention": PACED_APD}


def _normalized_flags(flags):
    """Scale assignments commute, while all other argv tokens must match."""
    if not isinstance(flags, list) or not all(isinstance(item, str) for item in flags):
        raise ValueError("Invalid bench flags in pacing receipt")
    if "--imp-par" not in flags:
        return flags
    index = flags.index("--imp-par") + 1
    if index == len(flags):
        raise ValueError("Missing scale assignments in pacing receipt")
    ordered = ",".join(sorted(flags[index].split(",")))
    return [*flags[:index], ordered, *flags[index + 1:]]


def _source(root, source, convention):
    spec = Source.model_validate(source)
    receipt = root / relative(spec.receipt)
    if receipt.name != "receipt.json" or receipt.parent.parent != root or receipt.resolve(strict=True) != receipt:
        raise ValueError("Use a receipt.json in a direct, non-symlink pacing directory")
    data = read_file(receipt, 1 << 20)
    if digest(data) != spec.sha256:
        raise ValueError("Pacing receipt hash changed")
    record = parse_json(data)
    if not isinstance(record, dict):
        raise ValueError("Invalid pacing receipt")
    params = PacedAnalysis.model_validate(spec.parameters)
    if (params.output_dir != receipt.parent.name or record.get("parameters") != params.model_dump(exclude_none=True)
            or _normalized_flags(record.get("flags")) != _normalized_flags(params.flags())):
        raise ValueError("Required protocol settings differ from the pacing receipt")
    trace = traces(receipt.parent, params, analyze=True)
    saved = record.get("trace")
    if not isinstance(saved, dict) or saved.get("sha256") != trace["sha256"]:
        raise ValueError("Raw bench trace hashes differ from the pacing receipt")
    if saved.get("measurement_convention") != trace["measurement_convention"] or trace["measurement_convention"]["id"] != convention:
        raise ValueError("Measurement convention or units mismatch")
    if saved != trace:
        raise ValueError("Stored measurements differ from the verified raw trace")
    source_record = {"receipt": spec.receipt, "sha256": spec.sha256, "raw_sha256": trace["sha256"]}
    return trace.get("beats", []), source_record


def _operands(expression, sources, used, depth):
    if not isinstance(expression, list) or len(expression) != 2:
        raise ValueError("Expected two ordered operands")
    left, right = [_numeric(item, sources, used, depth + 1) for item in expression]
    if left[1] != right[1] or (left[2] and right[2] and left[2] != right[2]):
        raise ValueError("Operands require matching measurement and unit")
    return left, right


def _numeric(expression, sources, used, depth):
    if depth > 16 or not isinstance(expression, dict):
        raise ValueError("Expected a bounded numeric measurement expression")
    if "minus" in expression and set(expression) <= {"minus", "expected"}:
        (x, unit, metric), (y, _, other_metric) = _operands(expression["minus"], sources, used, depth)
        if metric is None or other_metric is None:
            raise ValueError("Signed differences require measured operands")
        value = x - y
        if "expected" in expression:
            expected = expression["expected"]
            if type(expected) not in (int, float) or not math.isclose(value, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError("Signed difference disagrees with left minus right")
        return value, unit, metric
    if set(expression) == {"threshold", "unit"}:
        threshold = expression["threshold"]
        if type(threshold) not in (int, float) or not math.isfinite(threshold):
            raise ValueError("Threshold must be finite")
        return threshold, expression["unit"], None
    ref = Measurement.model_validate(expression)
    if ref.unit != METRIC_UNITS[ref.metric]:
        raise ValueError(f"{ref.metric} uses {METRIC_UNITS[ref.metric]}, not {ref.unit}")
    if ref.source not in sources or ref.beat > len(sources[ref.source]):
        raise ValueError("Unknown measurement source or unresolved beat")
    value = sources[ref.source][ref.beat - 1][ref.metric]
    if value is None or not math.isfinite(value):
        raise ValueError("Measurement is unresolved for the requested beat")
    used.add(ref.source)
    return value, ref.unit, ref.metric


def _render(template, sources, used, depth=0):
    if depth > 16:
        raise ValueError("Answer nesting exceeds 16 levels")
    if isinstance(template, list) and template:
        return [_render(item, sources, used, depth + 1) for item in template]
    if not isinstance(template, dict) or not template:
        raise ValueError("Answer leaves must select measured values or derived comparisons")
    keys = set(template)
    if keys == {"source", "beat", "metric", "unit"} or keys in ({"minus"}, {"minus", "expected"}):
        value, _, _ = _numeric(template, sources, used, depth)
        return value
    if keys in ({"less_than"}, {"opposite_sign"}):
        operator, = keys
        (x, _, left_metric), (y, _, right_metric) = _operands(template[operator], sources, used, depth)
        if not left_metric and not right_metric:
            raise ValueError("At least one operand must come from a measurement")
        if operator == "less_than":
            return x < y
        if not left_metric or not right_metric:
            raise ValueError("Opposite sign requires two measured operands")
        return (x < 0 < y) or (y < 0 < x)
    if keys == {"all"}:
        children = template["all"]
        if not isinstance(children, list) or not children:
            raise ValueError("all requires a nonempty list of comparisons")
        values = [_render(child, sources, used, depth + 1) for child in children]
        if any(type(value) is not bool for value in values):
            raise ValueError("all requires boolean comparisons")
        return all(values)
    return {key: _render(value, sources, used, depth + 1) for key, value in template.items()}


def _deliver(root, arguments):
    request = Delivery.model_validate(arguments)
    root = root.resolve(strict=True)
    destination = output_path(root, request.output)
    if destination.suffix != ".json" or not destination.parent.is_dir():
        raise ValueError("Use a fresh JSON output in an existing workspace directory")
    loaded = {key: _source(root, item, request.convention) for key, item in request.sources.items()}
    parts = destination.relative_to(root).parts
    if len(parts) > 1:
        top = root / parts[0]
        if top.name.casefold() in {"original", "replay", "attempts", "inputs"} or any(
            top.samefile((root / source["receipt"]).parent) for _, source in loaded.values()
        ):
            raise ValueError("Keep answer files outside source run and protected directories")
    used = set()
    result = _render(request.answer, {key: source[0] for key, source in loaded.items()}, used)
    if used != loaded.keys():
        raise ValueError("Remove unused sources from the delivery request")
    data = (json.dumps(result, indent=2, allow_nan=False) + "\n").encode("utf-8")
    temporary = None
    try:
        with NamedTemporaryFile(dir=destination.parent, prefix=".autocarp-answer-", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        _answer(temporary, [], request.answer_schema)
        for _, source in loaded.values():
            receipt = root / source["receipt"]
            if digest(read_file(receipt, 1 << 20)) != source["sha256"] or any(
                digest(read_file(receipt.parent / file, 8 * 1000002)) != pin
                for file, pin in source["raw_sha256"].items()
            ):
                raise ValueError("Source changed during delivery")
        os.link(temporary, destination, follow_symlinks=False)
    finally:
        if temporary is not None:
            temporary.unlink()
    return {"ok": True, "answer": request.output, "sha256": digest(data),
            "convention": request.convention, "sources": {key: value[1] for key, value in loaded.items()}}



REQUESTS = {"bench_route": BenchRoute, "pace": PacedAnalysis, "deliver_measurements": Delivery}


def execute(root, name, arguments):
    try:
        if name == "pace":
            return pace(root, arguments, analyze=True)
        if name == "bench_route":
            return _route(root, arguments)
        if name == "deliver_measurements":
            return _deliver(root, arguments)
        raise ValueError("Unknown bench operation")
    except ValidationError as error:
        first = error.errors(include_input=False)[0]
        location = ".".join(map(str, first["loc"]))
        return {"ok": False, "error": f"{location}: {first['msg']}"[:200]}
    except (ValueError, ScienceError, UnicodeError, ArithmeticError, RecursionError) as error:
        return {"ok": False, "error": str(error)[:200]}
    except OSError:
        return {"ok": False, "error": "Check readable sources and a fresh writable workspace answer path"}
