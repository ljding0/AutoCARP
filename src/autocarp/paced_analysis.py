"""Opt-in voltage analysis using the shared directed-crossing definitions."""

from bisect import bisect_left, bisect_right
from dataclasses import dataclass

from typing import Annotated, Literal
from pydantic import Field

from autocarp.apd_conventions import PACED_APD, compatibility, paced_definition
from autocarp.measurements import _beat
from autocarp.pacing import Pacing


COMMON = ("GNa", "GKr", "GKs", "Gto")
CONDUCTANCES = {
    "DrouhardRoberge": ("GNa", "Gsi"),
    "Courtemanche": (*COMMON, "GCaL"),
    "tenTusscherPanfilov": (*COMMON, "GCaL"),
    "OHara": (*COMMON, "GNaL"),
}


class PacedAnalysis(Pacing):
    """Run openCARP bench once per condition. Creates output_dir with cell_header.txt,
    cell.t.bin, cell.Vm.bin and receipt.json. For --imp-par GKr*0.8 use
    scales={"GKr":0.8} alone. DrouhardRoberge: GNa/Gsi. Others: GNa/GKr/GKs/Gto
    plus GNaL (OHara) or GCaL. Returns beats (ms, mV, stim uA/cm^2). Mean [-10,0),
    earliest peak [0,30], capture if rise >=70 and rising -20 by peak. Sustained
    APD80/90 from interpolated onset to recovery by BCL-10 or trace end. Null if unavailable."""

    model: Literal["DrouhardRoberge", "Courtemanche", "tenTusscherPanfilov", "OHara"]
    scales: dict[str, Annotated[float, Field(ge=0.01, le=10)]] = Field(
        default=None, min_length=1, max_length=5
    )

    required_measurement_convention: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
        description="Exact APD convention ID. An unsupported ID retains validated raw traces without beat metrics.",
    )

    def flags(self):
        allowed = CONDUCTANCES[self.model]
        if self.scales is not None and (
            self.gna_scale is not None or self.gsi_scale is not None
        ):
            raise ValueError("Use scales or legacy multipliers separately")
        if (self.gsi_scale is not None and "Gsi" not in allowed) or any(
            name not in allowed for name in self.scales or {}
        ):
            raise ValueError(
                f"{self.model} supports {', '.join(allowed)}. Use native bench for other parameters"
            )
        flags = super().flags()
        if self.scales:
            flags[-4:-4] = [
                "--imp-par",
                ",".join(f"{k}*{v}" for k, v in self.scales.items()),
            ]
        return flags


@dataclass(frozen=True)
class _Convention:
    sign: int = 1
    baseline_window: tuple = (-10, 0)
    peak_window: tuple = (0, 30)
    onset_start: float = 0
    onset_level: float = -20
    min_amplitude: float = 70
    fractions: tuple = (0.8, 0.9)
    recovery: str = "sustained"
    group_by: tuple = ()


def beats(t, vm, params):
    convention = _Convention()
    results = []
    for i in range(params.numstim):
        stimulus = params.stim_start_ms + i * params.bcl_ms
        end = stimulus + params.bcl_ms - 10
        lo = bisect_left(t, stimulus - 10)
        hi = bisect_right(t, end)
        trace = [(t[j] - stimulus, vm[j]) for j in range(lo, hi)]
        row = dict(
            beat=i + 1,
            stimulus_ms=stimulus,
            clipped=stimulus - 10 < t[0] or end > t[-1],
            baseline_mv=None,
            peak_mv=None,
            amplitude_mv=None,
            onset_ms=None,
            captured=None,
            apd80_ms=None,
            apd90_ms=None,
            complete=False,
        )
        results.append(row)
        if not any(x < 0 for x, _ in trace):
            row["reason"] = "missing_baseline"
            continue
        if not any(0 <= x <= 30 for x, _ in trace):
            row["reason"] = "missing_peak_window"
            continue
        m = _beat(convention, (), stimulus, trace)
        row.update(
            baseline_mv=m["baseline"],
            peak_mv=m["peak"],
            amplitude_mv=m["amplitude"],
            captured=m["captured"],
            onset_ms=m["onset"] if m["captured"] else None,
            complete=m["complete"],
        )
        if m["captured"]:
            row["apd80_ms"], row["apd90_ms"] = [r["duration"] for r in m["recoveries"]]
        if not row["complete"]:
            row["reason"] = (
                ",".join(m["capture_failures"]) or "missing_sustained_recovery"
            )
    return results


def measure(t, vm, params):
    match = compatibility(getattr(params, "required_measurement_convention", None), PACED_APD)
    result = {
        "trace_validation": "passed",
        "measurement_convention": paced_definition(),
        "measurement_compatibility": match,
    }
    if match["status"] == "unresolved":
        result["measurement_action"] = (
            "Keep the validated raw trace. Analyze it with the required convention or report "
            "which measurements remain unresolved."
        )
    else:
        result["beats"] = beats(t, vm, params)
    return result
