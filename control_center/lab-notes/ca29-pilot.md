# CA-29 · Independent paired tutorial pilot

**CA-29-public-v1 · Prospective protocol · Frozen plan** · [Evidence index](evidence.md)

Can each agent answer a new openCARP tutorial question within budget and demonstrate how a measurement contributed to the answer? CA-29 is a standalone public development check. [CA-28 remains blocked](ca28-results.md) because slot 004 timed out. No CA-29 outcome replaces an earlier observation or changes that decision.

## Examples and scope

Use two new packets of actual openCARP tutorial outputs, one per tier. Preserve each tutorial’s scientific question. Exclude synthetic replacements and previously tested packets. Fix the examples, scoring rules and model assignments before observing attempts. Do not adapt the task or choose a baseline based on performance.

- **Tier 2 · Mapping.** The default `02_EP_tissue/06_lats` run supplies transmembrane and extracellular voltage fields for 2,601 nodes. Compare threshold crossings across four zones using the specified 80% coverage rule for reporting medians.
- **Tier 3 · Population.** The `01_EP_single_cell/12_parallel_single_cell` tutorial’s `run()` entry point supplies DrouhardRoberge traces for a deterministic 3 × 3 grid of GNa and Gsi scalings. Describe onset and APD90 across the grid. The 100 mV amplitude cutoff is an operational filter and does not establish physiological capture.

The benchmark uses openCARP v20.0, bench 1.1 and carputils 0.0.0. The pinned `evaluation/ca29/provenance.json` records upstream scripts, resolved commands and raw output hashes. The plan binds all six packet files. Keep reference answers outside the assigned workspace.

Both models and examples change from CA-28. Report CA-29 separately without cross-pilot pooling or attribution of differences to model choice. The results cannot establish calibration, held-out performance or a general treatment effect.

## Fixed comparison

Within each pair give both arms identical tutorial files, prompt, scientific criteria, model profile, host and limits. The prompt must allow direct analysis without requiring a plugin call. Use fresh native Pi runs for the baseline. Keep the baseline and measurement configuration fixed throughout.

| Model and host | Tier 2 · `mapping` | Tier 3 · `population` |
|---|---|---|
| Muse Glimmer 1.5 on Ana | 000 native → 001 measurements | 002 measurements → 003 native |
| GPT-OSS 120B on Mac | 004 measurements → 005 native | 006 native → 007 measurements |

One serial lane per host gives four matched pairs and eight planned attempts. Each model has one trial per arm per task. Keep the CA-28 limits of 300 seconds, 120 tool calls and eight identical calls without artifact progress. Both arms use Pi 1.9.0 with read, write, edit and bash. Only the measurements arm adds `field_crossings` and `beat_measurements` through MCP. Neither arm has AutoCARP skills or the CLI on PATH.

The frozen CA-29 model profiles match the published CA-23 plan.

| Frozen profile | SHA-256 |
|---|---|
| `glimmer-local/glimmer-1.5-30b` | `a74e29f063df13e3897c478ce059eca4b04affe9b44f398c976668ff351c9cf5` |
| `gptoss-local/gpt-oss-120b-mxfp4` | `bf645302b53ec0e1e8dc73a9a47f55813a957e1cbe2a3b64bf05ba5d687af144` |

Confirm the GPT-OSS 120B listing before Mac release. If unavailable, report the unstarted slots separately and leave the four-treatment requirement unmet. No substitution is planned.

| Frozen record | Git revision or SHA-256 |
|---|---|
| Plan | `a0cc55aa7530029361844c4459bd607b1357d9333eff6e884a47b4940cdcfa63` |
| Benchmark source | `1a7be19e1970f7952d4497c952092d46433be498` |
| Oracle | `6f764bbb7f555516d3878c7757267a8a391963b152593e3b39857dce53ec765f` |
| Provenance manifest | `14563bad99954e2bffc240cbacd13ea7ebbd096f6056483d8d70d362f416578d` |
| openCARP | `ffce19513ca90235192fff261160f53167921877` |
| carputils Python tree | `028f941105b99dc5610941993c2e9193f80599a28dc739fbfe4b90b521268156` |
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

Use the [CA-28 attempt schema](ca28-attempts.csv) unchanged for `ca29-attempts.csv`. Retain the 30 columns in order, including `linked_calls` immediately after `mcp_calls`. Use the new plan’s task labels. Keep three-digit slots, full-precision seconds and blank incomplete token totals. Include sealed rows only. Record native decisions as `comparator` and treatment decisions as `qualified`, `blocked` or `unresolved`.

- Report each tier separately. Show every pair, acceptance and reasons, completion, artifact correctness, integrity, tool exposure, linked calls and substantive contribution. Include favorable, equal and unfavorable outcomes.
- Count tool starts and distinct failed call IDs. Report helper errors, dependencies, schema bytes and first-response input and output. Show whole-attempt usage and coverage separately. Never impute missing tokens.
- Compare measurements minus native actor seconds and tool calls only on joint completions. Identify joint passes separately. Within each tier and arm divide all admitted actor time, including failures, by acceptances. Leave the ratio undefined with incomplete timing or zero acceptances.
- Discuss ceiling effects, timeouts and missing observations. Each tier contains one example and each model runs on a different host. Avoid cross-host speed claims, generalization and pooling with prior studies.
