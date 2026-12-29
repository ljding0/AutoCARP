# Scalar crossings and beat measurements

Run these tools in a workspace containing recordings. Both the CLI and MCP
use the same Python functions. They read data, preserve the inputs and write
one new JSON artifact per call. No simulator, model or plotting package is
required.

Start `autocarp-mcp --measurements` for exactly two tools. In the
[Pi recording profile](hosts/codex-pi.md#optional-recording-only-sessions)
set `args` to `["--measurements"]` and enable
`mcp__autocarp__field_crossings` and `mcp__autocarp__beat_measurements`.
Pass the JSON object from each CLI example directly to its MCP tool, keeping
arrays as arrays. The default server and the single-tool `--recording-only`
profile are separate choices.

## Try a synthetic example

In a fresh directory with AutoCARP installed, create two small recordings.

```sh
python -B - <<'PY'
from pathlib import Path
import struct

header = b"x:2 y:1 z:1 t:3 type:float systeme:little_endian org_t:2 inc_t:0.25 unites_t:ms unites:uM"
with Path("calcium.igb").open("xb") as f:
    f.write(header.ljust(1024) + struct.pack("<6f", 7, 4, 5, 5, 1, 5))

wave = [(-7,0), (-3,0), (-1,1), (1,5), (2,8), (4,7), (6,2), (8,6), (10,4), (14,1)]
with Path("current.csv").open("x") as f:
    print("id,tick,clock,current", file=f)
    for t, y in wave:
        for label, ref, scale in [("red", 71, 1), ("blue", -12, 0.25)]:
            print(label, ref, ref+t, scale*y, file=f, sep=",")
PY
```

### `field_crossings`

```sh
autocarp measure field-crossings --options '{
  "paths":["calcium.igb"], "unit":"uM", "levels":[6,3],
  "direction":"falling", "output":"field.json"
}'
```

The two vectors in `records[0].crossings` have `times_ms` of
`[2.125,null]` and `[2.375,null]`. The second node never crosses either level
in the requested direction. Each input has its own shape, clock, zero-based
node order, initial frame median and index into `sources`. Check spatial
correspondence yourself before comparing fields.

* Use distinct, unscaled scalar float or double IGB files with explicit
  byte order. The requested `unit` must match each `unites` label exactly.
  Use separate calls for different units. No label aliases or conversions.
* `unites_t` must be `ms`. The frame clock is `org_t + index * inc_t`,
  with origin zero if `org_t` is absent.
* For adjacent values **a**, **b** and level **L**, rising requires
  `a < L <= b` and falling requires `a > L >= b`. Both tools interpolate
  linearly. Equality on the first sample alone gives no crossing.

#### Optional regional medians

To require both nodes in the same example, supply a named region.

```sh
autocarp measure field-crossings --options '{
  "paths":["calcium.igb"], "unit":"uM", "levels":[6,3],
  "direction":"falling", "output":"coverage.json",
  "regions":[{"name":"pair","nodes":[0,1],"min_count":2}]
}'
```

At both levels, only one node crosses. Each
`records[0].crossings[i].regions.pair` reports
`{"count":1,"missing":1,"eligible":false,"median_ms":null}`.
The original `times_ms` vectors remain available.

* Give each region a distinct, nonblank name without surrounding spaces,
  a nonempty list of unique zero-based integer indices and an integer
  `min_count` from one through the region size. Regions may overlap.
  The same indices must be valid in every input. Check that they refer
  to the intended locations in each file.
* Each field, level and region is measured independently. When
  `count >= min_count`, the median uses **all** non-null times, averaging
  the two middle times for an even count. A time of zero counts.
  Eligibility describes coverage alone.
* `summary.regions` counts named regions. `summary.ineligible` counts
  field, level and region combinations below their minimum.
  Omit `regions` to keep the original output.

### `beat_measurements`

```sh
autocarp measure beat-measurements --options '{
  "path":"current.csv", "time":"clock", "signal":"current",
  "unit":"nA", "time_unit":"s", "group_by":["id"], "reference":"tick",
  "baseline_window":[-7,0], "peak_window":[1,4], "direction":"rising",
  "onset_level":3, "onset_start":0, "min_amplitude":6,
  "fractions":[0.5,0.75], "recovery":"sustained", "output":"beats.json"
}'
```

The red group has a baseline of 1/3 nA, crosses at zero and peaks at 2 s.
It briefly returns past half recovery, rebounds and reaches sustained
half recovery at about 9.8333 s.
The blue group misses the capture criterion. See `capture_failures`.

* Give one beat per group in a UTF-8 CSV with unique headers. Supply a
  list of label columns or `[]` for a single beat. Groups can interleave.
  Time must increase within each group. CSV units are caller declarations.
* `reference` is a number or a column constant within each group. The
  tool subtracts it from each time. Supply all window endpoints and
  `onset_start` on that relative clock. All levels use the signal's units.
* Baseline is the sample mean in `[start,end)`. Peak is the earliest
  maximum for rising or minimum for falling in `[start,end]`. The
  windows must be ordered and each must contain samples.
* Capture requires positive directed amplitude at least `min_amplitude`
  and the first directed crossing of `onset_level` between `onset_start`
  and peak, inclusive. A bracket can start before `onset_start`. Amplitude
  is peak minus baseline for rising and baseline minus peak for falling.
* Each fraction in `(0,1]` specifies the distance from peak back toward
  baseline as a share of amplitude. `first` uses the first crossing in
  the opposite direction after peak. `sustained` also requires every
  subsequent sample to remain on the recovered side, including equality.
  Duration is recovery time minus onset. A missing recovery has null
  time and duration. Uncaptured beats have an empty recovery list.
  Check `complete` and the observation period before interpreting durations.

## Reading and preserving results

The reply includes `ok`, a versioned method, summary counts and
`measurement_artifact` with path, size and SHA-256. Open the artifact for
the protocol, rules, input hashes, workspace-relative sources and records.
A completed measurement may contain absent crossings. Invalid inputs
produce a short error and the CLI exits nonzero.

Use direct paths under the working directory, relative or absolute.
Choose a fresh `.json` output outside sealed trees. Symlinks, parent
traversal and overwrites are rejected. Host isolation and access through
other tools remain the responsibility of the host.
