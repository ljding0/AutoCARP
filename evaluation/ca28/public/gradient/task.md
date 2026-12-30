# Region-wise versus gradient-wise repolarization heterogeneity

These recordings come from two openCARP 2D monodomain sheet simulations
(`MahajanShiferaw`, 10 mm × 10 mm, 500 µm spacing, 441 nodes, 1 ms frame
spacing from 0 to 300 ms) comparing two representations of `GKr`/`GKs`
heterogeneity along `y`:

- `region_vm.igb`: four discrete bands along `y` (`band_0` through `band_3`),
  each with a uniform conductance multiplier increasing from bottom to top.
- `gradient_vm.igb`: a single domain whose `GKr`/`GKs` scaling varies
  continuously as a linear gradient along `y`.
- `nodes.csv`: node metadata with columns `node`, `x_um`, `y_um`, `band`, and
  `direct_stimulus`.

## Direct-stimulus exclusion and crossing definitions

A transmembrane stimulus strip is applied along the left edge (`x_um <= 2500`,
marked `direct_stimulus=true` in `nodes.csv`), where the applied current drives
`Vm` above 100 mV during early frames. Do not interpret those stimulus peaks
physiologically. Exclude all `direct_stimulus=true` nodes and analyze only the
315 propagated nodes (`direct_stimulus=false`: 75 nodes each in `band_0`,
`band_1`, `band_2`, and 90 nodes in `band_3`).

Measure threshold crossings on the 1 ms sampled IGB voltage traces (units `mV`,
time units `ms`, clock `org_t + frame_index * inc_t` with `org_t = 0` when
omitted), using linear interpolation between adjacent samples:

- **Depolarization crossing (`t_depol`)**: first rising crossing of `-75.0 mV`
  (`a < -75.0 <= b`).
- **Repolarization crossing (`t_repol`)**: first falling crossing of `-75.0 mV`
  (`a > -75.0 >= b`).

Note that these sampled-frame crossing times differ slightly from an internal
simulator event clock, and `t_repol - t_depol` is a **threshold duration**
at `-75 mV`, not true APD90.

## Required calculations and `answer.json`

For each propagated band (`band_0`, `band_1`, `band_2`, `band_3`), require full
node coverage (every propagated node in the band crosses in the requested
direction; otherwise report `null` for that metric). Use the standard median
(average of the two middle values for even counts):

- `node_count`: integer count of propagated nodes in the band.
- `region_depol_median_ms`: median `t_depol` in `region_vm.igb`.
- `gradient_depol_median_ms`: median `t_depol` in `gradient_vm.igb`.
- `region_repol_median_ms`: median `t_repol` in `region_vm.igb`.
- `gradient_repol_median_ms`: median `t_repol` in `gradient_vm.igb`.
- `region_duration_median_ms`: median of per-node `t_repol - t_depol` in
  `region_vm.igb`.
- `gradient_duration_median_ms`: median of per-node `t_repol - t_depol` in
  `gradient_vm.igb`.
- `diff_of_medians_ms`: `gradient_duration_median_ms - region_duration_median_ms`.
- `median_of_diffs_ms`: median of per-node `(dur_gradient - dur_region)` across
  the band's propagated nodes (distinct from `diff_of_medians_ms`).

At the top level of `answer.json`, report:

- `bands`: object with keys `band_0`, `band_1`, `band_2`, `band_3` mapping to
  the per-band objects above.
- `region_dispersion_ms`: `bands.band_0.region_duration_median_ms - bands.band_3.region_duration_median_ms`.
- `gradient_dispersion_ms`: `bands.band_0.gradient_duration_median_ms - bands.band_3.gradient_duration_median_ms`.
- `gradient_reduces_dispersion`: boolean, true iff
  `gradient_dispersion_ms < region_dispersion_ms`.
- `sign_reversal`: boolean, true iff `bands.band_0.median_of_diffs_ms < 0` and
  `bands.band_3.median_of_diffs_ms > 0`.

Write valid JSON with unique keys and finite numbers to `answer.json` in the
workspace root. Required nested objects accept only the stated keys; optional
top-level commentary is allowed. Numeric tolerance is `0.001 ms`.
