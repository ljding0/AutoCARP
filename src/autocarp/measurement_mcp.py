"""Compact, typed MCP schemas from the same strict models used by the CLI."""

import json
from pathlib import Path

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import CallToolResult, TextContent, Tool

from autocarp.measurements import REQUESTS, measure


def _tool(name, model):
    schema = model.model_json_schema()
    description = " ".join(schema.pop("description").split())
    schema.pop("title")
    # Keep the array item contract visible to clients that only forward properties.
    props = schema["properties"]
    if "regions" in props:
        region = schema.pop("$defs")["Region"]
        region.pop("title")
        props["regions"]["items"] = region
        for prop in region["properties"].values():
            prop.pop("title", None)
    for prop in props.values():
        prop.pop("title", None)
    return Tool(name=name, description=description, inputSchema=schema)


async def run(requests=REQUESTS, execute=measure):
    root = Path.cwd()
    server = Server("autocarp")

    @server.list_tools()
    async def list_tools():
        return [_tool(name, model) for name, model in requests.items()]

    # Validate once in the core so CLI and MCP return the same bounded diagnostics.
    @server.call_tool(validate_input=False)
    async def call_tool(name, arguments):
        if name not in requests:
            raise ValueError("Unknown measurement tool")
        result = execute(root, name, arguments)
        if not result["ok"]:
            return CallToolResult(
                isError=True,
                structuredContent=result,
                content=[TextContent(type="text", text=json.dumps(result))],
            )
        return result

    async with stdio_server() as (reader, writer):
        await server.run(reader, writer, server.create_initialization_options())
