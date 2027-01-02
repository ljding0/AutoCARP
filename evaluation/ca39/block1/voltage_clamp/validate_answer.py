"""Actor-visible structural and required-files validator for CA-39 Block 1 Voltage Clamp.

Contains NO target values or numerical oracle. Derives all key/type checks directly
from answer.schema.json in the workspace root.
"""

import json
import math
import sys
from pathlib import Path

REQUIRED_FILES = [
    f"{step}/{fn}"
    for step in ("step_m40", "step_m20", "step_0", "step_p20")
    for fn in ("clamp_header.txt", "clamp.t.bin", "clamp.Vm.bin", "clamp.Iion.bin")
]


def _no_nan(tok: str):
    raise ValueError(f"Non-finite JSON constant not allowed: {tok}")


def _finite_float(s: str) -> float:
    v = float(s)
    if not math.isfinite(v):
        raise ValueError(f"Non-finite JSON float not allowed: {s}")
    return v


def _unique_pairs(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate JSON key: {k}")
        obj[k] = v
    return obj


def _resolve_ref(schema: dict, root: dict) -> dict:
    if "$ref" in schema:
        parts = schema["$ref"].lstrip("#/").split("/")
        cur = root
        for part in parts:
            cur = cur[part]
        return cur
    return schema


def _validate(val, schema: dict, root: dict, path: str, errors: list[str]):
    schema = _resolve_ref(schema, root)
    t = schema.get("type")
    if t == "object":
        if not isinstance(val, dict):
            errors.append(f"{path}: expected object, got {type(val).__name__}")
            return
        req = schema.get("required", [])
        props = schema.get("properties", {})
        for k in req:
            if k not in val:
                errors.append(f"{path}: missing required key {k!r}")
        if schema.get("additionalProperties") is False:
            extra = sorted(set(val.keys()) - set(props.keys()))
            if extra:
                errors.append(f"{path}: unexpected extra keys {extra}")
        for k, sub in props.items():
            if k in val:
                _validate(val[k], sub, root, f"{path}.{k}", errors)
    elif t == "array":
        if not isinstance(val, list):
            errors.append(f"{path}: expected array, got {type(val).__name__}")
            return
        if "minItems" in schema and len(val) < schema["minItems"]:
            errors.append(f"{path}: expected at least {schema['minItems']} items, got {len(val)}")
        if "maxItems" in schema and len(val) > schema["maxItems"]:
            errors.append(f"{path}: expected at most {schema['maxItems']} items, got {len(val)}")
        item_schema = schema.get("items")
        if item_schema:
            for idx, item in enumerate(val):
                _validate(item, item_schema, root, f"{path}[{idx}]", errors)
    elif t == "number":
        if type(val) not in (int, float) or not math.isfinite(val):
            errors.append(f"{path}: expected finite number, got {val!r}")
    elif t == "integer":
        if type(val) is not int:
            errors.append(f"{path}: expected integer, got {val!r}")
    elif t == "boolean":
        if type(val) is not bool:
            errors.append(f"{path}: expected boolean, got {val!r}")
    elif t == "string":
        if type(val) is not str:
            errors.append(f"{path}: expected string, got {val!r}")
        elif "enum" in schema and val not in schema["enum"]:
            errors.append(f"{path}: value {val!r} not in allowed enum {schema['enum']}")


def validate_workspace(ws: Path) -> tuple[bool, list[str]]:
    errors: list[str] = []
    for rel in REQUIRED_FILES:
        p = ws / rel
        if p.is_symlink() or not p.is_file() or p.stat().st_size == 0:
            errors.append(f"missing or empty required file: {rel}")
    ans_p = ws / "answer.json"
    schema_p = ws / "answer.schema.json"
    if not schema_p.is_file():
        errors.append("missing answer.schema.json")
        return False, errors
    if ans_p.is_symlink() or not ans_p.is_file():
        errors.append("missing answer.json")
        return False, errors
    try:
        schema = json.loads(schema_p.read_text(encoding="utf-8"))
        ans = json.loads(
            ans_p.read_text(encoding="utf-8"),
            parse_constant=_no_nan,
            parse_float=_finite_float,
            object_pairs_hook=_unique_pairs,
        )
    except Exception as exc:
        errors.append(f"JSON parse error: {exc}")
        return False, errors
    _validate(ans, schema, schema, "$", errors)
    return len(errors) == 0, errors


def main():
    ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    ok, errs = validate_workspace(ws)
    print(json.dumps({"ok": ok, "errors": errs}, indent=2))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
