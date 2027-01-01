"""Local command-line entry point."""

import argparse
import importlib.util
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import sys

from autocarp.analysis import add_analyze_parser, run_analyze_command
from autocarp.recipes.cell_to_tissue import (
    BCL_MS,
    MODEL,
    NPLS,
    build_plan,
)
from autocarp.runner import execute_plan, manifest_path, replay, run_status

CONTROL_CENTER = Path(__file__).with_name("control_center")
if not CONTROL_CENTER.is_dir():
    # Editable installs serve the dashboard from the checkout.
    CONTROL_CENTER = Path(__file__).resolve().parents[2] / "control_center"


def _measurement_options(text):
    # Detect conflicting requirements before JSON decoding discards earlier keys.
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise argparse.ArgumentTypeError(f"Duplicate measurement option: {key}")
            result[key] = value
        return result

    return json.loads(text, object_pairs_hook=unique)


def doctor() -> dict[str, str | None]:
    carputils = importlib.util.find_spec("carputils")
    return {
        "openCARP": shutil.which("openCARP"),
        "bench": shutil.which("bench"),
        "carputils": (carputils.origin or "importable namespace") if carputils else None,
    }


def serve_dashboard(port: int) -> None:
    if not (CONTROL_CENTER / "roadmap.json").is_file():
        raise FileNotFoundError(
            "The project control center is available from a source checkout "
            "at control_center/index.html; it is not installed with the AutoCARP runtime."
        )
    handler = partial(SimpleHTTPRequestHandler, directory=str(CONTROL_CENTER))
    with ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
        print(f"AutoCARP control center at http://127.0.0.1:{httpd.server_port}", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


def _add_plan_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--model", default=MODEL, help="Pinned ionic model")
    parser.add_argument("--bcl", type=int, default=BCL_MS, help="Basic cycle length in ms")
    parser.add_argument("--npls", type=int, default=NPLS, help="Number of single-cell pulses")
    parser.add_argument("--opencarp-root", help="openCARP installation prefix")
    parser.add_argument("--carputils-python", help="Python interpreter that imports carputils")
    parser.add_argument("--carputils-settings", help="carputils settings.yaml")
    parser.add_argument("--example", help="Pinned upstream 03B_study_prep_init/run.py")
    parser.add_argument(
        "--stage-timeout",
        type=float,
        default=300.0,
        help="Per-stage timeout in seconds (default: 300)",
    )
    parser.add_argument(
        "--runs-dir",
        default=os.environ.get("AUTOCARP_RUNS_DIR", "runs"),
        help="Run directory root (default: runs or AUTOCARP_RUNS_DIR)",
    )
    parser.add_argument("--run-id", help="Run ID (default: generated)")
    parser.add_argument("--json", action="store_true", help="Print machine-readable output")


def _plan_from_args(args: argparse.Namespace) -> dict:
    return build_plan(
        run_id=args.run_id,
        model=args.model,
        bcl_ms=args.bcl,
        npls=args.npls,
        opencarp_root=args.opencarp_root,
        carputils_python=args.carputils_python,
        carputils_settings=args.carputils_settings,
        example=args.example,
        stage_timeout_s=args.stage_timeout,
    )


def _error(args: argparse.Namespace, error: Exception) -> int:
    if getattr(args, "json", False):
        print(json.dumps({
            "error": {"type": type(error).__name__, "message": str(error)}
        }, indent=2))
    else:
        print(f"error: {error}", file=sys.stderr)
    return 1


def _print_plan(plan: dict) -> None:
    recipe = plan["recipe"]
    print(f"Recipe: {plan['recipe_id']} @ {recipe['revision']}")
    print(f"Run ID: {plan['run_id']}")
    print(
        f"Model: {recipe['model']}; BCL {recipe['bcl_ms']} ms; "
        f"{recipe['npls']} pulses; np {plan['inputs']['np']['value']}"
    )
    print(f"openCARP: {plan['software']['openCARP']['release']} "
          f"({plan['software']['openCARP']['git_hash']})")
    for name, variant in plan["variants"].items():
        print(f"Variant {name}:")
        for stage in variant["stages"]:
            print(
                f"  {stage['name']}: {stage['command'][0]} "
                f"({len(stage['command'])} arguments; use --json for the full plan)"
            )


def _summary(manifest: dict, runs_dir: str | Path) -> dict:
    return {
        "run_id": manifest["run_id"],
        "execution_status": manifest["execution_status"],
        "manifest": str(manifest_path(runs_dir, manifest["run_id"])),
        "replay_command": manifest["replay"]["command"],
        "replay_of": manifest.get("replay_of"),
        "failure": manifest.get("failure"),
        "variants": {
            name: {
                "artifacts": variant["artifacts"],
                "state_sha256": variant.get("state_sha256"),
                "handoff": variant.get("handoff"),
            }
            for name, variant in manifest["variants"].items()
        },
    }


def _print_summary(summary: dict) -> None:
    print(f"Run ID: {summary['run_id']}")
    print(f"Execution status: {summary['execution_status']}")
    print(f"Manifest: {summary['manifest']}")
    if summary.get("replay_of"):
        print(f"Replay of: {summary['replay_of']}")
    if summary.get("failure"):
        print(f"Failure: {json.dumps(summary['failure'], sort_keys=True)}")
    for name, variant in summary["variants"].items():
        print(f"Variant {name}:")
        for key, relative in variant["artifacts"].items():
            print(f"  {key}: {relative}")
        if variant.get("state_sha256"):
            print(f"  state_sha256: {variant['state_sha256']}")
    print(f"Replay: {summary['replay_command']}")


def _print_status(status: dict) -> None:
    print(f"Run ID: {status['run_id']}")
    print(f"Execution status: {status['execution_status']}")
    if status.get("stale"):
        print("The recorded runner process is no longer alive.")
    if status.get("failure"):
        print(f"Failure: {json.dumps(status['failure'], sort_keys=True)}")
    for name, variant in status["variants"].items():
        print(f"Variant {name}:")
        for stage in variant["stages"]:
            print(f"  stage {stage['name']}: {stage['status']} "
                  f"(exit {stage['exit_code']})")
        for key, artifact in variant["artifacts"].items():
            marker = "ok" if artifact["exists"] else "missing"
            print(f"  {key}: {artifact['path']} [{marker}]")
        if variant.get("handoff"):
            print(f"  handoff: {json.dumps(variant['handoff'], sort_keys=True)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="autocarp", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    pacing = commands.add_parser("pace", help="Run explicit single-cell bench pacing")
    pacing.add_argument("--paced-analysis", action="store_true", help="Include per-beat Vm analysis")
    pacing.add_argument("--options", type=_measurement_options, required=True, help="JSON pacing arguments")

    bench_route = commands.add_parser("bench-route", help="Probe bench or route an explicit single-cell protocol")
    bench_route.add_argument("--options", type=_measurement_options, default={})
    delivery = commands.add_parser("deliver-measurements", help="Write fresh JSON from hash-verified pacing receipts")
    delivery.add_argument("--options", type=_measurement_options, required=True)

    recording = commands.add_parser("measure", help="Measure fields, beats, restitution or clamp I-V curves")
    recording.add_argument("operation", choices=["field-crossings", "beat-measurements", "restitution-slope", "clamp-iv"])
    recording.add_argument("--options", type=_measurement_options, required=True,
                           help="JSON arguments with fresh output file or curve output_dir")

    route = commands.add_parser("route", help="Check study support without running a simulation")
    route.add_argument("study_id", nargs="?")
    route.add_argument("--parameters", type=json.loads)
    route.add_argument("--required-parameters", type=json.loads)
    probes = commands.add_parser("probe-recording", help="Export selected Vm traces and optional activation or apparent speed")
    probes.add_argument("recording_path", type=Path)
    probes.add_argument("output_dir", type=Path, help="New directory for CSV, PNG and JSON")
    probes.add_argument("--nodes", nargs="+", type=int, required=True, help="Zero-based indices in propagation order")
    probes.add_argument("--threshold-mv", type=float, help="First upward crossing")
    probes.add_argument("--xyz", action="append", nargs=3, type=float, help="Repeat per node for speed")
    probes.add_argument("--coordinate-unit", choices=["um", "mm", "cm", "m"])
    probes.add_argument("--points-path", type=Path, help="Matching .pts mesh instead of --xyz")
    probes.add_argument("--json", action="store_true")
    state = commands.add_parser("inspect-state", help="Compare a saved state with a target model without simulation")
    state.add_argument("state_path", type=Path)
    state.add_argument("target_model")
    route.add_argument("--workflow", action="store_true")
    route.add_argument("--recording", action="store_true")
    check = commands.add_parser("check-artifacts", help="Validate requested files before delivery")
    check.add_argument("workspace", type=Path)
    check.add_argument("--answer")
    check.add_argument("--field", action="append")
    check.add_argument("--answer-schema", type=json.loads, help="Self-contained JSON Schema for the answer object")
    check.add_argument("--figure", action="append", help="Repeat for each PNG and numeric plot CSV")
    check.add_argument("--report")
    check.add_argument("--no-execution",action="store_true")
    for sub in (route, check, state):
        sub.add_argument("--json", action="store_true", default=True)

    doctor_parser = commands.add_parser("doctor", help="Detect local simulator dependencies")
    doctor_parser.add_argument("--bench", action="store_true", help="Probe the configured bench only")
    doctor_parser.add_argument("--json", action="store_true", help="Print machine-readable results")

    dashboard = commands.add_parser("dashboard", help="Serve the local project control center")
    dashboard.add_argument("--port", type=int, default=8765)

    plan_parser = commands.add_parser("plan", help="Resolve the pinned cell-to-tissue recipe")
    _add_plan_arguments(plan_parser)

    run_parser = commands.add_parser("run", help="Run both cell-to-tissue variants")
    _add_plan_arguments(run_parser)

    status_parser = commands.add_parser("status", help="Inspect a run by ID")
    status_parser.add_argument("run_id")
    status_parser.add_argument(
        "--runs-dir",
        default=os.environ.get("AUTOCARP_RUNS_DIR", "runs"),
        help="Run directory root (default: runs or AUTOCARP_RUNS_DIR)",
    )
    status_parser.add_argument("--json", action="store_true", help="Print machine-readable results")

    replay_parser = commands.add_parser("replay", help="Replay a saved run into a new run ID")
    replay_parser.add_argument("run_id")
    replay_parser.add_argument("--run-id", dest="new_run_id", help="New run ID (default: generated)")
    replay_parser.add_argument(
        "--stage-timeout",
        type=float,
        default=None,
        help="Override the saved per-stage timeout in seconds",
    )
    replay_parser.add_argument(
        "--runs-dir",
        default=os.environ.get("AUTOCARP_RUNS_DIR", "runs"),
        help="Run directory root (default: runs or AUTOCARP_RUNS_DIR)",
    )
    replay_parser.add_argument("--json", action="store_true", help="Print machine-readable results")

    from autocarp.science_api import add_parsers
    add_parsers(commands)
    add_analyze_parser(commands)
    args = parser.parse_args(argv)

    if args.command in {"bench-route", "deliver-measurements"} or (args.command == "doctor" and args.bench):
        from autocarp.bench_workflow import execute
        name = "bench_route" if args.command == "doctor" else args.command.replace("-", "_")
        result = execute(Path.cwd(), name, getattr(args, "options", {}))
        print(json.dumps(result, allow_nan=False))
        return 0 if result["ok"] else 1

    if args.command == "pace":
        from autocarp.pacing import pace
        result = pace(Path.cwd(), args.options, analyze=args.paced_analysis)
        print(json.dumps(result, allow_nan=False))
        return 0 if result["ok"] else 1

    if args.command == "measure":
        if args.operation in ("restitution-slope", "clamp-iv"):
            from autocarp.curves import analyze as measure
        else:
            from autocarp.measurements import measure
        result = measure(Path.cwd(), args.operation.replace("-", "_"), args.options)
        print(json.dumps(result, allow_nan=False))
        return 0 if result["ok"] else 1

    if args.command in {"route", "check-artifacts", "inspect-state", "probe-recording"}:
        from autocarp.submission import check_artifacts, route_study
        try:
            if args.command == "route":
                result = route_study(args.study_id, args.parameters, args.workflow, args.recording, args.required_parameters)
            elif args.command == "probe-recording":
                from autocarp.probes import probe_recording
                result = probe_recording(args.recording_path, args.output_dir, args.nodes,
                                         args.threshold_mv, args.xyz, args.coordinate_unit, args.points_path)
            elif args.command == "inspect-state":
                from autocarp.protocol_guard import inspect_state
                result = inspect_state(args.state_path.absolute(), args.target_model)
            else:
                result = check_artifacts(args.workspace.absolute(), args.answer, args.field, args.figure, args.report, args.no_execution, answer_schema=args.answer_schema)
        except Exception as error:
            return _error(args, error)
        print(json.dumps(result))
        return 0 if result.get("ok", True) and result.get("model_matches",True) and result.get("route")!="blocked" else 1

    if args.command in {"complete", "complete-workflow", "science", "study", "study-replay", "studies", "report", "report-check", "workflow"}:
        from autocarp.science_api import run_command
        try:
            return run_command(args)
        except Exception as error:
            return _error(args,error)

    if args.command == "analyze":
        return run_analyze_command(args)

    if args.command == "dashboard":
        if not 0 <= args.port <= 65535:
            dashboard.error("port must be between 0 and 65535")
        try:
            serve_dashboard(args.port)
        except OSError as error:
            dashboard.exit(1, f"Could not start control center: {error}\n")
        return 0

    if args.command == "doctor":
        checks = doctor()
        dependencies_detected = all(checks.values())
        if args.json:
            print(json.dumps({
                "python": sys.executable,
                "dependencies_detected": dependencies_detected,
                "checks": checks,
            }, indent=2))
        else:
            print(f"Python environment: {sys.executable}")
            for name, location in checks.items():
                print(f"{name}: {location or 'missing'}")
            print("Discovery only. Executable identity, versions, and simulation readiness are unverified.")
        return 0 if dependencies_detected else 1

    if args.command == "plan":
        try:
            plan = _plan_from_args(args)
        except Exception as error:
            return _error(args, error)
        if args.json:
            print(json.dumps(plan, indent=2))
        else:
            _print_plan(plan)
        return 0

    if args.command == "run":
        try:
            plan = _plan_from_args(args)
            manifest = execute_plan(plan, args.runs_dir)
        except Exception as error:
            return _error(args, error)
        summary = _summary(manifest, args.runs_dir)
        if args.json:
            print(json.dumps(summary, indent=2))
        else:
            _print_summary(summary)
        return 0 if manifest["execution_status"] == "succeeded" else 1

    if args.command == "status":
        try:
            status = run_status(args.runs_dir, args.run_id)
        except Exception as error:
            return _error(args, error)
        if args.json:
            print(json.dumps(status, indent=2))
        else:
            _print_status(status)
        return 0

    if args.command == "replay":
        try:
            manifest = replay(
                args.runs_dir,
                args.run_id,
                new_run_id=args.new_run_id,
                stage_timeout_s=args.stage_timeout,
            )
        except Exception as error:
            return _error(args, error)
        summary = _summary(manifest, args.runs_dir)
        if args.json:
            print(json.dumps(summary, indent=2))
        else:
            _print_summary(summary)
        return 0 if manifest["execution_status"] == "succeeded" else 1

    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
