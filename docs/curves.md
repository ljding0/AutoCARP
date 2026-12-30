# Offline curve analysis

Use `autocarp-mcp --curve-analysis` for just `restitution_slope` and `clamp_iv`. The CLI accepts identical JSON. Choose a new workspace directory. Each export contains curve.json with full-precision rows, conventions and input/output hashes, curve.csv with the plotted points and curve.png. A null final slope means there is no next point.

## Restitution

```sh
autocarp measure restitution-slope --options '{"path":"points.csv","format":"csv","di_window_ms":[50,250],"output_dir":"fit"}'
```

Use columns di_ms and apd90_ms in milliseconds. With format bench provide a ten-column bench AP statistics file. Only premature P rows are included, pairing APD90 with the preceding DI. An optional inclusive window limits the fit. Use one observation per DI. The OLS slope fits APD90 against DI with intercept and equal point weights. The maximum adjacent slope uses consecutive points sorted by DI. Both slopes are dimensionless. Adjacent slopes are sensitive to noise and spacing.

## Clamp current against voltage

```sh
autocarp measure clamp-iv --options '{"path":"currents.csv","current_unit":"pA/pF","statistic":"min","window_ms":[12,18],"output_dir":"iv"}'
```

Provide time_ms, voltage_mv (command voltage) and current, one sweep per distinct voltage. Times must increase within each sweep. Every sweep must span the supplied inclusive window and have at least one sample in it. Choose signed min, signed max or the unweighted sample mean. Specify pA/pF, uA/cm2, pA, nA or A/F. No unit conversion, leak subtraction or baseline correction is implied. Separate replicates first. Raw bench clamp outputs require extraction of the intended current and command voltage into this table.
