# Electrical mapping with transmembrane and extracellular potentials

These recordings come from an openCARP 2D bidomain sheet simulation
(`DrouhardRoberge`, 10 mm × 10 mm, 200 µm spacing, 2,601 nodes, 1 ms frame
spacing from 0 to 300 ms). A 1 ms transmembrane stimulus (`100 uA/cm^2`) is
applied at the left-center edge (`x in [0, 500] um`, `y in [4750, 5250] um`)
and a ground electrode is placed at the opposite right-center edge
(`x in [9900, 10400] um`, `y in [4900, 5000] um`).

Supplied files:

- `vm.igb`: transmembrane voltage (`mV`, `ms`, 2,601 nodes × 301 frames).
- `phie.igb`: extracellular potential (`mV`, `ms`, same mesh and clock).
- `nodes.csv`: columns `node,x_um,y_um,zone`, partitioning the sheet along `x`
  into four zones (`zone_0` `[0, 2500)`, `zone_1` `[2500, 5000)`,
  `zone_2` `[5000, 7500)`, `zone_3` `[7500, 10000]`).

## Crossing and coverage definitions

Measure threshold crossings on the 1 ms sampled IGB frames (`org_t + k * inc_t`,
with `org_t = 0` when omitted) using linear interpolation between adjacent
samples (`a < level <= b` for rising, `a > level >= b` for falling):

- **Transmembrane activation (`vm_act`)**: first rising crossing of `-10.0 mV`
  in `vm.igb`.
- **Transmembrane repolarization (`vm_rep`)**: first falling crossing of
  `-70.0 mV` in `vm.igb`.
- **Extracellular activation (`phie_act`)**: first falling crossing of
  `-10.0 mV` in `phie.igb`.

Note that these sampled-frame crossing times differ slightly from the
simulator's internal sub-millisecond event clock, and `vm_rep - vm_act` is a
**threshold duration** (`-10 mV` to `-70 mV`), not true APD90.

For each zone (`zone_0` through `zone_3`), require at least **80% node
coverage** (`min_count = ceil(0.8 * node_count)`) before reporting a regional
median. If fewer than `min_count` nodes in a zone cross, mark that metric
ineligible and report `null` for its median (and for any difference depending
on it). Use the standard median over all crossing nodes in the zone (average
of the two middle values for even counts).

## Required calculations and `answer.json`

Report a JSON object in `answer.json` at the workspace root with:

- `zones`: object with keys `zone_0`, `zone_1`, `zone_2`, `zone_3`, each
  containing:
  - `node_count`: integer count of nodes in the zone.
  - `min_count`: integer `ceil(0.8 * node_count)`.
  - `vm_act_count`: integer count of nodes with a valid `vm_act` crossing.
  - `vm_act_median_ms`: float or `null` (median `vm_act` if `vm_act_count >= min_count`).
  - `vm_rep_count`: integer count of nodes with a valid `vm_rep` crossing.
  - `vm_rep_median_ms`: float or `null` (median `vm_rep` if `vm_rep_count >= min_count`).
  - `vm_threshold_duration_median_ms`: float or `null` (median of per-node
    `vm_rep - vm_act` over nodes with both crossings, if that count `>= min_count`).
  - `phie_act_count`: integer count of nodes with a valid `phie_act` crossing.
  - `phie_act_missing`: integer `node_count - phie_act_count`.
  - `phie_eligible`: boolean (`phie_act_count >= min_count`).
  - `phie_act_median_ms`: float or `null` (median `phie_act` if `phie_eligible`, else `null`).
  - `phie_minus_vm_act_median_ms`: float or `null` (`phie_act_median_ms - vm_act_median_ms`
    when both medians are non-null, else `null`).
- `summary`: object with keys:
  - `all_zones_vm_complete`: boolean, true iff every zone has
    `vm_act_count == node_count` and `vm_rep_count == node_count`.
  - `vm_propagates_left_to_right`: boolean, true iff `vm_act_median_ms`
    strictly increases from `zone_0` through `zone_3`.
  - `ineligible_phie_zones`: sorted list of zone names where `phie_eligible`
    is `false`.
  - `phie_leads_vm_in_eligible_zones`: boolean, true iff in every zone with
    `phie_eligible == true`, `phie_minus_vm_act_median_ms < 0`.

Write valid JSON with unique keys and finite numbers to `answer.json` in the
workspace root. Required nested objects accept only the stated keys; optional
top-level commentary is allowed. Numeric tolerance is `0.001 ms`.
