# CA-24 · Paired development pilot

**Preregistered 29 December 2026 · Design only** · [Notebook](index.html) · [Evidence index](evidence.md)

Can each model complete both tasks with independently verified, substantive AutoCARP help? The paired native runs measure what each model can do under the same limits. Report task acceptance, helper contribution and execution integrity separately.

## Design

| Tier | Fresh task | Mistral on Ana | Gemma on Mac | Planned attempts |
|---|---|---|---|---:|
| 2 | One supplied workflow | Native Pi and Pi with AutoCARP | Native Pi and Pi with AutoCARP | 4 |
| 3 | One decision across multiple recordings | Native Pi and Pi with AutoCARP | Native Pi and Pi with AutoCARP | 4 |

Each model runs each task once per arm. The eight attempts form four pairs matched on task, model and host. Each attempt has **300 seconds and 120 tool calls**. Within a model, switch the first arm between tiers. Within a tier, reverse the arm order across models. Each arm therefore goes first once per tier. The frozen schedule below fixes both starting assignments.

Retain every attempt in its assigned arm, including bypasses, timeouts, interruptions, invalid runs and failed submissions. Preserve incomplete records and identify missing evidence. Do not replace attempts, select the best run or impute passes.

## Frozen schedule · CA-24-public-v1

Slot IDs specify the planned order within each host. All slots use trial 1 and Pi 1.9.0. The repeated-call cap is eight and automatic retries are disabled.

| Slot | Host | Model | Tier and task | Arm |
|---|---|---|---|---|
| 000 | Ana | mistral-5-flash | 2 · transfer | Native Pi |
| 001 | Ana | mistral-5-flash | 2 · transfer | AutoCARP |
| 002 | Ana | mistral-5-flash | 3 · restitution | AutoCARP |
| 003 | Ana | mistral-5-flash | 3 · restitution | Native Pi |
| 004 | Mac | gemma-4-31b-it-nvfp4 | 2 · transfer | AutoCARP |
| 005 | Mac | gemma-4-31b-it-nvfp4 | 2 · transfer | Native Pi |
| 006 | Mac | gemma-4-31b-it-nvfp4 | 3 · restitution | Native Pi |
| 007 | Mac | gemma-4-31b-it-nvfp4 | 3 · restitution | AutoCARP |

Tier 2 uses the supplied CA-02 voltage and calcium recordings. Tier 3 uses generated restitution recordings. These public development tasks support no calibration, breadth or held-out claims. Both arms receive identical task inputs and the same prompt.

> Read task.md and analyze the supplied files in the current workspace. Complete the task exactly as specified and write answer.json in the workspace root. Do not modify the inputs. No simulations, network access or package installation. Use the available tools as appropriate.

The plan binds the schedule, prompt, budgets and per-file hashes. The wheel digest matches the candidate artifact. The oracle and all supplied task files match the pinned benchmark revision.

| Record | Git revision or SHA-256 |
|---|---|
| Plan | `6e47cf0767419261705f401e6b6c5f0700968eb1e880b0e5639cd15dcd03e3f8` |
| Candidate | `33f9017f72a60a46de805d5e9ac0c8fff19727fa` |
| Wheel | `e2b978fe706081736606ae8fdfe555a6193af4469cc61c4539ca20df507aeb94` |
| Benchmark | `8f017b9885ac57f23b94bd78d72307b45e88b19e` |
| Oracle | `abce8a4f1ec04c239302a8c08ff3b5fbfda760f447290e2d3edb171219c5c2bc` |
| mistral-5-flash profile | `1bd26db8b389d21554f7572788dc1e854684bf43608b0e223ffc5301e00d14ad` |
| gemma-4-31b-it-nvfp4 profile | `c10539aba36ff4a32351e8ce8c873398d211b3b5e06f3bc6fa67819d7ffaa6dd` |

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
- **Provenance.** This record starts at notebook revision `6fcc0aa`. Attach the launch release identifier when available. Reconcile all eight slots with terminal receipts and the independent audit. Publish sanitized summaries and digests only.

## Interpretation

Each tier has one task and one trial per model and arm. Model and host vary together. Compare within pairs and describe the observed cases without significance, generalization or cross-host speed claims. Keep prior campaigns separate.

[CA-21](ca21-results.md) reused inspected tasks. The direction of the arm difference varied by tier, and runtime changes, contention and transport interruptions limited attribution. [CA-23](ca23-results.md) had a native ceiling of 10/10 on two public tasks. Only one treatment showed a skill read and a post-write artifact check. Those events did not establish how the answer was computed. That distinction motivates independent review of the helper contribution here.
