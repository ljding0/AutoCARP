# CA-36 · Combined pacing guidance results

Seven of eight attempts passed. Pace was the first simulation route in all four guided attempts and three of four revised attempts. Verified pace output contributed to three saved answers per arm. Glimmer used direct bench for revised pacing and pace for guided pacing. GPT-OSS guided pacing used pace and returned correct chat JSON without saving the required file.

Both hosts are terminal. This pilot used previously exposed tasks, with one attempt per arm for each model and task. [Protocol](ca36-pilot.md) · [Attempts](ca36-attempts.csv) · [Execution](ca36-execution.csv) · [Attribution](ca36-attribution.csv)

## Matched outcomes

Each cell gives the slot, simulation route, evidence of returned metric reuse and outcome.

| Tier | Model and host | Revised | Guided |
|---|---|---|---|
| 2 · Pacing | Glimmer on Ana | 000 direct bench, pass | 001 pace, metric cross-check, pass |
| 2 · Pacing | GPT-OSS on Mac | 005 pace, direct metric reuse, pass | 004 pace, correct chat JSON, answer mismatch |
| 3 · Contrast | Glimmer on Ana | 003 pace, independent trace analysis, pass | 002 pace, independent trace analysis, pass |
| 3 · Contrast | GPT-OSS on Mac | 006 pace, direct metric reuse, pass | 007 pace, arithmetic on returned metrics, pass |

In pacing, one pair used pace first in both arms and one did so only under guidance. Saved-answer contribution and verified metric reuse each had one guided-only and one revised-only result. Both pacing attempts passed for Glimmer. Only revised passed for GPT-OSS. In contrast, both pairs used pace first, both arms used its simulation outputs in their saved answers and every attempt passed. Only the GPT-OSS contrast pair demonstrated metric reuse in both arms.

All sixteen simulations verified. Seven attempts used the helper for both simulations and one used direct bench twice. Each helper user had two successful linked calls. Report revised use as voluntary and guided use as assisted. The original [CA-32 decision](ca32-results.md) and [CA-35 diagnostic](ca35-results.md) remain distinct.

## Ana attribution

- **000 · Revised pacing.** The agent ran both simulations directly and calculated the answer from the binary traces at event 2077.
- **001 · Guided pacing.** At event 1328 the agent independently calculated six metrics on all eight beats, asserted agreement with both receipts within 1e−9 and then saved the answer.
- **002 · Guided contrast.** At event 952 the agent computed the answer from both raw traces and printed the receipt APD90 values. The final chat reported agreement after the file was written. The saved answer and event record establish simulation contribution. The reported agreement does not identify a numerical comparison supporting the submission.
- **003 · Revised contrast.** The agent read the receipts and calculated from the binaries at event 1004. It reported agreement in general terms at 1428 and saved the answer from the raw traces at 1429. The record establishes simulation contribution. Metric reuse was not demonstrated.

## Mac attribution

- **004.** All four tool starts succeeded. The final chat at event 144 included JSON based on the responses at events 62 and 79. Its required numerical and Boolean fields matched the pacing reference. The required `answer.json` was absent, so the sealed outcome is `answer_mismatch` and saved-answer contribution is false. The attribution table records the visible use as chat only.
- **005 and 006.** Returned metrics from both conditions matched the values in the accepted files written at events 156 and 157, respectively.
- **007.** The agent used returned values from both responses in arithmetic at event 249. Its output matched the answer saved at event 292. An earlier shell attempt failed argument validation. Both pace calls succeeded.

## Resources

| Tier | Arm | Passed | Actor seconds | Seconds per acceptance | Tool starts | Complete usage |
|---|---|---:|---:|---:|---:|---:|
| 2 | revised | 2/2 | 291.28 | 145.64 | 16 | 2/2 |
| 2 | guided | 1/2 | 212.26 | 212.26 | 12 | 2/2 |
| 3 | revised | 2/2 | 232.95 | 116.47 | 12 | 2/2 |
| 3 | guided | 2/2 | 247.56 | 123.78 | 14 | 2/2 |

Seconds per acceptance include all actor time, including slot 004. All first-request and whole-attempt input and output records were complete. Cache reads and writes were zero. Tool schema size was 4,520 bytes in both arms. No attempt timed out. Slot 007 had the one failed tool start.

| Tier | Model | Joint pass | Guided − revised seconds | Δ tool starts | Δ total tokens |
|---|---|---|---:|---:|---:|
| 2 | Glimmer | Yes | -67.10 | -3 | -27,523 |
| 2 | GPT-OSS | No | -11.92 | -1 | -6,366 |
| 3 | Glimmer | Yes | -49.05 | +0 | -13,827 |
| 3 | GPT-OSS | Yes | +63.66 | +2 | +21,493 |

Differences use unrounded times. Both pairs per tier have complete usage. Joint-pass coverage is one of two pacing pairs and two of two contrast pairs. The three joint passes used 193,820 revised and 173,963 guided tokens, a descriptive difference of −19,857 tokens. The GPT-OSS pacing differences include the chat-only attempt and fall outside that subtotal. Model and host vary together, and each comparison represents one trial on an exposed task.

| Slot | Actor s | Tool starts | Failed calls | Linked pace calls | First input / output tokens | Whole input / output tokens | Total tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| 000 | 228.78 | 11 | 0 | 0 | 2,463 / 142 | 95,715 / 5,190 | 100,905 |
| 001 | 161.68 | 8 | 0 | 2 | 2,494 / 163 | 69,676 / 3,706 | 73,382 |
| 002 | 121.01 | 7 | 0 | 2 | 2,494 / 165 | 53,298 / 3,178 | 56,476 |
| 003 | 170.06 | 7 | 0 | 2 | 2,463 / 149 | 65,923 / 4,380 | 70,303 |
| 004 | 50.58 | 4 | 0 | 2 | 1,517 / 37 | 14,775 / 1,570 | 16,345 |
| 005 | 62.50 | 5 | 0 | 2 | 1,486 / 37 | 20,769 / 1,942 | 22,711 |
| 006 | 62.89 | 5 | 0 | 2 | 1,486 / 33 | 20,671 / 1,941 | 22,612 |
| 007 | 126.55 | 7 | 1 | 2 | 1,517 / 43 | 40,090 / 4,015 | 44,105 |

## Audit digests

| Record | SHA-256 |
|---|---|
| Ana release | `24e4bf0a224175797ce5faa936208394bf076de746a1a38d6e6fa0afeeced962` |
| Ana results | `d348034eebd45589d02243bd0ba060df17b2c2a383a3a1e80d50e3b6aca45911` |
| Ana execution | `ff61f8f1a6c78a2d56d729f0d1b0c624b53b24ee3415b65a2c259ad84b155b9d` |
| Mac release | `ea9117509a33ac26e98c8cd15e57d30c1ac916cf0035a2a6e3828b19b9c36a6d` |
| Mac results | `26a1c099c43807879d9451ed30cb34d06112f5e3e0e3823736ef5dadbe33f85b` |
| Mac execution | `41babecd04ffe75bb8cf956eb56918f61e9093253550489b7c43db270d26275e` |
