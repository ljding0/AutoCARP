# Choosing a smaller AutoCARP session

Give the host a short description of the operation at startup. Preview the choice without launching a server.

```sh
python -m autocarp.focus --intent 'pace a ventricular cell' --model OHara --explain
```

Omit `--explain` to use the command as a stdio MCP server. The host can change the description when starting a new session. The selector uses words in the supplied description. It reads no study files, never chooses numerical parameters and never executes a simulation on its own.

| Intent | What the server exposes |
|---|---|
| Pace a cell with a supported model | One `pace` tool returning beat measurements |
| Measure a CSV recording or IGB field | Beat and field measurement tools |
| Analyze voltage clamp or restitution | Curve analysis tools |
| Mixed or unclear scope, tissue, organ, workflow or report | The original catalog |
| Pacing with an explicitly unsupported model | Native guidance with no plugin tools |

For mixed work, choose explicit modes for each step when the full catalog does not cover the protocol. Check all model names and options against the native simulator. If a helper cannot express the required operation, use the installed openCARP tools directly where supported, preserve the model and original settings, and report any unsupported step. Never silently substitute a different protocol. The model argument informs discovery only. It does not constrain subsequent calls. See [pacing](pacing.md) for the required simulator configuration.

CA-32 uses an explicit pacing profile on both tasks. Its end-to-end results do not measure automatic selection or curve analysis.
