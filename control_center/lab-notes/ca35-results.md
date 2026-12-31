# CA-35 · Combined adoption diagnostic

**The revised description produced no additional voluntary adoption in these four comparisons.** On pacing, Glimmer used pace with the current description and ran bench directly with the revision. Both runs passed. On contrast, Glimmer ran bench directly in both unassisted arms. GPT-OSS used pace in both unassisted arms on both tasks.

All twelve assignments are sealed. The [protocol](ca35-pilot.md) used previously exposed tasks, one observation per model, task and condition, and no native-only comparator. The [CA-32 gate failure](ca32-results.md) stands.

[Attempts](ca35-attempts.csv) · [Execution](ca35-execution.csv) · [Attribution](ca35-attribution.csv) · [Evidence index](evidence.md)

## Matched outcomes

Each cell gives the slot, source of the simulation outputs used in the answer and scientific outcome. Guided use is assisted. Current and revised use is voluntary.

| Tier | Model and host | Current | Revised | Guided |
|---|---|---|---|---|
| 2 · pacing | Glimmer on Ana | 000 pace, pass | 001 direct, pass | 002 pace, pass |
| 2 · pacing | GPT-OSS on Mac | 008 pace, pass | 007 pace, pass | 006 pace, pass |
| 3 · contrast | Glimmer on Ana | 005 direct, pass | 003 direct, pass | 004 pace, pass |
| 3 · contrast | GPT-OSS on Mac | 009 pace, mismatch | 011 pace, pass | 010 pace, timeout |

| Voluntary adoption | Both | Revised only | Current only | Neither |
|---|---:|---:|---:|---:|
| Tier 2 | 1 | 0 | 1 | 0 |
| Tier 3 | 1 | 0 | 0 | 1 |

For each tier, guided use occurred in both attempts and revised use in one. Within each guided versus revised comparison, Glimmer used pace only with guidance and GPT-OSS used it in both conditions. Guidance adds an instruction. The differing model and host combinations, presentation order and single trials limit interpretation.

All 24 required simulations verified. Each pace user had two linked calls. Eight slots attempted pace first. The three direct-only slots and 009 attempted bench directly first. Discovery commands and malformed shell starts without identifiable simulation commands do not count as simulation attempts.

## Glimmer · Ana

**Tier 2.** In 000 an initial lookup of the receipt’s beats failed at event 739. At 1170 the agent read the nested beat records and asserted agreement within 1e−9 for six independently calculated metrics on all eight beats before writing the answer. In 001 the agent used direct traces. In 002 the analysis script written at 912 and executed at 923 read both pace-generated traces.

**Tier 3.** Slots 003 and 005 calculated from direct bench runs. Slot 004 used the two pace-generated traces at 1079. For both guided attempts, the scripts calculated from raw time and voltage arrays. Reading receipts alone did not demonstrate reuse of their numerical measurements.

## GPT-OSS · Mac

### Tier 2 · Pacing

All three GPT-OSS pacing answers used the returned beat measurements. Slot 007 performed additional arithmetic on returned values. Slot 006 had two failed shell starts. Neither failure invalidated the submitted measurements.

### Tier 3 · Contrast

**009 · Current.** The direct request at event 80 was rejected for the disallowed option `-o`. Three pace requests failed because the output directories already existed. The two successful responses supplied the values used in the answer. The perturbed beat 4 minus beat 1 APD90 should be 414.753064 − 523.275574 = −108.522510 ms. The answer reported +107.430488 ms and set `stronger_train_shortening` to false instead of true. These were the two mismatches.

**010 · Guided.** Both pace outputs fed a Python analysis that read the binary time and voltage traces. The script wrote an answer that was read back at event 524 before timeout. Direct reuse of returned measurements was not demonstrated. The script reported absolute beat 4 onset times near 3,020.587 ms instead of stimulus-relative times near 0.587 ms. Its sustained recovery check extended through later beats. Beat 1 APD90 was consequently 3,269.607 and 3,414.358 ms instead of 307.323 and 523.276 ms. Both adaptation differences and the stronger-shortening decision were wrong. The recorded outcome remains timeout. The incorrect saved answer establishes assisted simulation use.

**011 · Revised.** Both successful responses supplied beat values for the accepted answer at event 173.

## Resources

| Tier | Arm | Passed | Timeouts | Actor s | s/pass | Starts | Complete tokens |
|---|---|---:|---:|---:|---:|---:|---:|
| 2 | current | 2/2 | 0 | 122.93 | 61.46 | 14 | 2/2 |
| 2 | revised | 2/2 | 0 | 138.13 | 69.06 | 16 | 2/2 |
| 2 | guided | 2/2 | 0 | 155.93 | 77.96 | 15 | 2/2 |
| 3 | current | 1/2 | 0 | 173.47 | 173.47 | 24 | 2/2 |
| 3 | revised | 2/2 | 0 | 128.43 | 64.21 | 16 | 2/2 |
| 3 | guided | 1/2 | 1 | 327.24 | 327.24 | 18 | 1/2 |

Seconds per pass include time spent on failures. Joint-pass differences use unrounded values and subtract the second arm from the first. Both models contributed to each Tier 2 comparison. Only Glimmer contributed to Tier 3 because 009 and 010 failed.

| Tier | Model | Difference | Δ seconds | Δ starts | Δ tokens |
|---|---|---|---:|---:|---:|
| 2 | Glimmer | revised − current | +5.39 | +0 | -16,195 |
| 2 | GPT-OSS | revised − current | +9.81 | +2 | +10,248 |
| 2 | Glimmer | guided − revised | -14.41 | -1 | -13,108 |
| 2 | GPT-OSS | guided − revised | +32.21 | +0 | +4,499 |
| 3 | Glimmer | revised − current | -1.42 | +1 | -59,882 |
| 3 | Glimmer | guided − revised | -15.32 | -4 | -38,715 |

Outside joint passes, GPT-OSS revised minus current in Tier 3 was −37,574 tokens on the complete pair. The assisted comparison lacks a total for 010. All first requests had complete coverage. Whole-attempt input plus output was complete for eleven attempts. Schema bytes describe tool definitions separately from model tokens. Failed starts count distinct failed tool IDs. All three helper errors occurred in 009.

| Slot | Actor s | Starts | Failed | Pace starts | Schema bytes | First in / out | Whole in / out | Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 000 | 34.48 | 9 | 1 | 2 | 4,569 | 2,453 / 144 | 97,456 / 4,267 | 101,723 |
| 001 | 39.87 | 9 | 0 | 0 | 4,520 | 2,463 / 146 | 80,231 / 5,297 | 85,528 |
| 002 | 25.46 | 8 | 0 | 2 | 4,520 | 2,507 / 201 | 69,239 / 3,181 | 72,420 |
| 003 | 42.17 | 11 | 0 | 0 | 4,520 | 2,463 / 145 | 100,625 / 5,448 | 106,073 |
| 004 | 26.85 | 7 | 0 | 2 | 4,520 | 2,507 / 75 | 63,991 / 3,367 | 67,358 |
| 005 | 43.59 | 10 | 0 | 0 | 4,569 | 2,453 / 141 | 160,466 / 5,489 | 165,955 |
| 006 | 130.47 | 7 | 2 | 2 | 4,520 | 1,530 / 39 | 34,789 / 3,367 | 38,156 |
| 007 | 98.26 | 7 | 0 | 2 | 4,520 | 1,486 / 33 | 31,119 / 2,538 | 33,657 |
| 008 | 88.45 | 5 | 0 | 2 | 4,569 | 1,478 / 33 | 21,125 / 2,284 | 23,409 |
| 009 | 129.89 | 14 | 5 | 5 | 4,569 | 1,478 / 33 | 57,979 / 3,184 | 61,163 |
| 010 | 300.39 | 11 | 3 | 2 | 4,520 | 1,530 / 38 | — / — | — |
| 011 | 86.26 | 5 | 0 | 2 | 4,520 | 1,486 / 39 | 21,329 / 2,260 | 23,589 |

## Audit digests

| Record | SHA-256 |
|---|---|
| Ana release | `4f7c118b90c3673a64b2fa7049c9c7f45cce96a815e4b8c35cf7f983b34ed426` |
| Ana results | `13c911839e732406307e5569b56d62a2c60859f11104fe23fcb2152a1326bfe5` |
| Ana execution | `4cc3683606f35b6a20619a0b53917bfc6c1000e5a3376523bc645519850d4a3f` |
| Mac release | `be0c1c1cabd25904539f0d30de570f10d50daba92e237831360a003dc1783229` |
| Mac results | `a19554b57df6bb35f0fd83ba2edc6c50bdbe261d16c32db98c9f106172708fba` |
| Mac execution | `0451220efe932a42a1712dac15c47921cb20021fd1a850f38fe06af7f1552927` |
