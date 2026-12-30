# CA-35 · Mac-only adoption diagnostic

**GPT-OSS used verified pace output in both unassisted arms on each task.** Both guided attempts also used pace. The current and revised descriptions therefore tied on observed voluntary adoption. Four answers passed. This [diagnostic](ca35-pilot.md) leaves the [CA-32 gate failure](ca32-results.md) unchanged.

This interim report covers sealed Mac slots 006–011. Ana slots 000–005 are pending and excluded. Each tier has one exposed task and one observation per arm on this host. There is no native-only comparator.

[Attempts](ca35-attempts.csv) · [Execution](ca35-execution.csv) · [Attribution](ca35-attribution.csv) · [Evidence index](evidence.md)

## Matched outcomes

| Tier | Current | Revised | Guided |
|---|---|---|---|
| 2 · pacing | 008 accepted | 007 accepted | 006 accepted |
| 3 · contrast | 009 mismatch | 011 accepted | 010 timeout |

Within each tier, the voluntary adoption pair counts were one both, zero revised only, zero current only and zero neither. Guided and revised each used pace in both tiers. Guided use is assisted. The decision column identifies the type of observed use independently of acceptance.

All twelve required simulations matched settings and retained traces. Each attempt had two linked calls. Five attempts began with pace. Slot 009 first attempted direct bench. Discovery queries and malformed shell requests without an identifiable simulation command do not determine the first route.

### Tier 2 · Pacing

All three answers used the returned beat measurements. Slot 007 performed additional arithmetic on returned values. Slot 006 had two failed shell starts. Neither failure invalidated the submitted measurements.

### Tier 3 · Contrast

**009 · Current.** The direct request at event 80 was rejected for the disallowed option `-o`. Three pace requests failed because the output directories already existed. The two successful responses supplied the values used in the answer. The perturbed beat 4 minus beat 1 APD90 should be 414.753064 − 523.275574 = −108.522510 ms. The answer reported +107.430488 ms and set `stronger_train_shortening` to false instead of true. These were the two mismatches.

**010 · Guided.** Both pace outputs fed a Python analysis that read the binary time and voltage traces. The script wrote an answer that was read back at event 524 before timeout. Direct reuse of returned measurements was not demonstrated. The script reported absolute beat 4 onset times near 3,020.587 ms instead of stimulus-relative times near 0.587 ms. Its sustained recovery check extended through later beats. Beat 1 APD90 was consequently 3,269.607 and 3,414.358 ms instead of 307.323 and 523.276 ms. Both adaptation differences and the stronger-shortening decision were wrong. The recorded outcome remains timeout. The incorrect saved answer establishes assisted simulation use.

**011 · Revised.** Both successful responses supplied beat values for the accepted answer at event 173.

## Resources

| Slot | Actor s | Starts | Failed | Pace starts | Schema bytes | First in / out | Whole in / out | Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 006 | 130.47 | 7 | 2 | 2 | 4,520 | 1,530 / 39 | 34,789 / 3,367 | 38,156 |
| 007 | 98.26 | 7 | 0 | 2 | 4,520 | 1,486 / 33 | 31,119 / 2,538 | 33,657 |
| 008 | 88.45 | 5 | 0 | 2 | 4,569 | 1,478 / 33 | 21,125 / 2,284 | 23,409 |
| 009 | 129.89 | 14 | 5 | 5 | 4,569 | 1,478 / 33 | 57,979 / 3,184 | 61,163 |
| 010 | 300.39 | 11 | 3 | 2 | 4,520 | 1,530 / 38 | — / — | — |
| 011 | 86.26 | 5 | 0 | 2 | 4,520 | 1,486 / 39 | 21,329 / 2,260 | 23,589 |

All six first requests had complete usage. Whole-attempt input plus output was available for all three pacing attempts and two of three contrast attempts. Cache reads and writes were zero on complete records. Slot 010 has unknown totals. Failed starts count distinct failed tool IDs. The three helper errors in 009 are included in its five failures.

With one attempt per tier and arm, seconds per acceptance equal the displayed duration for each pass and are undefined for 009 and 010. Both pacing comparisons have one joint pass. Revised minus current was +9.81 seconds, +2 starts and +10,248 tokens. Guided minus revised was +32.21 seconds, zero additional starts and +4,499 tokens. Neither contrast comparison had a joint pass. The complete contrast pair used 37,574 fewer tokens under revised than current, but current failed. No resource or adoption advantage can be inferred from these single observations.

## Mac audit digests

| Record | SHA-256 |
|---|---|
| Release | `be0c1c1cabd25904539f0d30de570f10d50daba92e237831360a003dc1783229` |
| Results | `a19554b57df6bb35f0fd83ba2edc6c50bdbe261d16c32db98c9f106172708fba` |
| Execution | `0451220efe932a42a1712dac15c47921cb20021fd1a850f38fe06af7f1552927` |
