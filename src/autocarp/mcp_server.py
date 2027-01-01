"""Local stdio MCP adapter for AutoCARP (CA-05).

The adapter is intentionally thin: every operation calls the same Python core
functions as the CLI. stdout is reserved for MCP protocol traffic; diagnostics
are written to stderr.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path
import shlex
import sys
from typing import Annotated, Any, Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field, field_validator

from autocarp.science import ScienceError
from autocarp.analysis import analyze_run, write_result
from autocarp.cli import doctor
from autocarp.recipes.cell_to_tissue import (
    BCL_MS,
    CARPUTILS_COMMIT,
    EXAMPLE_REVISION,
    EXAMPLE_RUN_PY_SHA256,
    MODEL,
    NPLS,
    NP,
    OPENCARP_GIT_HASH,
    OPENCARP_RELEASE,
    RECIPE_ID,
    PlanError,
    build_plan,
    resolve_environment,
)
from autocarp.runner import RunError, execute_plan, manifest_path, replay, run_status

SERVER_NAME = "autocarp_mcp"
RUN_ID_PATTERN = r"^[A-Za-z0-9._-]+$"

mcp = FastMCP(
    SERVER_NAME,
    instructions=(
        "Honor explicit models, protocols and units. Use native help directly outside catalog. "
        "If uncertain route_study once. Inspect supplied states before use. "
        "For data only use analyze_output (trace-batch for CSV), probe_recording (Vm nodes) or analyze_recording (field). "
        "Use complete_study for one simulation, complete_workflow for multiple components, handoffs or reports. "
        "Include delivery_options upfront. Resume the same tool with returned arguments. "
        "Preserve originals and indexes. Never bypass snapshot failures. Verify requested files together once, "
        "then reply with links, quantities and validation_scope. Execution alone cannot establish validity. "
        "Never publish raw logs or buildinfo. See autocarp-science or autocarp-researcher for cell-to-tissue."
    ),
)


class RecipeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recipe_id: str = Field(
        default=RECIPE_ID,
        description="Recipe identifier. Only 'cell-to-tissue' is supported.",
    )


class PlanRecipeInput(RecipeInput):
    run_id: str | None = Field(
        default=None,
        description="Optional run ID. A unique ID is generated when omitted.",
        min_length=1,
        max_length=128,
        pattern=RUN_ID_PATTERN,
    )
    model: str | None = Field(
        default=None,
        description="Ionic model. Only 'DrouhardRoberge' is pinned.",
    )
    bcl_ms: int | None = Field(
        default=None,
        gt=0,
        description="Basic cycle length in ms. The pinned reference uses 500.",
    )
    npls: int | None = Field(
        default=None,
        gt=0,
        description="Number of single-cell pacing pulses. The pinned reference uses 10.",
    )
    stage_timeout_s: float | None = Field(
        default=None,
        gt=0,
        description="Per-stage timeout in seconds. Default: 300.",
    )

    @field_validator("run_id")
    @classmethod
    def _reject_dot_segments(cls, value: str | None) -> str | None:
        if value in {".", ".."}:
            raise ValueError("run_id must not be '.' or '..'")
        return value


class RunIdInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str = Field(
        description="Run ID returned by plan_recipe, run_recipe, or the CLI.",
        min_length=1,
        max_length=128,
        pattern=RUN_ID_PATTERN,
    )

    @field_validator("run_id")
    @classmethod
    def _reject_dot_segments(cls, value: str) -> str:
        if value in {".", ".."}:
            raise ValueError("run_id must not be '.' or '..'")
        return value


def _runs_dir() -> Path:
    return Path(os.environ.get("AUTOCARP_RUNS_DIR", "runs"))


def _error(operation: str, error: Exception | str, **context: Any) -> dict[str, Any]:
    if isinstance(error, Exception):
        detail = {"type": type(error).__name__, "message": str(error)}
    else:
        detail = {"type": "Error", "message": str(error)}
    return {"ok": False, "operation": operation, "error": detail, **context}


def _require_recipe(recipe_id: str) -> None:
    if recipe_id != RECIPE_ID:
        raise PlanError(
            f"Unsupported recipe_id {recipe_id!r}. Supported recipes: {RECIPE_ID}."
        )


def _recipe_summary() -> dict[str, Any]:
    return {
        "recipe_id": RECIPE_ID,
        "title": "Cell-to-tissue initialization comparison",
        "description": (
            "Compare default tissue initialization with tissue initialized "
            "from a paced cell's saved state, then verify frame-zero Vm and Cai."
        ),
        "variants": [
            {"id": "default", "init_method": None},
            {"id": "sv_init", "init_method": "sv_init"},
        ],
        "model": MODEL,
        "defaults": {"bcl_ms": BCL_MS, "npls": NPLS, "np": NP},
        "reference": {
            "example_revision": EXAMPLE_REVISION,
            "example_run_py_sha256": EXAMPLE_RUN_PY_SHA256,
            "openCARP_release": OPENCARP_RELEASE,
            "openCARP_git_hash": OPENCARP_GIT_HASH,
            "carputils_commit": CARPUTILS_COMMIT,
        },
        "measurements": [
            {"name": "Vm", "unit": "mV"},
            {"name": "Cai", "unit": "uM"},
        ],
        "verification_status_values": ["passed", "failed", "incomplete"],
    }


def _plan_summary(plan: dict[str, Any]) -> dict[str, Any]:
    return {
        "run_id": plan["run_id"],
        "recipe_id": plan["recipe_id"],
        "recipe": plan["recipe"],
        "inputs": plan["inputs"],
        "software": {
            "openCARP": {
                "release": plan["software"]["openCARP"].get("release"),
                "git_hash": plan["software"]["openCARP"].get("git_hash"),
                "path": plan["software"]["openCARP"].get("path"),
            },
            "carputils": {
                "commit": plan["software"]["carputils"].get("commit"),
                "package_version": plan["software"]["carputils"].get("package_version"),
                "python": plan["software"]["carputils"].get("python"),
            },
        },
        "variants": {
            name: {
                "init_method": variant.get("init_method"),
                "working_directory": variant.get("working_directory"),
                "stages": [
                    {
                        "name": stage["name"],
                        "cwd": stage["cwd"],
                        "timeout_s": stage["timeout_s"],
                    }
                    for stage in variant["stages"]
                ],
                "artifacts": variant["artifacts"],
            }
            for name, variant in plan["variants"].items()
        },
    }


def _measurement_summary(measurement: dict[str, Any]) -> dict[str, Any]:
    return {
        "value": measurement.get("value"),
        "unit": measurement.get("unit"),
        "source": measurement.get("source"),
        "frame": measurement.get("frame"),
        "time": measurement.get("time"),
        "time_unit": measurement.get("time_unit"),
        "nodes": measurement.get("nodes"),
        "uniform": measurement.get("uniform"),
        "reference": measurement.get("reference"),
    }


def _variant_summary(variant: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": variant.get("status"),
        "measurements": {
            name: _measurement_summary(measurement)
            for name, measurement in variant.get("measurements", {}).items()
        },
        "state": variant.get("state"),
    }


def _replay_info(result: dict[str, Any], runs_dir: Path, run_id: str) -> dict[str, Any]:
    replay = result.get("replay") or {}
    command = replay.get("command")
    if not command:
        command = shlex.join(
            [
                "autocarp",
                "replay",
                "--runs-dir",
                str(runs_dir.resolve()),
                "--",
                run_id,
            ]
        )
    return {
        "command": command,
        "prerequisites": replay.get("prerequisites", {}),
    }


def _result_summary(
    result: dict[str, Any],
    runs_dir: Path,
    result_path: Path,
    *,
    run_id: str,
    generated_result: bool,
) -> dict[str, Any]:
    failed_checks = [
        check
        for check in result.get("checks", [])
        if check.get("status") == "fail" and check.get("required")
    ]
    summary = {
        "run_id": run_id,
        "recipe_id": result.get("recipe_id"),
        "execution_status": result.get("execution_status"),
        "verification_status": result.get("verification_status"),
        "verification": result.get("verification"),
        "references": result.get("references"),
        "variants": {
            name: _variant_summary(variant)
            for name, variant in result.get("variants", {}).items()
        },
        "failed_checks": failed_checks,
        "manifest_path": str((runs_dir / str(run_id) / "manifest.json").resolve()),
        "result_path": str(result_path.resolve()),
        "replay": _replay_info(result, runs_dir, run_id),
        "generated_result": generated_result,
    }
    if result.get("error"):
        summary["error"] = result["error"]
    return summary


def _incomplete_result(
    run_id: str,
    runs_dir: Path,
    result_path: Path,
    message: str,
    *,
    error_type: str = "AnalysisIncomplete",
    generated_result: bool = False,
    refreshed_result: bool = False,
) -> dict[str, Any]:
    """Return an actionable non-passing result without trusting stale files."""
    return {
        "ok": False,
        "run_id": run_id,
        "recipe_id": None,
        "execution_status": "unknown",
        "verification_status": "incomplete",
        "verification": {
            "summary": message,
            "counts": {"passed": 0, "failed": 0, "warnings": 0, "total": 0},
        },
        "references": None,
        "variants": {},
        "failed_checks": [],
        "manifest_path": str((runs_dir / run_id / "manifest.json").resolve()),
        "result_path": str(result_path.resolve()),
        "replay": {"command": None, "prerequisites": {}},
        "generated_result": generated_result,
        "refreshed_result": refreshed_result,
        "error": {"type": error_type, "message": message},
    }


def _list_recipes() -> dict[str, Any]:
    return {"ok": True, "recipes": [_recipe_summary()]}


def _check_environment(recipe_id: str) -> dict[str, Any]:
    try:
        _require_recipe(recipe_id)
    except Exception as error:
        return _error("check_environment", error, recipe_id=recipe_id)

    checks = doctor()
    resolved: dict[str, Any] = {}
    versions: dict[str, Any] = {}
    errors: list[str] = []
    try:
        environment = resolve_environment()
        resolved = {
            "opencarp_root": str(environment["root"]),
            "opencarp": str(environment["opencarp"]),
            "bench": str(environment["bench"]),
            "mesher": str(environment["mesher"]),
            "carputils_python": str(environment["carputils_python"]),
            "carputils_settings": str(environment["carputils_settings"]),
            "example": str(environment["example"]),
            "runs_dir": str(_runs_dir().resolve()),
        }
        try:
            plan = build_plan(run_id="environment-check")
            versions = {
                "openCARP": plan["software"]["openCARP"],
                "carputils": plan["software"]["carputils"],
            }
        except Exception as error:
            errors.append(str(error))
    except Exception as error:
        errors.append(str(error))
        resolved.setdefault("runs_dir", str(_runs_dir().resolve()))

    response = {
        "ok": not errors,
        "recipe_id": recipe_id,
        "ready": not errors,
        "checks": checks,
        "resolved": resolved,
        "versions": versions,
        "errors": errors,
        "note": (
            "ready reflects the pinned simulator environment, not whether the "
            "MCP server's own Python can import carputils."
        ),
    }
    if errors:
        response["error"] = {
            "type": "EnvironmentNotReady",
            "message": "; ".join(errors),
        }
    return response


def _plan_recipe(params: PlanRecipeInput) -> dict[str, Any]:
    try:
        _require_recipe(params.recipe_id)
        plan = build_plan(
            run_id=params.run_id,
            model=params.model if params.model is not None else MODEL,
            bcl_ms=params.bcl_ms if params.bcl_ms is not None else BCL_MS,
            npls=params.npls if params.npls is not None else NPLS,
            stage_timeout_s=(
                params.stage_timeout_s if params.stage_timeout_s is not None else 300.0
            ),
        )
    except Exception as error:
        return _error(
            "plan_recipe",
            error,
            recipe_id=params.recipe_id,
            run_id=params.run_id,
        )
    return {
        "ok": True,
        **_plan_summary(plan),
        "note": "No run directory was created. Use run_recipe with this run_id to execute.",
    }


def _run_recipe(params: PlanRecipeInput) -> dict[str, Any]:
    run_id = params.run_id
    try:
        _require_recipe(params.recipe_id)
        plan = build_plan(
            run_id=run_id,
            model=params.model if params.model is not None else MODEL,
            bcl_ms=params.bcl_ms if params.bcl_ms is not None else BCL_MS,
            npls=params.npls if params.npls is not None else NPLS,
            stage_timeout_s=(
                params.stage_timeout_s if params.stage_timeout_s is not None else 300.0
            ),
        )
        run_id = plan["run_id"]
        runs_dir = _runs_dir()
        manifest = execute_plan(plan, runs_dir)
        run_dir = runs_dir / run_id
        result = analyze_run(run_dir)
        result_path = run_dir / "result.json"
        if result.get("run_id") != run_id:
            return _incomplete_result(
                run_id,
                runs_dir,
                result_path,
                f"Analyzed run_id {result.get('run_id')!r} does not match "
                f"requested run_id {run_id!r}; result.json was not written.",
                error_type="RunIdentityMismatch",
            )
        try:
            write_result(result, result_path)
        except OSError as error:
            return _error(
                "run_recipe",
                error,
                run_id=run_id,
                execution_status=manifest.get("execution_status"),
                verification_status=result.get("verification_status"),
                manifest_path=str(manifest_path(runs_dir, run_id).resolve()),
            )
        execution_ok = manifest.get("execution_status") == "succeeded"
        verification_ok = result.get("verification_status") == "passed"
        response = {
            "ok": execution_ok and verification_ok,
            **_result_summary(
                result,
                runs_dir,
                result_path,
                run_id=run_id,
                generated_result=True,
            ),
        }
        if not execution_ok:
            failure = manifest.get("failure") or {}
            response["failure"] = failure
            response["error"] = {
                "type": "RunFailed",
                "message": (
                    f"Run {run_id} finished with execution_status="
                    f"{manifest.get('execution_status')}: "
                    f"{failure.get('reason', 'unknown failure')}"
                ),
            }
        elif not verification_ok:
            response["error"] = {
                "type": "VerificationFailed",
                "message": result.get("verification", {}).get(
                    "summary", "Scientific verification did not pass."
                ),
            }
        return response
    except Exception as error:
        return _error(
            "run_recipe",
            error,
            recipe_id=params.recipe_id,
            run_id=run_id,
        )


def _get_run_status(run_id: str) -> dict[str, Any]:
    runs_dir = _runs_dir()
    try:
        status = run_status(runs_dir, run_id)
    except Exception as error:
        return _error("get_run_status", error, run_id=run_id)
    return {
        "ok": True,
        **status,
        "manifest_path": str(manifest_path(runs_dir, run_id).resolve()),
    }


def _get_run_result(run_id: str) -> dict[str, Any]:
    runs_dir = _runs_dir()
    run_dir = runs_dir / run_id
    if not run_dir.is_dir():
        return _error(
            "get_run_result",
            RunError(f"Run directory not found: {run_dir}"),
            run_id=run_id,
        )

    result_path = run_dir / "result.json"
    manifest_file = run_dir / "manifest.json"
    if not manifest_file.is_file():
        # A result without its manifest is not scientific evidence. Do not read
        # it, do not let its embedded run_id redirect paths, and do not
        # overwrite it while reporting the problem.
        detail = f"Manifest not found for run {run_id!r}: {manifest_file}."
        if result_path.is_file():
            detail += " The existing result.json was not used or overwritten."
        return _incomplete_result(run_id, runs_dir, result_path, detail)

    try:
        manifest_data = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        return _incomplete_result(
            run_id,
            runs_dir,
            result_path,
            f"Cannot read manifest for run {run_id!r}: {error}. "
            "The existing result.json was not used or overwritten.",
        )
    if not isinstance(manifest_data, dict):
        return _incomplete_result(
            run_id,
            runs_dir,
            result_path,
            f"Manifest for run {run_id!r} is not a JSON object. "
            "The existing result.json was not used or overwritten.",
        )
    if manifest_data.get("run_id") != run_id:
        return _incomplete_result(
            run_id,
            runs_dir,
            result_path,
            f"Manifest run_id {manifest_data.get('run_id')!r} does not match "
            f"requested run_id {run_id!r}. The existing result.json was not "
            "used or overwritten.",
            error_type="RunIdentityMismatch",
        )

    # Re-analyze real runs so a deleted or replaced artifact cannot leave a
    # stale passing result. The analyzer is the canonical source of truth.
    generated = not result_path.is_file()
    refreshed = result_path.is_file()
    result = analyze_run(run_dir)
    if result.get("run_id") != run_id:
        return _incomplete_result(
            run_id,
            runs_dir,
            result_path,
            f"Analyzed run_id {result.get('run_id')!r} does not match "
            f"requested run_id {run_id!r}. The existing result.json was not "
            "used or overwritten.",
            error_type="RunIdentityMismatch",
        )
    try:
        write_result(result, result_path)
    except OSError as error:
        return _error("get_run_result", error, run_id=run_id)

    verification_status = result.get("verification_status")
    response = {
        "ok": verification_status == "passed" and not result.get("error"),
        **_result_summary(
            result,
            runs_dir,
            result_path,
            run_id=run_id,
            generated_result=generated,
        ),
        "refreshed_result": refreshed,
    }
    if not response["ok"]:
        response["error"] = {
            "type": (
                "VerificationFailed"
                if verification_status == "failed"
                else "AnalysisIncomplete"
            ),
            "message": result.get("error")
            or result.get("verification", {}).get(
                "summary",
                "Scientific verification did not pass.",
            ),
        }
    return response


@mcp.tool(
    name="list_recipes",
    annotations=ToolAnnotations(
        title="List supported AutoCARP recipes",
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def list_recipes() -> dict[str, Any]:
    """List the recipes this AutoCARP server can plan and run."""
    return _list_recipes()


@mcp.tool(
    name="check_environment",
    annotations=ToolAnnotations(
        title="Check the pinned simulator environment",
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def check_environment(params: RecipeInput) -> dict[str, Any]:
    """Check simulator paths, pinned versions, and the run directory."""
    return _check_environment(params.recipe_id)


@mcp.tool(
    name="plan_recipe",
    annotations=ToolAnnotations(
        title="Plan the cell-to-tissue comparison",
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def plan_recipe(params: PlanRecipeInput) -> dict[str, Any]:
    """Resolve and validate a run plan without creating a run directory."""
    return _plan_recipe(params)


@mcp.tool(
    name="run_recipe",
    annotations=ToolAnnotations(
        title="Run and verify the cell-to-tissue comparison",
        readOnlyHint=False,
        destructiveHint=False,
        idempotentHint=False,
        openWorldHint=False,
    ),
)
def run_recipe(params: PlanRecipeInput) -> dict[str, Any]:
    """Run both variants, write manifest.json and result.json, and return evidence."""
    return _run_recipe(params)


@mcp.tool(
    name="get_run_status",
    annotations=ToolAnnotations(
        title="Inspect a run's execution status",
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def get_run_status(params: RunIdInput) -> dict[str, Any]:
    """Read a run's manifest, stage outcomes, and artifact presence by run ID."""
    return _get_run_status(params.run_id)


@mcp.tool(
    name="get_run_result",
    annotations=ToolAnnotations(
        title="Read a run's scientific verification result",
        readOnlyHint=False,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def get_run_result(params: RunIdInput) -> dict[str, Any]:
    """Read result.json, generating it with the Python analyzer if needed."""
    return _get_run_result(params.run_id)


class AnalyzeOutputInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation: str = Field(description="trace-batch: CSV file or directory, options time, time_unit, signals {column:unit}, optional files [names], group_by [labels], thresholds {column:value}. activation-batch: Vm IGB file or directory with files, threshold_mv and output. Both return compact receipt for fresh output JSON. Prefer recording-bundle (workspace, optional output/output_dir/node) for provided IGB analysis: measures, plots and exports actual evidence without simulation. Prefer field-summary (whole-volume activation + actual IGB clock, optional output JSON) or cell-summary (bcl_ms, optional output JSON) for compact source-bound measurements. Other operations: igb-info, igb-trace (node), cell-metrics (bcl_ms, quantity Vm/Cai), mesh-info (coordinate_unit um/mm), speed (points_path, node_a, node_b, coordinate_unit), activation (output, threshold_mv), restitution-summary (bench AP stats table), cv-summary (tuneCV results.dat), plot (output_prefix, node, quantity), plot-restitution (output_prefix), plot-cv (output_prefix, target_m_per_s), plot-activation (output_prefix, points_path, coordinate_unit, threshold_mv), animate (output_prefix, points_path, coordinate_unit, fps, frame_stride). Options in parentheses go in options.")
    path: str = Field(description="Absolute input artifact path. IGB, bench *_header.txt, or mesh .pts as appropriate.")
    options: dict[str, Any] = Field(default_factory=dict)


class StudyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    study_id: str = Field(description="cell-pacing, apd-restitution, conduction-velocity, niederer, or organ-pacing (requires mesh_prefix and explicit coordinate_unit um). Call list_studies for defaults. Unsupported requests never select a substitute.")
    output_dir: str = Field(description="Fresh absolute output directory, typically under this workspace.")
    parameters: dict[str, Any] = Field(default_factory=dict)
    timeout_s: float = Field(default=300,gt=0,le=3600)


class ReplayStudyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    original_dir: str
    output_dir: str
    timeout_s: float = Field(default=300,gt=0,le=3600)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False))
def probe_recording(recording_path: str, output_dir: str, nodes: list[int],
                    threshold_mv: float | None = None, coordinates: list[list[float]] | None = None,
                    coordinate_unit: str | None = None, points_path: str | None = None) -> dict[str, Any]:
    """Extract zero-based Vm IGB nodes to CSV, PNG and JSON without simulation. Use absolute paths and a new output directory. Add threshold_mv for first interpolated upward crossings. For apparent speed between successive probes in propagation order also give coordinate_unit (um/mm/cm/m) and one XYZ per node or a matching .pts points_path."""
    from autocarp.probes import probe_recording as extract
    try:
        return {"ok": True, **extract(recording_path, output_dir, nodes, threshold_mv,
                                     coordinates, coordinate_unit, points_path)}
    except (ValueError, OSError) as error:
        return _error("probe_recording", error)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=False))
def inspect_state(state_path: str, target_model: str) -> dict[str, Any]:
    """First for supplied states. Compare an existing absolute .sv file to the intended ionic model without running a study. Stop on error or model_matches=false."""
    from autocarp.protocol_guard import inspect_state as inspect
    try:
        return {"ok": True, **inspect(state_path, target_model)}
    except (ScienceError, OSError) as error:
        return _error("inspect_state", error)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=False))
def route_study(study_id: str | None = None, parameters: dict[str, Any] | None = None,
                workflow: bool = False, recording: bool = False, required_parameters: dict[str, Any] | None = None) -> dict[str, Any]:
    """Only if support is uncertain. A native route ends catalog discovery. Omit arguments for IDs or pass exact study_id and parameters. Set workflow for multiple components or reports. No execution or substitution."""
    from autocarp.submission import route_study as route
    try:
        return route(study_id, parameters, workflow, recording, required_parameters)
    except ScienceError as error:
        return _error("route_study", error)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=False))
def check_artifacts(workspace: str, answer: str | None = None, fields: list[str] | None = None,
                    figures: list[str] | None = None, report: str | None = None, no_execution: bool = False,
                    answer_schema: dict[str, Any] | None = None) -> dict[str, Any]:
    """Before submitting, check requested relative paths under an absolute workspace. Supply answer JSON and required top-level fields or a self-contained answer_schema, figures (PNG and headered numeric plot CSV together) or PDF report. Set no_execution=true when claiming nothing ran. Check execution records and fix issues when ok=false."""
    from autocarp.submission import check_artifacts as check
    try:
        return check(workspace, answer, fields, figures, report, no_execution, answer_schema=answer_schema)
    except ScienceError as error:
        return _error("check_artifacts", error)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=False))
def list_studies() -> dict[str, Any]:
    """Full protocol schemas and restrictions only. Skip for native work."""
    from autocarp.studies import catalog
    return {"ok":True,"recommended_tool":"complete_study","provided_data_tool":"analyze_recording","workflow_tool":"complete_workflow","guidance":"Supply workspace, study_id and the researcher's exact parameters; include delivery_options for requested answer/plot filenames. The core assembles actual evidence and exact file delivery. For supplied data call analyze_recording with workspace and recording_path; do not simulate or write an IGB parser. Use complete_workflow with all components for multi-component, state-handoff or report work; it resumes and delivers the whole request.","studies":catalog()}


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,idempotentHint=False,openWorldHint=False))
def analyze_recording(workspace: Annotated[str, Field(description="Absolute root for the whole research task, normally the current working directory. Do not pass inputs/ or an individual simulation output directory.")],
                      recording_path: Annotated[str, Field(description="Existing provided Vm IGB file or workspace input alias; no new simulation is requested.")]) -> dict[str, Any]:
    """Whole-field Vm/IGB analysis without simulation. Measures actual clock, plots node zero and writes the final completion.json (component recording). For a custom index use complete_study with recording_path."""
    from autocarp.completion import complete_study as complete
    try:
        return {'ok':True,**complete(workspace,recording_path=recording_path,output='completion.json')}
    except Exception as error:
        return _error('analyze_recording',error)


class DeliveryOptions(BaseModel):
    """Requested destination values; all execution and path rules stay in the core."""
    model_config = ConfigDict(extra="forbid")
    answers: str | None = Field(default=None, description="Fresh relative filename for flat exact measured answers, e.g. answers.json.")
    plot_png: str | None = Field(default=None, description="Fresh relative destination filename for the existing PNG plot, e.g. figure.png.")
    plot_csv: str | None = Field(default=None, description="Fresh relative destination filename for the existing plotted CSV, e.g. figure.csv.")
    report_directory: str | None = Field(default=None, description="Fresh relative directory for an explicitly requested existing report bundle.")
    report_spec: str | None = Field(default=None, description="Fresh relative destination filename for an explicitly requested existing report specification.")
    measurements: list[str] | None = Field(default=None, description="Actual returned measurement keys to deliver; omitted selects all available quantities.")
    primary_component: str | None = Field(default=None, description="Actual managed component ID selecting the primary plot; supplied-recording analysis uses recording.")
    receipt: str | None = Field(default=None, description="Optional fresh relative delivery receipt filename; omitted uses a versioned receipt.")


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,idempotentHint=False,openWorldHint=False))
def complete_study(workspace: Annotated[str, Field(description="Absolute root for the whole research task, normally the current working directory. Do not pass original/<component> or a run output directory; the core creates original/ and figures/ itself.")], study_id: Annotated[str | None, Field(description="One supported protocol ID from list_studies. For multiple components or state handoff, use complete_workflow instead.")] = None,
                   parameters: Annotated[dict[str, Any] | None, Field(description="Exact scientific parameters supported by this study's list_studies schema; preserve the user's choices.")] = None,
                   component_id: Annotated[str | None, Field(description="Study component name, controlling original/<component_id>/. Preserve a requested component name. Not the index filename.")] = None,
                   recording_path: Annotated[str | None, Field(description="Existing supplied Vm IGB path for analysis only; alternative to study_id, never launches simulation.")] = None,
                   output: Annotated[str, Field(description="Relative JSON artifact-index filename outside original/, e.g. completion.json. Not a raw-output directory or flat measured-answer file.")] = 'completion.json', wait_s: float = 20,
                   timeout_s: Annotated[float, Field(gt=0, le=3600, strict=True, description="Existing per-study execution timeout in seconds; default 900. Does not change the calling host's independent time/tool limits.")] = 900,
                   budget_s: Annotated[float, Field(gt=0, le=14400, strict=True, description="Existing managed execution budget in seconds; default 3600. Preserved in running next_action calls.")] = 3600,
                   delivery_options: Annotated[DeliveryOptions | None, Field(description="Optional ordinary destination values for requested flat answers/PNG/CSV/report files. They are delivered before completed; missing requested reports return awaiting_narrative.")] = None,
                   required_parameters: Annotated[dict[str, Any] | None, Field(description="Copy all explicitly requested protocol settings before mapping parameters. Reject omissions or substitutions. Cell pacing only exposes model, BCL and duration. Use the exact native protocol for other settings.")] = None) -> dict[str, Any]:
    """One study with exact parameters. Inspect supplied states first. Simulate, measure, plot, replay and export an index. recording_path analyzes Vm only. component_id names original/<id>. Include delivery_options upfront. Follow same-tool next_action. Use complete_workflow for multiple components, handoffs or reports."""
    from autocarp.completion import complete_study as complete
    try:
        result=complete(workspace,study_id,parameters,component_id,recording_path,output,wait_s,timeout_s,budget_s,required_parameters=required_parameters,delivery_options=DeliveryOptions.model_validate(delivery_options).model_dump(exclude_none=True) if delivery_options is not None else None)
        return {'ok':True,**result}
    except Exception as error:
        return _error('complete_study',error)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,idempotentHint=False,openWorldHint=False))
def analyze_output(params: AnalyzeOutputInput) -> dict[str, Any]:
    """Measure or plot actual cell/tissue/organ outputs using shared parsers.

    For cell-metrics (Vm) or cell-summary, options.required_measurement_convention
    can require bench-vm-max-dvdt-first-recovery-v1. Other explicit conventions
    fail without changing the trace. IGB clocks come from inc_t, never timedt.
    Plot writes PNG/PDF/CSV and a source-bound sidecar.
    """
    from autocarp.science_api import analyze_output as analyze
    try:
        return {"ok":True,**analyze(params.operation,params.path,params.options)}
    except Exception as error:
        return _error("analyze_output",error)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,idempotentHint=False,openWorldHint=False))
def run_study(params: StudyInput) -> dict[str, Any]:
    """Low-level simulation only. Prefer complete_study for requested measurements/plots/index too. This tool records source/software hashes and outputs but does not assemble the final deliverable. Fresh directories only; no independent numerical verification."""
    from autocarp.studies import run_study as run
    try:
        result=run(params.study_id,params.output_dir,params.parameters,params.timeout_s)
        return {"ok":result["execution_status"]=="succeeded",**result}
    except Exception as error:
        return _error("run_study",error)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,idempotentHint=False,openWorldHint=False))
def replay_study(params: ReplayStudyInput) -> dict[str, Any]:
    """Replay a saved study into a fresh directory. Capture and compare original file hashes automatically."""
    from autocarp.studies import replay_study as replay_saved
    try:
        result=replay_saved(params.original_dir,params.output_dir,params.timeout_s)
        return {"ok":result["execution_status"]=="succeeded" and result["original_preserved"],**result}
    except Exception as error:
        return _error("replay_study",error)



class ReportInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    spec_path: str = Field(description="Absolute path to an agent-authored study report JSON spec, with relative artifact paths and source-bound numerical claims. See the autocarp-science skill for schema_version=1.")
    output_dir: str = Field(description="Fresh absolute output directory for report.pdf, report.html and portable source assets. Existing reports are preserved.")


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,idempotentHint=False,openWorldHint=False))
def create_report(params: ReportInput) -> dict[str, Any]:
    """Only for an explicitly requested report document. Package the agent's own methods/results/limits with verified bindings. A request to report a metric does not require this tool. Rendering is not independent scientific acceptance; no narrative/data is invented."""
    from autocarp.reporting import build_report
    try:
        return {"ok":True,**build_report(params.spec_path,params.output_dir)}
    except Exception as error:
        return _error("create_report",error)


class ReportCheckInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    spec_path: str
    output_dir: str | None = None


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=False))
def check_report(params: ReportCheckInput) -> dict[str, Any]:
    """Read-only preflight for an explicitly requested report document. Check bindings/paths and renderer readiness; never rerun simulation. Numerical study completion alone does not require a PDF report."""
    from autocarp.report_preflight import check_report_spec
    try:
        return {"ok": True, **check_report_spec(params.spec_path,params.output_dir)}
    except Exception as error:
        return _error("check_report",error)


class WorkflowComponent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: Annotated[str, Field(strict=True, pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,47}$", description="Requested component name; determines original/<id>/.")]
    study_id: Literal['cell-pacing','apd-restitution','conduction-velocity','niederer','organ-pacing']
    parameters: dict[str, Any] | None = Field(default=None,description="Exact scientific parameter values from list_studies. Omitted or null uses core defaults; values are passed without conversion.")
    required_parameters: dict[str, Any] | None = Field(default=None,description="Original explicit settings to compare before defaults.")
    initial_state_from: str | None = Field(default=None,description="For an organ component: earlier same-model cell component ID; core validates the actual state handoff.")
    acceptance: dict[str, Any] = Field(default_factory=dict,description="Optional explicit acceptance values. Core currently supports speed_abs_tolerance_m_per_s for conduction-velocity only.")


class WorkflowPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Annotated[int, Field(strict=True,ge=1,le=1)]
    title: Annotated[str, Field(strict=True,min_length=1)]
    components: Annotated[list[WorkflowComponent], Field(min_length=1,max_length=10,description="Every requested component in dependency order, before any execution.")]


class WorkflowNarrative(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summary: Annotated[str, Field(strict=True,min_length=1,max_length=20_000)] = Field(description="Your authored study summary; not a file path.")
    methods: Annotated[list[Annotated[str, Field(strict=True,min_length=1,max_length=20_000)]], Field(min_length=1,max_length=50)] = Field(description="Your authored methods paragraphs.")
    results: Annotated[list[Annotated[str, Field(strict=True,min_length=1,max_length=20_000)]], Field(min_length=1,max_length=50)] = Field(description="Your interpretation of the actual returned results.")
    limitations: Annotated[list[Annotated[str, Field(strict=True,min_length=1,max_length=20_000)]], Field(min_length=1,max_length=50)] = Field(description="Your authored limitations paragraphs.")
    conclusions: Annotated[list[Annotated[str, Field(strict=True,min_length=1,max_length=20_000)]], Field(min_length=1,max_length=50)] = Field(description="Your authored conclusions paragraphs.")


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,idempotentHint=False,openWorldHint=False))
def complete_workflow(workspace: str, plan: WorkflowPlan, delivery_options: DeliveryOptions | None = None,
                      narrative: WorkflowNarrative | None = None,
                      wait_s: Annotated[float, Field(ge=0,le=30,strict=True)] = 20,
                      timeout_s: Annotated[float, Field(gt=0,le=3600,strict=True)] = 900,
                      budget_s: Annotated[float, Field(ge=1,le=14400,strict=True)] = 3600) -> dict[str, Any]:
    """Resumable multi-component plan, handoffs or reports. Include all components and delivery_options upfront with primary_component for multiple components. Resume with returned arguments and your five narrative fields for requested reports. Plans and outputs freeze. Completed repeats verify hashes."""
    from autocarp.workflow_completion import complete_workflow as complete
    try:
        result = complete(workspace,WorkflowPlan.model_validate(plan).model_dump(exclude_unset=True),
            DeliveryOptions.model_validate(delivery_options).model_dump(exclude_none=True) if delivery_options is not None else None,
            WorkflowNarrative.model_validate(narrative).model_dump() if narrative is not None else None,wait_s,timeout_s,budget_s)
        return {'ok':result.get('state') not in ('failed','interrupted'),**result}
    except Exception as error:return _error('complete_workflow',error)


class WorkflowInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal['create','advance','poll','brief','run','analyze','replay','context','report','status','recover','export','deliver']
    workspace: str = Field(description="Absolute workspace. Simulation originals are sealed; analysis, figures, replay and reports use separate directories.")
    plan: WorkflowPlan | None = Field(default=None,description="Create only: schema_version=1,title,components [{id,study_id,parameters,initial_state_from?,acceptance?}]. Include ALL requested components before any execution. id names original/<id>/. A state dependency names an earlier same-model cell. Do not append low-level simulations after sealing. Protocol choices belong to the agent.")
    component: str | None = None
    spec_path: str | None = Field(default=None,description="Report only: agent-authored JSON directly in workspace; context returns the artifact registry and blank narrative template.")
    timeout_s: float = Field(default=900,gt=0,le=3600)
    narrative_path: str | None = Field(default=None,description="Report only: agent-written JSON with exactly summary, methods, results, limitations, conclusions. Core supplies the source registry and exact bindings. Use brief for actual facts and a small template.")
    narrative: WorkflowNarrative | None = Field(default=None,description="Report only: inline five-field agent-authored narrative. Alternative to narrative_path/spec_path; stored as an exclusive versioned source, then existing report composition binds actual facts.")
    wait_s: float = Field(default=0,ge=0,le=30,description="Poll only: wait up to 30 seconds for progress since since_revision; avoids repeated short calls.")
    since_revision: int | None = Field(default=None,ge=0)
    budget_s: float = Field(default=3600,ge=1,le=14400,description="advance only: workflow execution budget, excluding agent narrative writing. Individual studies also obey timeout_s.")
    retry: bool = Field(default=False,description="Explicitly retry a failed stage in a fresh directory. Never changes frozen parameters.")
    export_options: dict[str, Any] | None = Field(default=None,description="Export only: output (fresh relative index filename), primary_component, component_aliases, measurements (actual quantity names), require_replay, require_report. Writes exact existing source bindings without manual JSON transcription.")
    delivery_options: dict[str, Any] | None = Field(default=None,description="Deliver only: requested answers,plot_png,plot_csv,report_directory,report_spec paths; optional measurements,primary_component,receipt. Returns awaiting_narrative if a requested report is missing. Never copy files into originals.")


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,idempotentHint=False,openWorldHint=False))
def manage_workflow(params: WorkflowInput) -> dict[str, Any]:
    """Advanced stages. Prefer complete_workflow. Create one plan with all components, advance and poll, brief for facts, report with authored narrative, then deliver_workflow. Preserve sealed originals. Inspect interruptions with status. Recovery never kills or reruns existing processes."""
    from autocarp.workflows import manage_workflow as manage
    try:
        plan = WorkflowPlan.model_validate(params.plan).model_dump(exclude_unset=True) if params.plan is not None else None
        narrative = WorkflowNarrative.model_validate(params.narrative).model_dump() if params.narrative is not None else None
        result=manage(params.action,params.workspace,plan,params.component,params.spec_path,params.timeout_s,params.retry,params.narrative_path,params.wait_s,params.since_revision,params.budget_s,params.export_options,params.delivery_options,narrative=narrative)
        ok=result.get('state') not in ('failed','interrupted') and result.get('status') not in ('failed','needs_revision') and all(c.get('status')!='failed' for c in result.get('components',[]))
        return {"ok":ok,**result}
    except Exception as error:
        return _error("manage_workflow",error)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,idempotentHint=True,openWorldHint=False))
def deliver_workflow(workspace: str, options: DeliveryOptions) -> dict[str, Any]:
    """Deliver exact measured values and plot/report bytes after complete_study or manage_workflow. options accepts fresh relative answers, plot_png, plot_csv, report_directory, report_spec, plus measurements and primary_component. If awaiting_narrative, author the report as directed and repeat. Never transcribe or recalculate."""
    from autocarp.workflows import manage_workflow as manage
    try:
        values = DeliveryOptions.model_validate(options).model_dump(exclude_none=True)
        return {'ok':True,**manage('deliver',workspace,delivery_options=values)}
    except Exception as error:return _error('deliver_workflow',error)


def cli(argv: list[str] | None = None) -> None:
    """Run the AutoCARP MCP server over stdio."""
    parser = argparse.ArgumentParser(prog="autocarp-mcp", allow_abbrev=False)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--recording-only", action="store_true",
                        help="Expose only CSV and Vm IGB batch measurements under the current directory")
    modes.add_argument("--curve-analysis", action="store_true", help="Expose restitution and clamp I-V analysis only")
    modes.add_argument("--bench-workflow", action="store_true",
                       help="Expose bench readiness, focused pace and verified measurement delivery")
    modes.add_argument("--paced-analysis", action="store_true", help="Expose pace with per-beat Vm analysis")
    modes.add_argument("--pacing-only", action="store_true", help="Expose only single-cell bench pacing")
    modes.add_argument("--measurements", action="store_true",
                       help="Expose scalar field crossings and grouped beat measurements only")
    args = parser.parse_args(argv)
    if args.bench_workflow:
        import asyncio
        from autocarp.bench_workflow import REQUESTS, execute
        from autocarp.measurement_mcp import run
        asyncio.run(run(REQUESTS, execute))
    elif args.curve_analysis:
        import asyncio
        from autocarp.curves import REQUESTS, analyze
        from autocarp.measurement_mcp import run
        asyncio.run(run(REQUESTS, analyze))
    elif args.pacing_only or args.paced_analysis:
        import asyncio
        from autocarp.measurement_mcp import run
        from autocarp.pacing import Pacing, pace
        schema = Pacing
        if args.paced_analysis:
            from autocarp.paced_analysis import PacedAnalysis
            schema = PacedAnalysis
        asyncio.run(run({"pace": schema}, lambda root, name, options: pace(root, options, analyze=args.paced_analysis)))
    elif args.measurements:
        import asyncio
        from autocarp.measurement_mcp import run
        asyncio.run(run())
    else:
        main(recording_only=args.recording_only)


def main(*, recording_only: bool = False) -> None:
    """Embedded callers retain their own command-line arguments."""
    logging.basicConfig(
        level=os.environ.get("AUTOCARP_MCP_LOG_LEVEL", "WARNING"),
        stream=sys.stderr,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    if recording_only:
        from autocarp.recording_mcp import recording_server
        server = recording_server(Path.cwd())
    else:
        server = mcp
    server.run(transport="stdio")


if __name__ == "__main__":
    cli()
