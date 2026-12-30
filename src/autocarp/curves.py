"""Offline restitution and voltage-clamp curves with explicit input conventions."""

import csv
import hashlib
import io
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Literal

from PIL import Image, ImageDraw
from pydantic import BaseModel, ConfigDict, ValidationError

from autocarp.measurements import Text, Window, _input, _path
from autocarp.science import restitution_summary
from autocarp.study_contract import ensure_writable


class Curve(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)
    path: Text
    output_dir: Text


class Restitution(Curve):
    """Fit APD90 vs preceding DI in ms. Use CSV di_ms,apd90_ms or bench
    AP statistics (premature beats only). Optional inclusive DI window.
    Writes points, adjacent slopes, OLS fit, PNG and provenance in a new directory."""

    format: Literal["csv", "bench"]
    di_window_ms: Window | None = None


class Clamp(Curve):
    """Reduce long CSV voltage_mv,time_ms,current (one trace per command voltage)
    over an inclusive time window. Signed sample min/max or arithmetic mean.
    Writes I-V CSV, PNG and provenance in a new directory."""

    current_unit: Literal["pA/pF", "uA/cm2", "pA", "nA", "A/F"]
    window_ms: Window
    statistic: Literal["min", "max", "mean"]


REQUESTS = {"restitution_slope": Restitution, "clamp_iv": Clamp}


def _csv(data, names):
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig")), strict=True)
    header = next(reader, [])
    if len(set(header)) != len(header) or set(header) != set(names):
        raise ValueError("Expected CSV columns " + ", ".join(names))
    indices = [header.index(k) for k in names]
    for row in reader:
        if len(row) != len(names):
            raise ValueError(f"Malformed row {reader.line_num}")
        values = [float(row[i]) for i in indices]
        if not all(map(math.isfinite, values)):
            raise ValueError("Nonfinite sample")
        yield values


def _window(window):
    if window[0] > window[1]:
        raise ValueError("Window start must not exceed its end")
    return window


def _fit(req, path, data):
    if req.format == "bench":
        table = restitution_summary(path)
        rows = zip(table["di_ms"], table["apd90_ms"], strict=True)
    else:
        rows = _csv(data, ["di_ms", "apd90_ms"])
    points = []
    for di, apd in rows:
        if di < 0 or apd <= 0:
            raise ValueError("DI must be nonnegative and APD positive")
        if (
            req.di_window_ms is None
            or _window(req.di_window_ms)[0] <= di <= req.di_window_ms[1]
        ):
            points.append((di, apd))
    points.sort()
    if len(points) < 2 or len({x for x, _ in points}) != len(points):
        raise ValueError(
            "Need at least two points and unique DI values. Separate replicates first"
        )
    x, y = zip(*points)
    fit = statistics.linear_regression(x, y)
    slopes = [(b - a) / (v - u) for (u, a), (v, b) in zip(points, points[1:])]
    summary = dict(
        ols_slope=fit.slope, intercept_ms=fit.intercept, max_adjacent_slope=max(slopes)
    )
    return (
        ["di_ms", "apd90_ms", "slope_to_next"],
        [(*p, s) for p, s in zip(points, slopes + [None], strict=True)],
        summary,
    )


def _iv(req, data):
    start, end = _window(req.window_ms)
    traces = defaultdict(list)
    for voltage, t, current in _csv(data, ["voltage_mv", "time_ms", "current"]):
        trace = traces[voltage]
        if trace and t <= trace[-1][0]:
            raise ValueError(
                "Times must increase within each voltage. Separate sweeps first"
            )
        trace.append((t, current))
    if len(traces) < 2:
        raise ValueError("Need at least two command voltages")
    reduce = {"min": min, "max": max, "mean": statistics.fmean}[req.statistic]
    rows = []
    for voltage, trace in sorted(traces.items()):
        samples = [i for t, i in trace if start <= t <= end]
        if not samples or trace[0][0] > start or trace[-1][0] < end:
            raise ValueError(f"Incomplete window at {voltage} mV")
        rows.append((voltage, reduce(samples), len(samples)))
    return (
        ["voltage_mv", "current", "sample_count"],
        rows,
        dict(current_unit=req.current_unit, statistic=req.statistic),
    )


def _plot(rows, req):
    image = Image.new("RGB", (860, 480), "white")
    draw = ImageDraw.Draw(image)
    x, y, _ = zip(*rows)

    def scale(value, values, size):
        lo, hi = min(values), max(values)
        return size * (value - lo) / (hi - lo) if hi != lo else size / 2

    points = [(95 + scale(a, x, 710), 400 - scale(b, y, 325)) for a, b, _ in rows]
    draw.line([(95, 65), (95, 400), (810, 400)], fill="#263748", width=2)
    for i in range(6):
        for values, loc in [(x, (95 + 142 * i, 418)), (y, (48, 400 - 65 * i))]:
            draw.text(
                loc,
                f"{min(values) + (max(values) - min(values)) * i / 5:.5g}",
                fill="black",
                anchor="mm",
                font_size=14,
            )
    labels = (
        ("Command voltage (mV)", f"{req.statistic} current ({req.current_unit})")
        if isinstance(req, Clamp)
        else ("Preceding DI (ms)", "APD90 (ms)")
    )
    draw.text((450, 452), labels[0], anchor="mm", fill="black", font_size=18)
    draw.text((85, 22), labels[1], fill="black", font_size=18)
    draw.line(points, fill="#095774", width=3)
    for a, b in points:
        draw.ellipse((a - 3, b - 3, a + 3, b + 3), fill="#a73610")
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def _export(root, operation, req):
    path = _input(root, req.path)
    folder = _path(root, req.output_dir)
    ensure_writable(folder)
    if folder.exists() or not folder.parent.is_dir():
        raise ValueError("Choose a fresh directory inside an existing workspace folder")
    if path.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("Input exceeds 16 MiB")
    data = path.read_bytes()
    columns, rows, summary = (
        _iv(req, data) if isinstance(req, Clamp) else _fit(req, path, data)
    )
    if any(not math.isfinite(v) for row in rows for v in row if v is not None):
        raise ValueError("Nonfinite curve result")
    summary["points"] = len(rows)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(columns)
    writer.writerows(rows)
    table = buf.getvalue().encode()
    png = _plot(rows, req)
    sha = lambda b: hashlib.sha256(b).hexdigest()
    record = dict(
        method=operation + "-v1",
        parameters=req.model_dump(),
        source_sha256=sha(data),
        summary=summary,
        columns=columns,
        rows=rows,
        files={"curve.csv": sha(table), "curve.png": sha(png)},
    )
    payload = json.dumps(record, allow_nan=False, sort_keys=True).encode()
    if path.read_bytes() != data:
        raise ValueError("Input changed during analysis")
    folder.mkdir()
    for name, content in (
        ("curve.csv", table),
        ("curve.png", png),
        ("curve.json", payload),
    ):
        dest = _path(root, str(folder / name))
        with dest.open("xb") as f:
            f.write(content)
        if dest.read_bytes() != content:
            raise ValueError("Curve export verification failed")
    return dict(
        ok=True,
        summary=summary,
        artifact=str(folder.relative_to(root) / "curve.json"),
        sha256=sha(payload),
    )


def analyze(root: Path, operation, options):
    try:
        if operation not in REQUESTS:
            raise ValueError("Unknown curve operation")
        return _export(
            root.resolve(strict=True),
            operation,
            REQUESTS[operation].model_validate(options),
        )
    except ValidationError as exc:
        problem = exc.errors(include_input=False)[0]
        return dict(ok=False, error=f"{problem['loc']}: {problem['msg']}"[:180])
    except (ValueError, OSError, ArithmeticError, csv.Error, RuntimeError) as exc:
        return dict(ok=False, error=str(exc)[:180])
