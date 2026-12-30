# CA-35 · Prospective pace adoption diagnostic

**CA-35-public-v1** · Does clarifying the pace description change voluntary use on the two previously exposed [CA-32 tasks](ca32-pilot.md)? The primary comparison is revised versus current. Guided use is assisted and reported separately. This diagnostic cannot authorize expansion. The [CA-32 failure](ca32-results.md) stands.

## Frozen assignments

| Model and host | Tier 2 · pacing | Tier 3 · contrast |
|---|---|---|
| Glimmer 1.5 on Ana | 000 current → 001 revised → 002 guided | 003 revised → 004 guided → 005 current |
| GPT-OSS 120B on Mac | 006 guided → 007 revised → 008 current | 009 current → 010 guided → 011 revised |

Run one serial lane per host, one attempt per model, task and arm. Keep all twelve assignments, including nonuse, errors and interruptions. No retries or best-run selection. Each host requires explicit release. Inspect evidence only after its terminal handoff.

All three arms expose read, write, edit, bash and pace. Direct bench and Python remain available in each. There is no native-only arm. Current uses the CA-32 description. Revised names the output files and illustrates conductance scaling. Guided uses the revised wheel and adds exactly this text through Pi’s `--append-system-prompt` option.

> AutoCARP pace runs openCARP bench and returns raw files and beat measurements. Use it when its inputs and analysis fit the requested protocol. Direct bench and Python remain available.

Current and revised have no appended instruction. Keep the [common user prompt](ca32-pilot.md#design-fixed-before-release), profiles, isolation, simulator, reference traces, oracle and task files unchanged. Each attempt requires two simulations. Pi 1.9.0 allows 300 seconds and 120 tool calls, with the same stop after eight repeated calls without progress.

## Pins

Plan SHA-256 `72fa52363c198712baa2351b0ab85e9ae5ecca953acc02bb93d958e8bf7a6422`. Benchmark source `cf6ce24dfc66900db9d8a771354213abd808e70a`, tree `evaluation/ca32`. The [frozen CA-32 records](ca32-pilot.md#frozen-plan--ca-32-public-v1) identify task and grader hashes. Resolve each slot through `conditions[slot.arm]` for candidate, wheel, schema bytes, schema digest and appended prompt. The top-level wheel identifies the revised build only.

| Condition | Candidate | Wheel SHA-256 | Tool bytes | Tool SHA-256 |
|---|---|---|---:|---|
| current | `93320bd3297148fad6341bc59ed93948b2547ed2` | `436f0730d96bb24c97da2d4e34cd3e0f833ebe03997fce90029b75d659fae323` | 4569 | `456869c697dc5429c358bad008ac475523fd2030ed32ba1ccfb4f439118b49f8` |
| revised | `042b6a7594182963172d5f3bfe3ba1094b63df5a` | `e8d446b3436411792f1c64a9c276ed2f7b83844efd961fa38c4298994766148b` | 4520 | `661d5cf1341331d4dfed8a45f964170c5289df296fb1bfa7f730c296131e0aef` |
| guided | `042b6a7594182963172d5f3bfe3ba1094b63df5a` | `e8d446b3436411792f1c64a9c276ed2f7b83844efd961fa38c4298994766148b` | 4520 | `661d5cf1341331d4dfed8a45f964170c5289df296fb1bfa7f730c296131e0aef` |

## Adoption and attribution

Set `substantive_use=True` only when verified simulation output from pace contributes to a submitted answer. Establish a chain from a successful call to the assigned condition, execution receipt, matching raw files and downstream calculation or validation supporting the submission. Link retained outputs by hashes and event order. Flag mixed execution and overwritten files. A call, file inspection, unused output or correct direct-only solution cannot establish adoption. Record unresolved evidence explicitly and identify missing coverage.

For each slot record the first attempted simulation route, including failures, separately from the source of the final traces. Exclude help, discovery and version queries from simulation starts. Report linked calls, independent analysis and returned metric reuse separately. Identify values used directly or cross-checked, with event evidence retained privately. Calculating from helper-produced traces can demonstrate adoption without reusing returned metrics. Keep answer correctness, timely acceptance, integrity and adoption distinct. Preserve timeouts even when files are correct.

## Terminal tables

- Keep the 30 [CA-32 attempt columns](ca32-attempts.csv) in order in `ca35-attempts.csv`. Use three-digit slots, the assigned arm names, full precision seconds and blank incomplete totals. Preserve the [execution schema](ca32-execution.csv) in `ca35-execution.csv` with one row per required simulation. Record route, source, contribution, guidance and measurement evidence separately in `ca35-attribution.csv`.
- Publish only sealed host records. A partial report covers six attempts, twelve required runs and six attribution rows. Name the missing host without assigning outcomes. Preserve published rows when adding the second host. Reconcile the final 12 attempts, 24 runs and 12 attributions with the independent audits.
- Within each tier show both models’ matched triplets. Compare voluntary adoption in revised and current, retaining failures and nonuse in the denominators. Show both, revised only, current only and neither. Compare guided with revised separately as assisted use. Report acceptance and timeouts for every arm. Never pool guided and voluntary adoption.
- Show actor seconds, tool starts, distinct failed calls, helper errors, schema bytes, first input and output tokens and whole-attempt input and output totals with coverage. Include failures in actor time per acceptance, undefined at zero acceptances or incomplete timing. Show time and tool differences on joint passes and token differences only with complete paired usage. Give eligible counts and separate schema bytes from prompt tokens.

These are four exposed model–task combinations with one observation per condition. Host and model vary together. Order, prior exposure and the added instruction limit interpretation. No claims about new scientific performance, native-only advantage, statistical significance or generalization follow from this diagnostic.
