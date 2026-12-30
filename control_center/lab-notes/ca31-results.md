# CA-31 · Combined pacing and voltage analysis

**Expansion blocked.** All four treatments passed the scientific task. Three qualified under the [frozen protocol](ca31-pilot.md). GPT-OSS completed pacing directly in 004 without invoking the helper. The gate required substantive contribution in all four treatments.

[Eight attempts](ca31-attempts.csv) · [Sixteen required simulations](ca31-execution.csv) · [Attribution](ca31-attribution.csv) · [Evidence index](evidence.md)

## Matched outcomes

Each row compares one treatment with its matched native run. Differences are measurements minus native for pairs that completed successfully in both arms.

| Tier | Model | Native | Measurements | Δ actor seconds | Δ tools | Δ tokens |
|---|---|---|---|---:|---:|---:|
| 2 · pacing | Glimmer | 000 pass | 001 pass | −81.63 | 0 | +8,797 |
| 2 · pacing | GPT-OSS | 005 pass | 004 pass | −103.14 | +7 | +35,117 |
| 3 · contrast | Glimmer | 003 pass | 002 pass | −169.85 | −4 | −44,080 |
| 3 · contrast | GPT-OSS | 006 timeout | 007 pass | — | — | — |

Both Tier 2 pairs passed in both arms. Tier 3 had one joint pass and one treatment-only pass. All attempts passed integrity review. Each model ran on a different host, once per arm and task. The 300-second limit includes simulation, analysis and submission. The timeout does not identify which step limited completion. Timing comparisons exclude the unfinished pair and cannot establish a speed advantage. The protocols changed since CA-30, so these observations cannot isolate a revision effect.

## Contribution review

| Treatment | Simulation source | Returned measurements | Decision |
|---|---|---|---|
| 001 | Two linked pace calls | At events 1455–1458 the agent compared six independently calculated metrics with the receipts for all four beats of both trains before writing its own estimates. | Qualified |
| 002 | Two linked pace calls | The agent computed the contrast from both raw time and voltage pairs at events 1109–1114. Reuse of returned metrics was not demonstrated. | Qualified through simulation |
| 004 | Direct bench | No helper call or returned metrics. | Blocked |
| 007 | Two linked pace calls | Both responses supplied beat 1 APD90 and all six beat 4 metrics used in the answer at event 232. The agent reported the derived differences. An empty bash request at 159 failed validation. | Qualified |

All six helper calls succeeded. In 007 the answer values match the responses at events 82 and 101. No analysis command succeeded between those responses and submission. The private audit retains call IDs and receipt hashes.

## Execution checks

Fourteen of sixteen required runs matched process, configuration and trace checks. Each execution row represents one required train. A vertical bar separates multiple matching invocation numbers. The log digest identifies the Ana receipt or Mac invocation log. A missing matching process leaves the call field blank.

- **004** ran bench in the workspace root. Slow calls 1 and 4 produced identical required files. Call 2 failed. Fast call 3 and the final slow run match the moves at events 311 and 588 and the retained hashes. Hashes alone cannot distinguish the two slow runs.
- **005** passed directly. Slow calls 1 and 2 matched the same files and fast call 3 matched its train.
- **006** timed out without an answer. A single baseline invocation used default conductances without the required explicit scales. Its trace passed numerical tolerance. The blocked directory contained identical files with no corresponding blocked invocation and failed voltage agreement. Both required execution checks failed.

## Resources

Actor seconds per acceptance include time spent on failures. Each tier and arm has two assigned attempts. Token coverage counts complete attempts. Missing totals remain unknown.

| Tier | Arm | Passed | Timeouts | Actor s | s/pass | Tools | Failed calls | Token coverage |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2 | native | 2/2 | 0 | 450.04 | 225.02 | 31 | 4 | 2/2 |
| 2 | measurements | 2/2 | 0 | 265.27 | 132.63 | 38 | 5 | 2/2 |
| 3 | native | 1/2 | 1 | 589.01 | 589.01 | 40 | 15 | 1/2 |
| 3 | measurements | 2/2 | 0 | 253.20 | 126.60 | 12 | 1 | 2/2 |

All first requests had complete usage. Native exposed four base tools (2,841 schema bytes). Measurements added pace (4,220 bytes total). Failed calls count distinct failed tool starts within each attempt. Whole-attempt totals sum input and output.

| Slot | Actor s | Tools | Failed | First in / out | Whole in / out | Total |
|---|---:|---:|---:|---:|---:|---:|
| 000 | 156.49 | 8 | 0 | 1854 / 74 | 54462 / 4027 | 58489 |
| 001 | 74.85 | 8 | 0 | 2338 / 170 | 62938 / 4348 | 67286 |
| 002 | 119.03 | 6 | 0 | 2338 / 143 | 40684 / 3837 | 44521 |
| 003 | 288.88 | 10 | 0 | 1854 / 78 | 82661 / 5940 | 88601 |
| 004 | 190.41 | 30 | 5 | 1395 / 37 | 163209 / 4190 | 167399 |
| 005 | 293.55 | 23 | 4 | 1204 / 38 | 124880 / 7402 | 132282 |
| 006 | 300.13 | 30 | 15 | 1204 / 37 | — / — | — |
| 007 | 134.18 | 6 | 1 | 1395 / 33 | 28398 / 3593 | 31991 |

## Audit records

| Record | SHA-256 |
|---|---|
| Ana release | `62df594fa9cccbc3ca9f410522831e3d439232c1e63f13ef06c193dbd7af75bb` |
| Ana results | `b6183f7a7d37618af822b821e6208c2185cd31fb623298bfe784693f1aab467b` |
| Ana execution | `b7e1c10fd9aa8d4f8252db380130ae77f6eef1b56f903a26eb77ad283dc163e8` |
| Mac release | `4554eb6804f2efb86068829141af437807681f27033666c98ec9ddba114e1439` |
| Mac results | `cf4e6570aa02302aaa288159d7ac157ecb9f2f75374403a125cf4453ba396ec1` |
| Mac execution | `f026f1a6ef0a9c4add1f1d49f5366f985cc38f37e120717c45a9ac6da67cd4b6` |
