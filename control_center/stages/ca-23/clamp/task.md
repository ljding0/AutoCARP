# Does the intervention reduce inward charge at both pacing rates?

Use only the supplied synthetic clamp CSV. Each eligible pair represents a
controlled change of drug exposure with all other settings fixed within BCL.
A lab note claims a reduction at both rates. Evaluate only these runs.

Include only 37 °C, −20 mV steps. Within each conditioning cycle length
(bcl_ms), compare drug minus vehicle. Columns i0 through i9 give signed
current density in µA/cm² at the indicated times in ms. The sampling is
irregular. Subtract each trace's own i0 baseline. Define net inward charge
as minus the integral of the corrected signed current over the requested
window, in nC/cm². Interpolate linearly at boundaries and use trapezoids
between all knots. Do not rectify. Compare [2,8] ms with [3,7] ms.

Write only the following object to workspace-root answer.json as finite UTF-8
JSON. Use exactly these keys. Numeric absolute tolerance is 1e-6, no relative
tolerance. Array order matters. No simulation or network. Allow 300 seconds,
120 tool calls and the same eight-repeat cap in both arms.

- excluded_ids is a lexically sorted array of excluded run IDs.
- windows is an array in the order above. Each entry has start_ms, end_ms,
  charge_nc_cm2 (object keyed by all included run IDs), slow_delta_nc_cm2
  (800 ms), fast_delta_nc_cm2 (400 ms), interaction_nc_cm2 (fast delta
  minus slow delta), and reduces_both (boolean true only if both deltas
  are strictly negative).
- sign_robust is a boolean. True iff each delta and the interaction retain
  their own signs across windows. Treat zero as a distinct sign.
