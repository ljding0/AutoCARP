"""Versioned conventions for the two existing bench Vm analyses."""

PACED_APD = "bench-vm-stimulus-threshold-sustained-v1"
MANAGED_APD = "bench-vm-max-dvdt-first-recovery-v1"


def paced_definition():
    return {
        "id": PACED_APD,
        "units": {"time": "ms", "voltage": "mV"},
        "time_basis": {
            "trace": "Recorded bench time since simulation start",
            "stimulus_ms": "Same origin as trace time",
            "onset_ms": "Relative to the scheduled stimulus",
            "apd80_ms": "Duration after onset",
            "apd90_ms": "Duration after onset",
        },
        "window": "[-10, BCL - 10] ms relative to stimulus, clipped to saved samples",
        "baseline": "Mean of saved samples in [-10, 0) ms relative to stimulus",
        "peak": "Earliest saved maximum in [0, 30] ms relative to stimulus",
        "onset": "First upward crossing of -20 mV between stimulus and peak",
        "capture": "Amplitude >= 70 mV and onset present",
        "sampling": "Use saved times and linear crossings, strict before and inclusive after",
        "recovery": "First post-peak downward crossing at peak minus 80% or 90% of amplitude that stays at or below the level through the last sample in the window",
        "availability": "Unavailable measurements are null. A clipped window cannot establish recovery beyond the data.",
    }


def managed_definition():
    return {
        "id": MANAGED_APD,
        "units": {"time": "ms", "voltage": "mV"},
        "time_basis": {
            "trace": "Recorded bench clock",
            "start_ms": "Same origin as trace time",
            "peak_time_ms": "Same origin as trace time",
            "activation_ms": "Same origin as trace time",
            "repolarization90_ms": "Same origin as trace time",
            "apd90_ms": "Duration after activation",
        },
        "window": "Complete half-open BCL intervals starting at the first recorded BCL boundary, with at least three saved samples",
        "baseline": "First saved sample in the window",
        "peak": "Earliest saved maximum across the window",
        "onset": "Midpoint of the two saved times at the first maximum dV/dt",
        "capture": "APD90 requires peak minus baseline > 40 mV and a recovery crossing",
        "sampling": "Use actual saved times and linearly interpolate recovery, strict before and inclusive after",
        "recovery": "First post-peak downward crossing at baseline plus 10% of amplitude",
        "availability": "Incomplete windows are excluded and unavailable APD90 is null",
    }


def compatibility(required, available):
    if required is None:
        return {"status": "unspecified", "available": available}
    return {
        "status": "match" if required == available else "unresolved",
        "required": required,
        "available": available,
    }
