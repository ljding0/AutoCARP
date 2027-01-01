"""Read-only routing and structural checks for requested research deliverables."""

import csv
import hashlib
import math

from autocarp.science import ScienceError
from autocarp.protocol_guard import require_explicit, inspect_state, execution_evidence
from autocarp.studies import CATALOG
from autocarp.study_contract import UnsupportedModel, parameter_schema, resolve_parameters
from autocarp.workflow_export import inside, json_bytes, parse_json, relative, workspace_path

NATIVE = (
    "Skip further catalog calls. Check any supplied state against the requested model first. "
    "Inspect the matching supplied tutorial or $AUTOCARP_OPENCARP_ROOT/share/examples "
    "using its run.py --help with $AUTOCARP_CARPUTILS_PYTHON, or bench --help. "
    "Use a fresh directory and the exact requested protocol only if supported and authorized. "
    "Otherwise report the unsupported requirement. Never substitute a model or protocol."
)


def route_study(
    study_id=None,
    parameters=None,
    workflow=False,
    recording=False,
    required_parameters=None,
):
    require_explicit(parameters, required_parameters)
    if recording:
        if study_id or parameters:
            raise ScienceError("Separate existing recording analysis from new studies")
        return dict(
            route="analyze_recording",
            guidance="Use workspace and recording_path. No simulation. Use analyze_output for a specific node or quantity.",
        )
    if study_id is None:
        if parameters:
            raise ScienceError("Supply study_id with parameters")
        return dict(route="catalog", studies=list(CATALOG), outside_catalog=NATIVE)
    if study_id not in CATALOG:
        return dict(route="native", reason="Outside managed catalog", guidance=NATIVE)
    try:
        if (
            study_id == "organ-pacing"
            and isinstance(parameters, dict)
            and parameters.get("initial_state")
        ):
            state = inspect_state(
                parameters["initial_state"],
                parameters.get("model", CATALOG[study_id]["defaults"]["model"]),
            )
            if not state["model_matches"]:
                return dict(route="blocked", state=state)
        resolved = resolve_parameters(study_id, parameters)
    except UnsupportedModel as error:
        return dict(route="native", reason=str(error), guidance=NATIVE)
    except ScienceError as error:
        return dict(
            route="review",
            reason=str(error),
            accepted_parameters=sorted(parameter_schema(study_id)["properties"]),
            guidance="Check spelling, units and constraints. Keep all required settings. If outside the catalog, "
            + NATIVE,
        )
    return dict(
        route="complete_workflow" if workflow else "complete_study",
        parameters=resolved,
        defaulted=sorted(resolved.keys() - (parameters or {}).keys()),
        limits="Tutorial-controlled settings outside this list are not configurable. Use the exact native protocol if additional settings are specified.",
        scope="Parameter support only. Check inputs, environment and state compatibility before execution.",
    )


def _answer(path, keys, schema):
    data = json_bytes(path)
    obj = parse_json(data)
    if not isinstance(obj, dict) or not obj:
        raise ScienceError(
            "Write a nonempty JSON object with the requested measurements"
        )
    missing = [key for key in keys if key not in obj]
    if missing:
        raise ScienceError(
            "Add missing answer fields from source measurements: " + ", ".join(missing)
        )
    if schema is not None:
        from jsonschema import Draft202012Validator
        from jsonschema.exceptions import SchemaError, ValidationError
        from referencing import Registry
        from referencing.exceptions import Unresolvable

        try:
            Draft202012Validator.check_schema(schema)
            Draft202012Validator(schema, registry=Registry()).validate(obj)
        except SchemaError as exc:
            raise ScienceError("Correct the supplied answer schema") from exc
        except Unresolvable as exc:
            raise ScienceError("Use self-contained answer schemas with local references") from exc
        except ValidationError as exc:
            where = ".".join(map(str, exc.absolute_path)) or "answer"
            raise ScienceError(f"Answer schema failed at {where}: {exc.validator}") from exc
    return dict(fields=len(obj), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def _series(path):
    """Check a numeric plot table without assuming axis order, units or sampling."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        labels = [s.strip() for s in next(rows, [])]
        if len(labels) < 2 or not all(labels) or len(set(labels)) != len(labels):
            raise ScienceError("Use at least two distinct, named columns")
        try:
            for label in labels:
                float(label)
        except ValueError:
            pass
        else:
            raise ScienceError("Expected a header before numeric samples")
        count = 0
        for row in rows:
            if not row:
                continue
            if len(row) != len(labels):
                raise ScienceError(f"Wrong column count at line {rows.line_num}")
            try:
                finite = all(math.isfinite(float(value)) for value in row)
            except ValueError:
                finite = False
            if not finite:
                raise ScienceError(f"Expected finite numeric plot data at line {rows.line_num}")
            count += 1
        if not count:
            raise ScienceError("Missing plot data rows")
        return dict(columns=len(labels), rows=count)


def _figure(path):
    from PIL import Image

    with Image.open(path, formats=["PNG"]) as image:
        image.verify()
    with Image.open(path, formats=["PNG"]) as image:
        image.load()
        return dict(width=image.width, height=image.height)


def _report(path):
    from pypdf import PdfReader

    with path.open("rb") as stream:
        pdf = PdfReader(stream)
        if pdf.is_encrypted or not len(pdf.pages):
            raise ScienceError("Provide a readable PDF with pages")
        return dict(pages=len(pdf.pages))


def check_artifacts(
    workspace, answer=None, fields=None, figures=None, report=None, no_execution=False, *, answer_schema=None
):
    root = workspace_path(workspace)
    if (fields or answer_schema is not None) and not answer:
        raise ScienceError("Specify the answer JSON path for required fields")
    if answer_schema is not None and not isinstance(answer_schema, dict):
        raise ScienceError("Answer schema must be a JSON object")
    if not (answer or figures or report):
        raise ScienceError(
            "Specify at least one requested answer, figure or report path"
        )
    items = []

    def check(kind, name, reader, action):
        item = dict(kind=kind, path=name)
        items.append(item)
        try:
            requested = root / relative(name)
            if not requested.exists() and not requested.is_symlink():
                raise ScienceError(f"Missing required {kind} file: {name}")
            path = inside(root, name)
            if path != root / name:
                raise ScienceError("Use an unaliased workspace path")
            item.update(reader(path), ok=True)
        except Exception as exc:
            item.update(
                ok=False,
                reason=str(exc)
                if isinstance(exc, ScienceError)
                else type(exc).__name__,
                action=action,
            )

    if answer is not None:
        check(
            "answer",
            answer,
            lambda p: _answer(p, fields or [], answer_schema),
            "Save the requested JSON object at this path with the required fields and types. Check it against the raw measurements.",
        )
    for name in figures or []:
        if str(name).lower().endswith(".csv"):
            check("series", name, _series,
                  "Check the numeric CSV against its source. Preserve missing observations, never invent values.")
            continue
        check(
            "figure",
            name,
            _figure,
            "Export the requested plot from its measured series as a readable PNG here.",
        )
    if report is not None:
        check(
            "report",
            report,
            _report,
            "Check the report specification with check_report and render the PDF here.",
        )
    evidence = execution_evidence(root) if no_execution else None
    if no_execution and evidence["records"]:
        items.append(
            dict(
                kind="execution",
                ok=False,
                action="Review the recorded studies and disclose actual attempts. Distinguish a blocked downstream step from prior runs.",
            )
        )
    return dict(
        execution=evidence,
        ok=all(i["ok"] for i in items),
        artifacts=items,
        scope="Requested files and structure only. Verify values, units, plot clocks and report claims against raw outputs separately.",
    )
