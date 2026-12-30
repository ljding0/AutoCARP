# Single-cell three-beat pacing with `DrouhardRoberge`

Run an openCARP `bench` single-cell simulation from scratch and analyze the
resulting transmembrane voltage trace. Do not generate plots.

## Simulation settings and required raw output

Run `bench` in a workspace-relative subdirectory `pacing/` with these exact
parameters:

- Ionic model: `DrouhardRoberge` (`--imp DrouhardRoberge`)
- Stimulus start: `10.0 ms` (`--stim-start 10.0`)
- Stimulus strength: `60.0 uA/cm^2` (`--stim-curr 60.0`)
- Stimulus duration: `1.0 ms` (`--stim-dur 1.0`)
- Basic cycle length: `500.0 ms` (`--bcl 500.0`)
- Number of stimuli: `3` (`--numstim 3`)
- Total duration: `1500.0 ms` (`--duration 1500.0`)
- Time step: `0.01 ms` (`--dt 0.01`)
- Output time step: `1.0 ms` (`--dt-out 1.0`)
- Binary validated output prefix inside `pacing/`:
  `--bin --validate --fout=cell` (also pass `--no-trace` if invoking `bench`
  directly).

Retain the raw binary outputs inside `pacing/`, including `pacing/cell_header.txt`,
`pacing/cell.t.bin`, and `pacing/cell.Vm.bin` (1,501 little-endian `float64`
samples from `0.0` to `1500.0 ms`).

## Beat measurement definitions

Analyze beats 1, 2, and 3 using `stimulus_ms` equal to `10.0`, `510.0`, and
`1010.0 ms` respectively. For each beat, slice samples with relative time
`t = time_ms - stimulus_ms` in `[-10.0, 490.0] ms`:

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

- `beats`: object with keys `"1"`, `"2"`, `"3"`, each containing:
  - `baseline_mv`: float
  - `peak_mv`: float
  - `amplitude_mv`: float
  - `onset_ms`: float
  - `apd80_ms`: float
  - `apd90_ms`: float
- `summary`: object with keys:
  - `all_captured`: boolean, true iff all three beats satisfy
    `amplitude_mv >= 70.0` and have a valid `onset_ms`.
  - `all_complete`: boolean, true iff all three beats are captured and have
    valid `apd80_ms` and `apd90_ms`.
  - `apd90_beat3_minus_beat1_ms`: float (`beats["3"].apd90_ms - beats["1"].apd90_ms`).
  - `apd90_beat3_exceeds_beat1`: boolean (`apd90_beat3_minus_beat1_ms > 0`).
  - `apd90_non_monotonic`: boolean, true iff `beats["2"].apd90_ms` is strictly
    greater than both `beats["1"].apd90_ms` and `beats["3"].apd90_ms`.

Write valid JSON with unique keys and finite numbers. Required nested objects
accept only the stated keys; optional top-level commentary is allowed. Numeric
tolerance is `0.001` in the stated units.
