# CA-31 fixed-BCL rate-dependence and conductance contrast benchmark

These two public development tasks adapt `01_EP_single_cell/02B_APD_restitution`
to fixed-BCL 4-beat `DrouhardRoberge` pacing trains run from scratch with
openCARP `bench` (no steady-state equilibrium is claimed). Both follow the
CA-30 participant contract, common prompt, and binary trace layout.

- **Tier 2 (`pacing`)**: compares 4-beat `slow/` (`bcl = 800 ms`, `duration = 3220 ms`)
  versus `fast/` (`bcl = 350 ms`, `duration = 1420 ms`) fixed-BCL trains,
  testing rate-dependent APD90 shortening (`-43.80 ms` at beat 4) and opposite
  beat-1-to-beat-4 adaptation (`+23.67 ms` slow vs `-20.13 ms` fast).
- **Tier 3 (`contrast`)**: compares 4-beat rapid pacing (`bcl = 400 ms`,
  `duration = 1620 ms`) under `baseline/` (`GNa*1.0,Gsi*1.0`) versus `blocked/`
  (`GNa*0.7,Gsi*0.6`), testing peak reduction (`-0.650 mV`), onset delay
  (`+0.229 ms`), APD90 shortening (`-98.851 ms`), and opposite beat-1-to-beat-4
  adaptation (`-8.470 ms` baseline vs `+23.815 ms` blocked).

Run the CA-31 tests from the repository root:

```sh
python3 -B -m unittest discover -s tests -p 'test_ca31*.py' -v
```
