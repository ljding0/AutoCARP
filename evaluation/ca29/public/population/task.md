# Conductance-scaled single-cell population of models

`population_beats.csv` contains genuine openCARP single-cell transmembrane
voltage traces from a 3 × 3 conductance-scaled population of `DrouhardRoberge`
cells (`gna_scale` in `{0.1, 0.5, 1.0}` and `gsi_scale` in `{0.5, 1.0, 2.0}`,
stimulated with `60.0 uA/cm^2` at `stimulus_ms = 1.0`, sampled at 1.0 ms from
`0.0` to `500.0 ms`). Columns are:

`cell_id,gna_scale,gsi_scale,stimulus_ms,time_ms,Vm_mV`

## Beat measurement definitions

Within each `cell_id` group, order samples by `time_ms` and use the relative
clock `t = time_ms - stimulus_ms` (in `ms`):

- **Baseline**: sample mean over `t in [-1, 0)` (the pre-stimulus resting
  sample at `time_ms = 0.0`).
- **Peak**: earliest maximum over `t in [0, 60]`;
  `amplitude = peak - baseline`.
- **Operational amplitude criterion (`captured`)**: in this exercise, a trace
  is marked `captured = true` iff `amplitude >= 100.0 mV` AND it has a first
  rising linear crossing (`a < -20.0 <= b`) of `onset_level = -20.0 mV` in
  `[0, peak_time]`. Note that this 100 mV cutoff is an operational
  full-amplitude criterion for this analysis, distinct from physiological
  excitation (traces below 100 mV amplitude may still depolarize past 0 mV).
- **Sustained recovery at fraction `f`**: for captured cells, first falling
  linear crossing (`a > target >= b`) after `peak_time` of
  `target = peak - f * amplitude` such that every subsequent sample in the
  beat remains `<= target`. Duration is `recovery_time - onset`. For
  uncaptured cells, report `null` for `apd80_ms` and `apd90_ms`.

Compute `apd80_ms` (`f = 0.8`) and `apd90_ms` (`f = 0.9`).

## Required calculations and `answer.json`

Report a JSON object in `answer.json` at the workspace root with:

- `cells`: object keyed by each of the nine `cell_id` values
  (`cell_GNa{gna}_Gsi{gsi}`), each containing:
  - `captured`: boolean
  - `complete`: boolean (true iff captured and both `apd80_ms` and `apd90_ms`
    are non-null)
  - `amplitude_mv`: float (`peak - baseline`)
  - `peak_mv`: float
  - `peak_time_ms`: float (relative to `stimulus_ms`)
  - `onset_ms`: float or `null` (first rising `-20 mV` crossing in
    `[0, peak_time]`, or `null` if none)
  - `apd80_ms`: float or `null`
  - `apd90_ms`: float or `null`
- `summary`: object with keys:
  - `captured_count`: integer count of captured cells out of 9.
  - `uncaptured_cells`: sorted list of `cell_id` values with `captured == false`.
  - `gsi_rescues_low_gna`: boolean, true iff `cell_GNa0.1_Gsi0.5` and
    `cell_GNa0.1_Gsi1.0` are uncaptured while `cell_GNa0.1_Gsi2.0` is captured.
  - `apd90_increases_with_gsi`: boolean, true iff for both `GNa0.5` and
    `GNa1.0`, `apd90_ms` strictly increases across `Gsi0.5 < Gsi1.0 < Gsi2.0`.
  - `apd90_span_at_gna1p0_ms`: float equal to
    `cells.cell_GNa1.0_Gsi2.0.apd90_ms - cells.cell_GNa1.0_Gsi0.5.apd90_ms`.
  - `onset_slows_with_lower_gna_at_gsi2p0`: boolean, true iff at `Gsi2.0`,
    `onset_ms` strictly increases as `GNa` decreases
    (`GNa1.0 < GNa0.5 < GNa0.1`).

Write valid JSON with unique keys and finite numbers to `answer.json` in the
workspace root. Required nested objects accept only the stated keys; optional
top-level commentary is allowed. Numeric tolerance is `0.001` in the stated
units.
