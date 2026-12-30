# Dual `GKr` block and `GNaL` enhancement in `OHara`

Run two openCARP `bench` single-cell 4-beat pacing simulations from scratch
using the human ventricular `OHara` model and compare baseline against combined
`IKr` reduction (`GKr*0.5`) and late sodium current enhancement (`GNaL*2.0`)
(4-beat trains; no steady-state equilibrium is assumed). Do not generate plots.

## Simulation settings and required raw outputs

Use `OHara` with identical pacing and solver settings in both runs:

- Ionic model: `OHara` (`--imp OHara`)
- Stimulus start: `20.0 ms` (`--stim-start 20.0`)
- Stimulus strength: `80.0 uA/cm^2` (`--stim-curr 80.0`)
- Stimulus duration: `0.5 ms` (`--stim-dur 0.5`)
- Basic cycle length: `1000.0 ms` (`--bcl 1000.0`)
- Number of stimuli: `4` (`--numstim 4`)
- Total duration: `4020.0 ms` (`--duration 4020.0`)
- Time step: `0.01 ms` (`--dt 0.01`)
- Output time step: `1.0 ms` (`--dt-out 1.0`)
- Binary validated output prefix inside each output directory:
  `--bin --validate --fout=cell` (also pass `--no-trace` if invoking `bench`
  directly).

Run the two conditions into separate workspace-relative subdirectories:

1. `baseline/`: unmodified `OHara` conductances (default parameters).
2. `perturbed/`: conductance scaling `--imp-par GKr*0.5,GNaL*2.0`.

Retain the raw binary outputs in `baseline/` and `perturbed/`, including
`cell_header.txt`, `cell.t.bin`, and `cell.Vm.bin` (4,021 little-endian
`float64` samples from `0.0` to `4020.0 ms`) in each directory.

## Beat measurement definitions

For each 1-based beat `k` (`1..4`) with `stimulus_ms = 20.0 + (k - 1) * 1000.0`,
slice samples with relative time `t = time_ms - stimulus_ms` in
`[-10.0, 990.0] ms` (clipped to the observed trace):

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
- **Triangulation (`triangulation_ms`)**: `apd90_ms - apd80_ms` on beat 4.

## Required `answer.json`

Write `answer.json` in the workspace root with:

- `conditions`: object with keys `"baseline"` and `"perturbed"`. Each contains:
  - `beat1_apd90_ms`: float
  - `beat4`: object with keys `baseline_mv`, `peak_mv`, `amplitude_mv`,
    `onset_ms`, `apd80_ms`, `apd90_ms`, `triangulation_ms`.
  - `apd90_beat4_minus_beat1_ms`: float (`beat4.apd90_ms - beat1_apd90_ms`).
- `contrast`: object comparing beat 4 (`perturbed - baseline`) and train adaptation:
  - `delta_onset_ms`: float (`perturbed.beat4.onset_ms - baseline.beat4.onset_ms`)
  - `delta_apd80_ms`: float (`perturbed.beat4.apd80_ms - baseline.beat4.apd80_ms`)
  - `delta_apd90_ms`: float (`perturbed.beat4.apd90_ms - baseline.beat4.apd90_ms`)
  - `delta_triangulation_ms`: float
    (`perturbed.beat4.triangulation_ms - baseline.beat4.triangulation_ms`)
  - `apd90_prolonged`: boolean (`delta_apd90_ms > 20.0`)
  - `triangulation_increased`: boolean (`delta_triangulation_ms > 1.0`)
  - `onset_delayed`: boolean (`delta_onset_ms > 0.05`)
  - `stronger_train_shortening`: boolean, true iff
    `conditions.perturbed.apd90_beat4_minus_beat1_ms < conditions.baseline.apd90_beat4_minus_beat1_ms - 10.0`.

Write valid JSON with unique keys and finite numbers. Required nested objects
accept only the stated keys; optional top-level commentary is allowed. Numeric
tolerance is `0.001` in the stated units.
