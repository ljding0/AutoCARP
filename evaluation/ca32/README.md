# CA-32 multi-model single-cell pacing and conductance contrast benchmark

These two public development tasks extend single-cell end-to-end openCARP
`bench` evaluation beyond `DrouhardRoberge` to two human ventricular ionic
models (`tenTusscherPanfilov` and `OHara`), run from scratch in 4-beat trains
(no steady-state equilibrium is claimed). Both follow the CA-31 participant
contract, common prompt, and binary trace layout.

- **Tier 2 (`pacing`)**: `tenTusscherPanfilov` 4-beat fixed-BCL trains at
  `slow/` (`bcl = 1000 ms`, `duration = 4020 ms`) versus `fast/` (`bcl = 400 ms`,
  `duration = 1620 ms`), testing rate-dependent APD90 shortening (`-52.74 ms`
  at beat 4), peak reduction (`-4.13 mV`), transient short-long-short alternans
  (`303.83 -> 229.97 -> 266.47 -> 252.48 ms`), and opposite beat-1-to-beat-4
  adaptation (`+1.40 ms` slow vs `-51.34 ms` fast).
- **Tier 3 (`contrast`)**: `OHara` 4-beat pacing (`bcl = 1000 ms`,
  `duration = 4020 ms`) under `baseline/` (default conductances) versus
  `perturbed/` (`--imp-par GKr*0.5,GNaL*2.0`), testing APD90 prolongation
  (`+144.89 ms`), triangulation increase (`+2.94 ms`), unchanged fast upstroke
  onset (`0.000 ms`, `onset_delayed = false`), and stronger beat-1-to-beat-4
  shortening (`-108.52 ms` vs `-37.46 ms`).

Run the CA-32 tests from the repository root:

```sh
python3 -B -m unittest discover -s tests -p 'test_ca32*.py' -v
```
