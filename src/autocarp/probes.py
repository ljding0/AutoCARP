"""Selected scalar Vm probes, without simulator, worker, or whole-field activation.

Upstream basis (openCARP v20.0 distribution, carputils source SHA256):
carpio/igb.py read, 0bdad7997596f2b28d2962f1495ae2d93150988e8f1ce974903a3b54f9f3abcc
tuning.py CVtuning.measureCV, d5c9ddb765bd82452ddc2c6e2b534b5da7d81efb85d921124be60d0d0ea1e61e
We use the IGB clock and distance / arrival delay convention. Unlike tuneCV's
averaged sites and simulator LATs, we interpolate recorded samples at nodes.
"""
import csv
import json
import math
from pathlib import Path
import struct

from autocarp.science import ScienceError, fingerprint, igb_info, read_points
from autocarp.study_contract import ensure_writable


def _read(path, info, nodes):
    endian = "<" if info["header"]["systeme"] == "little_endian" else ">"
    sample = struct.Struct(endian + ("f" if info["sample_bytes"] == 4 else "d"))
    traces = [[] for _ in nodes]
    times = []
    with path.open("rb") as stream:
        for i in range(info["frames"]):
            time = info["time_start_ms"] + i * info["time_step_ms"]
            if not math.isfinite(time) or (times and time <= times[-1]):
                raise ScienceError("Recording clock must increase strictly")
            times.append(time)
            for node, values in zip(nodes, traces):
                stream.seek(1024 + (i * info["nodes"] + node) * sample.size)
                raw = stream.read(sample.size)
                if len(raw) != sample.size:
                    raise ScienceError("Incomplete IGB sample")
                value, = sample.unpack(raw)
                if not math.isfinite(value):
                    raise ScienceError(f"Nonfinite Vm at node {node}, frame {i}")
                values.append(value)
    return times, traces


def _arrival(node, times, values, threshold):
    for i, (a, b) in enumerate(zip(values, values[1:])):
        if a < threshold <= b:
            fraction = (threshold - a) / (b - a)
            return times[i] + fraction * (times[i+1] - times[i])
    raise ScienceError(f"No observed upward crossing of {threshold} mV at node {node}")


def _plot(path, nodes, times, traces, threshold, arrivals):
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (1200, 650 + 30 * len(nodes)), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=19)
    low = min(map(min, traces))
    high = max(map(max, traces))
    pad = (high - low) * 0.06 or 1
    low, high = low - pad, high + pad

    def x(t):
        return 110 + 1020 * (t - times[0]) / (times[-1] - times[0])

    def y(v):
        return 550 - 480 * (v - low) / (high - low)

    def label(pos, text, anchor="mm"):
        draw.text(pos, text, font=font, fill="#17283b", anchor=anchor)

    label((110, 30), "Vm (mV)", "lm")
    label((620, 615), "Recording time (ms)")
    for i in range(6):
        v = low + i * (high - low) / 5
        t = times[0] + i * (times[-1] - times[0]) / 5
        draw.line((110, y(v), 1130, y(v)), "#dbe1e9")
        label((98, y(v)), f"{v:.5g}", "rm")
        label((x(t), 576), f"{t:.10g}")
    draw.line((110, 70, 110, 550, 1130, 550), "#17283b", 2)
    if threshold is not None:
        draw.line((110, y(threshold), 1130, y(threshold)), "#667381", 2)
        label((1130, 30), f"First upward crossing at {threshold:g} mV", "rm")
    for i, (node, trace) in enumerate(zip(nodes, traces)):
        color = f"hsl({(i * 137 + 210) % 360}, 80%, 35%)"
        draw.line([(x(t), y(v)) for t, v in zip(times, trace)], color, 3)
        caption = f"Node {node}"
        if arrivals:
            draw.circle((x(arrivals[i]), y(threshold)), 6, color)
            caption += f"    activation {arrivals[i]:.10g} ms"
        row = 649 + 30 * i
        draw.line((110, row, 165, row), color, 4)
        label((180, row), caption, "lm")
    image.save(path)


def probe_recording(recording_path, output_dir, nodes, threshold_mv=None,
                    coordinates=None, coordinate_unit=None, points_path=None):
    """Export selected traces. Supplying geometry requests ordered pair speeds."""
    path = Path(recording_path).expanduser().resolve(strict=True)
    output = ensure_writable(output_dir)
    if output.exists():
        raise ScienceError("Choose a new output directory")
    info = igb_info(path, strict_scalar=True)
    if info["quantity_unit"] != "mV" or info["frames"] < 2:
        raise ScienceError("Require explicit Vm units mV and at least two frames")
    if not nodes or any(type(n) is not int or not 0 <= n < info["nodes"] for n in nodes):
        raise ScienceError("Select valid zero-based node indices")
    if len(set(nodes)) != len(nodes):
        raise ScienceError("Select distinct nodes")
    if threshold_mv is not None and not math.isfinite(threshold_mv):
        raise ScienceError("Provide a finite threshold in mV")

    result = {"source": info, "nodes": nodes, "threshold_mv": threshold_mv}
    if any(v is not None for v in (coordinates, coordinate_unit, points_path)):
        if threshold_mv is None or len(nodes) < 2 or coordinate_unit not in ("um", "mm", "cm", "m"):
            raise ScienceError("Speed requires threshold_mv, ordered nodes and explicit coordinate_unit um/mm/cm/m")
        if (coordinates is None) == (points_path is None):
            raise ScienceError("Supply either ordered XYZ coordinates or one corresponding .pts mesh")
        if points_path is not None:
            try:
                points = read_points(points_path)
            except (StopIteration, ValueError) as error:
                raise ScienceError("Invalid .pts mesh") from error
            if len(points) != info["nodes"]:
                raise ScienceError("Mesh and IGB node counts differ")
            coordinates = [points[n] for n in nodes]
            result["mesh_source"] = fingerprint(points_path)
        if len(coordinates) != len(nodes) or any(
            len(p) != 3 or not all(math.isfinite(c) for c in p) for p in coordinates
        ):
            raise ScienceError("Supply one finite XYZ triple per selected node, in order")
        result.update(coordinates=coordinates, coordinate_unit=coordinate_unit)

    times, traces = _read(path, info, nodes)
    arrivals = []
    if threshold_mv is not None:
        arrivals = [_arrival(n, times, v, threshold_mv) for n, v in zip(nodes, traces)]
        result.update(activation_ms=arrivals, definition="First upward crossing (previous < threshold <= current), linear interpolation.")
    if coordinates is not None:
        factor = {"um": .001, "mm": 1, "cm": 10, "m": 1000}[coordinate_unit]
        result["segments"] = []
        result["limitation"] = "Apparent straight-line speed. Verify a common wavefront, beat and propagation direction."
        for i in range(1, len(nodes)):
            distance = math.dist(coordinates[i-1], coordinates[i]) * factor
            delay = arrivals[i] - arrivals[i-1]
            if not (0 < distance < math.inf and 0 < delay < math.inf and math.isfinite(distance / delay)):
                raise ScienceError("Speed requires separated points and increasing arrival times in probe order")
            result["segments"].append({"nodes": nodes[i-1:i+1], "distance_mm": distance,
                                       "delay_ms": delay, "speed_m_per_s": distance / delay})

    output.mkdir(parents=True, exist_ok=False)
    with (output / "traces.csv").open("x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["time_ms", *(f"node_{n}_mV" for n in nodes)])
        writer.writerows(zip(times, *traces))
    _plot(output / "traces.png", nodes, times, traces, threshold_mv, arrivals)
    result["artifacts"] = {name: str(output / name) for name in ("traces.csv", "traces.png", "probes.json")}
    (output / "probes.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    return result
