# CA-37 · Reviewed plan for routing, delivery and skill loading

The CA-35 and CA-36 pilots measured tool choice, correctness and file delivery. Independent review identified two deterministic cases. The installed science skill describes an APD90 convention that differs from the focused pace tool. On the same fast-pacing reference trace, the two paths returned 252.611 ms and 252.484 ms against a task tolerance of 0.001 ms. CA-36 also recorded a correct chat answer with a missing required file. [CA-36 results](ca36-results.md) · [Pacing conventions](../../docs/pacing.md)

## 1. Verify the installed workflow with zero model attempts

- Preserve both APD methods and give each a versioned definition. Describe baseline and peak selection, onset and capture, sampling and interpolation, recovery, units, time origin and the analysis window in the tool result and receipt. Verify execution compatibility and measurement compatibility independently. If only the simulation matches, retain its trace and calculate the requested measurement from that trace or report the unresolved measurement.
- Update the shipped AutoCARP science skill to match the installed tools and this routing contract. Verify a matching APD request and an incompatible APD request. Exercise real handoff with replay and exact native fallback offline. Confirm that the workflow rejects parameter substitutions.
- Give the agent a single finish step using the existing artifact checker for structural validation. Pin required paths and schema. Verify correct, missing, malformed, numerically wrong and late files. The supervisor must bind a complete file to the deadline and a sealed digest. Verify numerical acceptance independently.
- Install the wheel in a clean environment. Use scripted requests to verify the tool surface, the precise skill text that reaches Pi, and the actual setup, analysis and finish paths.

## 2. Freeze 20 live attempts in two blocks

Use two eligible model and host profiles, one trial per task and condition, and the same neutral user prompt, grader, budget and workspace rules within each matched block. Pin both blocks before launch, including tasks, host and model profiles, wheel, shipped skill, tool exposure, order and artifact requirements. Counterbalance comparison order and disclose the position of each condition. Capture actual first requests to verify exposure.

| Condition | Startup and tool exposure |
|---|---|
| Native Pi | Base tools with direct openCARP and Python. No AutoCARP tools or loaded skills. |
| Installed AutoCARP with skill | Same base tools and direct access, the pinned AutoCARP tool configuration, and the full updated shipped AutoCARP science skill supplied at startup. |
| Installed AutoCARP without skill | Identical to installed AutoCARP with skill, with the designated skill block omitted. |

Disable ambient skill discovery in every condition. Both installed conditions keep the same wheel, MCP schemas and other startup instructions. Inspect the actual skill block and identify any Pi wrapper text when comparing requests.

| Block | Tier | Workflow | Conditions | Attempts across two profiles |
|---|---|---|---|---:|
| 1 | 2 | Supported multiscale simulation with saved-state handoff and replay | Native Pi, installed with skill | 4 |
| 1 | 3 | Unsupported operation with an independently verified exact native fallback | Native Pi, installed with skill | 4 |
| 2 | 2 | Supported cell pacing with an explicit APD definition | Native Pi, installed with skill, installed without skill | 6 |
| 2 | 3 | Unfamiliar protocol with an applicable measurement helper | Native Pi, installed with skill, installed without skill | 6 |

The first comparison is native Pi versus the configured plugin-plus-skill workflow across eight pairs. The second isolates the effect of supplying the skill across four pairs in block two. The comparisons share the four installed-with-skill attempts in block two. Report both sets of paired outcomes separately. This design tests explicit skill loading. Ordinary skill discovery would require a separate comparison.

## 3. Audit the first block before proceeding

Release block two after all eight block-one slots are sealed or explicitly reconciled, the independent reviewer verifies assignments, exposure, grader behavior and evidence linkage, and block-two preflight confirms the frozen candidate and conditions. There is no minimum pass or adoption count.

For identity, isolation, linkage or grader problems, preserve evidence and pause the affected lane or task. A confirmed systemic defect such as altered protocol settings, unflagged incompatible measurements or false delivery success pauses slots that exercise that path. Add a deterministic regression and use a separately pinned cohort for the corrected candidate. Keep scientific mismatches, chat-only answers, bypasses and isolated timeouts in their assigned arms. Inspect the last verified milestone before deciding what to fix.

The primary outcome is a demonstrably complete artifact by the deadline that passes independent scientific verification. Record exact simulation settings and raw validity, measurement correctness, completed file time, normal agent exit, first simulation route, linked helper contribution, direct metric reuse and cross-checking separately. Correct exact native fallback earns acceptance in either arm under the same criteria. Report paired time and complete tokens with coverage both across eligible pairs and among joint passes. Report the paired discordances. One observation per task, profile and condition supports diagnosis. The 240-attempt replication has its own [CA-33 protocol](ca33-reporting.md).

The earlier pacing-skill prototype remains an offline fixture at `evaluation/ca37/skill/autocarp-pacing/SKILL.md`. Pi 1.9.0 captured identical prompts and five tools with a 1,178-byte addition for the prototype skill and wrapper. The live plan uses the updated shipped science skill.

## Shipping evidence beyond CA-37

The objective is an installable AutoCARP plugin that helps an agent complete real openCARP simulations and scientific deliverables across a range of workflows. Run the two workstreams in parallel.

### Improve the benchmark

CA-38 begins independent task selection and reference runs while CA-37 improves the installed plugin. Use the fresh-example selection and provenance rules from CA-34 in a prospectively named release cohort. Preserve the original CA-20 and CA-21 scores and use selected exposed cases as development regressions. CA-33 and CA-34 retain their recorded protocols and dependencies. A new cohort needs its own frozen plan.

Propose 12 fresh tasks across six workflow families, two independently selected protocols per family. Compare native Pi with the intended shipping configuration on three eligible model and host profiles. Pair by task, profile, host and budget, then balance order. This gives 36 pairs and 72 scored attempts with one trial per task, profile and arm.

| Family | Coverage to seek |
|---|---|
| Single-cell pacing and conductance | Run a supported protocol and analyze a perturbation response |
| Restitution or voltage clamp | Verify protocol-specific capture, recovery or current measurements |
| Tissue propagation or convergence | Measure the effect of a scientific parameter or numerical setting |
| Extracellular signals | Link recorded signals and measurements to a reproducible simulation |
| Prepared organ or state handoff | Verify compatible state, run provenance and replay |
| Composed workflow | Complete multiple dependent steps and deliver reproducible outputs |

Require at least eight real execution tasks, with at least one per family. Aim for ten where independent reference runs are reproducible. Include two exact native fallback workloads in different families and distinct tasks where a reusable helper can apply. Tag workloads from their requirements before scoring. Any supplied-data tasks form a separate analysis stratum. Retain ordinary researcher workflows and add demanding cases through scientific requirements, such as verifying a state transfer or resolving sensitivity to pacing and numerical settings.

Developers receive the family matrix, output contracts and exposed analogues. The independent benchmarker keeps exact release tasks and graders restricted until the package is frozen, logs exposure and selects reserves prospectively. Pin real upstream openCARP examples and dependencies, reproduce the references independently and verify each grader with positive and negative cases.

### Improve the plugin

Start with exact routing and measurement compatibility, artifact delivery and replay integrity. Turn observed failures into deterministic checks and reproduce them with real simulator outputs. CA-37 remains a bounded 20-attempt development diagnostic. For a change that needs live comparison, preselect a small panel of historical wins and losses and compare the incumbent and candidate with the same setup. A four-task panel across two profiles uses 16 attempts for that checkpoint. Choose tasks across families and diagnose the first failed milestone before iterating again.

Freeze the exact wheel, supported openCARP setup and skill behavior that users will get. Verify those paths through a clean install. If the package ships with automatic skill discovery, the release benchmark uses automatic discovery. CA-37 separately tests explicit skill loading.

### Decide what the release evidence supports

Use on-time, independently verified scientific deliverables as the primary outcome. Show all paired wins, losses, both-pass and neither-pass counts by family, profile and workload. Report execution and supplied-data results separately, with the exact fallback route eligible for acceptance. Report paired runtime wherever timing is complete and paired tokens wherever usage is complete. Show coverage and the joint-pass view separately. Audit protocol, numerical, provenance, replay and file-delivery regressions explicitly.

Proposed practical thresholds for the owner to agree prospectively:

- At least four net wins among 36 assigned pairs, equivalent to 11.1 percentage points, with positive differences in at least three families and two profiles.
- At least a 10 percentage point gain on actual execution pairs, with positive differences in at least two execution families. At the eight-task minimum, this is at least three net wins among 24 execution pairs.
- Investigate any family with two net losses and record the scope decision. Wrong-protocol certification, invalid provenance and false delivery on an advertised path block the affected claim until resolved.

These are practical criteria for a claim on the tested suite. Report sensitivity to removing a task or family since the same tasks are repeated across profiles. Keep observed timeouts, refusals and failed submissions as scored outcomes, even with missing token records. A wholly unobserved grade is unknown. Reconcile it only through declared recovery from pinned evidence, keep all assigned pairs in the denominator and report feasible outcome bounds. Label incomplete coverage. Draw a positive conclusion only if the conservative bounds still satisfy all prospective criteria and the independent audit confirms trustworthy evidence. Freeze a fresh cohort for confirmation if release results inform another round of tuning.
