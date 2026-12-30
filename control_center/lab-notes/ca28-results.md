# CA-28 · Paired openCARP tutorial results

**Expansion blocked.** All four measurement attempts used the tools substantively and passed integrity checks. Three qualified. Gemma produced a correct gradient answer in 004 but timed out before finishing. The [protocol](ca28-pilot.md) requires all four treatments to qualify.

[Eight sealed attempts](ca28-attempts.csv) · [Tutorial maps and traces](../stages/ca-28/index.html) · [Evidence index](evidence.md)

## Matched acceptance

| Tier and task | Native | Measurements | Both passed | Native only | Measurements only | Neither |
|---|---:|---:|---:|---:|---:|---:|
| 2 · Gradient | 1/2 | 1/2 | 1 | 0 | 0 | 1 |
| 3 · Stretch | 1/2 | 2/2 | 1 | 0 | 1 | 0 |

| Tier | Model and host | Native outcome | Measurement outcome | Treatment decision |
|---|---|---|---|---|
| 2 | Mistral on Ana | 000 passed | 001 passed | Qualified |
| 2 | Gemma on Mac | 005 timeout, no answer | 004 timeout, correct file | Blocked |
| 3 | Mistral on Ana | 003 passed | 002 passed | Qualified |
| 3 | Gemma on Mac | 006 incomplete, no answer | 007 passed | Qualified |

All five completed attempts passed. The Tier 3 difference rests on one Gemma pair. Each tier contains one public tutorial question with one trial per arm and model. Model and host vary together. The pilot cannot establish a general performance benefit, calibrated difficulty or cross-host speed differences.

## Tier 2 · Gradient

**001 used both measurements in the calculation.** Mistral requested rising and falling −75 mV crossings for both voltage fields. Its script read both outputs, paired the times by node and calculated durations and regional summaries. It also checked the answer against the original recordings. Independent review matched 32 numerical values exactly.

**004 also used both measurements.** Gemma’s script read the two crossing files and the node table to compute the answer. A successful readback at 288.697 seconds relative to the user message showed the correct file. The supervisor recorded a timeout at 300.34 seconds on its own clock. The file passes scientific review, but the attempt remains unaccepted.

In native 005, Gemma reshaped the voltage data as 441 nodes by 301 samples. The file stores 301 successive frames of 441 nodes each. This layout error mixed node values across frames. The attempt timed out without an answer. The record does not isolate the cause of the timeout.

## Tier 3 · Stretch

**002 used both measurements for validation.** Mistral independently calculated voltage and tension measures from the CSV. Before submitting, its script compared baselines, amplitudes, peak and onset times and recovery durations against the two helper files across all six model and stretch groups. Independent review matched 48 numerical values with a maximum absolute difference of 1.43 × 10⁻¹⁴ or less.

In native 006, Gemma reached the response length limit at 8,192 output tokens. It made zero tool calls and left no answer. The recorded outcome is agent incomplete, distinct from a timeout.

**007 used the measurements directly.** Gemma read the task, called the beat tool separately for voltage and tension, read both outputs and wrote a correct answer. The two files each covered all six groups. The agent completed the task within budget.

## Resources

| Tier | Slot | Actor seconds | Calls | Failed calls | MCP / linked | First input / output tokens | Whole input / output tokens |
|---|---|---:|---:|---:|---:|---:|---:|
| 2 | 000 | 161.32 | 8 | 0 | 0 / 0 | 1,295 / 102 | 39,651 / 4,770 |
| 2 | 001 | 151.45 | 12 | 0 | 2 / 2 | 2,286 / 98 | 139,499 / 5,960 |
| 2 | 004 | 300.34 | 13 | 2 | 2 / 2 | 2,117 / 107 | Unknown |
| 2 | 005 | 300.12 | 21 | 5 | 0 / 0 | 1,376 / 80 | Unknown |
| 3 | 002 | 138.79 | 10 | 0 | 2 / 2 | 2,286 / 84 | 60,920 / 5,154 |
| 3 | 003 | 96.56 | 7 | 0 | 0 / 0 | 1,295 / 74 | 44,516 / 5,262 |
| 3 | 006 | 212.14 | 0 | 0 | 0 / 0 | 1,376 / 8,192 | 1,376 / 8,192 |
| 3 | 007 | 236.79 | 6 | 0 | 2 / 2 | 2,117 / 86 | 45,976 / 7,079 |

All first responses have usage records. Whole-attempt coverage is 1/2 per arm in Tier 2 and 2/2 per arm in Tier 3. The CSV leaves incomplete totals blank for 004 and 005. Slot 006 has complete usage despite incomplete execution. Tool definitions occupied 2,841 bytes for native and 5,987 bytes for measurements. Failed calls count distinct call IDs. All eight MCP calls succeeded and were linked to assigned inputs.

| Tier | Native seconds per acceptance | Measurement seconds per acceptance | Joint completions | Paired Δ seconds | Paired Δ calls |
|---|---:|---:|---:|---:|---:|
| 2 | 461.44 | 451.79 | 1/2 | −9.87 | +4 |
| 3 | 308.70 | 187.79 | 1/2 | +42.23 | +3 |

Seconds per acceptance include all actor time, including failures. Paired differences use measurements minus native on joint completions only. Only Mistral completed both arms in either tier. Its stretch attempt took 42.23 seconds longer with measurements. The lower Tier 3 time per acceptance across models reflects the additional Gemma acceptance.

## Verification and provenance

Both host audits reconciled the frozen assignments, inputs, tool exposure, receipts, cleanup, outcomes and usage. All eight attempts passed integrity checks and remain in their original arms without retries. The private review matched call IDs, source hashes, saved measurements and submitted answers. The [preregistration](ca28-pilot.md) identifies the upstream examples, wheel, oracle and plan.

| Slot | Measurement start events | Evidence of use |
|---|---|---|
| 001 | 982, 983 | Calculation at 1426–1429 and independent check at 1809–1812 |
| 002 | 338, 339 | Validation at 1092–1095 before submission at 1416 |
| 004 | 373, 397 | Script execution at 1111 and answer readback at 1132–1135 |
| 007 | 280, 316 | Reads at 340 and 401 before submission at 1176 |

| Record | SHA-256 |
|---|---|
| Ana release | `8b3bd7dc687bcb2921fcf5e53f63df48d355dc0f849df9de572681da0179c87a` |
| Ana results | `3adaba3117eac36e82d345cc35c2f827407bb31ae7373991890d499c2c75f2b8` |
| Mac release | `36c34061afbee3ca57c63b5281ac5ebfbb81e8d63b341bad85cadc6260b2e7d7` |
| Mac results | `8443604f0d7233e9d72543aedf26b7ae953e5c8f3199969bdfcf57d0cb6cbf38` |
