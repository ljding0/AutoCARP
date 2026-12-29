# CA-24 · Paired development pilot

**Preregistered 29 December 2026 · Design only** · [Notebook](index.html) · [Evidence index](evidence.md)

Can each model complete both tasks with independently verified, substantive AutoCARP help? The paired native runs measure what each model can do under the same limits. Report task acceptance, helper contribution and execution integrity separately.

## Design

| Tier | Fresh task | Mistral on Ana | Gemma on Mac | Planned attempts |
|---|---|---|---|---:|
| 2 | One supplied workflow | Native Pi and Pi with AutoCARP | Native Pi and Pi with AutoCARP | 4 |
| 3 | One decision across multiple recordings | Native Pi and Pi with AutoCARP | Native Pi and Pi with AutoCARP | 4 |

Each model runs each task once per arm. The eight attempts form four pairs matched on task, model and host. Each attempt has **300 seconds and 120 tool calls**. Within a model, switch the first arm between tiers. Within a tier, reverse the arm order across models. Each arm therefore goes first once per tier. Record the exact starting assignment from the frozen schedule before execution.

Retain every attempt in its assigned arm, including bypasses, timeouts, interruptions, invalid runs and failed submissions. Preserve incomplete records and identify missing evidence. Do not replace attempts, select the best run or impute passes.

## Decision before expansion

**All four AutoCARP attempts must qualify individually.** For each treatment attempt, the independent reviewer must establish all three conditions.

| Condition | Evidence to record |
|---|---|
| Task passed | The submitted result satisfies the frozen task checks. Keep the automated verdict and independent review visible separately. |
| Substantive helper use | Identify the operation, its successful output and the specific calculation, workflow product or decision that used it. Trace the contribution through the recorded events to the submission. |
| Valid integrity | Verify the assigned inputs and configuration, workspace isolation, permitted actions, limits and evidence completeness against the release. Flag any discrepancy. |

A skill read, tool discovery, failed invocation or post-write existence check alone cannot establish substantive use. If an answer passes without that evidence, retain its pass and mark the helper condition unmet. Record uncertainty explicitly. Any failed or unverified condition blocks expansion. A native failure cannot compensate for a treatment failure. Meeting the gate permits consideration of expansion and does not establish superiority.

## Terminal reporting

- **Separate tiers.** For each tier show both model pairs, acceptance out of two per arm, and counts for both passed, native only, AutoCARP only, neither and unresolved. Show the three gate checks for each treatment. The four-attempt gate is the only cross-tier decision.
- **Attribution.** Identify which work the agent performed directly and which outputs came from helpers. Report observed use, substantive use and bypasses separately. Inspect discordant pairs for calculation, submission, timeout, transport or verification issues. Keep the original verdict alongside any diagnostic review.
- **Resources.** Give per-attempt elapsed seconds, tool calls, helper calls and errors, timeouts, input and output tokens, and usage completeness. Count unique failed calls by attempt and call ID. Report coverage by tier and arm. Leave missing values unknown. Sum all attempt seconds per arm within each tier and divide by passes only with complete timing and at least one pass. Show paired time and tool differences for joint successes using AutoCARP minus native.
- **Provenance.** This record starts at notebook revision `6fcc0aa`. Attach the frozen schedule, release, candidate, model profile, task, input and grader identifiers when available. Reconcile all eight slots with terminal receipts and the independent audit. Publish sanitized summaries and digests only.

## Interpretation

Each tier has one task and one trial per model and arm. Model and host vary together. Compare within pairs and describe the observed cases without significance, generalization or cross-host speed claims. Keep prior campaigns separate.

[CA-21](ca21-results.md) reused inspected tasks. The direction of the arm difference varied by tier, and runtime changes, contention and transport interruptions limited attribution. [CA-23](ca23-results.md) had a native ceiling of 10/10 on two public tasks. Only one treatment showed a skill read and a post-write artifact check. Those events did not establish how the answer was computed. That distinction motivates independent review of the helper contribution here.
