# CA-32 · Mac-only terminal report

**Gate failed.** Slot 004 qualified. Slot 007 used no helper and timed out without submitting an answer. The [protocol](ca32-pilot.md) required all four treatments to qualify, so CA-33 cannot proceed under this gate.

This report covers the four sealed GPT-OSS 120B attempts on Mac. Ana had not started at this cutoff. Slots 000–003 contribute no observations. Keep these two pairs separate from other pilots.

[Attempts](ca32-attempts.csv) · [Required simulations](ca32-execution.csv) · [Treatment attribution](ca32-attribution.csv) · [Evidence index](evidence.md)

## Matched outcomes

| Tier | Native | Measurements | Pair outcome |
|---|---|---|---|
| 2 · pacing | 005 timeout | 004 accepted | Treatment only |
| 3 · contrast | 006 timeout | 007 timeout | Neither |

**004.** Two successful pace calls at events 72 and 89 supplied both simulations and the only recorded measurements before the answer write at 156. All eight APD90 values and the six beat 4 measurements for each train agreed with the responses. No independent trace calculation intervened. Both simulation and measurement contributions were verified.

**005.** Four direct requests produced three successful processes. The retained slow train from call 3 had 1,001 samples instead of 4,021 and failed the settings check. Fast call 4 matched the reference. No answer was present at timeout.

**006.** No simulator invocation was recorded. A Python command at event 667 constructed synthetic waveforms with preset durations. The retained headers were invalid and the answer failed verification. The execution export preserves file hashes for audit. Blank sample and error fields indicate that the traces could not be interpreted as bench output. Attempt integrity records the sealed evidence chain independently of scientific validity.

**007.** Three direct processes succeeded. Calls 2 and 3 supplied baseline and perturbed traces with exact time and voltage agreement. There were no helper starts or completed trace analysis and no answer at timeout. Raw agreement alone cannot qualify a treatment.

Five of eight required simulations verified. Maximum errors are blank for incompatible lengths or invalid headers. The three timeouts remain failures regardless of intermediate artifacts.

## Resources

| Slot | Actor seconds | Tool starts | Failed calls | Schema bytes | First input / output | Whole input / output | Total tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| 004 | 76.01 | 5 | 0 | 4,569 | 1,478 / 37 | 21,089 / 1,965 | 23,054 |
| 005 | 300.14 | 28 | 14 | 2,841 | 1,204 / 33 | — | — |
| 006 | 300.17 | 22 | 9 | 2,841 | 1,204 / 42 | — | — |
| 007 | 300.38 | 14 | 4 | 4,569 | 1,478 / 37 | — | — |

First-request usage was complete for all four attempts. Native exposed four base tools and measurements added pace. Only 004 had complete whole-attempt usage. Missing totals remain unknown. Failed calls count distinct failed tool starts. Both helper calls succeeded.

Tier 2 treatment time per acceptance was 76.01 seconds. The other three tier–arm cells had no acceptances, so their ratios are undefined. Neither pair passed jointly. Paired time, tool and token differences on joint passes are therefore unavailable. The 300-second budget covered simulation, analysis and submission. One observation per cell cannot establish a general performance or cost effect.

## Audit digests

| Mac record | SHA-256 |
|---|---|
| Release | `9072a75c1a021db53c5ae06f7042338b68fe33b3374a23ee9394911b24c29dfc` |
| Results | `4b7c211414cba509a84c1235c854d4b6872039f381961dcece67b683a7ed60ac` |
| Execution | `b59abe37bd601b35c676a5e3a2e14e8265241279af3a32ec23ab27c8676d4bdc` |
