# Codex and Pi clean-install setup (CA-06)

This is the supported clean-host recipe for the CA-06 pilot. Build the locked
checkout, install its wheel into an isolated virtual environment, start that
environment's `autocarp-mcp` executable, and put the same `bin` directory on the
host and replay `PATH`. Use that installation for the host simulation and the
CLI replay.

The pilot uses Codex CLI 0.175.0 and Pi 1.9.0. The simulator environment
is the [pinned openCARP/carputils reference](../reference/cell-to-tissue.md#pinned-environment).

## 1. Choose explicit locations

Keep the install, workspace, and outputs in separate, known directories. Create a fresh case root for each session.

| Purpose | Variable | Example |
| --- | --- | --- |
| Locked AutoCARP checkout | `CHECKOUT` | Your AutoCARP checkout |
| Case root for all raw artifacts | `CASE` | A fresh folder under `$CHECKOUT/runs/` |
| Isolated Python environment | `VENV` | `$CASE/venv` |
| Fresh researcher workspace | `WORKSPACE` | `$CASE/workspace` |
| Run root (`AUTOCARP_RUNS_DIR`) | `RUNS` | `$CASE/simulations` |
| Pi clean profile | `PI_CODING_AGENT_DIR` | `$CASE/pi-config` |

```bash
CHECKOUT=$(git rev-parse --show-toplevel)
mkdir -p "$CHECKOUT/runs"
CASE=$(mktemp -d "$CHECKOUT/runs/ca-06-host-local.XXXXXX")
VENV="$CASE/venv"
WORKSPACE="$CASE/workspace"
RUNS="$CASE/simulations"
mkdir -p "$CASE" "$WORKSPACE" "$RUNS"
```

## 2. Build and install the locked wheel

```bash
cd "$CHECKOUT"
uv build --wheel --out-dir "$CASE/dist"
uv export --locked --no-emit-project --no-hashes --format requirements-txt \
  --output-file "$CASE/constraints.txt"
uv venv --python 3.12 "$VENV"
uv pip install --python "$VENV/bin/python" --constraint "$CASE/constraints.txt" \
  "$CASE"/dist/autocarp-*.whl
"$VENV/bin/autocarp" --help
```

The constraints file keeps the isolated environment on the committed
`uv.lock` resolution. `autocarp --help` must list `replay` and `analyze`; if it
does not, the wrong source tree was installed.

Install the researcher skill into the fresh workspace. The wheel contains the
Python package only, so copy the skill from the same checkout:

```bash
mkdir -p "$WORKSPACE/.agents/skills"
cp -R "$CHECKOUT/.agents/skills/autocarp-researcher" "$WORKSPACE/.agents/skills/"
git init -q "$WORKSPACE"
cat > "$WORKSPACE/AGENTS.md" <<'EOF'
For AutoCARP requests, use the installed autocarp-researcher skill in
.agents/skills/autocarp-researcher/SKILL.md and the connected autocarp MCP server.
EOF
```

## 3. Codex: clean profile and native stdio MCP

Use the case workspace with explicit provider and MCP settings. Set
`AUTOCARP_ERGO_URL` to the local Responses endpoint, including `/v1`, and set
the three simulator variables to your [pinned installation](../reference/cell-to-tissue.md#pinned-environment).
The example uses an Ergo endpoint that accepts unauthenticated local requests.

```bash
export AUTOCARP_ERGO_URL=http://127.0.0.1:8000/v1
source "$HOME/opencarp-v20.0/env.sh"
export AUTOCARP_OPENCARP_ROOT="$OPENCARP_ROOT"
export AUTOCARP_CARPUTILS_PYTHON="$HOME/opencarp-v20.0/venv_carputils/bin/python"
export AUTOCARP_CARPUTILS_SETTINGS="$HOME/.config/carputils/settings.yaml"

PROMPT="Compare default tissue initialization with initialization from a paced cell's saved state. Verify the handoff, explain the measured difference, and give me a command to replay the comparison."
cd "$WORKSPACE"
PATH="$VENV/bin:$PATH" codex --ask-for-approval never exec \
  --ignore-user-config --ephemeral --json -m ergo \
  -c 'model_provider="ergo-local"' \
  -c 'model_reasoning_effort="low"' -c 'web_search="disabled"' \
  -c "model_providers.ergo-local={name=\"Ergo (local)\",base_url=\"$AUTOCARP_ERGO_URL\",wire_api=\"responses\"}" \
  -c "mcp_servers.autocarp={command=\"$VENV/bin/autocarp-mcp\",cwd=\"$WORKSPACE\",env={AUTOCARP_RUNS_DIR=\"$RUNS\",AUTOCARP_OPENCARP_ROOT=\"$AUTOCARP_OPENCARP_ROOT\",AUTOCARP_CARPUTILS_PYTHON=\"$AUTOCARP_CARPUTILS_PYTHON\",AUTOCARP_CARPUTILS_SETTINGS=\"$AUTOCARP_CARPUTILS_SETTINGS\"}}" \
  "$PROMPT" > "$CASE/codex-events.jsonl"
```

The local provider rejects the native web-search tool type. The recorded
trace shows whether Codex discovered AutoCARP and called `run_recipe`.

## 4. Pi: clean profile and native stdio MCP

Pi uses a case-local agent directory. `models.json` defines the local provider;
`mcp.json` starts the installed server by absolute path. No credentials are
needed for this provider.

```bash
mkdir -p "$CASE/pi-config"
cat > "$CASE/pi-config/models.json" <<EOF
{
  "providers": {
    "ergo-local": {
      "baseUrl": "$AUTOCARP_ERGO_URL",
      "api": "openai-responses",
      "apiKey": "unused",
      "models": [
        {
          "id": "ergo",
          "name": "Ergo local",
          "contextWindow": 1048576,
          "maxTokens": 8192,
          "reasoning": true,
          "input": ["text"]
        }
      ]
    }
  }
}
EOF
cat > "$CASE/pi-config/mcp.json" <<EOF
{
  "mcpServers": {
    "autocarp": {
      "command": "$VENV/bin/autocarp-mcp",
      "args": [],
      "cwd": "$WORKSPACE",
      "env": {
        "AUTOCARP_RUNS_DIR": "$RUNS",
        "AUTOCARP_OPENCARP_ROOT": "$AUTOCARP_OPENCARP_ROOT",
        "AUTOCARP_CARPUTILS_PYTHON": "$AUTOCARP_CARPUTILS_PYTHON",
        "AUTOCARP_CARPUTILS_SETTINGS": "$AUTOCARP_CARPUTILS_SETTINGS"
      },
      "exposure": "direct"
    }
  }
}
EOF
PI_CODING_AGENT_DIR="$CASE/pi-config" PI_OFFLINE=1 pi mcp list --json
```

The server must report `"state": "connected"` and the six AutoCARP tools. Then
start the session with the same venv on `PATH`:

```bash
PI_CODING_AGENT_DIR="$CASE/pi-config" PI_OFFLINE=1 PATH="$VENV/bin:$PATH" \
  pi --model ergo-local/ergo --thinking off --no-session --mode json --print \
  --no-context-files --skill "$WORKSPACE/.agents/skills/autocarp-researcher" \
  --tools 'read,mcp__autocarp__*' "$PROMPT" > "$CASE/pi-events.jsonl"
```

## 5. Replay through the installed CLI

`manifest.json` records `replay.command` as `autocarp replay ...`. That command
is correct only when the installed venv's `bin` directory is on `PATH`. Run it
exactly as reported, then analyze the new run with the same CLI:

```bash
cd "$WORKSPACE"
RUN_ID=original-run-id
REPLAY_ID=fresh-replay-id
PATH="$VENV/bin:$PATH" autocarp replay --runs-dir "$RUNS" --run-id "$REPLAY_ID" -- "$RUN_ID"
PATH="$VENV/bin:$PATH" autocarp analyze "$RUNS/$REPLAY_ID"
```

The absolute `"$VENV/bin/autocarp"` also works. Replace the example IDs with
the original ID and a fresh ID. Analyze the exact run ID created by replay.

## Preflight evidence

`runs/ca-06-wheel-check.1dpWjJ/` records the isolated wheel install and run.
The Codex trace and replay are in `runs/ca-06-installed-hosts.4v9zgW/codex-positive/`.
The bounded Pi trace and replay are in `runs/ca-06-pi-bounded.oWEg2M/`.
These runs established the setup before final CA-06 acceptance.

## Optional recording-only sessions

For supplied data, start `autocarp-mcp --recording-only` in the workspace
containing the recordings. This mode registers one MCP tool, `measure`.
It needs no simulator. The default command still exposes the full server.
Use a separate Pi profile with this `mcp.json`, replacing both paths with
absolute physical paths on the host.

```json
{
  "mcpServers": {
    "autocarp": {
      "command": "/path/to/venv/bin/autocarp-mcp",
      "args": ["--recording-only"],
      "cwd": "/path/to/workspace",
      "exposure": "direct"
    }
  }
}
```

For Pi 1.9, use `--no-skills --no-extensions --extension builtin:mcp --tools read,write,edit,bash,mcp__autocarp__measure`.
Skip the simulation skills for this session. Use the normal profile for
simulation, plotting, reporting or other operations. This interface limits
MCP discovery and dispatch. Shell access and filesystem isolation remain
the host's responsibility.

Pass these arguments directly to `measure` for a CSV recording.

```json
{
  "operation": "trace-batch",
  "path": "/path/to/workspace/signals.csv",
  "options": {
    "time": "t",
    "time_unit": "ms",
    "signals": {"V": "mV"},
    "group_by": ["sample"],
    "thresholds": {"V": -30}
  }
}
```

Use the actual headers and units. Omit grouping for a single trace. Each
group needs increasing times. The core measures first sampled extrema,
signed trapezoidal integral, time-weighted mean and optional linearly
interpolated rising and falling crossings. For a compact response add
`output` to save full results, including input hashes.

For multiple Vm IGB files, use a directory and distinct basenames in
`files`. For one file, use its path and omit `files`. Both forms also
work for CSV.

```json
{
  "operation": "activation-batch",
  "path": "/path/to/workspace",
  "options": {
    "files": ["first.igb", "second.igb"],
    "threshold_mv": 0,
    "output": "/path/to/workspace/arrivals.json"
  }
}
```

Each field retains its own clock. The output contains first interpolated
upward crossing times in ms per zero-based node, with null for no observed
crossing. Check mesh correspondence before comparing fields.

Use direct absolute paths under the server working directory. Choose a
fresh `.json` output outside sealed trees. Activation requires this output.
Check `ok` and the returned receipt or error before using results.

For scalar fields such as calcium, multiple crossing levels or grouped beat
capture and recovery, see the [two-tool measurement profile](../measurements.md).
Select `--measurements` in a separate session.

## Pi installed workflow with skill discovery

For an installed science workflow in Pi 1.9.0, use the default
`autocarp-mcp` server from the same virtual environment as the `autocarp`
CLI. In `mcp.json`, use the absolute path to that server, an empty
`args` list and direct exposure. Keep the configured native simulator and
Python accessible. For focused pacing and other opt-in operations, use
the installed CLI commands documented for those operations.

The wheel contains the researcher and science skills. Copy them into the
`skills` directory of a fresh Pi agent configuration to enable automatic
discovery. Install the wheel and create the case-local provider and MCP
configuration before running these commands.

```bash
"$VENV/bin/python" - "$CASE/pi-config" <<'PY'
from importlib.resources import files
from pathlib import Path
from shutil import copytree
import sys

destination = Path(sys.argv[1]) / "skills"
destination.mkdir()
shipped = files("autocarp").joinpath("skills")
for name in ("autocarp-researcher", "autocarp-science"):
    copytree(Path(str(shipped.joinpath(name))), destination / name)
PY
PI_CODING_AGENT_DIR="$CASE/pi-config" PI_OFFLINE=1 PATH="$VENV/bin:$PATH" \
  pi --model "$MODEL" --no-session --mode json --print --no-context-files \
  --no-extensions --extension builtin:mcp \
  --tools 'read,write,edit,bash,mcp__autocarp__*' "$PROMPT"
```

Use a workspace without additional project-local skills when reproducing
this configuration. Pi advertises the two installed skills at startup
and can read the relevant instructions during the task. The earlier
CA-06 example uses a restricted tool set and explicitly registers a skill
for its historical comparison.
