"""Select a small MCP surface at session startup from a researcher description."""

import argparse
import json
import re


def select(intent: str, model: str | None = None) -> dict:
    """Select capabilities only. Never infer scientific or simulator parameters."""
    from autocarp.paced_analysis import CONDUCTANCES

    words = set(re.findall(r"[a-z0-9]+", intent.casefold()))
    chosen = set()
    if words & {"clamp", "restitution", "iv"}:
        chosen.add("curve-analysis")
    if words & {"igb", "csv", "recording", "recordings", "traces"}:
        chosen.add("measurements")
    if words & {"pace", "pacing", "paced", "bench", "stimuli"}:
        chosen.add("paced-analysis")
    if words & {"organ", "mesh", "tissue", "workflow", "report", "replay"}:
        chosen.add("catalog")
    if len(chosen) != 1 or "catalog" in chosen:
        return dict(
            mode="catalog",
            advice="Review the full catalog for mixed or unclear work. Use native openCARP for unsupported settings.",
        )
    mode = chosen.pop()
    if mode == "paced-analysis" and model is not None and model not in CONDUCTANCES:
        return dict(
            mode="native",
            advice="Inspect native bench support for the requested model and preserve its exact parameters. Do not substitute another model.",
        )
    return dict(
        mode=mode,
        advice="Validate the protocol and units before use. Inspect native openCARP if the requested operation is unavailable.",
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--intent", required=True, help="Brief description of the operation"
    )
    parser.add_argument("--model", help="Exact ionic model for pacing")
    parser.add_argument(
        "--explain", action="store_true", help="Print the decision without starting MCP"
    )
    args = parser.parse_args(argv)
    decision = select(args.intent, args.model)
    if args.explain:
        print(json.dumps(decision))
        return
    mode = decision["mode"]
    if mode == "native":
        from mcp.server.fastmcp import FastMCP

        FastMCP("autocarp", instructions=decision["advice"]).run(transport="stdio")
        return
    from autocarp.mcp_server import cli

    cli([] if mode == "catalog" else ["--" + mode])


if __name__ == "__main__":
    main()
