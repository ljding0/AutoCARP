---
name: autocarp-science
description: Run, replay, analyze, or report openCARP studies and supplied recordings. Match the requested protocol and measurement convention, verify state handoff, and check required files before submission.
---

# AutoCARP scientific workflow

Read the requested models, settings, measurement definitions and deliverable paths first.
Keep every explicit setting and unit. In managed calls pass the original settings as
`required_parameters` alongside `parameters` for each component.

| Request | Start here |
| --- | --- |
| Supported explicit bench protocol | Focused `pace` if exposed by `autocarp-mcp --paced-analysis`, or `autocarp pace --paced-analysis --options '<JSON>'` |
| One managed cell, restitution, CV, slab, or organ study | `complete_study` |
| Multiple managed components, paced-state handoff, or report | `complete_workflow` with all components and requested paths |
| Supplied recording | `analyze_output`, `analyze_recording`, or `probe_recording` according to the requested measurement |

Focused pace supports DrouhardRoberge, tenTusscherPanfilov, Courtemanche
and OHara with the documented conductance scales. Check all settings before
running. The full MCP server exposes managed tools including `check_artifacts`.
The focused server exposes only `pace`. Use the installed CLI for other
operations if only the focused server is configured.

For a supplied state, call `inspect_state` with its absolute path and target model.
Stop the handoff if compatibility is uncertain or fails. Use a fresh destination
for each run or replay. Preserve seals, original artifacts, and component IDs.
Verify actual state loading and a source-bound measurement before claiming
handoff success. See [managed examples](references/managed.md) for exact schemas.

## Match the measurement before using it

Verify the model, stimulus, time steps and other protocol settings separately
from the measurement definition. Check the returned `measurement_convention`,
units, time origin, window, capture, and available measurements. Two built-in
Vm conventions are:

- `bench-vm-stimulus-threshold-sustained-v1` from focused pace. Stimulus-relative
  −20 mV onset, baseline from [−10, 0) ms, peak in [0, 30] ms,
  amplitude ≥70 mV, sustained recovery through the observed beat window.
  Check `clipped`, capture, and null durations.
- `bench-vm-max-dvdt-first-recovery-v1` from managed cell metrics. Complete
  BCL windows, first-sample baseline, maximum dV/dt segment midpoint,
  amplitude >40 mV, first interpolated APD90 recovery.

Pass `required_measurement_convention` to focused pace when the request specifies
an exact convention. Reuse returned values when they match the requested
definition. If only the simulation matches, keep the raw trace and analyze it
using the requested convention. Use `analyze_output` with `cell-metrics` and
the exact BCL. Set `options.required_measurement_convention` to
`bench-vm-max-dvdt-first-recovery-v1` when the task calls for that definition.
Managed cell metrics and summaries reject any other explicit ID. Calculate
from saved time and Vm samples for other definitions. Report unresolved measurements.

## Exact native fallback

Use the exact supplied native command or inspect the matching upstream example
under `$AUTOCARP_OPENCARP_ROOT/share/examples`. For cell protocols inspect the
configured bench with `--help`. For tutorials copy the full example to a fresh
directory and invoke its `run.py` using `$AUTOCARP_CARPUTILS_PYTHON` and the
configured settings. Preserve every requested parameter, input and dependency.
If support is uncertain, ask `route_study` once with exact inputs. A native
route ends catalog discovery. If no exact native route is available, report the
gap. Record the actual command and check the raw arrays and clocks after execution.

For numeric CSV batches use `analyze_output` with `trace-batch`, the real column
names and explicit units. For grouped CSV use `group_by` with an increasing clock
in each group. For multiple Vm fields use `activation-batch` with explicit
`threshold_mv` and matching mesh correspondence. Read measured times from the
saved clock. See the [scientific reference](references/science-reference.md).

## Finish

Save the requested deliverables at their exact relative paths. Then call
`check_artifacts` once with the absolute workspace and the requested files.
For example, the CLI equivalent for an answer with a required field is
`autocarp check-artifacts . --answer answer.json --field duration_ms`.
Pass `answer_schema` (CLI `--answer-schema`) when the request supplies a JSON
Schema. Include all requested PNG and numeric plot CSV files and any PDF.
Fix any missing or invalid file using the recorded evidence and check again.
A structural pass checks delivery. Verify numeric values and units separately.
After the check passes, finish with a normal reply linking the delivered files.
Use `no_execution=true` when verifying a claim that nothing ran. Reconcile
managed records with any direct simulator attempts before making that claim.

For CV, enable calibration only when requested. Keep target and achieved speed
separate. Restitution pairs APD(n) with preceding DI(n−1) on captured beats.
For IGB timings use the saved origin and interval. For mesh coordinates use the
declared unit. Check full recordings before claiming whole-tissue activation.
Report modeling simplifications and keep raw logs private.
