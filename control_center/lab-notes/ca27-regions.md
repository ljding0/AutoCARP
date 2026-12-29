# CA-27 · Minimum coverage for a regional median

**29 December 2026 · Offline regression check** · [Interactive station table](../stages/ca-27/index.html) · [Input hashes, node times and output digest](../stages/ca-27/stations.json)

In [CA-26 attempt 004](../stages/ca-26/index.html#threshold), Gemma correctly obtained individual crossing times but accepted the median of only five nodes. That changed the conclusion about propagation. The original result remains a failure.

The caller can now specify a minimum count for each named region in `field_crossings`. Coverage below that minimum produces a null median. All original node times remain available. The caller still chooses the threshold and regions, distinguishes missing crossings from missing data and interprets the response.

## Check against the original reference

The [public synthetic fields](https://github.com/ljding94/AutoCARP/tree/213c8989b708f53b9ad722d5e8779297463ece73/evaluation/ca26/public/bridge) use 27 nodes per field. We measured first rising crossings of −25 mV with linear interpolation. For each of 12 files we used three consecutive regions of nine nodes, with six crossings required per region.

All 36 counts and median results agreed with the original reference. There were 303 crossings and 21 absent crossings. C2 distal alone fell short at five. D2 distal met the minimum exactly at six and returned 94.3125 ms. A separate test varied the minimum from one through nine across all 36 stations. All 324 checks agreed with direct aggregation, including 21 cases with insufficient coverage.

The scripted Pi 1.9.0 check used six tool definitions totaling 5,987 compact UTF-8 bytes, up 435 bytes. This measures request size only. The exercise reused exposed inputs and made no live model calls. Whether an agent will supply the right minimum or finish more often remains open.

## Reproduce

Build [the implementation](https://github.com/ljding94/AutoCARP/commit/c510f5d8d7b06b2514fe0945786c5ee51b7dab23) with `SOURCE_DATE_EPOCH=1798579110 uv build --offline --wheel`. The tested wheel SHA-256 was `db4e35f4b9543030bd40c118c84faa5ffa93f87fe2d3bc816cd9dd5ee1ae150a`. From the integrated repository, run the following with the matching environment.

```sh
python -B control_center/stages/ca-27/build.py --command .venv/bin/autocarp --check
python -B -m unittest discover -s tests -p test_ca27_coverage.py -v
```
