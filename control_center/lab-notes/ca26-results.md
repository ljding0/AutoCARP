# CA-26 · Paired measurement pilot results

**29 December 2026 · Both hosts audited · Expansion blocked.** Only 002 met all three [preregistered conditions](ca26-pilot.md). Mistral used the measurement tool to validate independently computed beat durations in that attempt. In 004, Gemma used a measurement but reached an incorrect decision. [All eight sealed attempts](ca26-attempts.csv) · [Evidence index](evidence.md)

Ana and Mac ran under separate releases. The earlier Mac-only snapshot is preserved in commit `64f6020`. Its four CSV rows are unchanged. All eight attempts passed integrity checks. None was retried or regraded.

## Outcomes by tier

| Tier and task | Native accepted | Measurements accepted | Both passed | Neither passed | Discordant |
|---|---:|---:|---:|---:|---:|
| 2 · Bridge | 1/2 | 1/2 | 1 | 1 | 0 |
| 3 · Phase | 1/2 | 1/2 | 1 | 1 | 0 |

Mistral on Ana passed both arms in each tier. Gemma on Mac had no accepted attempt. Each model ran on only one host, with one public task per tier and one observation per condition. These matched outcomes cannot establish equivalence, general efficacy or a host speed difference.

| Slot | Arm | Outcome | Saved answer correct | Substantive use | Decision |
|---|---|---|---|---|---|
| 000 | Native | Passed | Yes | — | Comparator |
| 001 | Measurements | Passed | Yes | No | Blocked |
| 002 | Measurements | Passed | Yes | Yes | Qualified |
| 003 | Native | Passed | Yes | — | Comparator |
| 004 | Measurements | Finished, answer mismatch | No | Yes | Blocked |
| 005 | Native | Timeout | Yes | — | Comparator |
| 006 | Native | Timeout | Yes | — | Comparator |
| 007 | Measurements | Timeout | Yes | No | Blocked |

### Tier 2 · Bridge

Mistral completed 000 and 001 without calling either MCP tool. The correct answer in 001 earned scientific acceptance but failed the contribution requirement.

In 004, Gemma called `field_crossings` once for rising crossings at −25 mV across 12 recordings. The audit linked the returned file to the assigned inputs and verified 303 crossing times and 21 absences. Gemma read the file and used it in a Python analysis to compute station summaries and interpret the pacing delay.

The analysis counted **five of nine distal nodes** in recording C2 but reported a median of 91.125 ms. The task required at least six crossings. The distal median should have been null, leaving insufficient evidence for preparation C. Counting C alongside A and D changed the overall conclusion from unsupported to supported.

In 005, native Pi read back a correct answer at 213.069 seconds but did not finish within the supervisor limit.

### Tier 3 · Phase

**002 qualified through substantive validation.** Mistral called `beat_measurements` on the assigned CSV (call `3ryl6c3pO`, events 457–458) and read the result at 473–474. At 1701 it identified failed capture at C/L beat 2 and failed sustained recovery at D/R beat 5 and related those exclusions to the original beat windows. The submitted centers were 4, 6 and 8 for C and 2 and 8 for D.

Mistral calculated the estimator independently from `beats.csv`. Before computing contrasts, its script opened the helper artifact and checked all 72 records. Each duration had to agree within 10⁻⁹ ms or be absent in both calculations. The check ran successfully (call `XnNB9qxVl`, events 1702–1705) before submission at 1899. Mistral later removed the working file. The captured copy survives with the digest below. Native 003 also passed.

Native slot 006 and measurement slot 007 read back correct answers at 281.918 and 260.841 seconds respectively. Both timed out. Slot 007 had access to both measurement tools and invoked neither. Slots 005–007 made no MCP calls. Readback times are relative to the user message. The supervisor uses a separate clock for its 300-second limit.

## Resources

| Tier | Slot | Actor seconds | Calls | Failed calls | MCP / linked | Tool schema bytes | First input / output tokens | Whole input / output tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2 | 000 | 191.74 | 8 | 0 | 0 / 0 | 2,841 | 1,295 / 72 | 38,829 / 4,737 |
| 2 | 001 | 89.63 | 7 | 0 | 0 / 0 | 5,552 | 2,152 / 90 | 40,435 / 3,424 |
| 3 | 002 | 125.53 | 8 | 0 | 1 / 1 | 5,552 | 2,152 / 69 | 78,378 / 5,587 |
| 3 | 003 | 125.60 | 8 | 0 | 0 / 0 | 2,841 | 1,295 / 81 | 112,647 / 5,031 |
| 2 | 004 | 287.58 | 7 | 0 | 1 / 1 | 5,552 | 2,016 / 94 | 57,396 / 7,667 |
| 2 | 005 | 300.07 | 11 | 3 | 0 / 0 | 2,841 | 1,376 / 92 | Unknown |
| 3 | 006 | 300.11 | 7 | 1 | 0 / 0 | 2,841 | 1,376 / 116 | Unknown |
| 3 | 007 | 300.33 | 5 | 0 | 0 / 0 | 5,552 | 2,016 / 112 | Unknown |

Failed calls count distinct tool IDs with errors. Both linked calls succeeded. First-response coverage was 4/4 in each tier. Whole-attempt coverage was 3/4 in Tier 2 and 2/4 in Tier 3. Slots 005–007 have unknown totals, left blank in the export. No missing usage was imputed.

| Tier | Native seconds per pass | Measurements seconds per pass | Joint completions | Paired Δ seconds | Paired Δ calls |
|---|---:|---:|---:|---:|---:|
| 2 | 491.81 | 377.21 | 1/2 | −102.11 | −1 |
| 3 | 425.71 | 425.86 | 1/2 | −0.07 | 0 |

Seconds per pass include all actor time, including failures, divided by one acceptance per arm per tier. Paired differences use measurements minus native on joint completions only, both on Ana. Times were rounded after calculation. The faster Tier 2 measurement-arm attempt made no helper call, so its timing cannot be attributed to helper execution.

## Verification

The host audit checked the frozen plan, release, receipt chain, packet hashes, first-request tools, cleanup, timing, saved answers and usage. The contribution review linked the 004 proposal, execution and result at events 395–397 to the read at 417 and subsequent analysis and submission. The export retains the original outcome labels and unrounded actor durations.

| Record | SHA-256 |
|---|---|
| Ana release | `0b5ecb4814bc43e3270aedcf5906ba534db98f48340acb24e1dce4d0c3fa9279` |
| Ana index | `d4f631caeed5365f43af1db66d2441ff797004a40d6d41716fc0e5418c81fe8e` |
| 002 measurement | `b3dc0d09ea695a072c41a165cd250aa77001ddbe19ff6308babd9f1f6d9211f7` |
| 002 answer | `b99f96ff5f93cf5146ee7d6f00d18edc26d0b74de73ce21ccca9111eb52f6100` |
| Mac release | `74ac0947c2392a3772fb0ab50291be6db9fc8bf5283e8d67df641948a8744e62` |
| Mac index | `6befc37c7029ad23c321f9c38eb90967975a03fcb30451433f172edeec5ee7bb` |
| Mac completion | `6d0bcef1180d8403e8e5affd80594ae38c6b42efb3370452ebc8fc4c10484f7e` |
| 004 measurement | `5efba6896eaa84a64ea5e9a69329672f4d49c80aa30db88726d2aa89765fb8ca` |
| 004 answer | `b8228750d9429ce8c505d6912c9512de4a75f8eef9517da806ce2b3581749597` |
