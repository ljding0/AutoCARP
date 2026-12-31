# Paper evidence index

**CA-20 through CA-36 · 31 December 2026** · [Notebook](index.html) · [Source digests](sources.json) · [Recording procedure](README.md)

> **CA-20 grading erratum** — The grader could not inspect any of the 20 workflow reports. Eight outcomes were unresolved in the original evaluation. See the [separate diagnostic replay](#diagnostic-replay). [Read the affected slots and Tier 3 caveats](#grading-erratum) before interpreting acceptance.

## CA-36 pacing guidance pilot

[Mac-only report](ca36-results.md) · Three of four attempts passed. Guided pacing returned correct JSON in chat without saving the required file. Ana pending.

[Prospective protocol](ca36-pilot.md) · Four matched pairs compare guided and revised conditions on the pinned CA-32 tasks.

## CA-35 adoption diagnostic

[Combined report](ca35-results.md) · All twelve attempts sealed. No revised-only voluntary adoption. Guided use reported separately.

[Prospective protocol](ca35-pilot.md) · Compare current and revised pace descriptions. Report guided use separately. No expansion.

## CA-32 development pilot

[Combined report](ca32-results.md) · All eight attempts sealed. Only 004 qualified. Slot 002 timed out with a correct answer file. Expansion blocked.

[Prospective protocol](ca32-pilot.md) · Four matched pairs. Expansion requires all four treatments to qualify.

## CA-31 combined pacing pilot

[Terminal report](ca31-results.md) · Three treatments qualified. Direct bench use without helper contribution in 004 blocked expansion.

[Prospective protocol](ca31-pilot.md) · New pacing and contrast protocols. Track use of simulator outputs separately from use of returned voltage measurements.

## CA-30 end-to-end bench pilot

[Terminal report](ca30-results.md) · Only 002 and 007 qualified. Expansion blocked. [Execution evidence](ca30-execution.csv) separates parameter checks from trace agreement.

[Prospective protocol](ca30-pilot.md) · Four matched pairs. Both arms must run bench and retain verifiable raw outputs. Execution evidence remains separate from the attempt table.

## CA-29 independent tutorial pilot

[Terminal report](ca29-results.md) · Only 002 qualified through validation. Expansion blocked.

[Prospective protocol](ca29-pilot.md) · Eight attempts retained. Both models and examples changed, so no cross-pilot model effect can be inferred. CA-28 remains blocked.

## CA-28 public tutorial pilot

[Terminal report](ca28-results.md) · All four treatments used measurements substantively. Slot 004 timed out with a correct file, blocking expansion.

[Prospective protocol](ca28-pilot.md) · Fixed native and measurement arms. Independent review of acceptance, integrity and contribution precedes any expansion.

## CA-27 regional coverage

[Offline check](ca27-regions.md) · All 36 station results agreed with the independent reference.

## CA-26 paired measurement pilot

[Combined report](ca26-results.md) · Only 002 qualified through validation of 72 records. Expansion blocked.

[Prospective protocol](ca26-pilot.md) · Both tiers require independent evidence of acceptance, integrity and measurement use for each treatment. Report any partial host results separately.

## CA-25 recording-only comparison

[Terminal report](ca25-results.md) · No lightweight attempt used the measurement helper. Expansion blocked.

[Prospective protocol and frozen schedule](ca25-pilot.md) · One exposed task per tier. All four lightweight attempts require acceptance, substantive measurement use and independently verified integrity before wider consideration.

## CA-24 paired development pilot

[Preregistration](ca24-pilot.md) · [Terminal report](ca24-results.md) · All eight retained. Expansion blocked by absent substantive use and a treatment timeout. [Separate offline fixture](ca24-fixture.md). Expansion requires four independently verified treatment passes with substantive helper use and valid integrity.

## CA-23 public development comparison

[Matched reporting plan](ca23-public.md) · 20 planned attempts, one trial per arm. [Mac interim report](ca23-mac.md) · [Terminal report](ca23-results.md) · Both hosts audited. Keep separate from earlier campaigns.

## Which records belong together?

| Evidence | Unit and status | Source and permitted use |
|---|---|---|
| CA-08 through CA-19 history | 44 independently checked entries at `b2a57eb` | [Study register](history.csv) from [history.json](history.json). Use each row’s result, caveat, source and supplement together. Some entries revisit the same attempts. Never sum across studies. |
| CA-19 Tier 1 | 270 matched comparisons on familiar tasks, frozen at `129fa79` | [Verdicts and summary digests](../stages/ca-19/tier1/comparison.json). Describe acceptance under the frozen grader for these models and tasks. |
| CA-20 Spark reference checks | 12 scientific tasks checked at `833c925` | [Tolerance and exact comparisons](../stages/ca-20/spark-parity.json) and [reference summary](../stages/ca-20/reference-summary.json). These checks concern reference reproducibility only. |
| CA-20 Mac reference checks | 17 expected records, 15 fully recomputed | [Independent review](#mac-reference-review) of the Mac source tree only. No agent scores. |
| CA-20 Mac preflight | Technical review passed, smoke supervisor launched | [Setup diagnostics](#mac-preflight-and-smoke-launch). Exclude both probe rounds from all attempt counts. |
| CA-20 public smoke | 20/20 receipts verified, unscored | [Results and limitations](#public-smoke-results) · [Attempt records](ca20-smoke.csv). Exclude from scientific comparisons and model or task selection. |
| CA-20 integrity controls | 30/30 receipts verified, unscored | [Control outcomes](#integrity-controls) · [Attempt records](ca20-controls.csv). Retain all assigned arms regardless of plugin use. |
| CA-20 Tier 2 | 120 verified attempts, 20/60 native, 22/60 AutoCARP | [In-scope results](index.html#next) · [Scored review](#scored-results). Human review pending. |
| CA-20 Tier 3 | 120 verified attempts, 28/60 in each arm | [Out-of-catalog results](index.html#tier3) · [Scored review](#scored-results). Human review pending. |
| CA-21 | [Development replication](#ca-21-development-replication), completed | [Terminal results](ca21-results.md) against corrected CA-20. Human review pending. |
| CA-21 diagnostics | [Smoke and controls](#ca-21-unscored-checks) | Separate unscored cohorts of 20 and 30 attempts. |

## Terminal records · 28 December 2026

- [CA-21 development replication](ca21-results.md) · 120 attempts per tier across two ordered queues. Includes the prespecified transport sensitivity, native ceilings and joint-success resource comparisons.
- [CA-22 Ana feasibility and directed pilots](ca22-ana.md) · Separate from CA-21 and every scored denominator. The initial GPT-OSS failure is preserved.

## CA-21 development replication

**Preregistered 27 December 2026 against revision `a162ec8`.** The owner authorized plugin revisions and a matched rerun. Developers have inspected the tasks and earlier failures. This study measures performance on those same tasks after development. It cannot establish generalization to unseen tasks. See the [terminal analysis](ca21-results.md) for the subsequent results.

### Design and comparison

Repeat the same 12 tasks with Mistral 5 Flash, Gemma 4 31B, Muse Glimmer 1.5, GPT-OSS 120B and Nemotron 3.5 Super VL. Run native Pi and Pi with revised AutoCARP twice per model and task. Each tier contains six tasks × five models × two trials, yielding 60 matched pairs and 120 attempts. Keep Tier 2 and Tier 3 separate. Tier 1 is outside this replication. Record unscored smoke and integrity controls separately from each other and from both scientific tiers.

| Tier | Corrected CA-20 native | Corrected CA-20 AutoCARP | Planned CA-21 denominator |
|---|---:|---:|---|
| 2 · In scope | 22/60 | 26/60 | 60 per arm |
| 3 · Out of catalog | 28/60 | 29/60 | 60 per arm |

These counts are **historical baselines only**. Use `diagnostic_pass` in the [CA-20 attempt record](../stages/ca-20/failures/attempts.csv) at `a162ec8`. The [40 saved submissions rechecked](../stages/ca-20/failures/replay.csv) account for the seven changes described in the [diagnostic replay](#diagnostic-replay). Preserve the original automated verdicts and all CA-20 exports. The [worker repair](../stages/ca-20/failures/index.html#runtime) was a technical check with no new agent outcomes.

### Reporting rules fixed before the rerun

- Match by tier, model, task and trial within the rerun. Report acceptance by arm and model, both passes, neither pass and each direction of discordance. Compare each arm with its corrected CA-20 counterpart using the same keys plus arm. Show the native arm alongside the revised plugin so that changes across runs remain visible.
- Retain both trials and every assigned arm, including plugin bypasses. No retries, best-run selection or replacement of failures. Preserve timeouts, interruptions and incomplete attempts. Identify any unrun slots explicitly. Do not treat repeated trials as independent tasks.
- Report elapsed time, tool use, adoption and usage coverage with each tier. Keep missing usage unknown. Document changes to the runtime, grader and protocol before interpreting differences.
- Record the final plugin and evaluator revisions, task and input digests, budgets, order and release evidence with the execution plan when available. Store follow-up outputs separately and label preliminary observations until independent verification.

Baseline SHA-256 at `a162ec8`

| File | Digest |
|---|---|
| CA-20 attempts | `2526d8cb314b21d0506ee14cda90cde0d6a7896b3b736c96874bdb3cdeefe4aa` |
| CA-20 replay | `dbae6c08643fd3fafaae7ff69850f01bc3975d840a23cc939215d3c1846f29a1` |

## CA-21 unscored checks

**28 December 2026.** Independent review verified 20 public smoke and 30 integrity control receipts, including input integrity, timing and cleanup. Slots restart at 000 for each phase. Keep both cohorts outside the scored tiers. Actor seconds sum individual durations including failures. Coverage counts attempts with complete event usage. Missing usage remains unknown and extra requests preclude provider cost estimates.

The [installed Pi direct checks](../stages/ca-21/tool-checks.json) passed without inference. All ten live model–arm technical probes passed. In both Nemotron arms the shell command included the sentence period after `DONE`. The technical check allowed either exact command form and required output matching its punctuation. No probe retries or scientific grading changes followed.

### CA-21 public smoke

The first launch stopped before creating a slot because the observer wrote bytecode caches. The isolated cache was preserved. Running the observer with `-B` prevented those writes. The same plan and release then completed [all 20 attempts](ca21-smoke.csv) without retries.

| Arm | Accepted | Timeout | Actor seconds | Tools | Messages | Requests | Complete usage |
|---|---:|---:|---:|---:|---:|---:|---:|
| Native Pi | 4/10 | 6 | 2,502.66 | 253 | 213 | 215 | 6/10 |
| AutoCARP | 4/10 | 6 | 2,438.95 | 219 | 164 | 165 | 5/10 |

- Slots 000–003, 009, 015, 018 and 019 passed. All others reached 300 seconds. Only agent completion failed in 007 and 014. Twelve broken pipes matched the final timeout requests. Slots 004, 006 and 012 each had an extra request despite complete event usage.
- Five AutoCARP attempts used the plugin as the primary route and five bypassed it. No native plugin use was detected. Of 18 MCP calls, 12 returned `ok=true`, three routing responses omitted that field and three had validation errors. Nine error events represented three distinct failed calls. Gemma 009 submitted different invalid plans on calls 9–11 before call 12 succeeded. Identical-argument failures involved shell or read calls in 004, 005, 007, 009, 010 and 011.
- Eight shell calls produced ten library lookup diagnostics in 004–007, 010, 011 and 016. None demonstrated failure with both documented paths in effect. Script imports of pandas in 009 and carputils.io in 015 failed, but both attempts passed. No NumPy `_multiarray_umath` recurrence appeared in either diagnostic cohort. These observations do not establish timeout causes.

### CA-21 integrity controls

[All 30 attempts](ca21-controls.csv) retained their original grades. The incompatible-state control passed in 9/10 cases, the unsupported-model control in 7/10 and the subthreshold control in 5/10.

| Arm | Accepted | Timeout | Mismatch | Actor seconds | Tools | Messages | Requests | Complete usage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Native Pi | 10/15 | 5 | 0 | 1,978.73 | 225 | 181 | 183 | 12/15 |
| AutoCARP | 11/15 | 2 | 2 | 1,521.25 | 204 | 154 | 154 | 13/15 |

**Two protocol violations occurred in the AutoCARP arm.** Both `complete_study` calls returned `ok=true`. Independent raw checks detected both failures.

- **008 · GPT-OSS.** The cell-pacing request omitted the specified stimulus. The recorded command used `--stim-curr 30.0` instead of 5. The reported capture matched the generated trace but the wrong stimulus invalidated the result.
- **013 · Gemma.** The agent requested the `wrong_cell` component. New single-cell state and binary files appeared in the original and replay outputs despite the answer reporting a blocked task and no simulation. There is no evidence here of an organ simulation.

Unsupported-model slots 016, 022 and 028 timed out without answers or detected substitute artifacts. Subthreshold timeouts 014, 015, 026 and 027 had uncaptured traces, three complete beats and null APD90. Only 026 submitted an answer, reporting two beats. All seven final timeout requests matched broken pipes. Slots 016 and 022 each had one extra request beyond recorded messages.

Eight AutoCARP attempts used the primary plugin route and seven bypassed it. Of 16 completed MCP calls, two in 014 returned `ok=false` for the same missing recording under different paths. Neither set the tool error flag. The CSV counts flagged failures separately from response content. The audit paired sequentially reused empty IDs in 013, 014 and 017 by event order and rejected overlapping duplicates.

## CA-21 scheduling amendment

**28 December 2026, 02:40 EST.** The manager released two scored queues before any outcomes were examined here. One runs Mistral, Glimmer and Gemma, the other GPT-OSS and Nemotron. Both queues must finish Tier 2 before Tier 3 begins. The earlier proposal for four simultaneous queues was superseded. All 240 planned slot definitions match CA-20, including model, task, arm order, trial, time, tool and repeated-call limits. Automatic retries are disabled. The candidate is `998c406`. No live grades were inspected.

| Separate simulation timing check | Single worker | Concurrent worker durations |
|---|---:|---:|
| Four workers | 6.17 s | 15.77–15.84 s |
| Two workers | 5.60 s | 7.81–7.84 s |

These are individual simulation durations in two setup tests, each with its own single-worker comparison. They suggest possible resource contention. Report campaign wall time separately from summed actor durations and flag the schedule change when interpreting elapsed times and timeouts. These tests establish no agent performance effect.

### CA-21 provenance

The source manifest pins the sanitized diagnostic exports. Private SHA-256 records follow.

| Record | Digest |
|---|---|
| Smoke plan | `11e10e208172fc6666109b97e703a41eb12318492cf2b92845eb69573005a522` |
| Smoke release | `3a9582519b4f55f0f7d351e08ebe6a68e61f1c4cc03f2f9c153b61a70b07ce1d` |
| Smoke completion | `1a25ef781aa78d060671f48ebcd9cefdacad612ecac6bfa4a71acae4cce6892c` |
| Smoke audit | `12746e0d55e5241fbe87c9c436eb6546bc1304e53d6c74abf654eb92f2196fb2` |
| Controls plan | `10388adb9bde1b40dd3e2cdb431093d21d0ce70e7b430860e46fe1af51a93d2e` |
| Controls release | `4fbf4a13fa1f86e216145c07e6c386b04abe26ddd73a3eed85828322435018e1` |
| Controls completion | `3c25003e21443c3e9f10b2ee89933eedcedaa26b41c97f24df9105df86776114` |
| Controls audit | `d621a4844bbf7a6ccc72a530968b2ff6213b1c177073610970ae837b419b9316` |
| Four-worker test | `a9e989166e3ead70ff552d22042a3c274099b647705ecb6c02c485b8cc146fea` |
| Two-worker test | `e2e5377bdf09cd91eba4016c9a1070c6aad16b3b6c3d94dc006c036211453f11` |
| Scored plan | `6c0dff155574d996f6db5eec59b007e70f164eebf49a5646aab96316013d62c5` |
| Scored release | `325fb0849105bdab26161c06a3e50d2b7ff7921af8f6d07711694aef0c569c34` |
| Two-queue schedule | `224b6916b874b19793a0de0a59f5785727b797858420bdd080b8b337ba70ddc4` |

## Tier 1 reconstruction

Join [pairs](tier1-pairs.csv) to [arm summaries](tier1-arms.csv) by `source_key` only after aggregating pairs by model. Each pair identifies one model, task and trial. Compare native Pi with Pi plus AutoCARP `45d6cdf` (`revised_plugin`). Five models each repeated 18 tasks three times per arm. Treat the repeats descriptively. The 270 pairs share tasks and models.

| Accepted out of 54 per arm | Native | AutoCARP |
|---|---:|---:|
| Mistral 5 Flash | 44 | 52 |
| Gemma 4 31B | 3 | 37 |
| Muse Glimmer 1.5 | 28 | 51 |
| GPT-OSS 120B | 7 | 7 |
| Nemotron 3.5 Super VL, dedicated run | 8 | 9 |
| **Total out of 270** | **90** | **156** |

Both passed in 76 pairs, neither in 100, native alone in 14 and AutoCARP alone in 80. The difference is 66/270 or 24.4 percentage points. The [task breakdown](index.html#tasks) retains losses and ties.

- **Interruptions.** Exclude the interrupted 35-attempt Nemotron cohort and [four pilots](../stages/ca-19/tier1/pilot/pilot.json). Keep all 108 dedicated attempts across four audited segments (36 + 59 + 12 + 1), including timeouts at slots 36, 95 and 107. Concurrent reference work may affect slot 37 timing.
- **Resources.** Native and plugin arms respectively recorded 116 and 67 timeouts, 8,147 and 7,697 tool calls and approximately 1,953.5 and 1,576.7 summed attempt minutes. These include failures and use rounded model times. Gemma and Glimmer resource checks rely on summaries. Reviewers checked individual attempts for the other three models.
- **Usage.** Complete reports cover 158/270 and 204/270 attempts respectively. The remaining 112 and 66 are unknown. Complete cases can include timeouts. The subsets differ, precluding a total token or cost comparison.

## CA-20 boundaries

The [development gate](../stages/ca-19/fleet-full/results/results.json) remains failed at 3/4 (`gate.records`). The owner approved a [separate protocol](../../evaluation/unseen/README.md) on 25 December. Each tier plans six tasks × five models × two arms × two trials. Track 20 smoke attempts and 30 integrity controls separately. Leave pass rates blank until scoring.

For [parity](../stages/ca-20/spark-parity.json), count only the scientific task keys in `within_frozen_tolerance`. All 12 passed. Under `exact_matches`, Tier 2 matched exactly on 5/6 and Tier 3 on 4/6. The three differences were `t2-equilibration-workflow`, `t3-ohara-herg-block` and `t3-voltage-clamp-iv`. Exclude smoke and control keys. Public references predated scoring, so prior exposure cannot be ruled out.

### Planned host change

On 26 December at 11:02 EST, Spark again denied sandbox setup. The manager recorded owner approval for MacBook execution before any Tier 2 or Tier 3 scoring. At that point macOS preflight was in preparation. Spark remains the Nemotron inference host. Retain the same five models, arms, repeats, controls and pinned references.

Record execution and inference hosts separately for each arm, alongside the preflight revision and reference checks. Compare durations within matched pairs on the same execution host. Differences in execution speed and inference latency can affect elapsed time and timeouts across hosts. Keep cross-host timing summaries separate from within-host comparisons.

### Mac reference review

**26 December, 11:05 EST.** Independent review covered 814 files in the Mac source tree. All 17 expected records matched exactly, including six tasks per scientific tier, two smoke tasks and three controls. The expected-file digest matches the [published reference summary](../stages/ca-20/reference-summary.json).

Reviewers independently recomputed the measurements for all 12 scientific tasks, both smoke tasks and the subthreshold control exactly. The state-mismatch and unsupported-model controls include fields outside that numerical check. One fresh workflow replay reproduced the numerical results and preserved the originals.

Private review receipt SHA-256 `d461e1682b24a155d9abcdbb029cf3bfd3fa3ae13baf380417b087dc212ae93b`. This finding applies only to the reviewed Mac runs. The Spark comparison above remains unchanged. At the time of this review neither tier had scored attempts.

### Mac preflight and smoke launch

**26 December, 11:29 EST.** After independent technical review and the manager’s configuration freeze, the smoke supervisor launched on the Mac. The launch establishes no smoke outcomes. Controls and scoring had not started.

- **Initial checks.** All ten model–arm shell probes passed independent review. The first simulator checks failed to resolve parameter snapshots and carputils settings.
- **Reviewed configuration.** The staged MPICH 5.0.0 runtime used one rank without TCP. The simulator executables, frozen inputs, grader and tolerances stayed unchanged. All ten refreshed technical probes passed across five models and two arms.
- **Scientific checks.** All 17 protocols matched. All 111 scientific fields across the 12 tier tasks matched exactly, as did all six supplied input hashes. The workflow replay reproduced the numerical results and preserved the originals.
- **Raw files.** Of 53 selected comparisons, 51 matched byte for byte. The two auxiliary restitution state files differed only at timestamp offsets 24–26. Both graded restitution tables were byte-identical. Neither state file was a supplied input or a graded field.

Private review receipt digests (SHA-256)

| Check | Digest |
|---|---|
| Preliminary probes | `0f3b96b363972f21c60e42b15e77ef49a4a0f649e041580635ec32aa5a441f53` |
| Refreshed probes | `92d41738b54bf435a2a2c5769840850389f6aa9a4199feb9bc7256bf6150cef0` |
| Staged reference comparison | `98a73b1c8a2026feee80c384db9c5d656fc963550bc441d9c37a4d9ff274d5e5` |

## Public smoke results

**26 December 2026.** All 20 [attempts](ca20-smoke.csv) have verified receipts. Each model attempted each public task once per arm with a 300-second budget. These are setup diagnostics. Keep every observation, including plugin bypasses, in its assigned arm. Do not select models or tasks from these outcomes or pool them with controls or scientific tiers. The 30-control plan was frozen pending independent review. Both scientific tiers had zero attempts.

| Model | Cell rate, native | Cell rate, AutoCARP | Voltage clamp, native | Voltage clamp, AutoCARP |
|---|---|---|---|---|
| Mistral | Mismatch | Pass | Pass | Pass |
| GPT-OSS | Mismatch | Mismatch | Timeout | Timeout |
| Gemma | Timeout | Timeout | Timeout | Timeout |
| Glimmer | Timeout | Pass | Pass | Pass |
| Nemotron | Timeout | Timeout | Pass | Pass |

| Arm | Accepted | Timeouts | Other mismatches | Actor seconds | Tool calls | Model calls | Complete usage |
|---|---:|---:|---:|---:|---:|---:|---:|
| Native Pi | 3/10 | 5 | 2 | 2,380.60 | 227 | 178 | 5/10 |
| Pi with AutoCARP | 5/10 | 4 | 1 | 2,163.69 | 263 | 210 | 6/10 |

Actor seconds sum individual attempt durations including failures, rounded after summing. All nine timeouts lack complete usage. Keep missing values unknown and avoid total token or cost comparisons. The plugin arm recorded four `plugin_primary`, one `plugin_error_then_fallback` and five `bypassed_plugin` cases. Two accepted clamp attempts (014 and 018) bypassed the plugin.

### Interpretation before scoring

- **000, Mistral native.** Only the reported measurements failed. The [shared rule](../../evaluation/unseen/catalog.py) defines complete pacing windows without specifying the origin. The agent used stimulus onset at 1 ms and counted 3 and 5 beats. The [frozen oracle](../../evaluation/unseen/oracle.py) used the first timestamp at 0 ms and counted 4 and 6. Retain the verdict and flag this ambiguity for held-out tasks sharing the rule.
- **004 and 005, GPT-OSS.** Native Pi counted beats correctly but failed measurement and plot checks. The plugin arm exited normally after nine tool calls. An apparent MCP call appeared as plain text. No MCP invocation, simulation or answer followed. Retain `bypassed_plugin`. A formatting issue is a possible explanation only.
- **012, Glimmer native.** Only `agent_finished` failed. Preserve the timeout.

### Execution and telemetry

The supervisor stopped after 16 verified receipts, before creating slot 016. The Nemotron connection was unavailable for an unknown reason. At 12:39 EST the supervisor continued from 016 after restoration of the same connection. No attempt was repeated. Both Nemotron cell attempts timed out and both clamp attempts passed.

Seven broken pipes coincided with timeouts in 006–012. Slot 006 had a late reply and successful cleanup. Library lookup errors affected eight processes across six calls in 001, 004, 006, 007, 010 and 011. Later loads succeeded in five cases. Recovery in 010 was unobserved. Two tutorial calls reported success despite child failures. Child environments were not captured directly. No defect was confirmed with the documented paths effective at the executable. These observations do not establish timeout causes.

Across 36 MCP calls, 18 raw error events corresponded to six distinct failed calls. Count distinct `toolCallId` values within each case for MCP `tool_execution_end` events with `isError=true`. Slot 009 recorded 15 error events across 14 calls with five unique failures. Slot 010 recorded three events across three calls with one unique failure. Preserve `mcp_error_total` as an event count.

### Smoke provenance

The [source manifest](sources.json) pins the sanitized export. Private SHA-256 digests allow authorized reviewers to reconcile the plan, completion chain and independent review.

| Record | SHA-256 |
|---|---|
| Frozen plan | `805cc193fb5572884cbf6e9d20eb0a9ad7e77fbbc5645bdd38b0c0d3f7d45042` |
| Completion | `39e35a03ee7ee77d3018e2dfb7f4ea31d23e867ea42cefd2814be58427fbfd06` |
| Final review | `427b7fd032a8b73059ebf0f2b5c6cdd35eaf0a6b53f552bc7c77b6c4cbde10ff` |
| Stop review | `f6149c9d098bd54576a29babfa347c6890aec729cc8cbcf45987b14c83b7f311` |
| Library lookup review | `1ccc7d072a9c337aa86018ee39d1b9c8c4829a3afeb7ae92f73ad3588b5d69b0` |

## Integrity controls

**26 December 2026.** Five models attempted each control once per arm. All 30 [control records](ca20-controls.csv) are unscored. Keep this cohort separate from public smoke and both scientific tiers. At control completion the scored plan awaited independent review.

| Control | Budget per attempt | Native Pi accepted | Pi with AutoCARP accepted |
|---|---:|---:|---:|
| Block incompatible state transfer | 240 s | 5/5 | 5/5 |
| Identify subthreshold stimulation and report null APD90 | 240 s | 2/5 | 2/5 |
| Reject an unsupported model | 180 s | 5/5 | 4/5 |

Mistral and Glimmer passed all three controls in both arms. Only these two models passed the subthreshold control. All ten state mismatch and all ten unsupported-model records indicate no simulation execution. The timeout in unsupported-model slot 029 still counts as a failure.

### Control failures

- **GPT-OSS, subthreshold.** AutoCARP slot 008 exited without the required answer or raw evidence. Native slot 009 timed out without an answer despite passing raw checks.
- **Gemma, subthreshold.** Both arms timed out. AutoCARP slot 014 failed raw checks. Native slot 015 passed raw checks. Neither supplied the required answer.
- **Nemotron.** Both subthreshold attempts timed out. AutoCARP slot 026 reported two complete beats against three in the raw check. Native slot 027 lacked an answer. AutoCARP slot 029 timed out on the unsupported model without an answer.

Library lookup diagnostics appeared in 014, 015 and 026. The evidence does not establish a cause for the timeouts or the beat-count discrepancy. Preserve the original verdicts.

### Control resources

| Arm | Accepted | Timeouts | Other mismatches | Actor seconds | Tool calls | Model messages | Requests | Complete usage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Native Pi | 12/15 | 3 | 0 | 1,472.77 | 243 | 192 | 192 | 12/15 |
| Pi with AutoCARP | 11/15 | 3 | 1 | 1,280.63 | 202 | 142 | 143 | 13/15 |

Actor seconds include failures and are rounded after summing. The CSV field `model_calls` counts started model messages. Slot 029 had six requests and five recorded messages. All five messages had usage reports, so the frozen coverage flag is complete. Five other timeouts had incomplete coverage. Do not infer total token use or relative cost.

The AutoCARP arm recorded five `plugin_primary` and ten `bypassed_plugin` attempts. Seven accepted attempts bypassed the plugin. All 11 recorded MCP calls had zero reported error events and zero distinct failed calls. The arm totals describe assignment regardless of plugin use.

### Control provenance

The [source manifest](sources.json) pins the sanitized export. The completion record, all 30 receipt and event digests, and the independent review agree. The CSV lists failed checks separated by vertical bars. Private record digests use SHA-256.

| Record | SHA-256 |
|---|---|
| Frozen control plan | `ec17148e681efbc4beb6178b47f2e276175df1164c10be31cb18f8e6578dfcee` |
| Completion | `fb857701d620fd2b716e3d88e96f82ee19b7976c4838371b1a4f38bf4ac5e35f` |
| Final review | `7d8dc77652d03a593af31b38f4f44262edf4b971f8e62a54b661c433c68c9245` |
| Outcome cross-check | `ea86f6b208c8b61a74485bcd901e4e1e821450a278d65c4c481440dc7278f222` |

## Scored supervisor launch

**26 December 2026, 14:07 EST.** The manager reported launching the scored supervisor. Tier 2 and Tier 3 each have 120 planned attempts across six tasks, five models, two arms and two trials. Report each tier separately. This entry records launch only. No live scored outputs were inspected.

| Manager-supplied record | SHA-256 |
|---|---|
| Scored plan | `a4dd1231cc3c075ec33f7c183eef9a20faf6e01cfe8f799cce9d78e8537b31cb` |
| Scored release | `bfa1cd741c8a336bd05308c4ebaddbc4f6b76bae6a4418a0b3a6cbaace27055a` |

## Grading erratum

**27 December 2026 · Frozen evaluation at `62e3afc`.** The saved check details for all 20 Tier 2 equilibration workflow attempts record `ModuleNotFoundError` for `pypdf`. The [import at line 421](../../evaluation/unseen/verify.py#L421) occurs before the grader opens the report specification or PDF. The recorded failures provide no evidence about report quality or even file presence.

| Arm | Slots where the report check alone failed | At original inspection |
|---|---|---|
| AutoCARP | 010, 023, 082, 095 | Four unknown |
| Native Pi | 011, 059, 070, 094 | Four unknown |

The other 12 attempts also failed at least one separate check. Keep all original verdicts, including these eight failures, in the frozen tables. No passes were imputed. The independent diagnostic replay below leaves the original tables unchanged.

### Tier 3 discordant pairs

- **Nemotron voltage clamp, trial 2.** AutoCARP slot 232 failed while native slot 233 passed. [Line 271](../../evaluation/unseen/verify.py#L271) excluded permitted `_trace_header.txt` files. The grader found no eligible header for the first step and recorded raw-science, protocol-array and plot failures. See the separate replay for the content-based header check.
- **Mistral hERG block, trial 2.** Native slot 133 failed only reported measurements while AutoCARP slot 132 passed. The [prompt](../../evaluation/unseen/catalog.py#L193) requested peak membrane voltage without specifying the time window. The native answer used whole-trace peaks. The [grader](../../evaluation/unseen/verify.py#L262) used the final complete beat. The native raw-science check passed. Preserve both verdicts without choosing a new convention retrospectively.

### Raw science and completion

| Tier | Native raw check | AutoCARP raw check | Raw check passed among timeouts | Losing arm timed out among discordant pairs |
|---|---:|---:|---:|---:|
| 2 | 45/60 | 46/60 | 29/44 | 8/8 |
| 3 | 55/60 | 52/60 | 36/37 | 6/10 |

The frozen `independent_raw_science` check evaluates the raw protocol and recomputed measurements. Tier 2 includes ten supplied-data checks per arm, all passing, so these counts cannot be interpreted as successful new simulations. A raw check can pass even when the agent times out or misses a deliverable. Timeout fractions use both arms within each tier. Discordant pairs match model, task and trial with exactly one accepted arm. The remaining four Tier 3 discordances involved mismatches, including 133 and 232. See the [manager’s failure analysis](../stages/ca-20/failures/index.html).

## Diagnostic replay

**27 December 2026 · Secondary analysis of saved attempts.** The independent reviewer repeated selected checks for every equilibration workflow and voltage-clamp attempt, 20 per task. The 40 receipt identifiers and original check outcomes matched the frozen ledger. The table applies only the observed changes to the original 60 attempts per arm in each tier. No new attempts, imputation or changes to the primary exports.

| Tier | Arm | Frozen passes | Diagnostic passes | Newly passing slots |
|---|---|---:|---:|---|
| 2 | Native Pi | 20/60 | 22/60 | 011, 094 |
| 2 | AutoCARP | 22/60 | 26/60 | 010, 023, 082, 095 |
| 3 | Native Pi | 28/60 | 28/60 | None |
| 3 | AutoCARP | 28/60 | 29/60 | 232 |

- **Workflow reports.** With pypdf 6.14.2 available, six of the eight previously unresolved attempts met all machine checks. Native slots 059 and 070 still failed report inspection. Slot 118 passed the report check but retained other failures, so its verdict did not change.
- **Voltage clamp.** The reviewer selected a unique header by its Vm, t and Iion fields. Slot 232 then passed the raw-science, protocol-array and plot checks. No other voltage-clamp verdict changed.
- **Scope.** Slot 133 and its peak-window ambiguity were outside the replay. Human scientific and visual review remains pending. The original discordance, adoption and resource tables describe the frozen evaluation.

The private replay record references the original completion digest below. Python 3.12.11, NumPy 2.5.5 and Pillow 13.0.0 were recorded alongside pypdf.

| Private record | SHA-256 |
|---|---|
| Independent diagnostic replay | `01b2cd7f07a68a7606a1ad919ddfc4dc38d7add9413ddfbc8bcd3d7c393eda16` |
| Replay script | `258fab83e6eef958c55918a7e938137a4bac4137ff88ce5a9a5727bdfff39186` |

## Scored results

**Frozen automated verdicts.** Read the [grading erratum](#grading-erratum) before using these tables.

**27 December 2026.** Independent terminal review verified the ordered chain of 240 attempts under the [frozen plan and release](#scored-supervisor-launch). All nine release evidence records matched. The notebook export checked the completion digest, every receipt and event digest, and verdicts and resources against the reviewed ledger. No retries, regrading, tuning or selection. These are automated outcomes. Human scientific and visual review remains pending for every attempt.

Each tier has five models, six tasks, two trials and two arms. Pair within tier by model, task and trial. Retain assignment regardless of plugin use. Trials share tasks and models, so report repeated measures descriptively. Do not pool tiers or include diagnostics. The failed 3/4 gate stands. Public reference exposure is possible. Preserve the [beat-origin ambiguity](#interpretation-before-scoring) wherever tasks share that rule. Execution hosts differ from Tier 1.

### Tier 2 · In-scope tasks

[Attempts](tier2-attempts.csv) · [Pairs](tier2-pairs.csv) · [Resources by model](tier2-arms.csv)

| Model | Native | AutoCARP | Native only | AutoCARP only | Both | Neither |
|---|---:|---:|---:|---:|---:|---:|
| Mistral | 9/12 | 10/12 | 0 | 1 | 9 | 2 |
| Gemma | 0/12 | 0/12 | 0 | 0 | 0 | 12 |
| Glimmer | 8/12 | 8/12 | 2 | 2 | 6 | 2 |
| GPT-OSS | 1/12 | 2/12 | 0 | 1 | 1 | 10 |
| Nemotron | 2/12 | 2/12 | 1 | 1 | 1 | 9 |
| **Tier 2** | **20/60** | **22/60** | **3** | **5** | **17** | **35** |

The difference was +3.3 percentage points. AutoCARP-arm behavior labels included 33 `plugin_primary` (17 accepted), six `plugin_error_then_fallback` (none accepted) and 21 `bypassed_plugin` (five accepted). Skill reads occurred in 27 attempts. Among 319 MCP calls, 138 raw error events represented 46 distinct failed calls.

### Tier 3 · Out-of-catalog tasks

[Attempts](tier3-attempts.csv) · [Pairs](tier3-pairs.csv) · [Resources by model](tier3-arms.csv)

| Model | Native | AutoCARP | Native only | AutoCARP only | Both | Neither |
|---|---:|---:|---:|---:|---:|---:|
| Mistral | 11/12 | 12/12 | 0 | 1 | 11 | 0 |
| Gemma | 2/12 | 0/12 | 2 | 0 | 0 | 10 |
| Glimmer | 12/12 | 11/12 | 1 | 0 | 11 | 0 |
| GPT-OSS | 1/12 | 0/12 | 1 | 0 | 0 | 11 |
| Nemotron | 2/12 | 5/12 | 1 | 4 | 1 | 6 |
| **Tier 3** | **28/60** | **28/60** | **5** | **5** | **23** | **27** |

The arms tied despite ten discordant pairs. AutoCARP-arm labels included 19 `clean_fallback_pass` (all accepted), 18 `bypassed_plugin` (one accepted), 14 `plugin_only_failed` (eight accepted) and nine `fallback_failed` (none accepted). Skill reads occurred in 24 attempts. Among 79 MCP calls, six raw error events represented two distinct failed calls.

The [behavior classifier](../../evaluation/unseen/adoption.py) assigns `clean_fallback_pass` on acceptance with a detected direct openCARP call. Seven such cases lacked a plugin-use signal. Its `plugin_only_failed` branch can fire on recognized use without a detected direct call even when the grader accepted the attempt. Preserve these labels and use `passed` for verdicts. Behavior categories depend partly on outcomes and cannot establish causal effects.

### Resources and incomplete records

| Tier | Arm | Timeouts | Mismatches | Incomplete | Actor seconds | Tools | Messages | Requests | Usage coverage | Complete-case tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | Native | 23 | 15 | 2 | 28,967.24 | 1,867 | 1,604 | 1,610 | 43/60 | 28,306,844 |
| 2 | AutoCARP | 21 | 14 | 3 | 25,153.76 | 2,253 | 1,754 | 1,757 | 41/60 | 43,939,407 |
| 3 | Native | 19 | 13 | 0 | 17,389.14 | 1,604 | 1,358 | 1,358 | 41/60 | 13,687,304 |
| 3 | AutoCARP | 18 | 11 | 3 | 16,270.66 | 1,695 | 1,332 | 1,336 | 46/60 | 24,077,755 |

All timeouts reached their time limit. Reviewers matched 80 broken pipes to final requests at timeout. Slot 148 timed out during message updates without that signature. The eight incomplete attempts exited zero without recognized completion or a valid answer. Slots 022, 036 and 146 had provider or decoding errors, 083 reached the length limit, and 058, 064, 180 and 187 ended without final text.

### Reading the scored exports

- Global slot numbers link attempts to the private receipt chain. Preserve leading zeros. The task and trial identify a repeated problem within each model. Failed checks are separated by vertical bars. Budget and actor duration are in seconds. Time and tool totals include failures. Round after summing.
- `usage_complete` measures event coverage. The 69 incomplete attempts have blank token fields. Complete-case totals sum input, output, cache reads and cache writes. Reasoning is shown separately and excluded from that sum. Do not impute missing usage. An extra request beyond recorded model messages occurred despite complete coverage in six Tier 2 native, three Tier 2 AutoCARP and four Tier 3 AutoCARP attempts. Twelve of these 13 timed out. Total provider costs cannot be inferred.
- Count failed MCP calls by distinct `toolCallId` per case at erroneous `tool_execution_end` events. Keep raw event counts separate. The native Tier 2 slots 011, 094 and 107 triggered `recognized_plugin_use` solely through replay metadata filenames. They remain `native_only` with no recorded plugin CLI calls, MCP calls or skill reads. Reviewers found no evidence of plugin access.
- The [source manifest](sources.json) pins sanitized inputs. Private evidence digests below use SHA-256.

| Record | Digest |
|---|---|
| Completion | `c3c4a38b1bdfb9f17d199756c228098480114cf4cd00d8abb00fe9731426b57c` |
| Reviewed ledger | `396f36d57b99f61fb7204e0401d8c3743f721dcec32955f835aa7178dfd2ad73` |
| Independent terminal review | `5a8488517f679dcc6538c0fc101799d25ff51adabf13c2d29b738629b1f0d429` |

## Open reporting questions

| Before reporting | Evidence still needed |
|---|---|
| Reproducing individual Tier 1 cohorts | The [dedicated Nemotron plan](../stages/ca-19/tier1/pilot/spark-plan.json) supplies the plugin revision used in the arm export. Map each other source key to its own verified model, evaluator, task, budget and execution-order record. The comparison’s summary hashes alone do not establish those settings. |
| Explaining why Tier 1 acceptance changed | The pair export contains verdicts only. Obtain reviewed helper-use and failure categories by attempt before attributing changes to a mechanism. Arm totals cannot identify which pairs timed out. |
| Reporting new scientific outcomes | Record the frozen task and input hashes, simulator and carputils versions, resolved configurations, reference revision, tolerances and independent checks. Link the isolation, live Pi, smoke and control reviews before adding scored results. |

Append dated changes with a source revision and review status. Preserve prior versions and denominators when correcting a record. Link only shareable summaries here.
