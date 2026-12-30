# CA-29 authentic openCARP tutorial recording benchmark

These two public development tasks use genuine recordings produced by pinned
upstream openCARP v20.0 library examples that were not used in CA-19 through
CA-28. Both follow the CA-26/CA-28 participant contract and flat-packet layout.

## Authentic upstream recordings

See [provenance.json](provenance.json) for exact openCARP v20.0 commit,
`carputils` version and source digest, upstream tutorial file SHA-256 hashes,
resolved commands, raw output hashes, and packet pins.

- **Tier 2 (`mapping`)**: `02_EP_tissue/06_lats/run.py` (exact default run,
  2D bidomain `DrouhardRoberge` 10 mm × 10 mm sheet, 2,601 nodes, 1 ms frames).
  Supplies unmodified `vm.igb` and `phie.igb` plus `nodes.csv`. Tests `-10 mV`
  rising and `-70 mV` falling `vm` crossings (100% coverage across all four
  zones) versus `-10 mV` falling `phie` crossings, where `zone_3` near the
  ground electrode falls to 354/663 (53.4% < 80% threshold) and is withheld
  (`eligible=false`, `median_ms=null`).
- **Tier 3 (`population`)**: `01_EP_single_cell/12_parallel_single_cell/run.py`
  invoked via its `run()` entry point using its `parser()` defaults
  (`--imp DrouhardRoberge`, `--stim-curr 60.0`, `--dt 0.01`, `--dt-out 1.0`,
  with `bench` default `--numstim 1`, `--stim-start 1.0`, `--stim-dur 1.0`)
  across a deterministic 3 × 3 `(GNa, Gsi)` scaling grid (distinct from the
  script's `__main__` block, which runs an unseeded 200-sample Latin Hypercube
  of spontaneous `Severi` at `--stim-curr 0.0` for `250000 ms`). Supplies
  `population_beats.csv` and applies an operational `100 mV` amplitude
  criterion (distinct from physiological capture), observing that
  `cell_GNa0.1_Gsi0.5` and `cell_GNa0.1_Gsi1.0` fall below 100 mV amplitude
  while `cell_GNa0.1_Gsi2.0` exceeds 100 mV with a peak at `52.0 ms`, `APD90`
  increases monotonically with `Gsi` (+362 ms span at `GNa*1.0`), and onset
  time increases as `GNa` decreases at `Gsi*2.0` (descriptive voltage-trace
  properties only; no causal mechanism claimed from `Vm` alone).

Run the CA-29 tests from the repository root:

```sh
python3 -B -m unittest discover -s tests -p 'test_ca29*.py' -v
```
