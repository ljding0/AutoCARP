# Does faster pacing shorten repolarization consistently?

Use recordings.csv only. These synthetic transmembrane recordings are paired
by preparation (A through F) at cycle lengths 600 ms (slow) and 400 ms (fast).
Each trace has its own clock. Subtract its stimulus_ms from time_ms. Use
sampled Vm_mV and linear interpolation between adjacent samples. Analyze
the single evoked response per trace, ignoring any later secondary peak for
peak selection. No simulation.

1. Baseline is the arithmetic mean of samples at relative times < 0.
   Peak is the largest sample in [0,30] ms, earliest on ties. Capture
   requires peak minus baseline >= 70 mV and an upward crossing of −20 mV
   (left < −20 <= right) between relative time 0 and peak inclusive.
   Activation is the first such interpolated crossing.
2. For 90% and 80% recovery use peak minus the specified fraction of
   (peak minus baseline). Starting at the peak, take the first downward
   crossing (left > level >= right) for which every sample from that right
   endpoint through the last sample stays <= level. Interpolate that
   crossing. APD in ms is recovery time minus activation time.
3. Exclude the entire pair if either trace lacks capture or either recovery.
   Report the first applicable reason per excluded preparation, checking
   capture before recovery. Use only the common eligible pairs throughout.
4. For each eligible preparation compute fast minus slow APD at both
   recoveries. For each recovery report the median across pairs and the
   largest leave-one-pair-out median (drop each eligible preparation in
   turn). Median of even samples averages the central two. Support robust
   shortening only if both full medians and both worst leave-one-out
   medians are <= −15 ms. Make decisions before rounding.

Write answer.json in the workspace root. Required fields are
* excluded, an object mapping excluded preparation IDs to "capture" or
  "recovery"
* delta_ms, an object mapping each eligible preparation ID to its two deltas
* median_ms and worst_loo_ms, each a two-number array
* supports_shortening, a JSON boolean.

Every two-number array uses order [90%,80%]. Absolute tolerance 0.0001 ms.
