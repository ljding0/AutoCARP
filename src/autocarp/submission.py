"""Read-only routing and structural checks for requested research deliverables."""

from autocarp.science import ScienceError
from autocarp.protocol_guard import require_explicit, inspect_state, execution_evidence
from autocarp.studies import CATALOG
from autocarp.study_contract import resolve_parameters
from autocarp.workflow_export import inside, load_json, workspace_path

NATIVE = (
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
    except ScienceError as error:
        return dict(
            route="review",
            reason=str(error),
            guidance="Check parameter spelling and units via list_studies. If the exact protocol is outside the catalog, "
            + NATIVE,
        )
    return dict(
        route="complete_workflow" if workflow else "complete_study",
        parameters=resolved,
        defaulted=sorted(resolved.keys() - (parameters or {}).keys()),
        limits="Tutorial-controlled settings outside this list are not configurable. Use the exact native protocol if additional settings are specified.",
        scope="Parameter support only. Check inputs, environment and state compatibility before execution.",
    )


def _answer(path, keys):
    obj = load_json(path)
    if not isinstance(obj, dict) or not obj:
        raise ScienceError(
            "Write a nonempty JSON object with the requested measurements"
        )
    missing = [key for key in keys if key not in obj]
    if missing:
        raise ScienceError(
            "Add missing answer fields from source measurements: " + ", ".join(missing)
        )
    return dict(fields=len(obj))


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
    workspace, answer=None, fields=None, figures=None, report=None, no_execution=False
):
    root = workspace_path(workspace)
    if fields and not answer:
        raise ScienceError("Specify the answer JSON path for required fields")
    if not (answer or figures or report):
        raise ScienceError(
            "Specify at least one requested answer, figure or report path"
        )
    items = []

    def check(kind, name, reader, action):
        item = dict(kind=kind, path=name)
        items.append(item)
        try:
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
            lambda p: _answer(p, fields or []),
            "Write finite JSON at this relative path and check field names.",
        )
    for name in figures or []:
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
