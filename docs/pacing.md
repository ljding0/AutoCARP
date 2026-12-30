# Single-cell pacing

Use a trusted openCARP v20 bench executable. Set AUTOCARP_BENCH to its absolute path and configure its library search path in the launching environment. Run from the intended workspace. The opt-in stdio server `autocarp-mcp --pacing-only` exposes just `pace`. The CLI accepts the same object.

```sh
autocarp pace --options '{"output_dir":"wave","model":"DrouhardRoberge","bcl_ms":350,"numstim":2,"duration_ms":700,"dt_ms":0.01,"dt_out_ms":0.5,"stim_start_ms":5,"stim_curr":55,"stim_dur_ms":1,"gna_scale":0.8,"gsi_scale":1.1}'
```

Only the two conductance multipliers are optional. Omit either to leave it unchanged. Times use milliseconds and stimulus current uses pA/pF. Include the last pulse in the duration and use an integer output stride. This profile supports DrouhardRoberge only. It uses binary output with validation and disables redundant text traces. The execution limit is 45 seconds.

Choose a new child directory for each run. Keep partial outputs after failure. Use cell_header.txt for the field names and storage widths. The compact receipt identifies the executable invoked (a shim if configured), flags, elapsed seconds, header and time and voltage hashes. It checks the recorded clock and finite voltage samples. A successful run does not establish capture, protocol suitability or the identity of a simulator behind a shim. For brokered deployments verify separate trusted backend receipts.
