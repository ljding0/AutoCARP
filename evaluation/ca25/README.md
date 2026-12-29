# CA-25 public recording check

Use Python 3.11 or newer with the project's locked dependencies already
available. From the checkout root, point `CA25_WHEEL` at the original
pure Python wheel. The verifier runs offline without installing the wheel.

```sh
export PYTHONDONTWRITEBYTECODE=1
export CA25_WHEEL=dist/autocarp-0.1.0-py3-none-any.whl
python -IB evaluation/ca25/verify_measurements.py "$CA25_WHEEL"
python -B -m unittest discover -s tests -p test_ca25_measurements.py -v
```

For an offline rebuild from the candidate source with cached build dependencies,
run `SOURCE_DATE_EPOCH=1700000000 uv build --offline --wheel`. The wheel must
match the SHA-256 in the [original receipt](../../control_center/stages/ca-25/measurement-check.json).
For a separate copy of that file, use `--receipt FILE` and set `CA25_RECEIPT`
for the test. The verifier pins the original receipt bytes.

The stdio subprocess loads the wheel's `autocarp-mcp --recording-only` entry
point directly from the archive. It measures temporary copies of the public
CA-24 inputs. An independent rational interpolation checks every Vm crossing
and each group's rising times relative to stimulus, including missing crossings.
The absolute tolerance is 1e-10 ms. Exact vector and group digests must also
match. The calcium negative control must reject µM and leave no output.

The original source and candidate revisions, Python and MCP versions,
`check_sha256` (the historical script), scope and manual steps describe
the original run. The verifier reports the recomputed measurement fields.
It checks the provenance record and generator hashes without regenerating
data. No simulations, models, scoring or conclusions about tool use are involved.
