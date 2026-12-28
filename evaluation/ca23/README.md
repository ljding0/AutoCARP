# CA-23 candidate scientific decision benchmark

Review draft only. No live execution, campaign registration or change to prior
grades. This module provides public analytical fixtures and prospective design
checks. It contains no private prompts, answers or calibration outcomes.

## Why keep three anchors?

The independent CA-21 terminal audit (completion 78feb68e, private
terminal-60330.md) found native Mistral passed 21/24 and native Glimmer 13/24.
Both passed both trials on exactly three shared problems, all in Tier 3.
Retain the original conductive heterogeneity, extracellular electrogram and
voltage clamp IDs in protocol.ANCHORS with their original instructions, limits
and checks. Report them separately as exposed, descriptive comparisons.
Preserve their historical outcomes. Do not pool them with fresh problems.
A model getting two attempts right provides limited evidence of mastery.

## Public demonstration

Both examples use small hand-authored mathematical signals. There was no
simulator, patient data, fitted plugin output or historical recording involved.
The CSV and task.md in each public directory are the entire participant packet.
Each instruction states the scientific question, clock, units, boundary rules,
required evidence fields, ordering, tolerance and budget. Supply identical
packets to each arm. Keep the evaluator and this reference discussion outside
the participant workspace. Use a fresh workspace and a regular answer.json
with unique keys. Do not assess unstated prose, file names, plots or tool choices.

- [Matched clamp contrasts](public/clamp/task.md) uses a synthetic two-rate
  intervention. The analyst must reject two unmatched settings, remove offsets,
  integrate irregular samples, contrast within each rate and test a second
  window. The intervention reduces charge at the slow rate but increases it at
  the fast rate. The two signed interactions are 11.25 and 9 nC/cm². These are
  conditional effects in the constructed pairs only.
- [Conflicting activation evidence](public/activation/task.md) asks for a
  threshold sensitivity check and reconciliation with extracellular slopes.
  Vm orders A before B at every threshold. The extracellular proxy orders B
  before A. C has no observed activation. Preserve disagreement and missing
  evidence. A direction claim cannot be established by the lowest voltage.

The independent standard-library oracle uses rational arithmetic. The tests
supply separate hand calculations. In the clamp fixture a unit pulse contributes
0.75 + 2 + 1 ms and 2 + 1 ms in the respective windows. In the activation fixture
the zero crossings are 7.5 and 11.5 ms, giving 12/4 = 3 m/s. The steepest negative
extracellular intervals have midpoints 14 and 9.5 ms. Both the decision and its
underlying evidence must match. Public fixtures are intentionally inspectable.
No claim of increased empirical difficulty is warranted before calibration.

Run from the checkout root with Python 3.11 or later.

```sh
python3 -B -m evaluation.ca23.oracle clamp
python3 -B -m evaluation.ca23.oracle activation
python3 -B -m evaluation.ca23.oracle activation --workspace /path/to/submission
python3 -B -m unittest discover -s tests -p 'test_ca23*.py' -v
```

The artifact checker returns success only on a complete match. It cannot attest
execution policy. A future supervisor must additionally verify untouched inputs,
no simulations, no external access, valid timing, process cleanup, complete
receipts and isolation. Reject infrastructure failures separately.

## Prospective separation and selection

1. **Public** examples and historical anchors never enter calibration or the
   locked estimate. Public toy data illustrate the contract, not an item bank.
2. **Private native calibration** uses three new problems per family, distinct
   raw sources and independent derivations. Use the approved Mistral and Glimmer
   native profiles, two trials each, giving 12 attempts per family, 24 total.
   No AutoCARP access, treatment results, adoption metrics or tuning feedback
   enter selection. Keep profile pins and host assignments fixed across arms
   in any later comparison. Document availability and require release first.
3. **Locked unseen** reserves three additional problems per family before
   calibration. A benchmark reviewer stores all private packets, reference
   calculations and the signed allocation outside plugin-visible checkouts,
   logs and version control. Only aggregate eligibility leaves that boundary.
   Independently author the scientific scenarios and verify the answer with
   two methods before committing the allocation. Include contrasting truth
   directions. A changed seed, relabelled trace or nearby window on the same
   recording is insufficient. Use blinded manual review for semantic duplication
   against public, historical and calibration material.

Before calibration call validate_partition on reviewer-only tuples of split,
family, index (0–2), source-lineage SHA-256, prompt SHA-256 and data SHA-256.
Hash the canonical parent source identity before any transformation. The check
rejects missing slots and duplicate digests. It cannot detect semantic leakage
or guarantee custody. Review and seal the full inventory, grading code, negative
controls, workspace packet, host setup and budget separately. No private
inventory is supplied by this draft.

## Difficulty and compute policy

The new tasks use supplied evidence only. Fix 300 s, 120 tool calls and eight
consecutive identical calls without artifact progress, consistent with the
CA-21 supplied-data allowance. Use no additional simulations. Reference
computation must complete in under one second per packet on each target host
in a warmed interpreter. Compare observed wall time, tools, timeouts and token
coverage separately. Equal caps do not imply equal resource use.

For each family pass exactly one native record per model, case and trial to
calibration. Label by first applicable outcome in this order.

1. Infrastructure covers missing evidence, transport, isolation, clock or grader
   faults. Hold the family pending independent review. Preserve the original.
2. Timeout includes any enforced time, tool or repetition limit.
3. Delivery means absent, malformed or incomplete required evidence.
4. Measurement means an incorrect intermediate quantity or evidence selection.
5. Decision means the evidence is correct but its interpretation is wrong.
6. Pass requires every published requirement.

A family is eligible for review only with 3–9 passes of 12, 1–5 per model,
at most two budget stops, at least two measurement or decision errors and zero
infrastructure faults. These proposed cutoffs target usable variation while
screening out tasks difficult solely because of packaging or runtime. They are
design heuristics, not significance tests. Review both families together.
If either fails, hold the panel and prospectively version any redesign with
fresh calibration. No cherry-picking individual items or adaptive retries.

For a separately authorized locked study, use both arms on every locked case,
two trials with reversed arm order per model and case. Predeclare model and
host strata, balance starting order, serialize shared endpoints, and preserve
all slots. Report paired wins in each direction, joint failures, joint passes,
repeatability and missing telemetry by family and model. Keep helper adoption
observational. Unblind once after terminal verification. Treat repeated trials
as dependent and report any protocol exposure. No live run is authorized here.
