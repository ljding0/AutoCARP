# CA-32 · Combined terminal report

**Gate failed.** Only 004 qualified. Treatments 001, 002 and 007 ran bench directly without invoking the helper and timed out. The [protocol](ca32-pilot.md) required all four treatments to qualify before considering CA-33.

All eight assignments are sealed. The four Ana records complete the earlier Mac-only report. The Mac export rows are unchanged from `dc6bef2`.

[Attempts](ca32-attempts.csv) · [Required simulations](ca32-execution.csv) · [Treatment attribution](ca32-attribution.csv) · [Evidence index](evidence.md)

## Matched outcomes

| Tier | Model and host | Native | Measurements | Pair outcome |
|---|---|---|---|---|
| 2 · pacing | Glimmer 1.5 on Ana | 000 accepted | 001 timeout | Native only |
| 2 · pacing | GPT-OSS 120B on Mac | 005 timeout | 004 accepted | Treatment only |
| 3 · contrast | Glimmer 1.5 on Ana | 003 timeout | 002 timeout | Neither |
| 3 · contrast | GPT-OSS 120B on Mac | 006 timeout | 007 timeout | Neither |

### Ana

All eight required simulations verified. Each attempt used direct bench. No helper calls were recorded.

**000.** The native agent calculated the pacing measurements from both binary traces and submitted a correct answer on time.

**001.** The agent inspected both traces and calculated measurements at event 1445. No answer file was present at timeout.

**002.** The agent wrote its own trace analysis at event 1807 and ran it at 1818. The saved answer passed the scientific check, but the agent timed out. The file remains marked correct and the attempt remains unaccepted.

**003.** The native agent examined both voltage traces and beat windows but timed out without an answer.

### Mac

**004.** Two successful pace calls at events 72 and 89 supplied both simulations and the only recorded measurements before the answer write at 156. All eight APD90 values and the six beat 4 measurements for each train agreed with the responses. No independent trace calculation intervened. Both simulation and measurement contributions were verified.

**005.** Four direct requests produced three successful processes. The retained slow train from call 3 had 1,001 samples instead of 4,021 and failed the settings check. Fast call 4 matched the reference. No answer was present at timeout.

**006.** No simulator invocation was recorded. A Python command at event 667 constructed synthetic waveforms with preset durations. The retained headers were invalid and the answer failed verification. The execution export preserves file hashes for audit. Blank sample and error fields indicate that the traces could not be interpreted as bench output. Attempt integrity records the sealed evidence chain independently of scientific validity.

**007.** Three direct processes succeeded. Calls 2 and 3 supplied baseline and perturbed traces with exact time and voltage agreement. There were no helper starts or completed trace analysis and no answer at timeout. Raw agreement alone cannot qualify a treatment.

Five of eight required Mac simulations verified. Maximum errors are blank for incompatible lengths or invalid headers. The three Mac timeouts remain failures regardless of intermediate artifacts.

## Resources

| Slot | Actor seconds | Tool starts | Failed calls | Schema bytes | First input / output | Whole input / output | Total tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| 000 | 127.07 | 9 | 0 | 2,841 | 1,854 / 148 | 62,102 / 3,953 | 66,055 |
| 001 | 300.00 | 8 | 0 | 4,569 | 2,453 / 151 | 70,987 / 3,022 | 74,009 |
| 002 | 300.00 | 8 | 0 | 4,569 | 2,453 / 80 | 46,777 / 4,137 | 50,914 |
| 003 | 300.00 | 7 | 0 | 2,841 | 1,854 / 253 | 33,786 / 3,067 | 36,853 |
| 004 | 76.01 | 5 | 0 | 4,569 | 1,478 / 37 | 21,089 / 1,965 | 23,054 |
| 005 | 300.14 | 28 | 14 | 2,841 | 1,204 / 33 | — | — |
| 006 | 300.17 | 22 | 9 | 2,841 | 1,204 / 42 | — | — |
| 007 | 300.38 | 14 | 4 | 4,569 | 1,478 / 37 | — | — |

All eight first requests had complete usage. Native exposed four base tools. Measurements added pace. Whole-attempt coverage reflects recorded model messages. Three Mac timeouts have unknown totals. Failed calls count distinct failed tool IDs. Both helper calls succeeded.

| Tier | Arm | Accepted | Timeouts | Actor s | s/acceptance | Tools | Complete usage |
|---|---|---:|---:|---:|---:|---:|---:|
| 2 | Native | 1/2 | 1 | 427.21 | 427.21 | 37 | 1/2 |
| 2 | Measurements | 1/2 | 1 | 376.01 | 376.01 | 13 | 2/2 |
| 3 | Native | 0/2 | 2 | 600.17 | — | 29 | 1/2 |
| 3 | Measurements | 0/2 | 2 | 600.38 | — | 22 | 1/2 |

Seconds per acceptance include failures and are undefined when neither attempt passed. No pair passed jointly, so paired time, tool and token differences on joint passes are unavailable. The 300-second budget covered simulation, analysis and submission. Model and host varied together. One observation per cell cannot establish a general performance or cost effect.

## Audit digests

| Record | SHA-256 |
|---|---|
| Ana release | `ca3ecc30c58700d6ad144e599dbd1c7d86e0da1097cf8e9dc91b5fafe2253e4a` |
| Ana results | `66766b57ff68af5f674df0b3671fc4b6ed7fab5bcea7b41016ce9ecf48156aef` |
| Ana execution | `ff61f8f1a6c78a2d56d729f0d1b0c624b53b24ee3415b65a2c259ad84b155b9d` |
| Mac release | `9072a75c1a021db53c5ae06f7042338b68fe33b3374a23ee9394911b24c29dfc` |
| Mac results | `4b7c211414cba509a84c1235c854d4b6872039f381961dcece67b683a7ed60ac` |
| Mac execution | `b59abe37bd601b35c676a5e3a2e14e8265241279af3a32ec23ab27c8676d4bdc` |
