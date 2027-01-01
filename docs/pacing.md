# Single-cell pacing

Use a trusted openCARP v20 bench executable. Set AUTOCARP_BENCH to its absolute path and configure its library search path in the launching environment. Run from the intended workspace. The opt-in stdio server `autocarp-mcp --pacing-only` exposes just `pace`. The CLI accepts the same object.

```sh
autocarp pace --options '{"output_dir":"wave","model":"DrouhardRoberge","bcl_ms":350,"numstim":2,"duration_ms":700,"dt_ms":0.01,"dt_out_ms":0.5,"stim_start_ms":5,"stim_curr":55,"stim_dur_ms":1,"gna_scale":0.8,"gsi_scale":1.1}'
```

Only the two conductance multipliers are optional. Omit either to leave it unchanged. Times use milliseconds and stimulus current uses µA/cm². Include the last pulse in the duration and use an integer output stride. This profile supports DrouhardRoberge only. It uses binary output with validation and disables redundant text traces. The execution limit is 45 seconds.

Choose a new child directory for each run. Keep partial outputs after failure. Use cell_header.txt for the field names and storage widths. The compact receipt identifies the executable invoked (a shim if configured), flags, elapsed seconds, header and time and voltage hashes. It checks the recorded clock and finite voltage samples. A successful run does not establish capture, protocol suitability or the identity of a simulator behind a shim. For brokered deployments verify separate trusted backend receipts.

## Optional beat analysis

Use `autocarp-mcp --paced-analysis` to expose just `pace` with the same arguments and additional measurements. For the example above add `--paced-analysis` after `autocarp pace`. The response includes a one-based `beats` array, also stored under `trace.beats` in the receipt. The original pacing-only mode omits it.

Each beat spans −10 through BCL − 10 ms relative to its scheduled stimulus, clipped to recorded samples. The baseline is the mean in [−10, 0) ms and the peak is the earliest maximum in [0, 30] ms. Capture requires a rise of at least 70 mV from baseline to peak and an upward crossing of −20 mV from stimulus through peak. Onset is relative to the stimulus. APD80 and APD90 measure milliseconds from onset to the first post-peak downward crossing of peak minus 80% or 90% of amplitude that stays at or below that level through the observed window. Crossings use linear interpolation with a strict left and inclusive right endpoint.

Missing windows yield unknown capture. Uncaptured beats return null onset and durations. Missing sustained recovery leaves the affected duration null. Inspect `reason` on incomplete beats. A clipped window can still yield both durations, but recovery beyond the recorded interval is unverified. These conventions are specific to this analysis profile.

The analysis profile also accepts `tenTusscherPanfilov`, `Courtemanche` and `OHara`. Their supported conductances are GNa, GKr, GKs and Gto, plus GCaL for the first two or GNaL for OHara. DrouhardRoberge accepts GNa and Gsi. Supply optional `"scales":{"GKr":0.8}` for a 20% reduction in a supported model. Factors range from 0.01 to 10 inclusive. Use either the map or legacy arguments. Unsupported protocols require direct native bench execution with separately verified model parameters. Check the suitability of these fixed capture thresholds before interpreting unfamiliar cell types.

The focused analysis result and `receipt.json` under `trace` carry
`measurement_convention.id = "bench-vm-stimulus-threshold-sustained-v1"`
and its units, time basis, sampling and recovery definition. You can supply
`required_measurement_convention` in focused CLI or MCP options. A match
returns the usual beat data. A different ID returns
`measurement_compatibility.status = "unresolved"` and preserves the validated
raw files, clock and hashes without reporting incompatible beats. `ok=true`
establishes simulator execution and trace validation. Read the separate
measurement status before reusing numerical results.

Managed `cell-metrics` and cell summaries identify their convention as
`bench-vm-max-dvdt-first-recovery-v1`. It uses the first sample in each complete
BCL window as baseline, the midpoint of the steepest saved upstroke for onset,
and the first interpolated post-peak 90% recovery. It requires amplitude >40 mV.
Use it on a suitable trace when that convention is requested. Match the exact
protocol and measurement definition before interpreting any APD.

To require that definition in managed analysis, use

```sh
autocarp science cell-metrics wave/cell_header.txt --options '{"bcl_ms":350,"required_measurement_convention":"bench-vm-max-dvdt-first-recovery-v1"}' --json
```

Use the same `options` object in MCP `analyze_output`. With
`cell-metrics`, convention selection applies to `quantity="Vm"`.
An incompatible or unknown ID fails before reading the input or exporting a
summary. Omit the option to use the existing defaults.
