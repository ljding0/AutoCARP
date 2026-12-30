# Working manuscript outline · AutoCARP evaluation

**Internal planning document.** The historical numbers below are observed automated outcomes. CA-32 through CA-34 remain prospective here. Literature citations and human scientific review require verification before drafting claims.

## 1. Research questions

When a coding agent receives AutoCARP, how often does it complete a scientifically verified task within budget? When does it use generated traces, reuse measurements or work independently? How do timing and tool use differ among jointly successful attempts?

## 2. Methods

Describe the native baseline and plugin interface by revision. Define task scope, supplied data versus new simulation, matched assignment, isolation, reference calculation, artifact checks and reviewer independence. Diagram historical development, the [CA-32 gate](ca32-pilot.md), conditional [CA-33 replication](ca33-reporting.md) and [CA-34 fresh examples](ca34-guardrails.md) as distinct cohorts. State the estimands and coverage rules before presenting outcomes.

## 3. Results structure

Lead with tier-specific matched outcomes. Each historical cell below gives native / AutoCARP counts out of 60 per arm. Usage counts indicate whole-attempt coverage.

| Campaign | Tier | Accepted | Timeouts | Complete usage |
|---|---|---:|---:|---:|
| CA-20 frozen | 2 | 20 / 22 | 23 / 21 | 43 / 41 |
| CA-20 frozen | 3 | 28 / 28 | 19 / 18 | 41 / 46 |
| CA-21 development replication | 2 | 19 / 25 | 27 / 26 | 39 / 36 |
| CA-21 development replication | 3 | 26 / 23 | 20 / 27 | 41 / 35 |

- **CA-20.** Link the [Tier 2](tier2-attempts.csv) and [Tier 3](tier3-attempts.csv) records to the [grading erratum](evidence.md#grading-erratum). Missing PDF support prevented 20 inspections. Eight were the sole failed check. The [40-attempt replay](evidence.md#diagnostic-replay) changed seven verdicts on saved work. Corrected counts were 22 / 26 in Tier 2 and 28 / 29 in Tier 3. Keep the trace filename and peak-window caveats visible.
- **CA-21.** [Paired results](ca21-results.md) show nine wins and three losses in Tier 2, three wins and six losses in Tier 3. Show the transport pair in primary counts and its paired exclusion separately. Explain task exposure, parallel scheduling and incomplete token coverage.
- **CA-31.** Use the [pacing pilot](ca31-results.md) to illustrate attribution. Both arms passed both Tier 2 attempts. Tier 3 had one native and two treatment passes. Of four treatments, one cross-checked measurements, one used helper traces with independent analysis, one used bench directly and one used returned metrics directly. The gate remained blocked.
- **Subsequent cohorts.** Report audited gate decisions before any conditional benchmark. Reserve separate tables for original and fresh tasks. If a cohort never starts, describe its status without assigning outcomes.

## 4. Interpretation and supporting materials

Discuss timeout-limited completion, raw correctness versus submission, repeated tasks, native ceiling, conditional timing comparisons, missing usage and model–host confounding. Avoid causal claims from changes across campaigns. Provide sanitized tables, grader versions, replay history and an evidence-to-claim index. Verify primary sources for the simulator, scientific protocols and benchmark methods before adding references.
