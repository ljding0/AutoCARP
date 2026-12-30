# Paired `GNa`/`Gsi` conductance block during rapid pacing in `DrouhardRoberge`

Run two openCARP `bench` 4-beat rapid-pacing simulations from scratch and
compare beat 1 and beat 4 between baseline and combined `GNa`/`Gsi` reduction
(no steady-state equilibrium is assumed). Do not generate plots.

## Simulation settings and required raw outputs

Use `DrouhardRoberge` with identical pacing settings in both runs:

- Ionic model: `DrouhardRoberge` (`--imp DrouhardRoberge`)
- Stimulus start: `20.0 ms` (`--stim-start 20.0`)
- Stimulus strength: `50.0 uA/cm^2` (`--stim-curr 50.0`)
- Stimulus duration: `1.0 ms` (`--stim-dur 1.0`)
- Basic cycle length: `400.0 ms` (`--bcl 400.0`)
- Number of stimuli: `4` (`--numstim 4`)
- Total duration: `1620.0 ms` (`--duration 1620.0`)
- Time step: `0.01 ms` (`--dt 0.01`)
- Output time step: `1.0 ms` (`--dt-out 1.0`)
- Binary validated output prefix inside each output directory:
  `--bin --validate --fout=cell` (also pass `--no-trace` if invoking `bench`
  directly).

Run the two conditions into separate workspace-relative subdirectories:

1. `baseline/`: `GNa*1.0,Gsi*1.0` (`gna_scale = 1.0`, `gsi_scale = 1.0`).
2. `blocked/`: `GNa*0.7,Gsi*0.6` (`gna_scale = 0.7`, `gsi_scale = 0.6`).

Retain the raw binary outputs in `baseline/` and `blocked/`, including
`cell_header.txt`, `cell.t.bin`, and `cell.Vm.bin` (1,621 little-endian
`float64` samples from `0.0` to `1620.0 ms`) in each directory.

## Beat measurement definitions

For each 1-based beat `k` (`1..4`) with `stimulus_ms = 20.0 + (k - 1) * 400.0`,
slice samples with relative time `t = time_ms - stimulus_ms` in
`[-10.0, 390.0] ms` (clipped to the observed trace):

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

- `conditions`: object with keys `"baseline"` and `"blocked"`. Each contains:
  - `beat1_apd90_ms`: float
  - `beat4`: object with keys `baseline_mv`, `peak_mv`, `amplitude_mv`,
    `onset_ms`, `apd80_ms`, `apd90_ms`.
  - `apd90_beat4_minus_beat1_ms`: float (`beat4.apd90_ms - beat1_apd90_ms`).
- `contrast`: object comparing beat 4 (`blocked - baseline`):
  - `delta_peak_mv`: float (`blocked.beat4.peak_mv - baseline.beat4.peak_mv`)
  - `delta_onset_ms`: float (`blocked.beat4.onset_ms - baseline.beat4.onset_ms`)
  - `delta_apd80_ms`: float (`blocked.beat4.apd80_ms - baseline.beat4.apd80_ms`)
  - `delta_apd90_ms`: float (`blocked.beat4.apd90_ms - baseline.beat4.apd90_ms`)
  - `peak_reduced`: boolean (`delta_peak_mv < 0`)
  - `onset_delayed`: boolean (`delta_onset_ms > 0`)
  - `apd90_shortened`: boolean (`delta_apd90_ms < 0`)
  - `opposite_train_adaptation`: boolean, true iff
    `conditions.baseline.apd90_beat4_minus_beat1_ms * conditions.blocked.apd90_beat4_minus_beat1_ms < 0`.

Write valid JSON with unique keys and finite numbers. Required nested objects
accept only the stated keys; optional top-level commentary is allowed. Numeric
tolerance is `0.001` in the stated units.
