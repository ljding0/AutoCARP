# CA-21 · Development replication

**28 December 2026 · Automated verdicts verified. Human scientific and visual review pending.** [Notebook tables](index.html#ca21) · [Preregistration](evidence.md#ca-21-development-replication) · [Scheduling amendment](evidence.md#ca-21-scheduling-amendment)

The revised plugin arm passed six more attempts on the inspected in-scope tasks and three fewer on the out-of-catalog tasks. The differences varied by model. Each tier contains six tasks repeated twice by five models in each arm. The 60 pairs share tasks and models. These descriptive results do not establish statistical significance, equivalence or generalization to new tasks.

| Tier | Verified records and downloads |
|---|---|
| 2 · In scope | [Attempts](ca21-tier2-attempts.csv) · [Trial pairs](ca21-tier2-pairs.csv) · [Tasks](ca21-tier2-tasks.csv) · [Arm resources and CA-20 changes](ca21-tier2-arms.csv) · [Paired summaries](ca21-tier2-summary.csv) |
| 3 · Outside the catalog | [Attempts](ca21-tier3-attempts.csv) · [Trial pairs](ca21-tier3-pairs.csv) · [Tasks](ca21-tier3-tasks.csv) · [Arm resources and CA-20 changes](ca21-tier3-arms.csv) · [Paired summaries](ca21-tier3-summary.csv) |

## Paired outcomes

Match by tier, model, task and trial. A win means only AutoCARP passed. A loss means only native Pi passed. All differences use AutoCARP minus native. Keep attempts in their assigned arm even when a tool was bypassed.

| Tier | Model | Native | AutoCARP | Wins | Losses | Both | Neither | Difference (pp) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2 | Mistral | 11/12 | 12/12 | 1 | 0 | 11 | 0 | +8.3 |
| 2 | Glimmer | 4/12 | 9/12 | 5 | 0 | 4 | 3 | +41.7 |
| 2 | GPT-OSS | 0/12 | 0/12 | 0 | 0 | 0 | 12 | 0.0 |
| 2 | Gemma | 2/12 | 4/12 | 3 | 1 | 1 | 7 | +16.7 |
| 2 | Nemotron | 2/12 | 0/12 | 0 | 2 | 0 | 10 | −16.7 |
| **2** | **All models** | **19/60** | **25/60** | **9** | **3** | **16** | **32** | **+10.0** |
| 3 | Mistral | 10/12 | 10/12 | 0 | 0 | 10 | 2 | 0.0 |
| 3 | Glimmer | 9/12 | 9/12 | 3 | 3 | 6 | 0 | 0.0 |
| 3 | GPT-OSS | 4/12 | 2/12 | 0 | 2 | 2 | 8 | −16.7 |
| 3 | Gemma | 1/12 | 0/12 | 0 | 1 | 0 | 11 | −8.3 |
| 3 | Nemotron | 2/12 | 2/12 | 0 | 0 | 2 | 10 | 0.0 |
| **3** | **All models** | **26/60** | **23/60** | **3** | **6** | **20** | **31** | **−5.0** |

In Tier 2, native timeouts accompanied five of nine wins and plugin-arm timeouts accompanied all three losses. In Tier 3, no wins involved a native timeout, while five of six losses involved a plugin-arm timeout. These counts describe the recorded failures without assigning causes.

### Native ceiling on the two repeated trials

Each cell gives native → AutoCARP passes out of two. A native count of two leaves zero possible additional passes on that task. A count of one leaves one possible gain. The task exports retain this headroom for every model. The pair exports identify the two trial outcomes, both slot IDs and each discordant direction.

| Tier | Task | Mistral | Glimmer |
|---|---|---:|---:|
| 2 | Equilibration workflow | 2 → 2 | 0 → 2 |
| 2 | Niederer convergence | 2 → 2 | 1 → 2 |
| 2 | Organ initialization | 1 → 2 | 2 → 2 |
| 2 | Rate adaptation | 2 → 2 | 0 → 1 |
| 2 | Restitution slope | 2 → 2 | 1 → 2 |
| 2 | Supplied two-probe recording | 2 → 2 | 0 → 0 |
| 3 | Repolarization dispersion | 2 → 2 | 1 → 2 |
| 3 | Conductive heterogeneity | 2 → 2 | 2 → 2 |
| 3 | Atrial restitution | 2 → 2 | 0 → 2 |
| 3 | Extracellular electrogram | 2 → 2 | 2 → 2 |
| 3 | hERG block | 0 → 0 | 2 → 1 |
| 3 | Voltage clamp | 2 → 2 | 2 → 0 |

Native Mistral reached the observed ceiling on 5/6 tasks in each tier. Native Glimmer reached it on 1/6 in Tier 2 and 4/6 in Tier 3. They shared no ceiling task in Tier 2 and three in Tier 3. Neither reached 12/12 in either tier. Glimmer’s Tier 3 tie hides losses in voltage clamp and hERG block offset by gains in atrial restitution and dispersion. No model–task pair switched the exclusive winner between trials.

## Failures and resource use

Each row covers 60 attempts. All actor durations and tool counts were available. Actor seconds per pass divides time spent on **all** attempts, including failures, by accepted attempts. It is undefined for a model with zero passes. Sum durations before rounding. These totals overlap in wall time.

| Tier | Arm | Timeouts | Mismatch | Incomplete | Raw check passed | Raw passed among timeouts | Actor seconds | Seconds/pass | Tools | Tools/attempt |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | Native | 27 (45.0%) | 13 | 1 | 44 | 18/27 | 29,463.82 | 1,550.73 | 1,873 | 31.22 |
| 2 | AutoCARP | 26 (43.3%) | 8 | 1 | 45 | 18/26 | 25,086.77 | 1,003.47 | 2,050 | 34.17 |
| 3 | Native | 20 (33.3%) | 13 | 1 | 57 | 19/20 | 17,180.03 | 660.77 | 1,462 | 24.37 |
| 3 | AutoCARP | 27 (45.0%) | 10 | 0 | 50 | 21/27 | 19,523.39 | 848.84 | 1,655 | 27.58 |

The independent raw check can pass without a complete submission. Tier 2 also includes a supplied recording. A raw pass alone cannot demonstrate a new simulation or a correct report.

### Pairs where both arms passed

All eligible pairs had both measurements. Differences use unrounded paired values. Direction counts give lower / tied / higher use with AutoCARP. Each [Tier 2](ca21-tier2-summary.csv) and [Tier 3](ca21-tier3-summary.csv) model summary includes both means, paired differences, directions and coverage. Blank statistics indicate no joint passes.

| Tier | Eligible pairs | Metric | Native mean | AutoCARP mean | Mean difference | Median difference | Lower / tied / higher |
|---|---:|---|---:|---:|---:|---:|---:|
| 2 | 16/60 | Actor seconds | 272.732 | 272.426 | −0.306 | +7.268 | 6 / 0 / 10 |
| 2 | 16/60 | Tools | 31.875 | 40.438 | +8.562 | +8 | 2 / 2 / 12 |
| 3 | 20/60 | Actor seconds | 171.168 | 210.075 | +38.907 | +16.745 | 5 / 0 / 15 |
| 3 | 20/60 | Tools | 23.45 | 26.70 | +3.25 | +2.5 | 3 / 2 / 15 |

Tier 2 had lower total time per acceptance with AutoCARP, yet ten of 16 joint successes took longer. Conditioning on two successful outcomes changes the mix of tasks. These comparisons cannot establish a general speedup.

### Coverage and adoption

| Tier | Arm | Started messages | Requests | Complete usage | Extra requests with complete coverage | Complete-case tokens |
|---|---|---:|---:|---:|---:|---:|
| 2 | Native | 1,593 | 1,599 | 39/60 | 6 | 25,299,242 |
| 2 | AutoCARP | 1,589 | 1,591 | 36/60 | 2 | 30,154,122 |
| 3 | Native | 1,243 | 1,244 | 41/60 | 1 | 12,605,205 |
| 3 | AutoCARP | 1,360 | 1,362 | 35/60 | 2 | 18,112,279 |

Coverage refers to event messages. Missing token fields stay blank. Complete-case totals include input, output and cache reads and writes. Reasoning tokens are not added again. The subsets differ, and event records can omit requests. Do not infer overall provider costs.

- **Tier 2.** The AutoCARP arm recorded 40 primary uses (25 accepted), one error followed by fallback and 19 bypasses (none accepted in either latter category). There were 357 MCP tool ends, 111 raw error events and 37 flagged tool ends. Native slots 011, 022, 083 and 094 had replay metadata filenames that triggered the recognition heuristic despite zero recorded skill, CLI or MCP use. They remain native.
- **Tier 3.** The AutoCARP arm recorded 16 clean fallback passes, 13 failed fallbacks, 21 bypasses (two accepted) and ten cases labeled `plugin_only_failed` (five accepted). Six clean fallback passes lacked a plugin-use signal. There were 101 MCP tool ends, 36 raw error events and 12 flagged tool ends.

Neither tier recorded an explicit false `ok` response in the parsed MCP outputs. Tool-end flags and response content are separate measures. Count completed calls in order, allowing a call ID to recur only after its earlier call ends. The [classifier](../../evaluation/unseen/adoption.py) uses outcome information in its categories. Use the frozen verdict for acceptance. Adoption cannot establish causation.

## Interruptions and prespecified sensitivity

The two queues sealed 99, then two, then 139 attempts across three supervisor sessions without retries. Tier 2 finished before Tier 3 began. Approximate wall times from the first start record to the last sealed receipt, including interruptions, were 9 h 43 min 17 s for Tier 2 and 6 h 06 min 22 s for Tier 3. These are filesystem timestamp estimates. Downtime was not separately measured. The audit matched 95 broken pipes to final timeout requests.

The Nemotron inference host rebooted at 08:57 and 09:15 EST with different kernels. The team restored the same pinned container and tunnel after each reboot. The unchanged release resumed at 99 and 101 sealed receipts, with 18 consecutive one-minute readiness checks before the second resumption. Both transport-affected attempts were incomplete. Primary counts retain slots 114 and 115, trial 2 of organ initialization.

| Tier 2 analysis | Native | AutoCARP | Difference | Both | Neither | Native only | AutoCARP only |
|---|---:|---:|---:|---:|---:|---:|---:|
| Primary | 19/60 | 25/60 | +10.00 pp | 16 | 32 | 3 | 9 |
| Exclude only the transport pair | 19/59 | 25/59 | +10.17 pp | 16 | 31 | 3 | 9 |

The direction is unchanged. Nemotron goes from 2/12 versus 0/12 to 2/11 versus 0/11. The sensitivity rows in the [arm export](ca21-tier2-arms.csv) give revised time, tools and coverage. All joint successes remain eligible. In Tier 3, GPT-OSS slot 151 recorded a message header error and 150 timed out. Both remain included. No other exclusions were applied.

## Corrected CA-20 comparison

Match the same tier, model, task, trial and arm. The baseline uses [corrected CA-20 verdicts](../stages/ca-20/failures/attempts.csv), including the [seven replay changes](evidence.md#diagnostic-replay). Gains and losses here compare campaigns within one arm. They differ from wins and losses between arms.

| Tier | Arm | Corrected CA-20 | CA-21 | Newly passed | Newly failed |
|---|---|---:|---:|---:|---:|
| 2 | Native | 22/60 | 19/60 | 4 | 7 |
| 2 | AutoCARP | 26/60 | 25/60 | 4 | 5 |
| 3 | Native | 28/60 | 26/60 | 5 | 7 |
| 3 | AutoCARP | 29/60 | 23/60 | 3 | 9 |

The Tier 2 arm difference widened from +6.7 to +10.0 percentage points while both arms passed fewer attempts. The Tier 3 difference moved from +1.7 to −5.0 points. Model-level changes are in the arm exports. Task exposure, runtime and grader repairs, two-queue contention and interruptions limit attribution to the plugin revision. Human review should examine discordant artifacts, especially report failures 083 and 094, and the previously identified [measurement ambiguities](evidence.md#grading-erratum).

## Audit trail

The 27 December design preceded launch. The detailed analysis plan (11:06 EST) and ceiling and resource amendment (17:29 EST) were recorded on 28 December during execution before inspecting scored outcomes. The transport sensitivity was specified after the disruptions were known. Independent review verified the two ordered lanes (144 and 96 records), isolation, input hashes, manifests, cleanup and tier barrier. The notebook reconciled the sealed evidence and model totals. No regrading or reruns. See the [plan, release and schedule pins](evidence.md#ca-21-provenance) and [sanitized source digests](sources.json).

| Private record | SHA-256 |
|---|---|
| Completion | `78feb68eeb7a9ba1285d131fe68907494e6cae065e9b942b036192c98c450db4` |
| Independent model audit | `19eab9f6aa7064622375a7901a902d3a5da9e29a8cde5cd627002e8f3a5e758f` |
| Analysis plan | `a55b5a5a4ba5a7e8122fa15aefe5ba1a5564f5f4df6f5fc02ab103a6c7f815ca` |
| Analysis amendment | `dd55fcf7e54e0b1ace944f260585fd762ab964c52a9fa292845114be45d13870` |
