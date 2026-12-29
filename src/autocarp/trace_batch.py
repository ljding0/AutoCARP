"""One-pass measurements of named numeric CSV traces on their native clock."""
import csv
from hashlib import sha256
import io
import math
from pathlib import Path

from autocarp.science import ScienceError


def _number(x):
    try:
        if not isinstance(x, bool) and math.isfinite(float(x)):
            return float(x)
    except (TypeError, ValueError, OverflowError):
        pass
    raise ScienceError(f"Expected finite numeric value, got {x!r}")


def _measure(clock, values, threshold):
    low = values.index(min(values))
    high = values.index(max(values))
    areas = ((b - a) * (y / 2 + z / 2)
             for a, b, y, z in zip(clock, clock[1:], values, values[1:]))
    integral = _number(math.fsum(areas))
    result = dict(min=values[low], min_time=clock[low], max=values[high],
                  max_time=clock[high], integral=integral,
                  mean=_number(integral / _number(clock[-1] - clock[0])))
    if threshold is not None:
        for direction in ("rising", "falling"):
            times = []
            for i, (y, z) in enumerate(zip(values, values[1:])):
                if (y < threshold <= z if direction == "rising" else y > threshold >= z):
                    fraction = (threshold - y) / _number(z - y)
                    times.append(clock[i] + fraction * (clock[i + 1] - clock[i]))
            result[direction] = times
    return result


def trace_batch(path, opts):
    """No resampling, unit conversion, or inferred thresholds."""
    unknown = opts.keys() - {"group_by", "files", "time", "time_unit", "signals", "thresholds", "output"}
    if unknown:
        raise ScienceError(f"Unknown trace-batch options: {sorted(unknown)}")
    groups = opts.get("group_by", [])
    time, unit = opts.get("time"), opts.get("time_unit")
    signals = opts.get("signals")
    thresholds = opts.get("thresholds", {})
    if (not isinstance(signals, dict) or not signals or
            not all(isinstance(x, str) and x.strip() for x in (time, unit, *signals, *signals.values()))
            or time in signals or not isinstance(thresholds, dict) or thresholds.keys() - signals.keys()):
        raise ScienceError("Specify time, time_unit, signals {column:unit} and thresholds by signal")
    thresholds = {k: _number(v) for k, v in thresholds.items()}
    if (not isinstance(groups, list) or any(not isinstance(g, str) or not g.strip() for g in groups)
            or len(set(groups)) != len(groups) or set(groups).intersection([time, *signals])):
        raise ScienceError("group_by requires distinct label columns")
    records = []
    for file in _files(path, opts.get("files")):
        name = file.name
        data = file.read_bytes()
        reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
        header = next(reader, [])
        keys = [time, *signals]
        if len(set(header)) != len(header) or set(keys + groups) - set(header):
            raise ScienceError(f"{name}: duplicate or missing headers, found {header}")
        indices = {k: header.index(k) for k in keys + groups}
        tables = {}
        for row in reader:
            if len(row) != len(header):
                raise ScienceError(f"{name}:{reader.line_num}: wrong field count")
            label = tuple(row[indices[k]] for k in groups)
            if any(not x.strip() for x in label):
                raise ScienceError(f"{name}:{reader.line_num}: empty label")
            if label not in tables:
                tables[label] = {k: [] for k in keys}
            for k in keys:
                tables[label][k].append(_number(row[indices[k]]))
        if not tables:
            raise ScienceError(f"{name}: no data")
        digest = sha256(data).hexdigest()
        for label, columns in tables.items():
            clock = columns.pop(time)
            if len(clock) < 2 or any(a >= b for a, b in zip(clock, clock[1:])):
                raise ScienceError(f"{name} {label}: require at least two strictly increasing times")
            records.append(dict(file=name, sha256=digest, group=dict(zip(groups, label)),
                                samples=len(clock), start=clock[0], end=clock[-1],
                                measurements={k: _measure(clock, v, thresholds.get(k))
                                              for k, v in columns.items()}))
    return dict(method="trace-batch-v1", time=time, time_unit=unit, signals=signals,
                group_by=groups, thresholds=thresholds, records=records)


def _files(path, names):
    root = Path(path)
    if names is None and root.is_file():
        root, names = root.parent, [root.name]
    if (not isinstance(names, list) or not names or
            any(not isinstance(n, str) or Path(n).name != n or n in ("", "..") for n in names)
            or len(set(names)) != len(names)):
        raise ScienceError("Supply a file or directory with distinct files (basenames)")
    for name in names:
        file = root / name
        if file.is_symlink() or not file.is_file():
            raise ScienceError(f"{name}: expected regular file")
        yield file


def activation_batch(path, opts):
    """Store full per-node vectors outside the response."""
    from autocarp.science import activation_times, igb_info
    if opts.keys() - {"threshold_mv", "files", "output"} or not opts.get("output"):
        raise ScienceError("Specify threshold_mv, fresh output JSON and optional files")
    threshold = _number(opts.get("threshold_mv"))
    records = []
    for file in _files(path, opts.get("files")):
        info = igb_info(file, strict_scalar=True)
        if info["frames"] < 2:
            raise ScienceError("Need at least two frames")
        record = activation_times(file, threshold)
        if info != record["source"]:
            raise ScienceError("IGB source changed")
        records.append(record)
    return dict(method="activation-batch-v1", records=records)
