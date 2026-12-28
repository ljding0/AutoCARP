"""Offline checks for user-specified constraints, supplied states and run evidence."""

from pathlib import Path

from autocarp.science import ScienceError, fingerprint
from autocarp.workflow_export import load_json


def require_explicit(parameters, required):
    """Compare before applying defaults. A matching default is still an omission."""
    if required is None:
        return
    if not isinstance(required, dict) or not required:
        raise ScienceError(
            "Provide the nonempty original parameter object or omit required_parameters"
        )
    if parameters is None:
        parameters = {}
    if not isinstance(parameters, dict):
        raise ScienceError("Study parameters must be an object")
    missing = sorted(required.keys() - parameters.keys())
    changed = sorted(
        k
        for k in required.keys() & parameters.keys()
        if required[k] != parameters[k]
        or isinstance(required[k], bool) != isinstance(parameters[k], bool)
    )
    if missing or changed:
        raise ScienceError(
            f"Explicit protocol mismatch. Missing: {missing}. Changed: {changed}. "
            "Preserve every requested setting and unit. Do not drop unsupported parameters to use defaults."
        )


def inspect_state(state_path, target_model):
    """Check declared ionic model identity only, without generating a replacement."""
    from autocarp.analysis import ArtifactError, parse_state_vector

    if not isinstance(target_model, str) or not target_model.strip():
        raise ScienceError("Specify the intended ionic model")
    if not isinstance(state_path, (str, Path)):
        raise ScienceError("Provide the path to an existing saved state")
    path = Path(state_path)
    if not path.is_absolute() or not path.is_file() or path.suffix.lower() != ".sv":
        raise ScienceError("Provide an absolute path to the existing .sv file")
    if path.stat().st_size > 16 * 1024 * 1024:
        raise ScienceError("State too large for model inspection")
    try:
        before = fingerprint(path)
        model, entries = parse_state_vector(path)
        if before != fingerprint(path):
            raise ScienceError("State changed while reading")
    except (OSError, ArtifactError) as exc:
        raise ScienceError(
            "Cannot identify a unique state model. Stop before execution."
        ) from exc
    if not model or not entries:
        raise ScienceError(
            "Missing state model or annotated values. Stop before execution."
        )
    match = model == target_model
    return dict(
        observed_model=model,
        target_model=target_model,
        model_matches=match,
        sha256=before["sha256"],
        scope="Read-only model identity check. No simulation by this operation. State values and protocol not validated.",
        guidance="Verify the remaining protocol constraints before using this state."
        if match
        else "Stop this handoff. Do not regenerate a state, change the model or run without the supplied state.",
    )


def execution_evidence(root):
    """Report surviving managed manifests only. Their absence cannot prove nonexecution."""
    records = []
    for folder in ("original", "attempts", "replay"):
        parent = root / folder
        if parent.is_symlink():
            raise ScienceError("Cannot establish execution history through an alias")
        for path in sorted(parent.rglob("study.json")):
            if path.resolve() != path or not path.is_file():
                raise ScienceError(
                    "Cannot establish execution history through an alias"
                )
            data = load_json(path)
            if not isinstance(data, dict) or not data.get("execution_status"):
                raise ScienceError(
                    "Cannot establish execution history from a malformed study manifest"
                )
            records.append(
                dict(
                    path=str(path.relative_to(root)),
                    study=data.get("study_id"),
                    status=data["execution_status"],
                    exit_code=data.get("exit_code"),
                )
            )
    return dict(
        records=records,
        scope="Existing managed manifests only. Include failed and replayed runs. Absence does not prove that no process ran.",
    )
