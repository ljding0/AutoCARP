"""Workspace-scoped scalar recording measurements. No simulation or inferred units."""

from __future__ import annotations

import array
import csv
import hashlib
import io
import json
import math
import statistics
import sys
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from autocarp.science import ScienceError, fingerprint, igb_info
from autocarp.study_contract import SEAL_NAME, ensure_writable

Text = Annotated[str, Field(min_length=1, pattern=r"\S")]
Window = Annotated[list[float], Field(min_length=2, max_length=2)]
RecoveryFraction = Annotated[float, Field(gt=0, le=1)]


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    unit: Text
    direction: Literal["rising", "falling"]
    output: Text

    @property
    def sign(self):
        return 1 if self.direction == "rising" else -1


def distinct(values):
    if len(set(values)) != len(values):
        raise ValueError("Use distinct values")
    return values


class Region(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: Text
    nodes: list[Annotated[int, Field(ge=0)]] = Field(min_length=1)
    min_count: int = Field(ge=1)

    @model_validator(mode="after")
    def validate_membership(self):
        if self.name != self.name.strip():
            raise ValueError("Remove surrounding whitespace from the region name")
        if len(set(self.nodes)) != len(self.nodes):
            raise ValueError("Use distinct node indices within each region")
        if self.min_count > len(self.nodes):
            raise ValueError("min_count exceeds the number of nodes in this region")
        return self

    def coverage(self, times):
        valid = [times[i] for i in self.nodes if times[i] is not None]
        count = len(valid)
        eligible = count >= self.min_count
        return dict(
            count=count,
            missing=len(self.nodes) - count,
            eligible=eligible,
            median_ms=_finite(statistics.median(valid)) if eligible else None,
        )


class FieldRequest(Request):
    """Scalar IGB fields (e.g. calcium or Vm). Match unites exactly, unites_t must be ms.
    First crossing per level per node, linear between samples (rising a < L <= b,
    falling a > L >= b). Write times_ms (null if absent) and initial medians to a
    fresh workspace .json. No conversion. Optional named regions use distinct
    zero-based nodes. Per level, median_ms is null below min_count crossings."""

    paths: list[Text] = Field(min_length=1)
    levels: list[float] = Field(min_length=1)
    # Only omission disables aggregation. An explicit empty list is invalid.
    regions: list[Region] = Field(default_factory=list, min_length=1)

    _distinct = field_validator("paths", "levels")(distinct)

    @field_validator("regions")
    @classmethod
    def unique_regions(cls, regions):
        if len({region.name for region in regions}) != len(regions):
            raise ValueError("Use distinct region names")
        return regions


class BeatRequest(Request):
    """One beat per CSV group. Give time and signal columns, units, group_by ([] for one),
    reference (number or constant column per group). Relative times. Mean baseline [a,b),
    earliest peak [c,d] (rising max, falling min). Capture needs positive directed amplitude
    >= min_amplitude and a linear onset_level crossing in [onset_start,peak] (strict left,
    inclusive right). Recover fractions of amplitude toward baseline. Sustained stays
    recovered to end. Write durations from onset or null to a fresh workspace .json."""

    path: Text
    time: Text
    signal: Text
    group_by: list[Text]
    time_unit: Text
    reference: float | Text
    baseline_window: Window
    peak_window: Window
    onset_level: float
    onset_start: float
    min_amplitude: float = Field(ge=0)
    fractions: list[RecoveryFraction] = Field(min_length=1)
    recovery: Literal["first", "sustained"]

    _distinct = field_validator("group_by", "fractions")(distinct)

    @model_validator(mode="after")
    def validate_protocol(self):
        distinct([self.time, self.signal, *self.group_by])
        if self.reference in (self.time, self.signal):
            raise ValueError("Use a separate reference column")
        if (
            not self.baseline_window[0]
            < self.baseline_window[1]
            <= self.peak_window[0]
            <= self.peak_window[1]
        ):
            raise ValueError("Baseline [a,b) must precede peak window [c,d]")
        if self.onset_start > self.peak_window[1]:
            raise ValueError("onset_start follows the peak window")
        return self


REQUESTS = {"field_crossings": FieldRequest, "beat_measurements": BeatRequest}


def _finite(value):
    if not math.isfinite(value):
        raise ScienceError("Expected finite samples, times and measurements")
    return value


def _cross(t0, t1, a, b, level, sign, earliest=None):
    if sign * a < sign * level <= sign * b:
        if earliest is not None and t0 <= earliest <= t1:
            # Only the onset bracket containing the boundary needs an exact
            # comparison. Rounding first can discard a crossing at the start.
            left, right, lo, hi, target, start = (
                Fraction(str(x)) for x in (t0, t1, a, b, level, earliest)
            )
            at = left + (target - lo) * (right - left) / (hi - lo)
            return float(at) if at >= start else None
        if b == level:
            return t1
        fraction = (level - a) / _finite(b - a)
        return _finite(t0 + fraction * _finite(t1 - t0))
    return None


def _path(root, name):
    path = root / name
    if (
        ".." in path.parts
        or not path.is_relative_to(root)
        or path.resolve() != path
        or path.is_symlink()
    ):
        raise ScienceError("Use direct workspace paths without symlinks or parent traversal")
    return path


def _input(root, name):
    path = _path(root, name)
    if not path.is_file():
        raise ScienceError(f"Expected a regular file: {name}")
    return path


def _field(path, req):
    info = igb_info(path, strict_scalar=True)
    if info["quantity_unit"] != req.unit:
        raise ScienceError(
            f"{path.name}: header unit {info['quantity_unit']!r} must match {req.unit!r} exactly"
        )
    if info["frames"] < 2:
        raise ScienceError("Need at least two IGB frames")
    count = info["nodes"]
    for region in req.regions:
        if max(region.nodes) >= count:
            raise ScienceError(
                f"{path.name}: region {region.name!r} requires zero-based indices in [0, {count})"
            )
    origin, step = info["time_start_ms"], info["time_step_ms"]
    width = info["sample_bytes"]
    vectors = [[None] * count for _ in req.levels]
    previous, before = None, origin
    sign = req.sign
    with path.open("rb") as stream:
        digest = hashlib.sha256(stream.read(1024))
        for frame in range(info["frames"]):
            now = _finite(origin + frame * step)
            raw = stream.read(count * width)
            if len(raw) != count * width:
                raise ScienceError("Truncated IGB frame")
            digest.update(raw)
            values = array.array("f" if width == 4 else "d", raw)
            if (info["header"]["systeme"] == "little_endian") != (sys.byteorder == "little"):
                values.byteswap()
            if not all(map(math.isfinite, values)):
                raise ScienceError(f"Nonfinite IGB sample in frame {frame}")
            if previous is None:
                initial = _finite(statistics.median(values))
            else:
                if now <= before:
                    raise ScienceError("IGB clock must increase strictly")
                for i, (a, b) in enumerate(zip(previous, values)):
                    if sign * a < sign * b:
                        for level, times in zip(req.levels, vectors):
                            if times[i] is None:
                                times[i] = _cross(before, now, a, b, level, sign)
            previous, before = values, now
        if stream.read(1) or digest.hexdigest() != info["sha256"]:
            raise ScienceError("IGB changed during measurement")
    clock = dict(origin_ms=origin, step_ms=step, frames=info["frames"])
    source = {key: info[key] for key in ("path", "bytes", "sha256")}
    geometry = [int(info["header"][k]) for k in ("x", "y", "z")]
    crossings = []
    for level, times in zip(req.levels, vectors):
        row = dict(level=level, missing=times.count(None), times_ms=times)
        if req.regions:
            row["regions"] = {region.name: region.coverage(times) for region in req.regions}
        crossings.append(row)
    return source, dict(
        unit=req.unit,
        clock=clock,
        nodes=count,
        shape_xyz=geometry,
        initial_median=initial,
        crossings=crossings,
    )


def _groups(data, req):
    rows = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    header = next(rows, [])
    required = {req.time, req.signal, *req.group_by}
    offset_column = isinstance(req.reference, str)
    if offset_column:
        required.add(req.reference)
    missing = required.difference(header)
    if missing:
        raise ScienceError(f"Missing CSV columns: {sorted(missing)}")
    if len(set(header)) != len(header) or not all(h.strip() for h in header):
        raise ScienceError("Use distinct nonempty CSV headers")
    fixed_ref = None if offset_column else Decimal(str(req.reference))
    groups = {}
    for row in rows:
        if len(row) != len(header):
            raise ScienceError(f"Wrong field count at CSV line {rows.line_num}")
        fields = dict(zip(header, row))
        key = tuple(fields[c] for c in req.group_by)
        if not all(s.strip() for s in key):
            raise ScienceError(f"Empty group label at CSV line {rows.line_num}")
        try:
            # Subtract decimal clocks before rounding to binary. A common offset must
            # not push a sample on the boundary outside the requested window.
            ref = Decimal(fields[req.reference]) if offset_column else fixed_ref
            _finite(float(ref))
            t = _finite(float(Decimal(fields[req.time]) - ref))
            y = _finite(float(fields[req.signal]))
        except (ValueError, InvalidOperation) as exc:
            raise ScienceError(
                f"Check numeric reference, time and signal at CSV line {rows.line_num}"
            ) from exc
        reference, trace = groups.setdefault(key, (ref, []))
        if reference != ref:
            raise ScienceError(f"Reference changed within group {key}")
        if trace and t <= trace[-1][0]:
            raise ScienceError(f"Time must increase within group {key}")
        trace.append((t, y))
    if not groups:
        raise ScienceError("No CSV samples")
    return groups


def _first(trace, level, sign, start_index=0, earliest=None):
    for i in range(start_index, len(trace) - 1):
        t0, a = trace[i]
        t1, b = trace[i + 1]
        if earliest is not None and t1 < earliest:
            continue
        crossing = _cross(t0, t1, a, b, level, sign, earliest)
        if crossing is not None:
            return crossing
    return None


def _beat(req, group, ref, trace):
    sign = req.sign
    a, b = req.baseline_window
    c, d = req.peak_window
    base = [y for t, y in trace if a <= t < b]
    candidates = [i for i, (t, y) in enumerate(trace) if c <= t <= d]
    if not base or not candidates:
        raise ScienceError(f"Need samples in both baseline and peak windows for {group}")
    baseline = _finite(statistics.mean(base))
    index = max(candidates, key=lambda i: sign * trace[i][1])
    peak_time, peak = trace[index]
    amplitude = _finite(sign * (peak - baseline))
    onset = _first(trace[: index + 1], req.onset_level, sign, earliest=req.onset_start)
    reasons = []
    if amplitude <= 0 or amplitude < req.min_amplitude:
        reasons.append("insufficient_amplitude")
    if onset is None:
        reasons.append("missing_onset")
    recoveries = []
    if not reasons:
        for fraction in req.fractions:
            # At full recovery use the measured baseline exactly, including on plateaus.
            level = baseline if fraction == 1 else _finite(peak - sign * fraction * amplitude)
            start = index
            if req.recovery == "sustained":
                # Only a crossing after the last unrecovered sample can persist.
                start = next(
                    (i for i in range(len(trace) - 1, index, -1) if sign * trace[i][1] > sign * level),
                    index,
                )
            at = _first(trace, level, -sign, start)
            duration = None if at is None else _finite(at - onset)
            recoveries.append(dict(fraction=fraction, level=level, time=at, duration=duration))
    return dict(
        group=dict(zip(req.group_by, group)),
        reference=float(ref),
        samples=len(trace),
        baseline=baseline,
        peak_time=peak_time,
        peak=peak,
        amplitude=amplitude,
        onset=onset,
        captured=not reasons,
        capture_failures=reasons,
        recoveries=recoveries,
        complete=not reasons and all(r["time"] is not None for r in recoveries),
    )


def _run(root, operation, req):
    dest = _path(root, req.output)
    if dest.suffix != ".json" or SEAL_NAME in (p.casefold() for p in dest.parts) or dest.exists():
        raise ScienceError("Choose a fresh .json file outside reserved paths")
    ensure_writable(dest)
    if isinstance(req, FieldRequest):
        paths = [_input(root, name) for name in req.paths]
        distinct(paths)
        sources, records = zip(*(_field(path, req) for path in paths))
        for i, record in enumerate(records):
            record["source_index"] = i
        summary = dict(
            fields=len(records),
            levels=len(req.levels),
            missing=sum(x["missing"] for r in records for x in r["crossings"]),
        )
        if req.regions:
            summary.update(
                regions=len(req.regions),
                ineligible=sum(
                    not stats["eligible"]
                    for record in records
                    for level in record["crossings"]
                    for stats in level["regions"].values()
                ),
            )
    else:
        path = _input(root, req.path)
        paths = [path]
        raw = path.read_bytes()
        sources = [dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())]
        records = [_beat(req, k, ref, trace) for k, (ref, trace) in _groups(raw, req).items()]
        summary = dict(
            groups=len(records),
            captured=sum(r["captured"] for r in records),
            complete=sum(r["complete"] for r in records),
        )
    if any(fingerprint(p) != s for p, s in zip(paths, sources)):
        raise ScienceError("Source changed during analysis")
    for path, source in zip(paths, sources):
        source["path"] = str(path.relative_to(root))
    method = operation + "-v1"
    options = req.model_dump(exclude={"path", "paths", "output"}, exclude_unset=True)
    rules = dict(
        crossing="first directed linear crossing, strict left and inclusive right", missing="null"
    )
    if isinstance(req, FieldRequest):
        rules.update(time="org_t (default 0) + frame index * inc_t in ms")
        if req.regions:
            rules["regions"] = (
                "Zero-based nodes per field and level. Median of non-null times in ms "
                "when count >= min_count, otherwise null."
            )
    else:
        rules.update(
            time="relative to reference",
            baseline="sample mean [start,end)",
            peak="earliest directional extremum [start,end]",
            amplitude="peak minus baseline for rising, baseline minus peak for falling",
            capture="positive directed amplitude >= minimum and onset in [onset_start,peak]",
            recovery="opposite crossing at a fraction of the return from peak to baseline",
            duration="recovery minus onset",
            sustained="recovered from right endpoint through final sample",
        )
    data = dict(
        method=method, rules=rules, parameters=options, sources=sources, summary=summary, records=records
    )
    encoded = json.dumps(data, allow_nan=False, separators=(",", ":")).encode() + b"\n"
    dest.parent.mkdir(parents=True, exist_ok=True)
    ensure_writable(_path(root, req.output))
    with dest.open("xb") as f:
        f.write(encoded)
    artifact = fingerprint(dest)
    if artifact["sha256"] != hashlib.sha256(encoded).hexdigest():
        raise ScienceError("Output changed during publication")
    return dict(ok=True, method=method, summary=summary, measurement_artifact=artifact)


def measure(root: Path, operation: str, options: dict) -> dict:
    """Both frontends use exactly this validation and dispatch path."""
    if operation not in REQUESTS:
        return {"ok": False, "error": "Choose field_crossings or beat_measurements"}
    try:
        return _run(root.resolve(strict=True), operation, REQUESTS[operation].model_validate(options))
    except ValidationError as exc:
        problem = exc.errors(include_input=False, include_url=False)[0]
        message = f"{'.'.join(map(str, problem['loc'])) or 'options'}: {problem['msg']}"
    except (ValueError, OSError, RuntimeError, ArithmeticError, csv.Error) as exc:
        message = str(exc)
    return {"ok": False, "error": " ".join(message.split())[:240]}
