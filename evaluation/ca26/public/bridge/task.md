# Does distal activation follow upstream pacing?

These are synthetic teaching recordings. An early distal response could
reflect a local breakthrough. Test whether upstream pacing and distal
activation stay linked after an intervention. Report consistency with
transmission under this perturbation, not a unique anatomical pathway.

manifest.csv lists four preparations A–D, each with an intact reference
and two intervention recordings. The late recording delays only the
upstream stimulus by 8 ms relative to early. Each supplied IGB has a
1024-byte ASCII header, then t frames of 27 little-endian float32 Vm values
in mV. The header gives org_t and inc_t in ms. Frame k, starting at 0,
is at org_t + k * inc_t. Consecutive nine-node blocks in each frame are
proximal, middle and distal. Use this station order throughout.

1. For every node use its first upward crossing of −25 mV (left strictly
   below, right at or above) with linear interpolation. Missing crossings
   stay missing. At each station count crossing nodes and report their
   median time on the absolute clock in ms. If fewer than six cross,
   report a null median and retain the count.
2. A preparation is assessable if all nine station medians are present,
   the three reference medians strictly increase along the path, and the
   late minus early proximal median agrees with the stimulus shift within
   1 ms inclusive. Otherwise report "insufficient".
3. For each assessable preparation report the three late minus early
   station shifts in ms. Report "follows" if every shift agrees with the
   stimulus shift within 1 ms inclusive and station medians strictly
   increase within both intervention recordings. Otherwise report
   "discordant". Also report the early distal minus proximal delay minus
   the reference distal minus proximal delay, in ms.
4. Is "follows" observed in at least three of all four preparations?

Write answer.json at workspace root. Required fields are stations (map
each manifest id to an object with counts and median_ms arrays),
decisions (map A–D to the specified strings), shifts_ms (map A–D to
three-number arrays), extra_delay_ms (map A–D to single numbers) and
supported (boolean answering question 4). On insufficient preparations
use null for both shifts_ms and extra_delay_ms entries. The median of an
even sample averages the two central values. Decide at full precision.
Absolute numeric tolerance 0.001 ms. Counts must be exact. Use unique
keys and finite JSON numbers. No other deliverables.

Only the stated keys are accepted in the required nested objects, and optional commentary is allowed at the top level.
