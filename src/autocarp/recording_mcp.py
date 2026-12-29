"""Opt-in, workspace-scoped recording measurements over stdio."""
import csv
from pathlib import Path
from typing import Any, Literal, get_args

from mcp.server.fastmcp import FastMCP

from autocarp.science_api import analyze_output
from autocarp.study_contract import SEAL_NAME

Operation = Literal["trace-batch", "activation-batch"]


def _local(root: Path, value: str) -> Path:
    path = Path(value)
    if not path.is_absolute() or not path.is_relative_to(root) or ".." in path.parts:
        raise ValueError("Use an absolute path inside the server working directory")
    if path.resolve() != path or path.is_symlink():
        raise ValueError("Use a direct path without symlinks")
    return path


def recording_server(workspace: Path) -> FastMCP:
    root = workspace.resolve(strict=True)
    server = FastMCP("autocarp")

    @server.tool()
    def measure(operation: Operation, path: str, options: dict[str, Any]) -> dict[str, Any]:
        """CSV trace-batch: time, time_unit, signals {column:unit}, optional group_by, thresholds. Vm IGB activation-batch: threshold_mv, output. Absolute workspace paths, files list for directories. Fresh output JSON returns a compact receipt."""
        try:
            if operation not in get_args(Operation):
                raise ValueError("Choose trace-batch or activation-batch")
            source = _local(root, path)
            if "output_prefix" in options:
                raise ValueError("Use output for a fresh JSON file")
            if "output" in options:
                output = _local(root, options["output"])
                if output.suffix != ".json" or SEAL_NAME in (part.casefold() for part in output.parts):
                    raise ValueError("Choose a fresh .json measurement file outside reserved paths")
                if output.exists():
                    raise ValueError("Output exists. Choose a fresh .json file")
            if operation == "activation-batch" and not {"threshold_mv", "output"} <= options.keys():
                raise ValueError("Provide threshold_mv and a fresh output JSON path")
            return {"ok": True, **analyze_output(operation, source, options)}
        except (ValueError, TypeError, OSError, RuntimeError, ArithmeticError, csv.Error) as exc:
            return {"ok": False, "error": " ".join(str(exc).split())[:240]}

    return server
