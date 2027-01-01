---
name: autocarp-pacing
description: Run openCARP single-cell pacing with the AutoCARP pace tool and verify the requested simulation and analysis files.
---

# AutoCARP pacing

Read the task and list the requested conditions, parameters, units, measurement definitions and deliverables.

- For a supported single-cell protocol, start with `mcp__autocarp__pace`. Run each condition once into a fresh output directory. Match the requested model, pacing cycle, stimulus and sampling settings. For conductance multipliers such as `--imp-par GKr*0.8`, pass `scales={"GKr":0.8}`. Use direct bench for protocols the pace tool cannot represent.
- Keep the required raw files, including `cell_header.txt`, `cell.t.bin` and `cell.Vm.bin`. Confirm success and inspect the returned beat measurements and receipt. Reuse the returned measurements where the task's units, time origin and definitions agree. Calculate any additional quantities from the retained traces or measurements.
- Write the answer to the requested workspace path. Read back the saved file and check its required keys, values and units. Confirm the raw files are still present before replying.
