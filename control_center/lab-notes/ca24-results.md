# CA-24 · Paired pilot results

**29 December 2026 · Expansion blocked.** None of the four AutoCARP attempts met all [preregistered conditions](ca24-pilot.md). No substantive helper contribution was verified. [Eight retained attempts](ca24-attempts.csv) · [Separate offline fixture](ca24-fixture.md)

## Acceptance and artifact review

| Tier | Task | Native | AutoCARP | Both passed | Native only | AutoCARP only | Neither | Unresolved |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2 | Transfer | 2/2 | 2/2 | 2 | 0 | 0 | 0 | 0 |
| 3 | Restitution | 1/2 | 1/2 | 1 | 0 | 0 | 1 | 0 |

The frozen oracle matched all eight saved answers. **Gemma slots 006 and 007 both reached the 300-second limit without finishing.** Their correct artifacts do not change the two timeout verdicts. No attempts were retried or replaced.

| Tier | Model | Native slot and outcome | AutoCARP slot and outcome | Δ seconds | Δ tool calls |
|---|---|---|---|---:|---:|
| 2 | Mistral | 000 pass | 001 pass | +35.16 | +4 |
| 2 | Gemma | 005 pass | 004 pass | +3.48 | 0 |
| 3 | Mistral | 003 pass | 002 pass | +8.34 | +5 |
| 3 | Gemma | 006 timeout | 007 timeout | — | — |

Differences use AutoCARP minus native on joint successes only. Each tier contains one public task with one trial per arm and model. These pairs cannot establish equivalence or generalization. Model and host vary together.

## Independent treatment review

| Slot | Task accepted | Integrity checks | Observed use | Substantive contribution |
|---|---|---|---|---|
| 001 | Yes | Passed | Skill read and artifact check | No |
| 002 | Yes | Passed | Skill read and artifact check | No |
| 004 | Yes | Passed | Bypassed helpers | No |
| 007 | No | Passed after inventory verification | Bypassed helpers | No |

Mistral used Python directly for the transfer calculations and restitution comparisons. In each treatment it read the science skill and called `check_artifacts` once after writing the answer. Neither check supplied a measurement or decision used in the submission. Gemma used no recorded AutoCARP tools or skill reads. Neither model invoked the AutoCARP CLI. There were no failed helper calls.

Ana first admitted 000 and Mac first admitted 004. During native slot 006 a Python bytecode file appeared. Execution paused before 007. The team preserved the file under `slot006-cache`, reverified the original inventory and resumed only 007. Slot 006 remains in the record. The evidence does not establish that the file caused either timeout.

## Resources

| Tier | Arm | Timeouts | Seconds | Seconds per pass | Tools | Failed calls | Complete usage | Recorded input | Recorded output |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | Native | 0 | 306.24 | 153.12 | 13 | 1 | 2/2 | 65,466 | 8,964 |
| 2 | AutoCARP | 0 | 344.88 | 172.44 | 17 | 2 | 2/2 | 202,748 | 12,001 |
| 3 | Native | 1 | 414.33 | 414.33 | 15 | 2 | 1/2 | 38,751 | 7,047 |
| 3 | AutoCARP | 1 | 422.86 | 422.86 | 20 | 2 | 1/2 | 154,818 | 6,703 |

Duration and tool counts cover every attempt. Seconds per pass include timeout time. Failed calls count distinct tool IDs per attempt with an error at execution end. **Tier 3 token counts cover Mistral alone.** Both Gemma timeout records have unknown usage, left blank in the export. No full Tier 3 token comparison is possible.

## Verification

The read-only audit checked the [frozen schedule and inputs](ca24-pilot.md), receipts and file hashes, Mac receipt chain, cleanup, timing, event usage, completion and oracle results. The notebook reconciled tool starts and ends by call ID and retained the original outcome labels. The independent artifact check leaves the automated grades intact.

| Evidence | SHA-256 |
|---|---|
| Ana release | `ec0cce1de90b1a3676a6c219853eb895c66ea499f6c2ba08a7783d3fa8855bde` |
| Mac release | `3c534cc1924e8c8c3258d0c935d78d92c3ef167a2ba35aea3318d23d6fdd8a87` |
| Ana index | `d6b8e41cacc7b202fc53b2c5aecbf15587278c1ec724b077ab9a572526b83b5e` |
| Mac index | `426267927cd2c5b6f0abebabe9d300937e9f07016ec8993032a2d0a126f32318` |
