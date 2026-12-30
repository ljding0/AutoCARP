# CA-32 · Prospective development pilot

**Decision before expansion.** Can the revised AutoCARP workflow contribute to each assigned task while the agent produces a correct answer and verifiable simulation outputs within budget? [CA-31](ca31-results.md) remains blocked. This pilot has its own gate. No observations carry forward.

## Design fixed before release

| Model and host | Tier 2 · pacing | Tier 3 · contrast |
|---|---|---|
| Muse Glimmer 1.5 on Ana | 000 native → 001 measurements | 002 measurements → 003 native |
| GPT-OSS 120B on Mac | 004 measurements → 005 native | 006 native → 007 measurements |

Use the [CA-31 model profiles](ca31-pilot.md#matched-design), one serial lane per host, one trial per cell and two required bench simulations per attempt. Keep each pair matched on model, host, task, prompt, base tools, simulator, isolation and limits. The measurements arm offers the revised plugin. Native has direct bench access. Allow 300 seconds and 120 tool calls per attempt, with the same stop after eight identical calls without artifact progress. Preserve interrupted attempts, failures and nonuse in their assigned arms. No retries or selection.

Send this exact [common prompt](ca31-pilot.md#common-prompt) without a trailing newline.

> Read task.md. Run the requested simulations with the available openCARP bench installation and analyze the resulting traces. Python 3.12 and NumPy are available. Write answer.json in the workspace root and retain the required raw outputs. Keep the supplied files unchanged. Do not install packages or access the network. Use the available tools as appropriate.

## Candidate and scope

| Build record | Value |
|---|---|
| Plugin revision | `93320bd3297148fad6341bc59ed93948b2547ed2` |
| Distribution | `autocarp-0.1.0-py3-none-any.whl` |
| Wheel SHA-256 | `436f0730d96bb24c97da2d4e34cd3e0f833ebe03997fce90029b75d659fae323` |
| Build epoch | `1798648083` |

Both treatment tasks use `autocarp-mcp --paced-analysis` with a single optional `pace` tool. The candidate supports DrouhardRoberge, Courtemanche, tenTusscherPanfilov and OHara with model-specific conductance scaling. Direct native bench remains available for unsupported protocols. Record direct fallback separately from helper contribution.

Only two ionic models enter the matched pilot. Each train starts from scratch and spans four beats. These short runs assess adaptation without establishing steady state.

| Tier | Ionic model | Required trains |
|---|---|---|
| 2 · pacing | tenTusscherPanfilov | Slow and fast cycle lengths of 1,000 and 400 ms, lasting 4,020 and 1,620 ms respectively |
| 3 · contrast | OHara | Baseline and perturbed trains at a 1,000 ms cycle length for 4,020 ms each. The perturbation scales GKr by 0.5 and GNaL by 2.0. |

**Offline evidence.** The manager reported independent reference checks of 12 raw files and 16 beats. Separate offline tests covered intent-based tool selection, restitution and voltage-clamp curve analysis, and validation of CSV, JSON and PNG exports. These checks contribute no agent attempts or adoption evidence. Fixed tool selection in the pilot cannot evaluate intent routing.

## Frozen plan · CA-32-public-v1

| Record | Pin |
|---|---|
| Plan SHA-256 | `937cad4eca3792acbf74d10431b7b456d1f55292e7ae40b71876044bd751744a` |
| Benchmark source | `cf6ce24dfc66900db9d8a771354213abd808e70a` |
| Grader SHA-256 | `a6cd1442292272912de25917b6c26f93d5c349374e10d14b4ce558c743903965` |
| pacing task SHA-256 | `1d66fd223d3db843c569782879567213400c7cc5639ddea703488ca41490d8cd` |
| contrast task SHA-256 | `335d0d31ac110a3d29c5efdedb3cf4f2c6d21b4e6f5a5d110dc843b470ca66c3` |

Pi 1.9.0 uses the profiles above with automatic retries disabled. The pinned source records reference files, tolerances and commands in `evaluation/ca32`. Pacing adapts `01_EP_single_cell/02B_APD_restitution` and contrast adapts `01_EP_single_cell/01_basic_bench` from openCARP v20.0 (`ffce19513ca90235192fff261160f53167921877`). Reference provenance reports bench 1.1 and carputils 0.0.0 with a pinned Python tree.

Require separate preflight and manager release for each host. Reconcile executable hashes and actual tool exposure with each release. Inspect only after terminal handoff. If Mac alone completes, report only sealed slots 004–007 with one GPT-OSS pair per tier. Keep 000–003 pending without imputation or extrapolation. Append Ana records after independent closure, preserving Mac rows. Partial coverage cannot clear the gate.

## Acceptance and contribution

1. For both arms verify completion within the limit, the submitted answer and both required simulations. Independently reconcile commands, resolved settings, binary identity, process status and retained headers, time and voltage hashes against the references. Check byte order, units, sample count, grid and voltage tolerance. Follow moved outputs through recorded commands and hashes. Document duplicates and missing runs. Record raw and answer correctness even on timeouts.
2. Separate simulation contribution from measurement reuse. A linked helper run supplying the required trace for the analysis can qualify even if the agent recomputes metrics independently. For measurement use identify the returned values and their downstream calculation, substantive validation or recorded explanation supporting the answer. Mere exposure, a call, inspection alone or a redundant check after submission cannot qualify. Preserve event order and private call and output evidence.
3. Independently verify assignment, inputs, isolation, seals and linkage. Keep scientific acceptance independent of attribution. Mark native as comparator. Mark treatment qualified only with acceptance, integrity and demonstrated substantive contribution. A failed requirement blocks the attempt. Unsettled evidence remains unresolved.

**All four of 001, 002, 004 and 007 must qualify.** Any blocked, unresolved or missing treatment prevents progression to CA-33. Native failures cannot compensate. Even a passing gate requires separate manager release.

## Terminal reporting contract

Keep the exact headers and order of the CA-31 [attempts](ca31-attempts.csv), [execution](ca31-execution.csv) and [attribution](ca31-attribution.csv) exports. Publish ca32-attempts.csv (30 columns, eight assignments), ca32-execution.csv (16 required trains) and ca32-attribution.csv (four treatments) with ca32-results.md. Use sealed records only. Identify missing coverage explicitly. Preserve three-digit slots, Boolean flags, full precision seconds and blank incomplete token totals.

Report each tier and model separately. Show paired acceptances, discordances, timeouts, correct files at timeout, execution and adoption. Compare measurements minus native actor seconds, tools and complete input plus output tokens on joint passes with coverage. Also give all-attempt actor time per acceptance including failures, undefined for incomplete timing or zero passes. Report tool starts, distinct failed calls, linked calls, helper errors, schema bytes, first-request exposure and first input and output separately from whole-attempt usage. Separate cache fields if available. Never infer cost from partial records.

One observation per arm, model and task cannot establish general effects. Model and host vary together. Joint passes select successful attempts. The time budget covers simulation, analysis and submission. Keep this development test separate from historical pilots and later benchmarks.
