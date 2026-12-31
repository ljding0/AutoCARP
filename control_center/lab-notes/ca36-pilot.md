# CA-36 · Prospective pacing guidance pilot

Four matched pairs on two previously exposed CA-32 tasks compare the revised pace description alone with the same description plus a short startup instruction. The outcomes are first simulation route, downstream contribution of verified outputs, reuse of returned measurements and scientific acceptance. This development pilot has no expansion decision. The earlier gate and adoption findings remain in their original reports. [CA-32 results](ca32-results.md) · [CA-35 results](ca35-results.md)

## Frozen design

| Model and host | Tier 2 · pacing | Tier 3 · contrast |
|---|---|---|
| Glimmer 1.5 on Ana | 000 revised → 001 guided | 002 guided → 003 revised |
| GPT-OSS 120B on Mac | 004 guided → 005 revised | 006 revised → 007 guided |

Run one serial lane per host and one attempt per arm, model and task. Each attempt requires two genuine bench simulations. Each host needs an explicit release. Retain every assigned attempt, including failures and interruptions, with zero retries. Inspect records after the terminal handoff.

Both arms expose read, write, edit, bash and pace. Direct bench and Python are available in every workspace. Use the pinned model profiles, isolated workspaces, task packets and common user prompt from CA-32. Pi 1.9.0 allows 300 seconds and 120 tool calls, with the existing limit of eight repeated calls without progress.

Send the common user prompt exactly as pinned, without a trailing newline.

> Read task.md. Run the requested simulations with the available openCARP bench installation and analyze the resulting traces. Python 3.12 and NumPy are available. Write answer.json in the workspace root and retain the required raw outputs. Keep the supplied files unchanged. Do not install packages or access the network. Use the available tools as appropriate.

The revised arm has an empty append field. The guided arm uses Pi’s `--append-system-prompt` with exactly this text.

> For supported pacing, use pace and reuse its beat measurements when they match the task. Otherwise use bench and Python.

## Provenance

| Record | Pin |
|---|---|
| Campaign | CA-36-public-v1 |
| Plan SHA-256 | `5475254d0df2a5b3e0d91b7e7ac201ad95d8d2356f2b7ea42eeb85031d5dfb99` |
| Benchmark source | `cf6ce24dfc66900db9d8a771354213abd808e70a` |
| Benchmark tree | `evaluation/ca32` |
| Candidate for both arms | `042b6a7594182963172d5f3bfe3ba1094b63df5a` |
| Wheel SHA-256 | `e8d446b3436411792f1c64a9c276ed2f7b83844efd961fa38c4298994766148b` |
| Tool schema bytes | 4,520 |
| Tool schema SHA-256 | `661d5cf1341331d4dfed8a45f964170c5289df296fb1bfa7f730c296131e0aef` |
| Oracle SHA-256 | `a6cd1442292272912de25917b6c26f93d5c349374e10d14b4ce558c743903965` |

Resolve the candidate, wheel, tool schema and startup addendum from the assigned arm in the frozen plan. The benchmark source records task hashes, all twelve reference files, numerical tolerances and exact simulation commands. Confirm host preflight, runner identity, prompt and tool exposure from the release and sealed records. [CA-32 source pins and model profiles](ca32-pilot.md)

## Outcome definitions

- **First simulation route.** Record the first identifiable request to run a simulation, including a rejected call. Classify the route as pace, direct bench, other, none or unresolved. Discovery commands and malformed requests without a recognizable simulation command carry no route information.
- **Verified contribution.** Link successful pace calls to their required condition, simulator process, retained file hashes and downstream use in a saved answer. Record direct, helper and mixed outputs at the simulation level. An accepted answer can come from direct bench. A scientifically incorrect or timed-out answer can still contain verified helper contributions. Preserve each outcome separately.
- **Metric reuse.** Trace returned numerical values into the answer, a calculation or a substantive cross-check before submission. Record direct reuse, cross-check or reuse not demonstrated. Analysis of the helper’s raw traces establishes a distinct form of contribution. Keep receipt and event evidence private.
- **Acceptance.** Apply the frozen CA-32 oracle and require timely completion under the sealed supervisor outcome. Report verified execution, saved answer correctness and acceptance independently. Preserve the count of correct files present at timeout.

## Terminal reporting

Use the existing schemas for `ca36-attempts.csv`, `ca36-execution.csv` and `ca36-attribution.csv`. Include eight attempts, sixteen required simulations and eight attributions across both sealed hosts. A host-only report contains only its four attempts, eight required simulations and four attributions. Keep three-digit slots, full precision actor times and blank incomplete usage fields. [CA-35 attempts](ca35-attempts.csv) · [Execution](ca35-execution.csv) · [Attribution](ca35-attribution.csv)

Show each of the four pairs by tier and model. For first route, contribution, metric reuse and acceptance, report outcomes side by side and summarize discordance by tier. Guided use is assisted. Revised use is voluntary. Include direct-use successes, tool errors, timeouts and unresolved records in the assigned denominators.

Report actor seconds, tool starts, linked calls, distinct failed calls, first input and output tokens and complete whole-attempt input plus output. Give usage coverage for every comparison. Show guided minus revised actor time and tools for all pairs with both records, with a separate joint-pass view. Compute token differences only when both totals are complete and identify joint passes within those pairs. Seconds per acceptance use all actor time in the cell and are undefined with incomplete timing or zero acceptances.

Each tier has one task and one trial per arm for each model. Model and host vary together. Prior exposure and run order limit interpretation. Treat the differences as descriptive and keep CA-35 results outside the CA-36 denominators.
