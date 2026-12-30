# Paired `GNa`/`Gsi` conductance contrast in `DrouhardRoberge`

Run two openCARP `bench` single-cell simulations from scratch and compare
beat 2 between a control condition and a conductance-perturbed condition. Do
not generate plots.

## Simulation settings and required raw outputs

Use `DrouhardRoberge` with identical pacing settings in both runs:

- Ionic model: `DrouhardRoberge` (`--imp DrouhardRoberge`)
- Stimulus start: `10.0 ms` (`--stim-start 10.0`)
- Stimulus strength: `60.0 uA/cm^2` (`--stim-curr 60.0`)
- Stimulus duration: `1.0 ms` (`--stim-dur 1.0`)
- Basic cycle length: `500.0 ms` (`--bcl 500.0`)
- Number of stimuli: `2` (`--numstim 2`)
- Total duration: `1000.0 ms` (`--duration 1000.0`)
- Time step: `0.01 ms` (`--dt 0.01`)
- Output time step: `1.0 ms` (`--dt-out 1.0`)
- Binary validated output prefix inside each output directory:
  `--bin --validate --fout=cell` (also pass `--no-trace` if invoking `bench`
  directly).

Run the two conditions into separate workspace-relative subdirectories:

1. `control/`: `GNa*1.0,Gsi*1.0` (baseline conductances, `gna_scale = 1.0`,
   `gsi_scale = 1.0`).
2. `perturbed/`: `GNa*0.5,Gsi*1.5` (reduced sodium conductance `gna_scale = 0.5`,
   elevated slow inward conductance `gsi_scale = 1.5`).

Retain the raw binary outputs in `control/` and `perturbed/`, including
`cell_header.txt`, `cell.t.bin`, and `cell.Vm.bin` (1,001 little-endian
`float64` samples from `0.0` to `1000.0 ms`) in each directory.

## Beat measurement definitions

For each condition, analyze beat 2 (`stimulus_ms = 510.0 ms`) over relative
time `t = time_ms - 510.0` in `[-10.0, 490.0] ms`:

- **Baseline (`baseline_mv`)**: sample mean of `Vm` over `t in [-10.0, 0.0)`.
- **Peak (`peak_mv`)**: earliest maximum of `Vm` over `t in [0.0, 30.0]`;
  `amplitude_mv = peak_mv - baseline_mv`.
- **Onset (`onset_ms`)**: first rising linear crossing (`a < -20.0 <= b`) of
  `-20.0 mV` in `[0.0, peak_time]`, requiring `amplitude_mv >= 70.0 mV`.
- **Sustained recovery (`apd80_ms`, `apd90_ms`)**: for fractions `f = 0.8`
  and `f = 0.9`, first falling linear crossing (`a > target >= b`) after
  `peak_time` of `target = peak_mv - f * amplitude_mv` such that every
  subsequent sample in the beat window remains `<= target`. Duration is
  `recovery_time - onset_ms`.

## Required `answer.json`

Write `answer.json` in the workspace root with:

- `conditions`: object with keys `"control"` and `"perturbed"`, each containing:
  - `baseline_mv`: float
  - `peak_mv`: float
  - `amplitude_mv`: float
  - `onset_ms`: float
  - `apd80_ms`: float
  - `apd90_ms`: float
- `contrast`: object with keys:
  - `delta_peak_mv`: float (`perturbed.peak_mv - control.peak_mv`)
  - `delta_onset_ms`: float (`perturbed.onset_ms - control.onset_ms`)
  - `delta_apd80_ms`: float (`perturbed.apd80_ms - control.apd80_ms`)
  - `delta_apd90_ms`: float (`perturbed.apd90_ms - control.apd90_ms`)
  - `peak_reduced`: boolean (`delta_peak_mv < 0`)
  - `onset_delayed`: boolean (`delta_onset_ms > 0`)
  - `apd90_prolonged`: boolean (`delta_apd90_ms > 0`)

Write valid JSON with unique keys and finite numbers. Required nested objects
accept only the stated keys; optional top-level commentary is allowed. Numeric
tolerance is `0.001` in the stated units.
