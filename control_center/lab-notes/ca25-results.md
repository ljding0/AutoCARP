# CA-25 · Recording-only pilot results

**29 December 2026 · Expansion blocked.** None of the four lightweight attempts used the measurement helper. Slots 002, 003 and 006 passed the task checks. Slot 011 timed out. All four passed the integrity audit, but each failed the [preregistered substantive-use requirement](ca25-pilot.md). [All 12 attempts](ca25-attempts.csv) · [Evidence index](evidence.md)

## Acceptance by tier

| Tier and exposed task | Native Pi | Full AutoCARP | Lightweight |
|---|---:|---:|---:|
| 2 · Transfer | 1/2 | 2/2 | 2/2 |
| 3 · Restitution | 1/2 | 1/2 | 1/2 |

| Tier | Model and host | Native Pi | Full AutoCARP | Lightweight |
|---|---|---|---|---|
| 2 | Mistral on Ana | 000 pass | 001 pass | 002 pass |
| 2 | Gemma on Mac | 008 timeout | 007 pass | 006 pass |
| 3 | Mistral on Ana | 004 pass | 005 pass | 003 pass |
| 3 | Gemma on Mac | 010 timeout | 009 timeout | 011 timeout |

All completed attempts passed. The Tier 2 difference comes from one native timeout with a correct saved answer. In Tier 3, Gemma timed out in every arm. Each tier repeats one previously exposed CA-24 task with one observation per model and arm. Model and host vary together. These cases cannot establish a performance effect, repeatability or generalization.

### Helper attribution

Mistral read the science skill and called `check_artifacts` once after writing each full-arm answer (001 and 005). Neither check supplied a measurement used in the answer. Gemma bypassed the full plugin on both tasks. All lightweight attempts had access to the measurement tool and bypassed it. No CLI calls or helper errors were recorded. No substantive contribution was verified in either plugin configuration.

### Timeout review

- **008 · Native transfer.** The [two saved-answer readbacks](../stages/ca-25/slot-008.json) show an incorrect calcium delay at 141.147 seconds and a corrected answer at 224.530 seconds after the prompt. The supervisor uses a separate clock. The attempt did not finish within its limit.
- **009–011 · Restitution.** All three Gemma attempts encountered a missing pandas dependency. Full AutoCARP left an empty answer in 009. Native 010 and lightweight 011 left byte-identical correct answers. Neither earned completion credit.
- The four Mac broken pipes corresponded to the final requests on the four timeouts. The evidence does not establish that a broken pipe or the missing dependency caused the timeouts. All verdicts stand without retries.

## Resources

Each row includes both attempts and all elapsed time, including timeouts. Failed calls count distinct tool call IDs with errors within an attempt. Seconds per pass use unrounded durations.

| Tier | Arm | Timeouts | Seconds | Seconds per pass | Calls | Failed calls |
|---|---|---:|---:|---:|---:|---:|
| 2 | Native | 1 | 337.59 | 337.59 | 18 | 2 |
| 2 | Full | 0 | 311.90 | 155.95 | 15 | 0 |
| 2 | Lightweight | 0 | 332.05 | 166.02 | 15 | 2 |
| 3 | Native | 1 | 371.77 | 371.77 | 15 | 1 |
| 3 | Full | 1 | 457.97 | 457.97 | 14 | 2 |
| 3 | Lightweight | 1 | 424.60 | 424.60 | 17 | 3 |

### Joint completions

Each cell gives seconds and tool calls for the first arm minus the second. All eligible pairs were joint passes. A dash means at least one attempt timed out.

| Tier | Contrast | Eligible pairs | Mistral Δ seconds / calls | Gemma Δ seconds / calls |
|---|---|---:|---:|---:|
| 2 | Lightweight − native | 1/2 | +14.03 / 0 | — |
| 2 | Lightweight − full | 2/2 | −0.54 / −2 | +20.69 / +2 |
| 2 | Full − native | 1/2 | +14.57 / +2 | — |
| 3 | Lightweight − native | 1/2 | +52.58 / +2 | — |
| 3 | Lightweight − full | 1/2 | −33.40 / 0 | — |
| 3 | Full − native | 1/2 | +85.98 / +2 | — |

### Tokens and coverage

The first request has reported input and output for every slot. The first two token columns sum those requests by tier and arm. The final two columns sum only attempts with complete usage. **Every 1/2 entry covers Mistral alone.** Whole-attempt input, output and total tokens remain blank for 008–011 in the export. No partial totals are imputed.

| Tier | Arm | First coverage | First input | First output | Whole coverage | Recorded input | Recorded output |
|---|---|---:|---:|---:|---:|---:|---:|
| 2 | Native | 2/2 | 2,653 | 81 | 1/2 | 21,473 | 2,235 |
| 2 | Full | 2/2 | 15,252 | 209 | 2/2 | 168,458 | 10,317 |
| 2 | Lightweight | 2/2 | 2,980 | 137 | 2/2 | 99,446 | 10,820 |
| 3 | Native | 2/2 | 2,653 | 110 | 1/2 | 32,035 | 3,048 |
| 3 | Full | 2/2 | 15,252 | 343 | 1/2 | 114,284 | 9,551 |
| 3 | Lightweight | 2/2 | 2,980 | 125 | 1/2 | 53,950 | 8,197 |

The first request's tool definitions occupied 2,841 bytes for native, 38,171 for full and 3,477 for lightweight on both hosts. These counts cover the tool definitions alone. Lightweight first-input token counts fell between native and full for each model. Whole-attempt usage varied with subsequent interactions. In Tier 2 Gemma used 82,719 total tokens with lightweight and 67,892 with full.

## Separate offline measurement check

The [direct capability receipt](../stages/ca-25/measurement-check.json) records three successful operations through the recording-only MCP server over stdio. The check measured two membrane voltage exports and one grouped CSV. A negative control correctly rejected a calcium field supplied as voltage and wrote no output. The inputs remained unchanged.

These scripted calls ran outside all 12 model attempts. They provide no evidence of model adoption, task acceptance or speed and do not count toward the expansion decision.

Receipt SHA-256 `43874e30329865b9e2ef8677bdb096f0dd97e8bf9641c5b2148b4a08b4dd0007`.

## Audit trail

Ana first admitted 000 at 13:43:36 EST and Mac admitted 006 at 13:45:35 EST on 29 December. The audit matched the [frozen assignments and inputs](ca25-pilot.md), tool inventories, receipts, cleanup, event usage and saved answers. The export preserves host outcome labels and separates acceptance from the artifact check and lightweight decision. Comparator rows do not enter the gate.

| Record | SHA-256 |
|---|---|
| Ana release | `318bcac1c41076b35020340eca9b38df1fd6978f9e1c3f34cb43e8adbaa8a413` |
| Mac release | `13e73818b574ccd55a28f146a09f635d9387a389311931b6c8370f256c1a02ac` |
| Ana index | `10406a6d65e0e4c9d8c0bb6f4c69784127cfba719e258ace05170924422a90cc` |
| Mac index | `1b9259b118c59654d0de1466092b785387e4e399230fcd46f2b2bf132a22f8ae` |
| Mac completion | `df0b434216139e68709a2a7e14027882d31929fd659e1c9023e6f1421c597e76` |
