# CA-39 Block 1 Task 1: Rate-dependent APD restitution and transient alternans in `tenTusscherPanfilov`

Run two openCARP `bench` single-cell 4-beat fixed-BCL pacing trains from scratch using the human ventricular `tenTusscherPanfilov` model and compare slow versus fast pacing (4-beat trains; no steady-state equilibrium is assumed). Do not generate plots.

## Simulation settings and required raw outputs

Use `tenTusscherPanfilov` with identical stimulus and solver settings in both runs:

- Ionic model: `tenTusscherPanfilov` (`--imp tenTusscherPanfilov`)
- Stimulus start: `20.0 ms` (`--stim-start 20.0`)
- Stimulus strength: `52.0 uA/cm^2` (`--stim-curr 52.0`)
- Stimulus duration: `1.0 ms` (`--stim-dur 1.0`)
- Number of stimuli: `4` (`--numstim 4`)
- Time step: `0.01 ms` (`--dt 0.01`)
- Output time step: `1.0 ms` (`--dt-out 1.0`)
- Binary validated output prefix inside each output directory: `--bin --validate --fout=cell` (also pass `--no-trace` when invoking `bench` directly).

Run the two fixed-BCL trains into separate workspace-relative subdirectories:

1. `slow/`: `bcl = 1000.0 ms`, `duration = 4020.0 ms` (stimuli at `20, 1020, 2020, 3020 ms`).
2. `fast/`: `bcl = 400.0 ms`, `duration = 1620.0 ms` (stimuli at `20, 420, 820, 1220 ms`).

Retain these six required raw binary files (regular files, non-empty):
- `slow/cell_header.txt`, `slow/cell.t.bin`, `slow/cell.Vm.bin`
- `fast/cell_header.txt`, `fast/cell.t.bin`, `fast/cell.Vm.bin`

## Beat measurement definitions

For each 1-based beat `k` (`1..4`) with `stimulus_ms = 20.0 + (k - 1) * bcl`, slice samples with stimulus-relative time `t = time_ms - stimulus_ms` in `[-10.0, bcl - 10.0] ms` (clipped to the observed trace):

- **Baseline (`baseline_mv`, mV)**: sample mean of `Vm` over `t in [-10.0, 0.0)`.
- **Peak (`peak_mv`, mV)**: earliest maximum of `Vm` over `t in [0.0, 30.0]`; `amplitude_mv = peak_mv - baseline_mv` (mV).
- **Onset (`onset_ms`, ms relative to stimulus)**: first rising linear crossing (`a < -20.0 <= b`) of `-20.0 mV` in `[0.0, peak_time]`, requiring `amplitude_mv >= 70.0 mV`.
- **Sustained recovery (`apd80_ms`, `apd90_ms`, ms)**: for fractions `f = 0.8` and `f = 0.9`, first falling linear crossing (`a > target >= b`) after `peak_time` of `target = peak_mv - f * amplitude_mv` such that every subsequent sample in the beat window remains `<= target`. Duration is `recovery_time - onset_ms`.
- **Null rule**: all 4 beats in both trains capture and recover completely; all reported numeric values must be finite floats (no `null`, `NaN`, or `Infinity`).

## Required `answer.json` (exact schema in `answer.schema.json`)

Write `answer.json` in the workspace root conforming strictly to `answer.schema.json`:

- `trains`: object with exact keys `"slow"` and `"fast"`. Each contains:
  - `beat_apd90_ms`: list of 4 finite floats (`[beat1, beat2, beat3, beat4]` `apd90_ms`, ms).
  - `beat4`: object with exact keys `baseline_mv`, `peak_mv`, `amplitude_mv`, `onset_ms`, `apd80_ms`, `apd90_ms`.
  - `apd90_beat4_minus_beat1_ms`: finite float (`beat4.apd90_ms - beat1.apd90_ms`, signed difference in ms).
- `restitution`: object comparing beat 4 (`fast - slow`) and beat-to-beat dynamics with exact keys:
  - `delta_peak_mv`: finite float (`fast.beat4.peak_mv - slow.beat4.peak_mv`, signed difference in mV)
  - `delta_apd80_ms`: finite float (`fast.beat4.apd80_ms - slow.beat4.apd80_ms`, signed difference in ms)
  - `delta_apd90_ms`: finite float (`fast.beat4.apd90_ms - slow.beat4.apd90_ms`, signed difference in ms)
  - `fast_shortens_apd90`: boolean (`delta_apd90_ms < -10.0`)
  - `fast_reduces_peak`: boolean (`delta_peak_mv < -1.0`)
  - `fast_alternates`: boolean, true iff for `fast.beat_apd90_ms` (`[b1, b2, b3, b4]`), `b2 < b1`, `b3 > b2`, and `b4 < b3`.
  - `opposite_train_adaptation`: boolean, true iff `trains.slow.apd90_beat4_minus_beat1_ms * trains.fast.apd90_beat4_minus_beat1_ms < 0`.

Write valid JSON with unique keys and finite numbers. Required nested objects accept only the stated keys; optional top-level commentary is allowed. Numeric tolerance is `0.001` in the stated units. Run `python3 -B validate_answer.py` to verify structure and required files before finishing.
