# CA-38 Mac-only partial results

Both arms had zero passes across the 24 audited Mac pairs. Ana accounts for the 12 unresolved pairs, leaving the suite-wide acceptance difference between −33.33 and +33.33 percentage points.

Timing was available for 24 of 36 pairs. Complete paired token totals were available for 12 of 36 pairs, all on GPT-OSS. Gemma's usage was partial. The observed set contained zero joint passes.

[Dashboard](../stages/ca-38/mac-partial-dashboard.html) · [Design](ca38-mac/design.csv) · [Attempts](ca38-mac/attempts.csv) · [Audit provenance](ca38-mac/public-audit.json) · [Reporting protocol](ca38-reporting.md)

Reconciled host audits (mac). Reviewed slot scope 48/72. Reconciliation SHA-256 25a6d25b95f52655ccb75be0104ced18179a81b6519226ba2397da0bbc099dab.

48/72 assigned attempts have observed grades across 36 assigned pairs.
Observed grades by host (ana 0/24, mac 48/48).

## Paired outcomes

Arm cells give observed passes / observed grades. Bounds keep every assigned pair in the denominator.

| Group | Assigned pairs | Native pass / grade | AutoCARP pass / grade | Both pass | AutoCARP only | Native only | Neither | Unresolved | Net wins | Δ percentage points |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Overall | 36 | 0/24 | 0/24 | 0 | 0 | 0 | 24 | 12 | -12 to 12 | -33.33 to +33.33 |
| Tier 2 | 9 | 0/6 | 0/6 | 0 | 0 | 0 | 6 | 3 | -3 to 3 | -33.33 to +33.33 |
| Tier 3 | 27 | 0/18 | 0/18 | 0 | 0 | 0 | 18 | 9 | -9 to 9 | -33.33 to +33.33 |
| gemma-local/gemma-4-31b-it-nvfp4 | 12 | 0/12 | 0/12 | 0 | 0 | 0 | 12 | 0 | 0 | +0.00 |
| glimmer-local/glimmer-1.5-30b | 12 | 0/0 | 0/0 | 0 | 0 | 0 | 0 | 12 | -12 to 12 | -100.00 to +100.00 |
| gptoss-local/gpt-oss-120b-mxfp4 | 12 | 0/12 | 0/12 | 0 | 0 | 0 | 12 | 0 | 0 | +0.00 |

## Paired resource contrasts

Differences are AutoCARP minus native Pi. Eligibility requires both measurements. Token totals use complete input plus output records. A dash denotes an unavailable estimate.

| Group | Pairs | Seconds eligible | Mean Δ s | Median Δ s | Tokens eligible | Mean Δ tokens | Median Δ tokens |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Overall | All pairs | 24/36 | 1.66 | 0.22 | 12/36 | 46,510.25 | 36,552.50 |
| Overall | Joint passes | 0/0 | — | — | 0/0 | — | — |
| Tier 2 | All pairs | 6/9 | -13.75 | 0.19 | 3/9 | 5,167.67 | -9,925.00 |
| Tier 2 | Joint passes | 0/0 | — | — | 0/0 | — | — |
| Tier 3 | All pairs | 18/27 | 6.79 | 0.23 | 9/27 | 60,291.11 | 42,990.00 |
| Tier 3 | Joint passes | 0/0 | — | — | 0/0 | — | — |
| gemma-local/gemma-4-31b-it-nvfp4 | All pairs | 12/12 | 0.21 | 0.22 | 0/12 | — | — |
| gemma-local/gemma-4-31b-it-nvfp4 | Joint passes | 0/0 | — | — | 0/0 | — | — |
| glimmer-local/glimmer-1.5-30b | All pairs | 0/12 | — | — | 0/12 | — | — |
| glimmer-local/glimmer-1.5-30b | Joint passes | 0/0 | — | — | 0/0 | — | — |
| gptoss-local/gpt-oss-120b-mxfp4 | All pairs | 12/12 | 3.10 | 6.31 | 12/12 | 46,510.25 | 36,552.50 |
| gptoss-local/gpt-oss-120b-mxfp4 | Joint passes | 0/0 | — | — | 0/0 | — | — |

## Verified failure breakdown

The independent reviewer classified the receipt evidence after confirming all 48 frozen grades.

| GPT-OSS 120B outcome at closure | Native Pi | AutoCARP |
| --- | ---: | ---: |
| No answer file | 3 | 4 |
| Answer present, required artifacts incomplete | 2 | 2 |
| Timely complete seal, required simulator receipts absent | 6 | 4 |
| Harness and raw artifacts passed, scientific answer failed | 1 | 2 |

All 24 Gemma attempts timed out without an answer or a complete seal. Every attempt had a matched first request, assistant messages and completed tool calls. Native Pi recorded 13 unsuccessful simulator invocations across five attempts. The installed arm made MCP calls in all 12 attempts and recorded zero simulator invocations. The shared timeout cause remains unresolved.

[Dashboard](../stages/ca-38/mac-partial-dashboard.html) · [Reconciled public audit](ca38-mac/public-audit.json)
