# Length-dependent active tension and electrophysiological invariance

`em_beats.csv` contains genuine openCARP single-cell electromechanical traces
(`tenTusscherPanfilov` coupled to `stress_niederer11` and `stress_land17`).
Each model was prepaced for 50 s at `bcl = 500 ms` (following the tutorial's
`exp02`/`exp06` prepacing protocol) and then simulated for 1000 ms at constant
fiber stretch `0.85`, `1.00`, and `1.15`. The file provides beat 2
(`stimulus_ms = 500.0`, sampled at 1.0 ms from `490.0` to `990.0 ms`) across
all six `(stress_model, stretch)` groups, with columns:

`stress_model,stretch,stimulus_ms,time_ms,Vm_mV,Tension_kPa`

## Beat measurement definitions

Within each `(stress_model, stretch)` group, order samples by `time_ms` and
use the relative clock `t = time_ms - stimulus_ms` (in `ms`).

- **Baseline**: sample mean over `t in [-10, 0)`.
- **Peak**: earliest maximum over `t in [peak_start, peak_end]`;
  `amplitude = peak - baseline`.
- **Onset**: first rising linear crossing (`a < level <= b`) of `onset_level`
  falling in `[0, peak_time]`, requiring `amplitude >= min_amplitude`.
- **Sustained recovery at fraction `f`**: first falling linear crossing
  (`a > target >= b`) after `peak_time` of `target = peak - f * amplitude`
  such that every subsequent sample in the beat remains `<= target`.
  Duration is `recovery_time - onset`.

Apply these exact settings per channel:

1. **Transmembrane voltage (`Vm_mV`, units `mV`)**:
   - `baseline_window = [-10, 0)`
   - `peak_window = [0, 30]`
   - `onset_level = -20.0`, `min_amplitude = 70.0`
   - sustained recovery fractions `0.8` (`vm_apd80_ms`) and `0.9` (`vm_apd90_ms`)

2. **Active tension (`Tension_kPa`, units `kPa`)**:
   - `baseline_window = [-10, 0)`
   - `peak_window = [0, 300]`
   - `onset_level = 10.0`, `min_amplitude = 10.0`
   - sustained recovery fractions `0.5` (`tension_dur50_ms`) and `0.8`
     (`tension_dur80_ms`)

## Required calculations and `answer.json`

Report a JSON object in `answer.json` at the workspace root with:

- `models`: object with keys `stress_niederer11` and `stress_land17`. Each
  maps to an object with keys `"0.85"`, `"1.00"`, and `"1.15"`, each containing:
  - `vm_apd80_ms`: float
  - `vm_apd90_ms`: float
  - `tension_baseline_kpa`: float
  - `tension_amplitude_kpa`: float (`peak - baseline`)
  - `tension_peak_time_ms`: float (relative to `stimulus_ms`)
  - `tension_onset_ms`: float (relative to `stimulus_ms`)
  - `tension_dur50_ms`: float
  - `tension_dur80_ms`: float
- `summary`: object with keys:
  - `vm_stretch_invariant`: boolean, true iff across all six groups
    `max(vm_apd80_ms) - min(vm_apd80_ms) <= 0.01` and
    `max(vm_apd90_ms) - min(vm_apd90_ms) <= 0.01`.
  - `both_frank_starling`: boolean, true iff `tension_amplitude_kpa` strictly
    increases (`0.85 < 1.00 < 1.15`) in both models.
  - `peak_time_shift_ms`: object with keys `stress_niederer11` and
    `stress_land17`, each equal to
    `tension_peak_time_ms("1.15") - tension_peak_time_ms("0.85")`.
  - `opposite_peak_time_trend`: boolean, true iff the two shifts in
    `peak_time_shift_ms` are nonzero and have opposite signs.
  - `land17_elevated_diastolic_at_1p15`: boolean, true iff
    `models.stress_land17["1.15"].tension_baseline_kpa - models.stress_niederer11["1.15"].tension_baseline_kpa >= 5.0`.

Write valid JSON with unique keys and finite numbers to `answer.json` in the
workspace root. Required nested objects accept only the stated keys; optional
top-level commentary is allowed. Numeric tolerance is `0.001` in the stated
units.
