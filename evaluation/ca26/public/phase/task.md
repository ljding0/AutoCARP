# Does beat alternation persist in opposite phases?

These are synthetic teaching recordings. Slow adaptation can resemble
alternation, while pooling sites can hide opposite phases. Test for
stable discordance using the original paced beat numbers.

beats.csv contains preparations A–D, sites L and R, and beats 1–9.
Samples may be interleaved. Within each preparation, site and beat,
order by time_ms and subtract stimulus_ms. Vm_mV is voltage in mV.
Use linear interpolation and all times in ms.

1. Use the mean of sampled voltages at negative relative times for
   baseline. Take the maximum sample on [0,30] ms for peak, earliest on
   ties. Require peak minus baseline at least 70 mV and an upward −20 mV
   crossing between zero and peak inclusive (left strictly below, right
   at or above). Activation is the first such crossing.
2. APD80 is the duration from activation to the first downward crossing
   after peak of peak minus 0.8 times (peak minus baseline) for which all
   samples from the right endpoint through the end stay at or below that
   level. Use left strictly above and right at or below. A temporary dip
   followed by a rebound is insufficient. A beat failing capture in step
   1 or lacking this recovery is unusable.
3. For each even center 2, 4, 6, 8 require that beat and its two immediate
   neighbors usable at both sites. Keep original indices. For each site
   compute center APD80 minus the mean APD80 of its two neighbors, which
   cancels a linear trend. Take each site's median signed contrast over
   these same retained centers.
4. Report "insufficient" with fewer than three retained centers. Otherwise
   report "weak" if either absolute median is below 10 ms, "discordant"
   if both reach 10 ms and signs differ, or "concordant" otherwise.
   Test stability by omitting each retained center once and recomputing
   both medians and the amplitude and sign tests (do not reapply the
   three-center minimum to the deletions). Use stable_discordant true
   only when the full decision and every deletion are discordant.
5. Are at least two of the four preparations stable_discordant? This is a
   descriptive rule. Overlapping windows are not independent replicates.

Write answer.json at workspace root with preparations (an object with
keys A–D) and supported (a boolean answering question 5). Each preparation
must have usable_centers (ascending original indices), contrast_ms (two
signed medians in L,R order, or null if insufficient), decision (one of
the four strings above) and stable_discordant (boolean, false when
insufficient). Average the central two values for an even sample. Use full
precision for decisions and absolute tolerance 0.001 ms for durations.
Use unique keys and finite JSON numbers. No other deliverables.

Only the stated keys are accepted in the required nested objects, and optional commentary is allowed at the top level.
