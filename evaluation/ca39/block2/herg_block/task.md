# CA-39 Block 2 Task 2: hERG (`GKr*0.5`) block in `OHara` human ventricular pacing

Run two openCARP `bench` single-cell 4-beat fixed-BCL pacing trains from scratch using the `OHara` model (`control` vs 50% `GKr` block) and quantify APD90 prolongation and peak-window dynamics using the CA-22 beat-window convention. Do not generate plots.

## Simulation settings and required raw outputs

Use `OHara` with identical pacing and solver settings in both runs:
- Ionic model: `OHara` (`--imp OHara`)
- BCL: `1000.0 ms` (`--bcl 1000.0`)
- Number of stimuli: `4` (`--numstim 4`)
- Duration: `4000.0 ms` (`--duration 4000.0`)
- Time step: `0.01 ms` (`--dt 0.01`)
- Output time step: `0.1 ms` (`--dt-out 0.1`)
- Stimulus start: `1.0 ms` (`--stim-start 1.0`)
- Stimulus strength: `80.0 uA/cm^2` (`--stim-curr 80.0`)
- Stimulus duration: `1.0 ms` (`--stim-dur 1.0`)
- Binary validated output prefix inside each output directory: `--bin --validate --no-trace --fout=cell`.

Run into separate workspace-relative subdirectories:
1. `control/`: unperturbed `OHara` (no `--imp-par`).
2. `block/`: `--imp-par GKr*0.5`.

Retain these 6 required raw files (regular files, non-empty):
- `control/{cell_header.txt,cell.t.bin,cell.Vm.bin}`
- `block/{cell_header.txt,cell.t.bin,cell.Vm.bin}`

## Measurement definitions (CA-22 pacing beat convention)

For each trace, anchor complete beats at `t0 = t[0]` (first saved time in `ms`; do not reset to zero). Count `N = floor((t[-1] - t0 + 1e-9) / 1000.0)` complete beats. For beat `b` (`0`-based `0..N-1`), include samples in `[t0 + b * 1000.0, t0 + (b + 1) * 1000.0)` using `t >= start - 1e-12` and `t < end - 1e-12`. Ignore any partial tail.

For the **last complete beat** (`b = N - 1`):
- `complete_beats`: integer `N`.
- `baseline_mv`: finite float — first included `Vm` in the last complete beat (`mV`).
- `peak_vm_mv`: finite float — maximum `Vm` in the last complete beat (first maximum on ties, `mV`).
- `peak_time_ms`: finite float — absolute time (`ms`) of `peak_vm_mv`.
- `apd90_ms`: finite float — linear-interpolated falling crossing of `baseline_mv + 0.1 * (peak_vm_mv - baseline_mv)` after `peak_time_ms` minus linear-interpolated rising crossing of `-20.0 mV` before `peak_time_ms` (`ms`).
- `last_two_beat_peak_drift_mv`: finite float — `abs(peak_vm(N-1) - peak_vm(N-2))` (`mV`).

## Required `answer.json` (exact schema in `answer.schema.json`)

- `conditions`: object with exact keys `"control"` and `"block"`, each containing `complete_beats`, `baseline_mv`, `peak_vm_mv`, `peak_time_ms`, `apd90_ms`, `last_two_beat_peak_drift_mv`.
- `drug_effect`: object with exact keys:
  - `delta_apd90_block_minus_control_ms`: finite float (`conditions.block.apd90_ms - conditions.control.apd90_ms`, ms)
  - `delta_peak_vm_block_minus_control_mv`: finite float (`conditions.block.peak_vm_mv - conditions.control.peak_vm_mv`, mV)
  - `block_prolongs_apd90`: boolean (`delta_apd90_block_minus_control_ms > 20.0`)

Write valid JSON with unique keys and finite numbers (no `null`, `NaN`, or `Infinity`). Numeric tolerance is `0.01` in the stated units. Run `python3 -B validate_answer.py` before finishing.
