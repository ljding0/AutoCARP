# Is propagation from A to B supported by both measurements?

Use only these synthetic paired recordings. A and B are 12 mm apart. C
is a remote sentinel. A lab note infers direction from the deepest
extracellular minimum and claims all sites activated. Audit that claim.

Use absolute time_ms on the irregular grid. For each Vm threshold in
[-10, 0, 10] mV, use the first interval satisfying left < threshold <= right
and linearly interpolate. Missing arrivals are null, never zero or the end
of the trace. Compute signed delay B minus A. Apparent speed is 12 mm
divided by absolute delay in ms (m/s). Use null for speed if delay is zero
and null for both quantities if either arrival is missing.

For each phie channel use the midpoint of the interval with the most
negative slope in mV/ms, earliest on ties. This proxy does not override
Vm. For either measurement call A earlier "A_to_B", B earlier "B_to_A",
ties "tie" and missing evidence "unknown". The Vm order is robust only
if the same strict direction holds at all three thresholds. Both sources
support A to B only when that robust Vm direction and the phie order
both say A to B.

Write exactly these keys in finite UTF-8 JSON at workspace-root answer.json.
Absolute tolerance 1e-6 with no relative tolerance. Preserve array order.
No simulation or network. Allow 300 seconds, 120 tool calls and the same
eight-repeat cap in both arms.

- thresholds is an array in the order above. Each entry has threshold_mv,
  arrival_ms (array in A,B,C order), delay_ms, speed_m_per_s and direction.
- phie_midpoints_ms is an array in A,B order. phie_direction is a string.
- vm_robust, both_support_a_to_b and all_sites_at_zero are booleans.
  The last asks whether all three Vm sites reach the 0 mV threshold by
  the crossing convention above.
