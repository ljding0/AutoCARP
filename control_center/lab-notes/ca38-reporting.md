# CA-38 · Prospective release benchmark reporting

The release cohort compares native Pi with the intended shipping configuration of AutoCARP. The public design allocates 36 pairs and 72 scored attempts across 12 tasks, six workflow families and three pinned profiles. Each task has one pair per profile and each family has two tasks. Report one trial per arm in each pair. [CA-37 work plan](ca37-pilot.md#shipping-evidence-beyond-ca-37) · [CA-38 public design](../stages/ca-38/index.html)

| Design element | Public coverage |
|---|---|
| Workflow families | Single-cell pacing and conductance, restitution or voltage clamp, tissue propagation or convergence, extracellular signals, prepared organ or state handoff, and composed workflows |
| Mac profiles | GPT-OSS 120B and Gemma 4 31B IT NVFP4, scheduled sequentially |
| Ana profile | Glimmer 1.5 30B |
| Workload strata | Draft allocation of ten execution and two supplied-data tasks. The frozen design must cover at least eight execution tasks, including one per family. |
| Route tags | Supported capability, applicable helper and exact native fallback. Two fallback tasks are in distinct execution families. |

## Public inputs and worksheet schema

Use UTF-8 CSV with a single header and one row per stated unit. Use the same named columns and row units if an output workbook mirrors the CSVs. Store task IDs and digests as text, counters as integers and time as seconds from the recorded attempt origin. Blank means unknown or unavailable. Preserve full precision through aggregation.

| Sheet or file | Unit and purpose |
|---|---|
| `Design` / `design.csv` | One row per assigned pair. This is the join authority for slot, arm, task, profile, host, limits, order and strata. |
| `Attempts` / `attempts.csv` | One row per assigned slot, including unobserved outcomes and observed attempts with incomplete resource records. |
| `Pairs` | One row per pair with both slots, grade pair, feasible net-win interval, signed resource differences and eligibility flags. |
| `Paired outcomes` | Overall and per tier, family, task and model. Add workload and route-tag views. Within each workload stratum give tier, family, task and profile results. |
| `Resources` | Arm coverage, observed totals and signed differences for all eligible pairs and for joint passes. Give the denominator for each metric. |
| `Sensitivity` | Recalculate the overall net-win interval and resource eligibility after omitting each entire task or family in turn. |
| `Provenance` | Plan, release, wheel and audit identifiers, public input digests, validation version, cutoff, reconciliation counts and release claim status. |

The derived sheets can be exported as long-form CSVs using these keys and measures.

| Table | Keys | Measures |
|---|---|---|
| `pairs.csv` | `pair_id` | Assigned slots, both grades, pair state, minimum and maximum net wins, joint-pass indicator, signed seconds, tool counts and token differences |
| `paired-outcomes.csv` | `scope, group, stratum` | Assigned pairs, observed arm grades and passes, five pair counts, arm pass bounds, net-win bounds and percentage-point bounds |
| `resource-contrasts.csv` | `scope, group, stratum, subset, metric` | Pair denominator, eligible pairs, mean, median, lower, tied and higher counts |
| `arm-resources.csv` | `scope, group, stratum, arm` | Assigned attempts, outcome counts, observed timing and tools, usage coverage, complete-case token totals and seconds per acceptance |
| `sensitivity.csv` | `omission_scope, omitted_id` | Remaining pair denominator, outcome and net-win bounds, and paired resource eligibility |

Use `all` for an unfiltered stratum. Use `all_pairs` and `joint_passes` as the resource subset labels. An ineligible difference is blank and each eligible count is explicit.

The public benchmarker supplies `design.csv` and `attempts.csv`. These are the agreed ordered headers.

```text
pair_id,tier,family,task_id,profile,profile_sha256,host,lane,budget_seconds,budget_tools,budget_repeated_calls,stratum,route_tag,slot_native,slot_installed,first_arm
slot,pair_id,task_id,arm,order_position,evidence_state,grade,outcome,normal_exit,sealed_before_deadline,failure_reason,elapsed_s,sealed_observed_s,tools_observed,usage_coverage,input_tokens,output_tokens,cache_read_tokens,cache_write_tokens,first_sim_route,mcp_calls_started,mcp_calls_bound,broker_invocations,helper_attribution,receipt_sha256,events_sha256
```

- `pair_id` spans P00–P35, `task_id` spans T01–T12 and `slot` spans 0–71. Use tier 2 or 3, full profile ID with its SHA-256 pin, and public host and lane tags. Pin both arms to the same task, profile, host and budget in each pair. The proposed slot limits are 300 seconds, 120 tool calls and eight repeated calls.
- `arm` and `first_arm` use `native_pi` or `installed_autocarp`. Order 0 is the first assigned arm. Present the observed order balance by reporting group.
- `evidence_state` is `sealed`, `reconciled` or `unobserved`. Sealed and reconciled rows carry `pass` or `fail` and the receipt digest. Sealed rows carry the event digest too. A reconciled grade links to an independently audited disposition from pinned evidence. An unobserved row has a blank grade and outcome. Retain observed timeouts, refusals, scientific mismatches, delivery failures, budget stops and infrastructure failures under their sealed grades. Use a short public code in `failure_reason`. The outcome vocabulary is `accepted`, `answer_mismatch`, `time_limit`, `tool_limit`, `agent_incomplete` and `infrastructure`.
- `elapsed_s` is actor time. `sealed_observed_s` is the observed seal time since attempt start. `normal_exit` and `sealed_before_deadline` accept `true`, `false` or blank. A pass requires independent scientific acceptance and a complete artifact sealed within the assigned deadline. The validator checks the reported deadline fields. Scientific and evidence validity come from the independent audit. A correct exact fallback is eligible in either arm.
- `usage_coverage` is `complete`, `partial` or `none`. Complete usage supplies all four token fields, including literal zeros. Partial and absent usage leave whole-attempt totals blank. Keep timing and tool counts independently available where verified.
- `first_sim_route` records the first evidenced simulator invocation. Use `mcp_pace`, `bash_bench`, `bash_opencarp` or a controlled `mcp_<registered_tool>` or `bash_<simulator_shim>` label such as `bash_mesher`. A managed workflow can invoke a simulator through either interface. Use the invocation and its event lineage to identify the route. Discovery, tool exposure and unexecuted proposals alone supply no route evidence. Use `none` for verified absence and blank when execution or order is unresolved.
- `helper_attribution` records `sole_source`, `mixed`, `native_only` or `none`. Base the classification on evidence linking executed work and outputs to the attempted deliverable. Tool availability, a call start and an unexecuted proposal do not establish downstream contribution. Use blank for unresolved attribution. Tabulate starts, bound calls, broker invocations and attribution separately. Public identifiers, outcomes and evidence digests suffice for the reporting join. The benchmarker retains the restricted task and audit material.

## Paired outcomes and uncertainty

Count both pass, installed only, native only, neither pass and unresolved for each group. Each arm receives the full assigned denominator. With complete grades, net wins are installed-only pairs minus native-only pairs. The acceptance difference in percentage points is 100 times net wins divided by assigned pairs.

For a missing grade, enumerate pass and fail while fixing any observed partner. For example, installed pass with native unobserved allows a pair difference of 0 or +1. Sum the within-pair minima and maxima and divide each by the assigned pair count to obtain a feasible difference interval. Show arm pass counts as observed passes through observed passes plus unknown grades. Show the observed discordance counts beside the bounds. The bounds describe missing outcomes under the fixed assignments. Compute leave-one-task-out and leave-one-family-out summaries using their own reduced denominators because each task is repeated across profiles.

Report execution and supplied data as distinct strata, including fallback-tagged tasks. A suite claim depends on the prospective scope criteria and the independent evidence review. The CA-37 work plan proposes four net wins overall, positive differences in three families and two profiles, and a ten-point execution gain with positive differences in two execution families. The owner confirms the final criteria before release. Evaluate any approved criteria against conservative lower bounds. Review families with two net losses and record any protocol, numerical, provenance, replay or artifact-delivery issue as an audit finding. [Prospective scope criteria](ca37-pilot.md#decide-what-the-release-evidence-supports)

## Resources and coverage

Use installed minus native for all signed differences. For each metric give the assigned pair count, eligible pair count, mean and median differences, and counts favoring lower, tied or higher use under AutoCARP. Eligibility requires both measurements. Repeat among observed joint passes and give that subset's own denominator. A pair with unresolved grades can still contribute to an all-pair resource comparison when both measurements are known.

Report arm-level timing, tool and token coverage separately. Actor time per accepted attempt is the sum over the entire arm cell, including failures, divided by passes when all grades and durations are known and at least one attempt passed. Report elapsed campaign time separately if independently available. Whole-attempt token totals sum recorded input and output on complete records. Display cache-read and cache-write fields separately and document their definitions before any cost comparison.

## Renderer and verification plan

1. The benchmarker's `public38.py` exports and validates both CSVs. It joins the sealed verdict and deadline record with the authoritative exit, broker invocation order, MCP and proposal evidence, receipt and event digests, and usage coverage. Receive the reviewed public CSVs and a release receipt with their SHA-256 digests. Match task, candidate, grader and runner pins to the released snapshot from public provenance. For partial coverage, include every frozen assigned slot and its current evidence state. Version a subsequent reconciliation so changes remain auditable.
2. Use the standard-library validator to check the exact headers, full task/profile grid, slot uniqueness, arm order, outcome and usage coherence, and deadline fields. It emits pair records, grouped summaries and leave-one-out results as deterministic JSON. Decimal statistics are serialized as decimal strings. The renderer reads this JSON as the single aggregation source and joins stable public IDs back to the CSVs.
3. Render the local HTML dashboard, then use the same summary for the terminal Markdown report and worksheet views. Lead with outcome coverage, bounds and audit status. Include per-family, per-tier, per-task and per-model tables, resource eligibility and the joint-pass view. Escape data labels in markup and write IDs and digests as text in worksheet cells. Keep the manager's stage and tracker as separate integration outputs.
4. Test with synthetic data for a full 36-pair grid, known discordances, a timed-out row with missing tokens, one-sided and two-sided missing outcomes, impossible grade/deadline combinations, schema changes, swapped assignments and invalid usage. Check JSON/Markdown/workbook agreement against independently calculated synthetic examples. Reconcile a terminal export against the independent receipt index and check sampled public rows before publication.

Run the synthetic validator tests from this directory.

```sh
python3 -B -m unittest -v test_ca38_reporting
```

After the public export handoff, generate the renderer's source data with the validated CSVs.

```sh
python3 -B ca38_reporting.py design.csv attempts.csv > ca38-summary.json
```

Preview a synthetic export or render a reviewed export locally.

```sh
python3 -B ca38_render.py design.csv attempts.csv --synthetic > ca38-preview.html
python3 -B ca38_render.py design.csv attempts.csv --audit-manifest public-audit.json > ca38-dashboard.html
```

## Reconcile independently audited host exports

Each host bundle has `design.csv`, `attempts.csv` and `public-audit.json`. The independent reviewer supplies `host` (`mac` or `ana`), `design_sha256`, `attempts_sha256`, `audit_sha256` and `audited_slots` in the manifest. The slot list uses integers from the frozen design. The CSVs use the existing headers. Send the same design bytes for both hosts and all 72 attempt rows in each export. Other-host rows have unobserved grades and blank evidence fields, with usage coverage `none`.

```sh
python3 -B ca38_reconcile.py --export mac-public --export ana-public --output-dir reconciled
python3 -B ca38_render.py reconciled/design.csv reconciled/attempts.csv \
  --audit-manifest reconciled/public-audit.json > ca38-dashboard.html
python3 -B ca38_render.py reconciled/design.csv reconciled/attempts.csv \
  --audit-manifest reconciled/public-audit.json --format markdown > ca38-results.md
```

For a reviewed Mac-only export, pass only `--export mac-public`. The output still contains 36 pairs and 72 slots, with Ana's 24 slots unobserved. The same rule applies to an Ana-only export. If either audited export has unfinished slots, preserve their unobserved grade and any covered evidence.

Both views label incomplete grade coverage as partial. The short Markdown view reports observed passes and feasible outcome bounds overall, by tier and by profile. It shows means, medians and the eligible denominator for signed time and complete-token contrasts across all pairs and joint passes.

When both independent host audits cover all 72 assignments, the combined Markdown adds the task, family, and workload results and their eligible resource contrasts. Both views evaluate the prospective targets from the release plan and flag families that reach or could reach the review threshold of two net losses. The tables apply the same assigned-pair bounds when reconciled evidence still leaves a grade unknown. The publication narrative links to the independently reviewed Mac diagnosis separately. [Evidence targets](ca37-pilot.md#decide-what-the-release-evidence-supports)

The reconciler verifies both CSV digests, exact design equality, the host assignments and reviewed slot scopes. It rejects duplicate host exports, differing designs and grade, timing, usage or other evidence outside the declared host and audit scopes. It preserves the original design bytes and the owned attempt fields, writing the rows in slot order. Reversing the input order produces identical output. Use a new output directory for each reviewed snapshot.

The reconciled manifest records the union of audited slots, each source audit and manifest digest, the digests of the new CSVs and a `reconciliation_sha256` over the canonical manifest before that field was added. The renderer verifies the combined statement and labels the page with its reconciliation digest. The combination records the independently reviewed scopes. Publication follows receipt of the applicable independent audits.

### Report an interrupted host

Keep the original design bytes and assigned denominator when a host stops. Preserve each sealed grade and include the admitted incomplete slot on its original row. An admitted slot with independently verified incident evidence can carry an audit-covered public reason code or verified timing while its grade and outcome remain blank. Untouched rows have blank evidence fields and usage coverage `none`. A blank grade within the reviewed slot scope still contributes the full feasible pair bounds.

Use an independently bound partial Ana bundle with the published Mac bundle if the continuation ends before all slots close. In the publication note, identify the last sealed slot, the admitted incomplete slot and the untouched or separately released range. Record the reviewed runner or release change and its cutover slot, if a continuation occurs. Keep the incident basis and any later reconciliation alongside the export provenance. After a continuation, the reviewer can bind a single Ana bundle covering the original and continued scopes. Preserve the earlier Ana rows by slot and use the same Mac audit for either view.

### Report terminal coverage with one unresolved grade

After the continuation and independent audit close, retain the reviewed Ana `runtime-segments.json` next to the reconciled export. It binds the original and continuation inventories, admissions, and releases, the graded slots in each segment, and the independently reviewed incident digest to the audited Ana attempt bytes. Report the correction boundary as part of provenance.

Pass `--ana-runtime-segments reconciled/runtime-segments.json` to either renderer format. The renderer checks both audit statements, the Ana export digest, the original and continuation slot coverage, and that the admitted incident is the only unresolved grade. The report then labels the run terminal with one unresolved grade and includes task, family and workload results and the prospective threshold intervals. The 36 assigned pairs and 72 slots remain the reporting denominators.

The next reporting milestone is a schema-compatible public export tied to the frozen release and independent audit. Terminal publication follows the receipt reconciliation and renderer checks.

[Validator](ca38_reporting.py) · [Host reconciliation](ca38_reconcile.py) · [Dashboard renderer](ca38_render.py) · [Synthetic tests](test_ca38_reporting.py)
