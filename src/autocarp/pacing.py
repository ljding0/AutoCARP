"""Explicit, workspace-local openCARP bench single-cell pacing."""

import hashlib
import json
import math
import os
from pathlib import Path
import stat
import struct
import subprocess
import time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Pacing(BaseModel):
    """Run openCARP bench in a new workspace child directory. Times in ms, stim_curr in
    uA/cm^2. Optional scales multiply GNa/Gsi. Retains cell_header.txt, binary traces
    and receipt.json. Returns time and Vm paths, extrema and hashes."""

    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    output_dir: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
    model: Literal["DrouhardRoberge"]
    bcl_ms: float = Field(ge=50, le=5000)
    numstim: int = Field(ge=1, le=20)
    duration_ms: float = Field(ge=10, le=10000)
    dt_ms: float = Field(ge=0.001, le=1)
    dt_out_ms: float = Field(ge=0.01, le=10)
    stim_start_ms: float = Field(ge=0, le=100)
    stim_curr: float = Field(ge=0, le=200)
    stim_dur_ms: float = Field(ge=0.1, le=20)
    gna_scale: float = Field(default=None, ge=0.01, le=10)
    gsi_scale: float = Field(default=None, ge=0.01, le=10)

    def flags(self):
        if (
            self.stim_start_ms + (self.numstim - 1) * self.bcl_ms + self.stim_dur_ms
            > self.duration_ms
        ):
            raise ValueError("Duration must include all requested stimulus pulses")
        ratio = self.dt_out_ms / self.dt_ms
        if ratio < 1 or not math.isclose(ratio, round(ratio), abs_tol=1e-10):
            raise ValueError("dt_out_ms must be a positive integer multiple of dt_ms")
        args = ["--imp", self.model]
        for flag in (
            "bcl",
            "numstim",
            "duration",
            "dt",
            "dt-out",
            "stim-start",
            "stim-curr",
            "stim-dur",
        ):
            key = flag.replace("-", "_")
            value = getattr(
                self, key if key in ("numstim", "stim_curr") else key + "_ms"
            )
            args.extend(["--" + flag, str(value)])
        scales = [
            f"{k}*{v}"
            for k, v in (("GNa", self.gna_scale), ("Gsi", self.gsi_scale))
            if v is not None
        ]
        if scales:
            args.extend(["--imp-par", ",".join(scales)])
        return args + ["--bin", "--validate", "--no-trace", "--fout=cell"]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_file(path, limit):
    with os.fdopen(
        os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb"
    ) as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError("Expected regular bench output")
        data = f.read(limit + 1)
        if len(data) > limit:
            raise ValueError("Oversized bench output")
        return data


def traces(folder, params, *, analyze=False):
    header = read_file(folder / "cell_header.txt", 65536)
    lines = header.decode("ascii").splitlines()
    if not lines or lines[0].split()[:1] != ["0"]:
        raise ValueError("Expected little-endian bench header")
    samples = {}
    files = {"cell_header.txt": digest(header)}
    for field in ("t", "Vm"):
        name = f"cell.{field}.bin"
        rows = [line.split() for line in lines[1:] if line.split()[:1] == [name]]
        if len(rows) != 1 or len(rows[0]) != 4 or rows[0][1:3] != ["Real", "8"]:
            raise ValueError(f"Invalid header entry for {name}")
        data = read_file(folder / name, 8 * 1000002)
        if len(data) != 8 * int(rows[0][3]) or len(data) < 16:
            raise ValueError(f"Invalid sample count for {name}")
        files[name] = digest(data)
        values = [v for (v,) in struct.iter_unpack("<d", data)]
        if not all(map(math.isfinite, values)):
            raise ValueError(f"Nonfinite samples in {name}")
        samples[field] = values
    t, vm = samples["t"], samples["Vm"]
    if (
        len(t) != len(vm)
        or abs(t[-1] - params.duration_ms) >= params.dt_out_ms + 1e-7
        or t[-1] > params.duration_ms + 1e-6
        or any(
            not math.isclose(v, i * params.dt_out_ms, abs_tol=1e-6)
            for i, v in enumerate(t)
        )
    ):
        raise ValueError("Trace clock or length disagrees with requested protocol")
    result = dict(
        samples=len(t),
        start_ms=t[0],
        end_ms=t[-1],
        min_mV=min(vm),
        max_mV=max(vm),
        dtype="float64-le",
        time_ms=f"{folder.name}/cell.t.bin",
        vm_mV=f"{folder.name}/cell.Vm.bin",
        sha256=files,
    )

    if analyze:
        from autocarp.paced_analysis import measure

        result.update(measure(t, vm, params))
    return result


def pace(root: Path, arguments, *, analyze=False):
    try:
        if analyze:
            from autocarp.paced_analysis import PacedAnalysis
            params = PacedAnalysis.model_validate(arguments)
        else:
            params = Pacing.model_validate(arguments)
        flags = params.flags()
        exe = Path(os.environ.get("AUTOCARP_BENCH", ""))
        if not exe.is_absolute() or not exe.is_file() or not os.access(exe, os.X_OK):
            raise ValueError(
                "Set AUTOCARP_BENCH to a trusted absolute bench executable"
            )
        executable_hash = digest(read_file(exe.resolve(strict=True), 128 << 20))
        folder = root.resolve(strict=True) / params.output_dir
        folder.mkdir(mode=0o700)
        started = time.monotonic()
        proc = subprocess.run(
            [str(exe), *flags],
            cwd=folder,
            timeout=45,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        elapsed = time.monotonic() - started
        if proc.returncode:
            raise ValueError(
                f"bench exited {proc.returncode}. Check executable, parameters and libraries"
            )
        if folder.is_symlink() or folder.resolve() != folder:
            raise ValueError("Output directory changed")
        trace = traces(folder, params, analyze=analyze)
        receipt = dict(
            parameters=params.model_dump(exclude_none=True),
            flags=flags,
            executable_sha256=executable_hash,
            seconds=elapsed,
            trace=trace,
        )
        data = json.dumps(receipt, sort_keys=True, allow_nan=False).encode()
        with (folder / "receipt.json").open("xb") as file:
            file.write(data)
        return dict(
            ok=True,
            receipt=f"{folder.name}/receipt.json",
            receipt_sha256=digest(data),
            **trace,
        )
    except ValidationError as exc:
        e = exc.errors(include_input=False)[0]
        return dict(ok=False, error=f"{str(e['loc'])[:80]}: {e['msg'][:120]}")
    except FileExistsError:
        return dict(ok=False, error="Use a fresh output_dir")
    except subprocess.TimeoutExpired:
        return dict(ok=False, error="bench exceeded 45 seconds")
    except (OSError, UnicodeError, ArithmeticError):
        return dict(
            ok=False, error="Check bench executable and fresh, readable trace files"
        )
    except ValueError as exc:
        return dict(ok=False, error=str(exc)[:150])
