# CA-39 Block 1 Task 2: Single-cell voltage-clamp I-V curve in `tenTusscherPanfilov`

Run four openCARP `bench` single-cell voltage-clamp steps from scratch using the human ventricular `tenTusscherPanfilov` model to construct a 4-point current-voltage (I-V) curve (`-40, -20, 0, +20 mV`). Do not generate plots.

## Simulation settings and required raw outputs

Use `tenTusscherPanfilov` with identical clamp timing and solver settings across all four steps:

- Ionic model: `tenTusscherPanfilov` (`--imp tenTusscherPanfilov`)
- Clamp start: `10.0 ms` (`--clamp-start 10.0`)
- Clamp duration: `100.0 ms` (`--clamp-dur 100.0`)
- Total duration: `120.0 ms` (`--duration 120.0`)
- Time step: `0.01 ms` (`--dt 0.01`)
- Output time step: `0.1 ms` (`--dt-out 0.1`)
- Stimulus current: `0.0 uA/cm^2` (`--stim-curr 0.0`)
- Binary validated output prefix inside each step directory: `--bin --validate --fout=clamp --no-trace`.

Run the four clamp voltage steps into separate workspace-relative subdirectories:

1. `step_m40/`: `--clamp -40.0`
2. `step_m20/`: `--clamp -20.0`
3. `step_0/`: `--clamp 0.0`
4. `step_p20/`: `--clamp 20.0`

Retain these 16 required raw binary files (regular files, non-empty; one voltage header per step directory with `t`, `Vm`, and `Iion` binary entries):
- `step_m40/{clamp_header.txt,clamp.t.bin,clamp.Vm.bin,clamp.Iion.bin}`
- `step_m20/{clamp_header.txt,clamp.t.bin,clamp.Vm.bin,clamp.Iion.bin}`
- `step_0/{clamp_header.txt,clamp.t.bin,clamp.Vm.bin,clamp.Iion.bin}`
- `step_p20/{clamp_header.txt,clamp.t.bin,clamp.Vm.bin,clamp.Iion.bin}`

## Measurement definitions (CA-22 clamp window convention)

For each step, read `clamp.t.bin` (absolute time in `ms`), `clamp.Vm.bin` (`mV`), and `clamp.Iion.bin` (`uA/cm^2`) using the endianness and data types declared in `clamp_header.txt`.

- **Clamp window**: use saved **absolute times in ms**, including **both endpoints** of `[10.0, 110.0]` with `1e-9 ms` boundary tolerance (`10.0 - 1e-9 <= t <= 110.0 + 1e-9`). Do **not** shift time by a pacing `t0`.
- **Per-step metrics**:
  - `clamp_mv`: finite float — command clamp potential (`-40.0`, `-20.0`, `0.0`, or `20.0` mV).
  - `peak_inward_iion`: finite float — minimum `Iion` (`uA/cm^2`) over the included clamp window samples.
  - `peak_inward_time_ms`: finite float — earliest absolute time (`ms`) within the clamp window achieving `peak_inward_iion` (first minimum on ties).
  - `end_iion`: finite float — `Iion` (`uA/cm^2`) at the **last included sample** in the clamp window.
  - `end_vm_mv`: finite float — `Vm` (`mV`) at the **last included sample** in the clamp window.
  - `sample_count`: integer — exact number of samples included in the clamp window.
- **Null rule**: all four steps must produce finite numeric values (no `null`, `NaN`, or `Infinity`).

## Required `answer.json` (exact schema in `answer.schema.json`)

Write `answer.json` in the workspace root conforming strictly to `answer.schema.json`:

- `steps`: object with exact keys `"step_m40"`, `"step_m20"`, `"step_0"`, `"step_p20"`. Each contains exact keys:
  - `clamp_mv`, `peak_inward_iion`, `peak_inward_time_ms`, `end_iion`, `end_vm_mv`, `sample_count`.
- `iv_summary`: object with exact keys:
  - `most_negative_peak_step`: string in `["step_m40", "step_m20", "step_0", "step_p20"]` — step key with the minimum `peak_inward_iion`.
  - `most_negative_peak_iion`: finite float — minimum `peak_inward_iion` across all four steps (`uA/cm^2`).
  - `delta_end_iion_p20_minus_m40`: finite float — signed difference `steps.step_p20.end_iion - steps.step_m40.end_iion` (`uA/cm^2`).
  - `end_iion_increases_m40_to_p20`: boolean (`delta_end_iion_p20_minus_m40 > 0.0`).
  - `clamp_voltage_reached_all_steps`: boolean (`all(abs(steps[s].end_vm_mv - steps[s].clamp_mv) <= 0.1 for s in steps)`).

Write valid JSON with unique keys and finite numbers. Required nested objects accept only the stated keys; optional top-level commentary is allowed. Numeric tolerance is `0.001` in the stated units. Run `python3 -B validate_answer.py` to verify structure and required files before finishing.
