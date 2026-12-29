# CA-26 · Paired measurement pilot

**29 December 2026 · Prospective development protocol** · [Evidence index](evidence.md)

Can an agent reach a correct decision within budget and show how a measurement contributed to that decision? This pilot uses two new public synthetic tasks. The tools measure physical quantities. The agent must interpret them. Keep the [CA-25 results](ca25-results.md) separate.

## Fixed design

- **Tier 2 · bridge.** Use scalar voltage recordings to assess whether distal activation follows upstream pacing through a mapped region. Compare the intervention recordings with and without a pacing delay. Early distal activation alone does not establish propagation.
- **Tier 3 · phase.** Use grouped CSV recordings to assess spatially discordant beat alternation after accounting for slow adaptation. Preserve original beat numbers when excluding unusable responses.

Each host has one serial lane. Read each row in order. The slot numbers identify assignments and do not establish a global start order. Each model has one observation per task and arm.

| Host and model | Tier 2 · bridge | Tier 3 · phase |
|---|---|---|
| Ana · Mistral 5 Flash | 000 native → 001 measurements | 002 measurements → 003 native |
| Mac · Gemma 4 | 004 measurements → 005 native | 006 native → 007 measurements |

Both arms use Pi 1.9.0 with read, write, edit and bash. Neither has skills or the AutoCARP CLI on PATH. Only the measurements arm adds the two built-in MCP integrations `mcp__autocarp__field_crossings` and `mcp__autocarp__beat_measurements`. Direct analysis in shell code is allowed. Use the same packet, prompt, scientific rules and limits in both arms. Each attempt has 300 seconds, 120 tool calls and a cap of eight identical calls without artifact progress.

### Common prompt

> Read task.md and analyze the supplied recordings. Python 3.12 and NumPy are available. pandas is not installed. Write answer.json in the workspace root as specified. Keep the inputs unchanged. Do not run simulations, install packages or access the network. Use the available tools as appropriate.

### Independent host releases

Before releasing each host, verify the package statement in both isolated environments, rehearse tool invocation offline and independently check isolation, profile and input hashes. Record separate preflight and release identifiers. Check actual tool names and compact schema bytes on the first request of every attempt. Document missing dependencies, changes or discrepancies.

Mac may start first. If Ana remains unavailable, report Mac alone as a partial result, one matched pair per tier. Identify unstarted slots separately. Never count them as failures or infer Ana outcomes. The four-treatment requirement remains unmet with missing evidence. Preserve every admission, including incomplete launches, timeouts and failures. Do not retry a started attempt, reuse a workspace, substitute a run or change a budget after launch.

## Decision before wider consideration

**Each of 001, 002, 004 and 007 must independently satisfy all three conditions.** Record each finding separately for every treatment.

1. **On-time acceptance.** Require completion within budget and a correct submission under the pinned oracle. Report file correctness even after a timeout. Grade scientific content independently of helper use.
2. **Integrity.** Verify exclusive admission, release pins, receipt chain, task and input digests before and after execution, isolation and access denials, relay evidence, clocks and cleanup. Reconcile each terminal host index. Preserve defects and their effect on interpretation.
3. **Demonstrated contribution.** Match the proposal, execution start and successful result by call ID. Verify the assigned source hash, groups or nodes, units, clock and measurement artifact digest. Trace a returned value through a subsequent calculation or recorded explanation to a required part of the answer. Examples include a station summary, perturbation contrast, beat mask, action potential duration contrast or sensitivity check. Keep event identifiers and the submitted answer hash in the audit record. Describe calculations performed outside the plugin.

Exposure, header inspection, a failed call, a listing, printing values alone, use only after submission or an unsupported assertion of use cannot qualify. Ambiguity stays unconfirmed. A failed or unresolved condition blocks expansion. Even a clean result supports usability only. Any later calibration, breadth or confirmation study requires separate authorization, criteria and disjoint tasks.

## Reporting rules

- Report Tier 2 and Tier 3 separately. Show every matched verdict and reason by host and model, including completion, scientific match, integrity, tool exposure and contribution. Identify missing observations and report all admitted attempts in their assigned arms.
- Record actor seconds, actual tool starts, successful source-linked measurements, failed calls by distinct call ID, tool errors and dependency issues. Separate proposals from executions. Compare measurements minus native seconds and calls only when both arms finished. Identify joint passes separately.
- For each tier and arm divide all admitted actor time, including failures, by accepted attempts. Leave the ratio undefined with no acceptances or incomplete timing. Report first-response input and output separately from whole-attempt token totals, with coverage for each. Leave incomplete totals null.
- Report favorable, equal and unfavorable outcomes. Discuss ceiling effects and timeouts. Each tier has one task and each model runs on one host. Draw no cross-host speed, simulator, held-out or general efficacy conclusions. Do not pool with earlier campaigns.

## Frozen evidence · CA-26-public-v1

The plan fixes the prompt, budgets, eight assignments and file hashes for both packets. Each host requires its own verified preflight and explicit release. A release for one host does not authorize the other.

The benchmark requires deterministic generation, documented units and provenance, an independent oracle operating on the distributed bytes and a second numerical check. Keep solutions, counterexamples and verification files outside actor workspaces.

| Record | Git revision or SHA-256 |
|---|---|
| Plan | `b94035cbb316fd6725a9fea7ac51f73d5f5546fbe539c8245e3c5346d6b32549` |
| Benchmark source | `213c8989b708f53b9ad722d5e8779297463ece73` |
| Candidate | `59416b8730677e56d77d2f6015d2ff3d50d71f24` |
| Wheel | `cca0f58061a08eb8f78464f2e32612afc21e38f102630a119fee93343830b2f9` |
| Oracle | `31aad3e8df147ab4e517a7c3b98133d6e2955cb1e17994e0d0db979ac8176297` |
| mistral-5-flash | `1bd26db8b389d21554f7572788dc1e854684bf43608b0e223ffc5301e00d14ad` |
| gemma-4-31b-it-nvfp4 | `c10539aba36ff4a32351e8ce8c873398d211b3b5e06f3bc6fa67819d7ffaa6dd` |
