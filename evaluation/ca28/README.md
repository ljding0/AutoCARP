# CA-28 authentic openCARP tutorial recording benchmark

These two public development tasks use genuine recordings produced by pinned
upstream openCARP v20.0 library examples that were not used in CA-19 through
CA-26. Both follow the CA-26 participant contract and flat-packet layout.

## Participant contract

Give each participant a fresh workspace containing every regular file in the
assigned packet (`public/gradient` or `public/stretch`) and nothing else.
Use [prompt.txt](prompt.txt) verbatim in both arms (identical to CA-26).
Both arms expose the four standard Pi tools; the treatment arm adds the two
CA-27 typed measurement tools (`field_crossings` with optional regional
coverage medians and `beat_measurements`). Budgets are 300 seconds, 120 tool
calls, and eight identical calls without artifact progress, with no automatic
retries.

The evaluator calls `evaluation.ca28.oracle.grade(task, workspace)` with
`gradient` or `stretch`. The [oracle](oracle.py) uses only the Python standard
library, verifies pinned packet SHA-256 hashes, and reads only `answer.json`.

## Authentic upstream recordings

See [provenance.json](provenance.json) for exact openCARP v20.0 commit,
upstream tutorial script hashes, resolved CLI commands, and packet SHA-256
pins.

- **Tier 2 (`gradient`)**: `02_EP_tissue/05C_Regions_vs_Gradients/run.py`
  (`--slabsize 10000 --resolution 500`, default `--min_scf 0.1 --max_scf 2.0`,
  `MahajanShiferaw`). Supplies unmodified `region_vm.igb` and
  `gradient_vm.igb` alongside `nodes.csv`. Documents and excludes the direct
  stimulus strip (`x_um <= 2500`, peak ~235 mV in frames 3–14), measures `-75 mV`
  sampled-frame crossings (distinct from simulator event-clock LATs) and
  threshold durations (distinct from APD90), and distinguishes median of
  per-node differences from difference of regional medians.
- **Tier 3 (`stretch`)**: `01_EP_single_cell/06_EM_coupling/run.py`
  (published protocols `exp02`–`exp05` for `stress_niederer11` and
  `exp06`–`exp09` for `stress_land17`, `tenTusscherPanfilov`, 50 s prepacing
  at `bcl = 500 ms`, constant fiber stretches `0.85`, `1.00`, `1.15`).
  Supplies beat 2 at 1.0 ms sampling in `em_beats.csv`, testing one-way
  electrophysiological invariance, Frank-Starling length-dependent tension,
  opposite time-to-peak shifts (`-100 ms` vs `+82 ms`), and elevated diastolic
  tension in `stress_land17` at `lambda = 1.15`.

Run the CA-28 tests from the repository root:

```sh
python3 -B -m unittest discover -s tests -p 'test_ca28*.py' -v
```
