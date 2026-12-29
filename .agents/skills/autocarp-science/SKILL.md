---
name: autocarp-science
description: Run, replay, analyze or report openCARP cell pacing, APD restitution, conduction velocity, Niederer tissue/slab and prepared organ studies. Use for single studies, multiple components, saved-state preparation/handoff, exact measured answers and plots, scientific PDF reports, and analysis of supplied Vm/IGB or CSV recordings. Check exact support, use native openCARP examples outside the catalog, and check requested files before delivery.
---

# AutoCARP scientific workflow

Read the request's models, protocols, component names and requested files before
executing anything.

For numeric CSVs call `analyze_output` once with `operation: trace-batch`, a
directory path and options such as
`{"files":["a.csv","b.csv"],"time":"t","time_unit":"ms","signals":{"V":"mV"},"thresholds":{"V":-30}}`.
For a single CSV pass its path and omit files. Optional output writes fresh
JSON with source hashes and returns a compact receipt. For long tables set
`group_by` to label column names. Each group needs its own increasing clock. Use exact headers and declared units. Each whole
trace uses the first sampled extrema, signed trapezoidal integral (signal ×
time), time-weighted mean and optional linear crossings (strict before,
inclusive after, empty if absent). No conversion or cycle inference.

For multiple Vm fields use `activation-batch` with directory, files,
threshold_mv and fresh output JSON. Read records[i].activation_ms by zero-based
node (first interpolated upward crossing, null if absent). Each field keeps
its own clock. Verify mesh correspondence separately.

- Inspect a supplied state first with `inspect_state(state_path, target_model)`
  using an absolute path. Stop the handoff on mismatch or uncertainty. Do not
  generate a replacement or start an uninitialized run without authorization.
- Preserve every explicit parameter and unit, including stimulus and time steps.
  Pass the original settings as `required_parameters` alongside `parameters`
  in `route_study`, `complete_study` or each workflow component. Never drop an
  unsupported setting. For a specified native command use that exact protocol.
- Before claiming nothing ran, pass `no_execution=true` to `check_artifacts`.
  Reconcile managed records with direct commands and failed attempts. A blocked
  later step does not erase earlier execution.

## Outside the managed catalog

For explicit native commands, custom protocols or unsupported models, skip
catalog calls and managed workflow setup even for multiple runs. Managed
pacing, restitution and cable studies accept tenTusscherPanfilov or
DrouhardRoberge. Organ pacing accepts DrouhardRoberge. The Niederer slab
uses its pinned model. For native work inspect the matching
supplied tutorial first. Otherwise look under `$AUTOCARP_OPENCARP_ROOT/share/examples`.
Copy the example and its auxiliary files into a fresh working directory. Inspect
`"$AUTOCARP_CARPUTILS_PYTHON" run.py --help` there, or inspect
`"$AUTOCARP_OPENCARP_ROOT/bin/bench" --help` for direct cell protocols.
Run only an authorized exact match with the configured environment and requested
settings. Record command, versions, input hashes and raw outputs. Check actual
arrays and clocks even after a zero exit. If no exact match exists, stop and
explain the gap. Never change the model or substitute a similar simulation.
Supplied recordings require no simulation. Preserve managed seals and originals.

## Managed work

For exact schemas, resumable jobs, named outputs and reports see
[managed examples](references/managed.md). Include requested paths in
`delivery_options` up front. Preserve component IDs, indexes and sealed originals.
Choose one route for the whole request:

| Request | Start here |
| --- | --- |
| Selected Vm traces, activation or probe speed | `probe_recording` (CSV, PNG, JSON) |
| Whole-field Vm/IGB recording only | `analyze_recording(workspace, recording_path)`; no simulation |
| One new cell, restitution, CV, slab or organ study | `complete_study` with explicit scientific parameters |
| Multiple components, a paced-state handoff, or a requested report document | `complete_workflow` with **all** components before execution |

If support is uncertain, call `route_study` once with the exact study ID and
parameters. Skip discovery for a known route. Use `list_studies` only for full
schemas. A successful tool transport can still return `ok=false`. Inspect the
reason and preserved outputs before continuing. Do not repeat failed requests.

## Before submitting

Check files together once they exist. Pass PNG and numeric plot CSV paths
together in `figures`. After a successful check, finish without repeating it.
Call `check_artifacts` with the absolute workspace and only the requested relative
paths. Example arguments for an answer, a required field, a plot and a PDF:

```json
{"workspace":"/absolute/project","answer":"measurements.json","fields":["duration_ms"],"figures":["trace.png","trace.csv"],"report":"report/report.pdf"}
```

CLI equivalents are `autocarp route cell-pacing` and
`autocarp check-artifacts . --answer measurements.json --field duration_ms --figure trace.png --figure trace.csv --report report/report.pdf`.
Repeat `--field` or `--figure` as needed. Correct missing or invalid files from
existing evidence. This checks structure only. Verify units, numbers, requested
nodes, time axes, report claims and source links separately. Finish with a
normal reply linking the requested files.

## Scientific rules

- `conduction-velocity` measures without tuning by default. For calibration set
  `converge=1`; set explicit `acceptance.speed_abs_tolerance_m_per_s` when
  requested. Keep target and achieved speed separate; formatted `results.dat`
  alone can hide precision needed for a tolerance decision.
- Cable calibration does not set conductivities in a separate Niederer slab.
- A .pts file has no unit metadata: use the input's stated coordinate unit.
  IGB times come from org_t/inc_t, not dim_t, timedt or a requested endpoint.
- APD90 uses complete pacing windows and starts at the midpoint of adjacent
  **sample times** where ΔVm/Δt is maximal: `(t[i-1] + t[i]) / 2`. This is not
  a 50%-voltage crossing. Prefer the core's measured APD result and complete-
  window count. Do not discard an initial complete recorded window as
  equilibration unless the requested protocol specifies that exclusion. It requires a
  >40 mV Vm excursion and an interpolated 90% repolarization crossing. Subthreshold or
  incomplete responses yield null, never zero. Peak similarity does not prove
  full-state convergence. Supported bench model calcium units are uM.
- Activation is the first interpolated upward threshold crossing over the whole
  field. Unactivated nodes stay unactivated. A partial window or sampled image
  does not establish full-heart activation.
- Restitution pairs APD(n) with preceding DI(n-1), pinned column 6. No captured
  S2 response means no measured DI/APD curve; do not invent points.
- Movies show actual saved frames and sampled volume nodes, not an anatomical
  surface. Disclose playback speed, isotropic conductivities, placeholder fibers
  and other simplifications. Exact replay establishes repeatability only.
- Originals are sealed and snapshotted automatically. Put derived outputs
  outside them. Seals detect accidental edits; they are not an OS sandbox.
- Never publish raw simulator logs/buildinfo. Keep private logs and publish
  source hashes plus minimal extracted evidence.

For individual operations, custom trace nodes, maps, animations, manual report
schemas or low-level execution, read [the scientific reference](references/science-reference.md).
Use those operations when the managed path does not cover the requested work.
