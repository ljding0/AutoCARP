# CA-30 · End-to-end openCARP bench pilot

**CA-30-public-v1 · Prospective development protocol · Freeze pending** · [Evidence index](evidence.md)

Can agents run the requested pacing simulations, retain verifiable traces and reach the correct scientific conclusion within 300 seconds? Compare native Pi with the lightweight pacing interface. **Both arms must execute the real openCARP bench simulator and pass the independent raw-output checks.** A plausible answer alone cannot qualify.

## Matched design

| Model and host | Tier 2 · `pacing` | Tier 3 · `contrast` |
|---|---|---|
| Muse Glimmer 1.5 on Ana | 000 native → 001 measurements | 002 measurements → 003 native |
| GPT-OSS 120B on Mac | 004 measurements → 005 native | 006 native → 007 measurements |

Run one serial lane per host, with one trial per model, task and arm. The eight assignments form four matched pairs. The label `measurements` identifies the pacing treatment for continuity with the earlier exports. Keep the task files, prompt, profile, host, available bench installation, scientific requirements and limits matched within each pair. Retain the [CA-29 protocol](ca29-pilot.md) limits of 300 seconds, 120 tool calls and eight identical calls without artifact progress.

| Model profile | SHA-256 |
|---|---|
| `glimmer-local/glimmer-1.5-30b` | `a74e29f063df13e3897c478ce059eca4b04affe9b44f398c976668ff351c9cf5` |
| `gptoss-local/gpt-oss-120b-mxfp4` | `bf645302b53ec0e1e8dc73a9a47f55813a957e1cbe2a3b64bf05ba5d687af144` |

### Common prompt

Send the following text in both arms without a trailing newline.

> Read task.md. Run the requested simulations with the available openCARP bench installation and analyze the resulting traces. Python 3.12 and NumPy are available. Write answer.json in the workspace root and retain the required raw outputs. Keep the supplied files unchanged. Do not install packages or access the network. Use the available tools as appropriate.

### Freeze and admission

Before release, bind the final task definitions, required simulations, raw file specifications, reference calculations, tolerances, tool configuration, candidate, wheel, grader and input hashes to the plan. Record bench and simulator revisions, effective configuration and each host’s preflight and release evidence. Confirm the stated environment and actual first-request tools. The task IDs and exact execution checks remain subject to the frozen contract.

Keep all admitted attempts in their assigned arms. Retain failures, interruptions, bypasses, incomplete launches and timeouts. Do not retry started attempts, replace results, reuse workspaces or adjust budgets after observing outcomes. Label any unstarted slots separately. Report only sealed evidence for each host.

## Independent review and expansion decision

1. **Execution and raw outputs in both arms.** For every required simulation, link evidence of the actual bench process to the assigned attempt, requested settings and retained raw files. Independently check the files against the frozen protocol, including the recorded signals, time base and units. Recompute the required quantities from the traces and compare them with the submission. Record missing, invalid or unverified evidence explicitly. Tool exposure, a proposed command or a successful process exit alone cannot establish a valid run.
2. **Acceptance and integrity.** Require on-time completion, a correct answer and verified execution and outputs. Report scientific correctness separately even when the attempt times out. Verify release identity, input preservation, exclusive admission, isolation, clocks, receipt chain and cleanup. Preserve the automated verdict alongside the independent findings.
3. **Treatment contribution.** Follow the call ID from proposal through execution and successful output. Trace the helper’s contribution to a required simulation, calculation, substantive validation or recorded explanation supporting the answer. Distinguish direct work from helper work. Inspection, failed calls, printing alone or use only after submission are insufficient. A native attempt has no adoption requirement.

**Slots 001, 002, 004 and 007 must each pass acceptance, integrity and substantive contribution review.** A failed or unresolved condition blocks expansion. Native failures cannot offset treatment failures. Four qualifications would support consideration of a wider study only. Any expansion requires independent authorization.

## Reporting contract

Keep the [CA-29 attempt schema](ca29-attempts.csv) unchanged for `ca30-attempts.csv`. Use all 30 columns in order, three-digit slots, unrounded actor seconds, Boolean flags and blank incomplete token totals. Use `comparator` for native and `qualified`, `blocked` or `unresolved` for treatments. Preserve the `mcp-evidence.json` counts for starts, linked calls and helper errors. A linked call does not by itself demonstrate contribution.

Maintain a **separate execution record** keyed by slot and required simulation. Include the execution evidence identifier, configuration and raw-output digests, process outcome, independent trace checks, answer agreement and reasons for discrepancies. Keep execution counts separate from MCP calls. Retain private logs locally and publish only sanitized evidence.

Report each tier separately. Show every pair, reason for its verdict, completion, execution, raw-output validity, scientific match, integrity and attribution. Count tool starts and distinct failed call IDs. Report schema bytes and first-response input and output separately from whole-attempt usage and coverage. Compare treatment minus native time and calls only on joint completions. Identify joint passes separately. Divide all admitted actor seconds per tier and arm, including failures, by acceptances. Leave this ratio undefined for zero acceptances or incomplete timing.

## Interpretation

The common clock covers setup, simulation, analysis and submission. A timeout can reflect any of these steps. Joint-completion timing omits interrupted pairs, while time per acceptance depends on both cost and success. Neither estimates simulator speed in isolation. Each tier has one task, one observation per model and arm, and a different host for each model. Keep CA-30 separate from [CA-29](ca29-results.md), which remains blocked and tested analysis of supplied recordings. Do not pool attempts or infer a model effect, general efficacy, calibration or held-out performance.
