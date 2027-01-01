"""Resolve and probe the same explicit bench executable used for focused runs."""
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory


def bench_executable():
    path = Path(os.environ.get("AUTOCARP_BENCH", ""))
    if not path.is_absolute() or not path.is_file() or not os.access(path, os.X_OK):
        raise ValueError("Set AUTOCARP_BENCH to a trusted absolute bench executable")
    return path


def probe_bench(workspace):
    """Read fixed help/version flags in scratch and return only recognized metadata."""
    try:
        path = bench_executable()
        with TemporaryDirectory(prefix=".autocarp-bench-probe-", dir=workspace) as directory:
            results = [
                subprocess.run(
                    [str(path), flag], cwd=directory, stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False, timeout=5,
                )
                for flag in ("--version", "--help")
            ]
    except ValueError as error:
        return {"ok": False, "scope": "bench", "error": str(error)}
    except (OSError, subprocess.TimeoutExpired):
        return {"ok": False, "scope": "bench", "error": "Bench probe failed. Check the executable, libraries or broker."}
    version, help_result = results
    token = rb"([0-9][A-Za-z0-9.+-]{0,30})"
    bench = re.search(rb"(?m)^bench " + token + rb"(?: \(openCARP v" + token + rb", brokered\))?$", version.stdout)
    broker = re.search(rb"(?m)^openCARP v" + token + rb" bench \(brokered\)$", version.stdout)
    summary = bench or broker
    options = set(re.findall(rb"(?<![\w-])--([a-z][a-z0-9-]*)", help_result.stdout))
    options = sorted(flag.decode("ascii") for flag in options & {
        b"imp", b"bcl", b"numstim", b"duration", b"dt", b"dt-out", b"stim-start",
        b"stim-curr", b"stim-dur", b"imp-par", b"bin", b"validate", b"no-trace", b"fout",
        b"clamp", b"clamp-start", b"clamp-dur", b"stim-times",
    })
    ready = not version.returncode and not help_result.returncode and summary is not None and "imp" in options
    if not ready:
        return {"ok": False, "scope": "bench",
                "error": "Configured bench did not return recognized version and help. Check broker and libraries."}
    result = {"ok": True, "scope": "bench", "version": summary[1].decode("ascii"),
              "version_scope": "bench" if bench else "broker-pinned openCARP", "options": options}
    if bench and bench[2]:
        result["broker_opencarp_version"] = bench[2].decode("ascii")
    return result
