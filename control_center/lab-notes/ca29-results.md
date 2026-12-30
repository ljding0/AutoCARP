# CA-29 · Mapping and population pilot

**Expansion blocked.** Only slot 002 met all three [preregistered requirements](ca29-pilot.md). All eight attempts passed integrity checks. Two treatments showed substantive use, but one of those timed out. The [attempt export](ca29-attempts.csv) retains every trial without retries or replacements.

## Matched results

| Tier and task | Native accepted | Measurements accepted | Both passed | Native only | Measurements only | Neither |
|---|---:|---:|---:|---:|---:|---:|
| 2 · Mapping | 1/2 | 0/2 | 0 | 1 | 0 | 1 |
| 3 · Population | 2/2 | 2/2 | 2 | 0 | 0 | 0 |

| Tier | Model and host | Native | Measurements | Substantive use | Treatment decision |
|---|---|---|---|---|---|
| 2 | Muse Glimmer 1.5 on Ana | 000 passed | 001 timeout, correct file | Yes | Blocked |
| 2 | GPT-OSS 120B on Mac | 005 timeout, no answer | 004 timeout, no answer | No | Blocked |
| 3 | Muse Glimmer 1.5 on Ana | 003 passed | 002 passed | Yes | Qualified |
| 3 | GPT-OSS 120B on Mac | 006 passed | 007 passed | No | Blocked |

The only discordant pair was Glimmer on mapping. Both saved answers were correct, but only native Pi finished in time. All four population attempts passed, leaving no room to increase acceptance on that task.

## Tier 2 · Mapping

**001 used all three measurement files directly.** Glimmer obtained rising and falling transmembrane crossings and falling extracellular crossings. Its calculation loaded all three arrays, checked their lengths against 2,601 nodes and wrote a correct answer (events 2598–2602). The attempt reached the time limit without finishing. The scientific match does not override the timeout.

**004 inspected the results without demonstrating a contribution.** GPT-OSS made five measurement calls. Three produced files linked to the assigned recordings. Two failed because of an invalid output destination and a unit mismatch. No subsequent calculation or explanation established use of the three files. A missing documentation file, an unavailable `exec` request (event 313) and malformed `bash` arguments (396) account for the other three failed calls. The attempt timed out without an answer.

Native 005 also timed out without an answer. Its seven failed calls comprised three restricted file inspection operations, three malformed shell requests and a numerical read that failed because the buffer length was incompatible with the element size. These observations do not establish a single cause for either timeout.

## Tier 3 · Population

**002 qualified through substantive validation.** Glimmer read the beat measurement file at events 2679–2680. Before writing, it explicitly reported at event 3320 that seven of nine records met the task’s amplitude criterion and that action potential durations agreed with its own calculations. The criterion is an operational filter, not a diagnosis of physiological capture.

Glimmer calculated the submitted values independently from the CSV and wrote the answer at 3321–3324. **The numerical assertions came after the write**, at 3377–3381, before the final response. They checked the classifications, amplitudes, peaks, timing and recovery values against the measurement file. The checks passed. The agent removed the temporary file, and the audit retained a verified copy.

Native 006 passed despite two malformed shell requests. Measurement slot 007 passed without calling MCP. Its five failed calls comprised two malformed shell requests, a JSON serialization error, malformed edit arguments and an unavailable `search` request (481). Scientific acceptance alone did not qualify 007.

## Resources and coverage

| Tier | Slot | Actor seconds | Starts | Failed | MCP / linked | First input / output | Whole input / output |
|---|---|---:|---:|---:|---:|---:|---:|
| 2 | 000 | 233.71 | 10 | 0 | 0 / 0 | 1,844 / 166 | 126,804 / 7,464 |
| 2 | 001 | 300.00 | 12 | 0 | 3 / 3 | 2,821 / 155 | 82,336 / 5,796 |
| 2 | 004 | 300.32 | 16 | 5 | 5 / 3 | 1,573 / 64 | Unknown |
| 2 | 005 | 300.12 | 16 | 7 | 0 / 0 | 1,194 / 50 | Unknown |
| 3 | 002 | 206.22 | 9 | 0 | 1 / 1 | 2,821 / 129 | 104,671 / 6,892 |
| 3 | 003 | 151.97 | 10 | 0 | 0 / 0 | 1,844 / 165 | 115,610 / 6,189 |
| 3 | 006 | 243.82 | 8 | 2 | 0 / 0 | 1,194 / 37 | 48,419 / 6,613 |
| 3 | 007 | 284.49 | 15 | 5 | 0 / 0 | 1,573 / 37 | 140,250 / 7,194 |

Starts include exact unavailable-tool rejections. Pi logged a start and failed end for each rejected request without executing a payload. Failed counts use distinct call IDs within each slot and include helper errors. First-request tool definitions occupied 2,841 bytes for native Pi and 5,987 for measurements.

First-response token coverage was complete for every slot. Whole-attempt coverage was 1/2 per arm in Tier 2 and 2/2 per arm in Tier 3. The timeout in 001 had complete usage records. Slots 004 and 005 have blank whole-attempt totals in the CSV. No missing usage was imputed.

| Tier | Arm | Total actor seconds | Acceptances | Seconds per acceptance |
|---|---|---:|---:|---:|
| 2 | Native | 533.83 | 1 | 533.83 |
| 2 | Measurements | 600.32 | 0 | Undefined |
| 3 | Native | 395.79 | 2 | 197.90 |
| 3 | Measurements | 490.71 | 2 | 245.36 |

Totals include failures and use unrounded durations. Neither Tier 2 pair completed jointly. Both Tier 3 pairs finished and passed. Measurements minus native took **54.24 additional seconds and one fewer call** for Glimmer and **40.67 additional seconds and seven more calls** for GPT-OSS. GPT-OSS never called a helper, so its elapsed difference cannot be attributed to helper execution.

## Scope and audit

Each tier has one public tutorial example and one observation per model and arm. Host and model vary together. Both models and tasks changed from [CA-28](ca28-results.md), which remains blocked. No pilot results are pooled, and these observations cannot isolate a model effect or establish general efficacy.

Both host audits reconciled the [frozen plan](ca29-pilot.md), assignments, input hashes, tool exposure, receipts, timing, cleanup, saved answers and usage. The contribution review distinguishes a successful source-linked call from demonstrable use in an answer or validation.

| Record | SHA-256 |
|---|---|
| Ana release | `4e4f281345eaedc6d725b5b54c1cfac58a1d6a265d71f11d3b3b0e955c623868` |
| Ana results | `ab074058c71f1efb036fe30d59e3df964f579000a7db681d726a25c08f844ce2` |
| Mac release | `0c2a0704c1ab3d512b7910f9a0ce8b06245d56e100426f5ed9627bf41e868c58` |
| Mac results | `7bc69e7a80fc7b4321a05c77e8ea21431ad5cce564a1007ab394af16f14e7f2b` |
