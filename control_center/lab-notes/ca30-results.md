# CA-30 · End-to-end bench pilot results

**30 December 2026 · Expansion blocked.** Only 002 and 007 met all three [preregistered requirements](ca30-pilot.md). In 001 the agent passed using bench directly. In 004 the helper produced a valid simulation, but the agent timed out without an answer.

[Eight attempts](ca30-attempts.csv) · [Twelve required simulations](ca30-execution.csv) · [Evidence index](evidence.md)

## Matched acceptance

| Tier | Native | Measurements | Both passed | Native only | Measurements only | Neither |
|---|---:|---:|---:|---:|---:|---:|
| 2 · Pacing | 2/2 | 1/2 | 1 | 1 | 0 | 0 |
| 3 · Contrast | 1/2 | 2/2 | 1 | 0 | 1 | 0 |

| Tier | Model and host | Native | Measurements | Treatment contribution | Decision |
|---|---|---|---|---|---|
| 2 | Muse Glimmer 1.5 on Ana | 000 passed | 001 passed | Direct bench only | Blocked |
| 2 | GPT-OSS 120B on Mac | 005 passed | 004 timeout | Verified pacing run and trace analysis | Blocked |
| 3 | Muse Glimmer 1.5 on Ana | 003 passed | 002 passed | Both runs used for contrasts | Qualified |
| 3 | GPT-OSS 120B on Mac | 006 timeout | 007 passed | Both runs used for contrasts | Qualified |

All eight attempts passed the integrity audit and retained their assigned arms. There were no retries or replacements. Both disagreements occurred on GPT-OSS, in opposite directions across tasks.

## Execution and scientific review

### Tier 2 · Pacing

All four simulations matched the requested settings and reference traces. Native 000 and 005 and treatment 001 ran bench directly. Slot 001 never called the optional tool, so its correct answer counts toward acceptance alone.

In 004, `pace` ran the required simulation at events 59–60. GPT-OSS read the generated time and voltage arrays into its analysis at events 385 and 461. This qualifies as substantive use for the simulation. Three malformed shell requests and two failed attempts to serialize the analysis as JSON left no answer at timeout. The tool call itself succeeded.

### Tier 3 · Conductance contrast

Glimmer used two `pace` calls in 002 (events 257 and 272). Its analysis at 1894–1897 read the control and perturbed binary traces and computed the beat-2 differences. In 007 GPT-OSS used both calls (64 and 82), wrote `compute_metrics.py`, then ran it again after revising the onset calculation. The final answer passed. Both treatments used the helper to run bench and calculated the metrics themselves.

Native 003 passed both simulation checks. In native 006, GPT-OSS made an additional single-stimulus run before the two required runs. Neither required invocation specified the assigned conductance multipliers. The control voltage trace matched within tolerance despite the parameter mismatch. The perturbed trace differed by up to 69.647 mV. Neither run satisfied the full execution requirement, and the attempt timed out without an answer.

### What the execution export counts

The execution table has one row per required simulation. The extra exploratory invocation in 006 is outside the 12 required rows. Its retained control and perturbed calls are numbered 2 and 3. The execution log digest identifies an individual backend receipt on Ana and the attempt’s invocation log on Mac. The call number identifies the invocation within each attempt. Answer hashes refer to the entire attempt.

All 12 required processes exited successfully and their retained file hashes matched the observed outputs. All headers indicated little-endian data, and all time grids matched exactly. Eleven voltage traces met the 0.0001 mV tolerance. **Ten simulations passed both parameter and raw-output checks.** The export distinguishes these checks from the answer verdict. No simulation was rerun for this review.

## Resources and coverage

| Tier | Slot | Actor seconds | Calls | Failed | Pace / linked | First input / output tokens | Whole input / output tokens |
|---|---|---:|---:|---:|---:|---:|---:|
| 2 | 000 | 162.69 | 7 | 0 | 0 / 0 | 1,854 / 190 | 40,371 / 4,124 |
| 2 | 001 | 259.11 | 8 | 0 | 0 / 0 | 2,296 / 74 | 67,428 / 6,063 |
| 2 | 004 | 300.32 | 8 | 5 | 1 / 1 | 1,351 / 37 | Unknown |
| 2 | 005 | 143.85 | 12 | 2 | 0 / 0 | 1,204 / 33 | 51,252 / 3,718 |
| 3 | 002 | 187.96 | 7 | 0 | 2 / 2 | 2,296 / 144 | 46,979 / 4,724 |
| 3 | 003 | 143.21 | 11 | 0 | 0 / 0 | 1,854 / 74 | 69,865 / 3,876 |
| 3 | 006 | 300.08 | 29 | 11 | 0 / 0 | 1,204 / 38 | Unknown |
| 3 | 007 | 138.86 | 10 | 0 | 2 / 2 | 1,351 / 31 | 48,642 / 3,640 |

First-response usage covers every slot. Whole-attempt coverage in Tier 2 was 2/2 native and 1/2 measurements. In Tier 3 it was 1/2 native and 2/2 measurements. Whole-attempt totals remain blank for 004 and 006. The first request carried 2,841 bytes of tool definitions in native and 4,083 in measurements. Failures count distinct tool call IDs. All five pacing calls succeeded and were linked to simulator outputs.

| Tier | Native seconds per pass | Measurements seconds per pass | Joint completions | Paired Δ seconds | Paired Δ calls | Paired Δ tokens |
|---|---:|---:|---:|---:|---:|---:|
| 2 | 153.27 | 559.43 | 1/2 | +96.41 | +1 | +28,996 |
| 3 | 443.30 | 163.41 | 1/2 | +44.74 | −4 | −22,038 |

Seconds per pass include all actor time, including failures. Paired differences use measurements minus native before rounding. Only Glimmer completed both arms in each tier. On contrast, 002 used 22,038 fewer tokens and four fewer calls than 003 but took 44.74 seconds longer. On pacing, 001 bypassed the helper, so its elapsed difference cannot be attributed to a pacing call.

## Limits and verification

The fixed budget includes simulation, analysis and submission. Seconds per pass reflect completion rates as well as duration. Paired time comparisons omit both GPT-OSS pairs. Each tier contains one public task with one observation per model and arm, and the model changes with the host. These results cannot establish simulator speed, general efficacy or a cross-host effect. Keep this execution pilot separate from [CA-29](ca29-results.md).

The independent checks reconciled releases, assigned inputs, process settings, receipt and output hashes, binary traces, tool events, usage and answers against the [frozen protocol](ca30-pilot.md). The original host labels and full-precision actor times remain in the attempt export.

| Record | SHA-256 |
|---|---|
| Ana release | `a17ddc1da996b05fd32d814153c8ed1bb6306f33ce92c5c2f569bf734d2375a7` |
| Ana results | `509d5d9f11cc53ffc8e865c295b8d1c5ff8822b93527a47ddad5540430d5370c` |
| Ana execution | `ab87fb1b3e4a927a49ca0a3a45563c1b3551910b0243e3679b27708a8a9504ae` |
| Mac release | `135b99f165c6007eab02c77f0d25019415c67848d009e92f3bfae8be99c2f704` |
| Mac results | `1cd7cf1d6f00f78f46a54397b7448586bd0f1d92b72ca6edb04bc7e93c1a8149` |
| Mac execution | `35003703484f6b39c40df4ab3f510522fece2d3763bf84a6644d0b5fd86ad0e6` |
