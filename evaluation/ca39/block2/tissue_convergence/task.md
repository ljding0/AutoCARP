# CA-39 Block 2 Task 1: Time-step convergence in 1D `tenTusscherPanfilov` tissue propagation

Generate a 1D cardiac cable mesh (`1.0 cm`, `dx = 500 um`) with `mesher` and run two `openCARP` monodomain simulations (`dt = 25.0 us` coarse vs `dt = 10.0 us` fine, `tend = 70.0 ms`) from scratch to measure activation time-step convergence. Do not generate plots.

## Mesh and simulation settings

1. Generate the 1D mesh into `mesh/cable500`:
   `mesher -size[0] 1.0 -size[1] 0 -size[2] 0 -resolution[0] 500 -mesh mesh/cable500`
2. Run two `openCARP +F <par_file>` simulations into `coarse/` (`dt = 25.0` us) and `fine/` (`dt = 10.0` us) using identical parameters otherwise:
   - `meshname = mesh/cable500`
   - `simID = coarse` (or `fine`)
   - `tend = 70.0`, `spacedt = 1.0`, `timedt = 5.0`
   - `num_imp_regions = 1`, `imp_region[0].im = tenTusscherPanfilov`, `imp_region[0].num_IDs = 1`, `imp_region[0].ID[0] = 0`
   - `num_gregions = 1`, `gregion[0].g_il = 0.174`, `gregion[0].num_IDs = 1`, `gregion[0].ID[0] = 0`
   - `num_stim = 1`, `stimulus[0].stimtype = 0`, `stimulus[0].strength = 100.0`, `stimulus[0].duration = 2.0`, `stimulus[0].start = 1.0`, `stimulus[0].x0 = -5100.0`, `stimulus[0].xd = 500.0`
   - `num_LATs = 1`, `lats[0].ID = act`, `lats[0].all = 0`, `lats[0].measurand = 0`, `lats[0].threshold = -20.0`, `lats[0].method = 1`

Retain these 5 required raw files (regular files, non-empty):
- `mesh/cable500.pts`, `mesh/cable500.elem`, `mesh/cable500.lon`
- `coarse/init_acts_act-thresh.dat`
- `fine/init_acts_act-thresh.dat`

## Measurement definitions

For each run (`coarse` and `fine`), read `init_acts_act-thresh.dat` (one activation time in `ms` per node, `-1.0` if unactivated) and node x-coordinates from `mesh/cable500.pts` (in `um`):
- `dt_us`: finite float (`25.0` for coarse, `10.0` for fine).
- `total_nodes`: integer total number of nodes in `init_acts_act-thresh.dat`.
- `activated_nodes`: integer count of nodes with activation time `>= 0.0`.
- `t_first_ms`: finite float — activation time at node index `0` (`ms`).
- `t_last_ms`: finite float — activation time at the last node index `total_nodes - 1` (`ms`).
- `span_ms`: finite float — `t_last_ms - t_first_ms` (`ms`).
- `apparent_cv_m_per_s`: finite float — `(x_last_um - x_first_um) * 1e-6 / (span_ms * 1e-3)` (`m/s`).

## Required `answer.json` (exact schema in `answer.schema.json`)

- `runs`: object with exact keys `"coarse"` and `"fine"`, each containing `dt_us`, `total_nodes`, `activated_nodes`, `t_first_ms`, `t_last_ms`, `span_ms`, `apparent_cv_m_per_s`.
- `convergence`: object with exact keys:
  - `delta_t_last_fine_minus_coarse_ms`: finite float (`runs.fine.t_last_ms - runs.coarse.t_last_ms`, ms)
  - `abs_delta_t_last_ms`: finite float (`abs(delta_t_last_fine_minus_coarse_ms)`, ms)
  - `relative_cv_change`: finite float (`abs(runs.fine.apparent_cv_m_per_s - runs.coarse.apparent_cv_m_per_s) / runs.fine.apparent_cv_m_per_s`)
  - `all_nodes_activated_both`: boolean (`runs.coarse.activated_nodes == runs.coarse.total_nodes and runs.fine.activated_nodes == runs.fine.total_nodes`)

Write valid JSON with unique keys and finite numbers (no `null`, `NaN`, or `Infinity`). Numeric tolerance is `0.005` in the stated units. Run `python3 -B validate_answer.py` before finishing.
