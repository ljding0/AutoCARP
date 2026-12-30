# CA-28 · Paired openCARP tutorial pilot

**Prospective development protocol · Task and release details pending** · [Evidence index](evidence.md) · [Notebook](index.html)

Can an agent answer a tutorial’s scientific question within budget and show where an AutoCARP measurement contributed to its answer? This fresh public development test carries forward the [CA-26 comparison rules](ca26-pilot.md) and uses the [CA-27 measurement revision](ca27-regions.md). It provides no calibration or held-out evidence.

## Tutorial selection and provenance

Use one distinct public openCARP tutorial example per tier. Give the agent actual outputs from the tutorial runs and ask the questions motivated by those examples. Exclude synthetic records and previously evaluated packets. Preserve the original scientific question, including cases where native Pi may already succeed. Do not tune inputs, thresholds, wording or task selection to induce failures or favor helper use.

Before launch, record the tutorial name and pinned upstream revision, simulator and carputils versions, resolved parameters, run provenance and file hashes for each example. Document any export or unit conversion and its correspondence to the original output. Freeze the inputs, question, reference calculation, tolerances and independent checks before observing attempts. Keep reference answers outside the agent workspace.

## Fixed comparison

Within each pair give both arms identical tutorial files, prompt, scientific criteria, model profile, host and limits. The prompt must allow direct analysis without requiring a plugin call. Use fresh native Pi runs for the baseline. Keep the baseline and measurement configuration fixed throughout.

| Model and host | Tier 2 order | Tier 3 order |
|---|---|---|
| Mistral 5 Flash on Ana | 000 native → 001 measurements | 002 measurements → 003 native |
| Gemma 4 on Mac | 004 measurements → 005 native | 006 native → 007 measurements |

One serial lane per host gives four matched pairs and eight planned attempts. Each model has one trial per arm per task. Keep the CA-26 limits of 300 seconds, 120 tool calls and eight identical calls without artifact progress. Both arms use Pi 1.9.0 with read, write, edit and bash. Only the measurements arm adds `field_crossings` and `beat_measurements` through MCP. Neither arm has AutoCARP skills or the CLI on PATH.

| Fixed measurement configuration | Identifier |
|---|---|
| CA-27 candidate | `c510f5d8d7b06b2514fe0945786c5ee51b7dab23` |
| Wheel SHA-256 | `db4e35f4b9543030bd40c118c84faa5ffa93f87fe2d3bc816cd9dd5ee1ae150a` |

Require separate preflight and release evidence for each host. Check the actual first request for the intended tools. Retain every admitted attempt in its assigned arm, including interrupted launches, timeouts and bypasses. Do not retry, replace, adaptively select or reuse workspaces. Label unstarted slots separately. Report partial coverage only for the hosts with sealed evidence.

## Independent decision before expansion

**Each of 001, 002, 004 and 007 must satisfy all three requirements.** An independent reviewer records each finding and its evidence per treatment.

1. **Acceptance.** The agent finishes on time and submits a scientifically correct answer under the frozen rules. Check the saved artifact separately, even on timeout. Grade scientific content independently of tool use.
2. **Integrity.** Verify the released configuration, exclusive start, receipt chain, input hashes before and after execution, workspace isolation, access restrictions, clocks, permitted actions and cleanup. Reconcile the terminal host index.
3. **Demonstrated contribution.** Match the proposal, execution and successful result by call ID. Verify the assigned source bytes, selected records or nodes, time base, units and returned artifact hash. Trace the value into a subsequent calculation, substantive validation or recorded explanation bearing on the submitted decision. Preserve the supporting event identifiers and answer digest. Identify what the agent computed independently.

Exposure, file inspection, failed calls, printing a result alone or use only after submission cannot establish contribution. Mark ambiguous evidence unresolved. Any failed or unresolved requirement blocks expansion, regardless of native performance. Four qualifications support consideration of usability only. A wider study requires separate authorization.

## Terminal reporting

Use the [CA-26 attempt schema](ca26-attempts.csv) unchanged for `ca28-attempts.csv`. Retain the 30 columns in order, including `linked_calls` immediately after `mcp_calls`. Use the new plan’s task labels. Keep three-digit slots, full-precision seconds and blank incomplete token totals. Include sealed rows only. Record native decisions as `comparator` and treatment decisions as `qualified`, `blocked` or `unresolved`.

- Report each tier separately. Show every pair, acceptance and reasons, completion, artifact correctness, integrity, tool exposure, linked calls and substantive contribution. Include favorable, equal and unfavorable outcomes.
- Count tool starts and distinct failed call IDs. Report helper errors, dependencies, schema bytes and first-response input and output. Show whole-attempt usage and coverage separately. Never impute missing tokens.
- Compare measurements minus native actor seconds and tool calls only on joint completions. Identify joint passes separately. Within each tier and arm divide all admitted actor time, including failures, by acceptances. Leave the ratio undefined with incomplete timing or zero acceptances.
- Discuss ceiling effects, timeouts and missing observations. Each tier contains one example and each model runs on a different host. Avoid cross-host speed claims, generalization and pooling with prior studies. The CA-27 offline regression check contributes no pilot attempts.
