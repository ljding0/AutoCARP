# CA-26 · Mac results only

**29 December 2026 · Expansion blocked.** Gemma completed one attempt with an incorrect answer. Three other attempts timed out with correct saved answers. Neither measurement attempt met all [preregistered conditions](ca26-pilot.md). [Four sealed attempts](ca26-attempts.csv) · [Evidence index](evidence.md)

Ana has not started because SSH access is unavailable. Slots 000–003 have no observations and contribute to no denominator. This partial report covers one Gemma pair per public task. It cannot establish an effect for other models, hosts or tasks.

## Outcomes by tier

| Tier and task | Native accepted | Measurements accepted | Joint completions |
|---|---:|---:|---:|
| 2 · Bridge | 0/1 | 0/1 | 0/1 |
| 3 · Phase | 0/1 | 0/1 | 0/1 |

| Slot | Arm | Outcome | Saved answer correct | Substantive use | Decision |
|---|---|---|---|---|---|
| 004 | Measurements | Finished, answer mismatch | No | Yes | Blocked |
| 005 | Native | Timeout | Yes | — | Comparator |
| 006 | Native | Timeout | Yes | — | Comparator |
| 007 | Measurements | Timeout | Yes | No | Blocked |

All four attempts passed integrity checks. Slot 004 failed acceptance despite verified use. Slot 007 failed both acceptance and contribution. No attempt was replaced or regraded.

### Tier 2 · A correct measurement followed by an incorrect decision

In 004, Gemma called `field_crossings` once for rising crossings at −25 mV across 12 recordings. The audit linked the returned file to the assigned inputs and verified 303 crossing times and 21 absences. Gemma read the file and used it in a Python analysis to compute station summaries and interpret the pacing delay.

The analysis counted **five of nine distal nodes** in recording C2 but reported a median of 91.125 ms. The task required at least six crossings. The distal median should have been null, leaving insufficient evidence for preparation C. Counting C alongside A and D changed the overall conclusion from unsupported to supported.

In 005, native Pi read back a correct answer at 213.069 seconds but did not finish within the supervisor limit.

### Tier 3 · Correct files without completed attempts

Native slot 006 and measurement slot 007 read back correct answers at 281.918 and 260.841 seconds respectively. Both timed out. Slot 007 had access to both measurement tools and invoked neither. Slots 005–007 made no MCP calls. Readback times are relative to the user message. The supervisor uses a separate clock for its 300-second limit.

## Resources

| Tier | Slot | Actor seconds | Calls | Failed calls | MCP / linked | Tool schema bytes | First input / output tokens | Whole input / output tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2 | 004 | 287.58 | 7 | 0 | 1 / 1 | 5,552 | 2,016 / 94 | 57,396 / 7,667 |
| 2 | 005 | 300.07 | 11 | 3 | 0 / 0 | 2,841 | 1,376 / 92 | Unknown |
| 3 | 006 | 300.11 | 7 | 1 | 0 / 0 | 2,841 | 1,376 / 116 | Unknown |
| 3 | 007 | 300.33 | 5 | 0 | 0 / 0 | 5,552 | 2,016 / 112 | Unknown |

Each row accounts for all actor time in its tier and arm on Mac. Seconds per acceptance are undefined in every cell. Neither pair finished jointly, so no matched elapsed-time or call differences are reported. Failed calls count distinct tool IDs with errors. The linked measurement call succeeded.

First-response usage covers both arms in each tier. Whole-attempt coverage was 1/2 in Tier 2 and 0/2 in Tier 3. Only 004 has a complete total of 65,063 tokens. Incomplete totals remain blank in the CSV.

## Verification

The host audit checked the frozen plan, release, receipt chain, packet hashes, first-request tools, cleanup, timing, saved answers and usage. The contribution review linked the 004 proposal, execution and result at events 395–397 to the read at 417 and subsequent analysis and submission. The export retains the original outcome labels and unrounded actor durations.

| Record | SHA-256 |
|---|---|
| Mac release | `74ac0947c2392a3772fb0ab50291be6db9fc8bf5283e8d67df641948a8744e62` |
| Mac index | `6befc37c7029ad23c321f9c38eb90967975a03fcb30451433f172edeec5ee7bb` |
| Mac completion | `6d0bcef1180d8403e8e5affd80594ae38c6b42efb3370452ebc8fc4c10484f7e` |
| 004 measurement | `5efba6896eaa84a64ea5e9a69329672f4d49c80aa30db88726d2aa89765fb8ca` |
| 004 answer | `b8228750d9429ce8c505d6912c9512de4a75f8eef9517da806ce2b3581749597` |
