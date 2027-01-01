"""Reconcile independently audited CA-38 host exports into a renderer-ready bundle."""

import argparse
from collections import Counter
import csv
from decimal import InvalidOperation
from hashlib import sha256
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from ca38_reporting import (
    ATTEMPTS, DESIGN, digest, parse_csv, require, validate_attempts, validate_design,
)

HOST_COUNTS = {"ana": 24, "mac": 48}
AUDIT_NAME = "public-audit.json"
RUNTIME_PINS = ("plan", "incident_sha256", "runtime_segments_sha256")


def hash_bytes(raw):
    return sha256(raw).hexdigest()


def canonical_json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, indent=2).encode() + b"\n"


def valid_digest(value):
    return isinstance(value, str) and bool(digest(value))


def observed_slots(rows):
    evidence_fields = set(ATTEMPTS[6:]) - {"usage_coverage"}
    return {
        slot for slot, row in rows.items()
        if row["evidence_state"] != "unobserved" or row["usage_coverage"] != "none"
        or any(row[field] not in ("", None) for field in evidence_fields)
    }


def review_scope(audit, assignments, *, require_host=False):
    """Validate the declared slot scope and return it as a set."""
    scope = audit.get("audited_slots")
    require(isinstance(scope, list) and all(type(i) is int and i in assignments for i in scope),
            "invalid audited slot list")
    require(len(scope) == len(set(scope)), "duplicate audited slot")
    host = audit.get("host")
    if require_host or "host" in audit:
        require(isinstance(host, str) and host in HOST_COUNTS, "expected audit host ana or mac")
        require(all(assignments[i][0]["host"] == host for i in scope),
                f"{host}: audit covers slots assigned to another host")
    return set(scope)


def validate_export_audit(audit, design_sha, attempts_sha, assignments, rows):
    """Check the audit statement, its input digests and the covered evidence."""
    require(isinstance(audit, dict), "expected an audit manifest object")
    require(audit.get("design_sha256") == design_sha, "audit design digest does not match")
    require(audit.get("attempts_sha256") == attempts_sha, "audit attempt digest does not match")
    scope = review_scope(audit, assignments)
    if "source_audits" in audit:
        sources = audit["source_audits"]
        require(isinstance(sources, list) and 1 <= len(sources) <= len(HOST_COUNTS),
                "expected one or two host audit records")
        require("host" not in audit, "reconciled manifest carries its host scopes in source_audits")
        combined, hosts = set(), set()
        for source in sources:
            require(isinstance(source, dict), "invalid host audit record")
            host = source.get("host")
            require(isinstance(host, str) and host in HOST_COUNTS and host not in hosts,
                    "invalid or duplicate host audit record")
            require(source.get("design_sha256") == design_sha, f"{host}: source design digest differs")
            require(all(valid_digest(source.get(key)) for key in
                        ("attempts_sha256", "audit_sha256", "manifest_sha256")),
                    f"{host}: invalid source digest")
            combined |= review_scope(source, assignments, require_host=True)
            hosts.add(host)
        require(combined == scope, "reconciled scope differs from constituent host audits")
        recorded = audit.get("reconciliation_sha256")
        unsigned = {key: value for key, value in audit.items() if key != "reconciliation_sha256"}
        require(recorded == hash_bytes(canonical_json(unsigned)), "invalid reconciliation digest")
    else:
        require(valid_digest(audit.get("audit_sha256")), "invalid independent audit digest")
    require(observed_slots(rows) <= scope, "export contains evidence outside the audited slot scope")
    return scope


def reconcile(folders):
    """Return validated bundle bytes and the reconciliation manifest."""
    design_bytes = None
    sources, merged = {}, {}
    for folder in folders:
        current_design = (folder / "design.csv").read_bytes()
        raw_attempts = (folder / "attempts.csv").read_bytes()
        raw_manifest = (folder / AUDIT_NAME).read_bytes()
        audit = json.loads(raw_manifest)
        require(isinstance(audit, dict) and "source_audits" not in audit, "expected an independent host audit")
        if design_bytes is None:
            design_bytes = current_design
            design_sha = hash_bytes(design_bytes)
            assignments = validate_design(parse_csv(design_bytes, DESIGN, "design.csv"))
            require(Counter(pair["host"] for pair, _ in assignments.values()) == HOST_COUNTS,
                    "expected 48 Mac slots and 24 Ana slots in the design")
        else:
            require(current_design == design_bytes, "host exports have different design CSV bytes")

        host = audit.get("host")
        require(isinstance(host, str) and host in HOST_COUNTS and host not in sources,
                "expected one independent export per host")
        raw_rows = parse_csv(raw_attempts, ATTEMPTS, "attempts.csv")
        rows = validate_attempts(raw_rows, assignments)
        own_slots = {i for i, (pair, _) in assignments.items() if pair["host"] == host}
        require(observed_slots(rows) <= own_slots, f"{host}: evidence in another host's row")
        scope = validate_export_audit(audit, design_sha, hash_bytes(raw_attempts), assignments, rows)
        merged.update((int(row["slot"]), row) for row in raw_rows if int(row["slot"]) in own_slots)
        sources[host] = {
            "host": host, "design_sha256": design_sha, "attempts_sha256": audit["attempts_sha256"],
            "audit_sha256": audit["audit_sha256"], "audited_slots": sorted(scope),
            "manifest_sha256": hash_bytes(raw_manifest),
        }
        for key in RUNTIME_PINS:
            if key in audit:
                require(valid_digest(audit[key]), f"{host}: invalid {key}")
                sources[host][key] = audit[key]

    require(bool(sources), "expected at least one audited export")
    for slot, (pair, arm) in assignments.items():
        if slot not in merged:
            merged[slot] = dict.fromkeys(ATTEMPTS, "")
            merged[slot].update(
                slot=str(slot), pair_id=pair["pair_id"], task_id=pair["task_id"], arm=arm,
                order_position=str(int(pair["first_arm"] != arm)),
                evidence_state="unobserved", usage_coverage="none",
            )
    ordered_rows = [merged[slot] for slot in sorted(assignments)]
    normalized = validate_attempts(ordered_rows, assignments)
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, ATTEMPTS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(ordered_rows)
    attempt_bytes = buffer.getvalue().encode()
    audit = {
        "design_sha256": design_sha, "attempts_sha256": hash_bytes(attempt_bytes),
        "audited_slots": sorted(slot for source in sources.values() for slot in source["audited_slots"]),
        "source_audits": [sources[host] for host in sorted(sources)],
    }
    audit["reconciliation_sha256"] = hash_bytes(canonical_json(audit))
    validate_export_audit(audit, design_sha, audit["attempts_sha256"], assignments, normalized)
    return design_bytes, attempt_bytes, audit


def write_bundle(output, design_bytes, attempt_bytes, audit):
    require(not output.exists() and not output.is_symlink(), "output directory already exists")
    with TemporaryDirectory(prefix=".ca38-reconcile-", dir=output.parent) as staging:
        folder = Path(staging) / "bundle"
        folder.mkdir()
        (folder / "design.csv").write_bytes(design_bytes)
        (folder / "attempts.csv").write_bytes(attempt_bytes)
        (folder / AUDIT_NAME).write_bytes(canonical_json(audit))
        require(not output.exists() and not output.is_symlink(), "output directory already exists")
        folder.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", action="append", type=Path, required=True,
                        help="directory containing design.csv, attempts.csv and public-audit.json")
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="new directory for the reconciled bundle")
    args = parser.parse_args()
    try:
        bundle = reconcile(args.export)
        write_bundle(args.output_dir, *bundle)
    except (OSError, ValueError, InvalidOperation) as exc:
        parser.exit(1, f"CA-38 reconciliation failed: {exc}\n")
    audit = bundle[2]
    print(f"CA-38 reconciled {len(audit['audited_slots'])}/72 audited slot assignments "
          f"from {len(audit['source_audits'])} host export(s) into {args.output_dir}.")


if __name__ == "__main__":
    main()
