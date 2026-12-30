# CA-28 · Paired openCARP tutorial pilot

**Prospective development protocol · CA-28-public-v1 · Frozen plan** · [Evidence index](evidence.md) · [Notebook](index.html)

Can an agent answer a tutorial’s scientific question within budget and show where an AutoCARP measurement contributed to its answer? This fresh public development test carries forward the [CA-26 comparison rules](ca26-pilot.md) and uses the [CA-27 measurement revision](ca27-regions.md). It provides no calibration or held-out evidence.

## Tutorial selection and provenance

Both examples use actual outputs from openCARP tutorials pinned to upstream v20.0. The examples were selected before the paired agent attempts. Successful tutorial execution establishes availability of the recordings only.

- **Tier 2 · `gradient`.** Use `02_EP_tissue/05C_Regions_vs_Gradients` with `run.py --slabsize 10000 --resolution 500 --ID rg_500`. Compare region-wise and gradient-wise repolarization using the supplied voltage fields and node coordinates. Exclude the directly stimulated strip (x ≤ 2,500 µm). Measure −75 mV crossings from sampled frames and report the time above that threshold. This duration is distinct from APD90.
- **Tier 3 · `stretch`.** Use `01_EP_single_cell/06_EM_coupling` and its published experiments `exp02` through `exp09`. Compare active tension and electrical behavior at fiber stretches 0.85, 1.00 and 1.15 for `stress_niederer11` and `stress_land17`. The CSV contains the second beat sampled at 1 ms after 50 seconds of prepacing at a 500 ms cycle length.

Exclude synthetic records and previously evaluated packets. Preserve the original scientific question, including cases where native Pi may already succeed. Do not tune inputs, thresholds, wording or task selection to induce failures or favor helper use.

The frozen benchmark records the upstream script hashes, resolved commands and input provenance in `evaluation/ca28/provenance.json`. It uses openCARP v20.0, bench 1.1 and carputils 0.0.0, identified below by its Python tree digest. The plan pins all six packet files. Give each participant only the files for the assigned task. Keep reference answers and the oracle outside the workspace.

## Fixed comparison

Within each pair give both arms identical tutorial files, prompt, scientific criteria, model profile, host and limits. The prompt must allow direct analysis without requiring a plugin call. Use fresh native Pi runs for the baseline. Keep the baseline and measurement configuration fixed throughout.

| Model and host | Tier 2 · gradient | Tier 3 · stretch |
|---|---|---|
| Mistral 5 Flash on Ana | 000 native → 001 measurements | 002 measurements → 003 native |
| Gemma 4 on Mac | 004 measurements → 005 native | 006 native → 007 measurements |

One serial lane per host gives four matched pairs and eight planned attempts. Each model has one trial per arm per task. Keep the CA-26 limits of 300 seconds, 120 tool calls and eight identical calls without artifact progress. Both arms use Pi 1.9.0 with read, write, edit and bash. Only the measurements arm adds `field_crossings` and `beat_measurements` through MCP. Neither arm has AutoCARP skills or the CLI on PATH.

| Frozen record | Git revision or SHA-256 |
|---|---|
| Plan | `dce10d7345851332a8e62f8ed87c3079cedc93d494e1845f72f3a1308c3be0ab` |
| Benchmark source | `59a24c2efcb998acc2d4ccc3e9a5ac77d8820fac` |
| Oracle | `ea5c5f6f68f481cad3ebcf2d9a7d8cf7b58d54d1e6d3a5a8e8256270d4e9a3c6` |
| Provenance manifest | `e2dbbb229cd250204d1db6f226331025d2c51f1704bae34d9c33b0cafedeb869` |
| openCARP | `ffce19513ca90235192fff261160f53167921877` |
| carputils Python tree | `028f941105b99dc5610941993c2e9193f80599a28dc739fbfe4b90b521268156` |
| mistral-5-flash profile | `1bd26db8b389d21554f7572788dc1e854684bf43608b0e223ffc5301e00d14ad` |
| gemma-4-31b-it-nvfp4 profile | `c10539aba36ff4a32351e8ce8c873398d211b3b5e06f3bc6fa67819d7ffaa6dd` |
| CA-27 candidate | `c510f5d8d7b06b2514fe0945786c5ee51b7dab23` |
| Wheel SHA-256 | `db4e35f4b9543030bd40c118c84faa5ffa93f87fe2d3bc816cd9dd5ee1ae150a` |

### Common prompt

> Read task.md and analyze the supplied recordings. Python 3.12 and NumPy are available. pandas is not installed. Write answer.json in the workspace root as specified. Keep the inputs unchanged. Do not run simulations, install packages or access the network. Use the available tools as appropriate.

### Host releases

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
