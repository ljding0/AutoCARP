# CA-23 · Public development comparison

**29 December 2026 · Both hosts audited** · [All 20 attempts](ca23-attempts.csv) · [Original plan](ca23-public.md) · [Mac interim snapshot](ca23-mac.md)

Native Pi passed **10/10** attempts and Pi with AutoCARP passed **9/10**. Nine pairs passed in both arms. Mistral on clamp was the only native-only pass. There were no AutoCARP-only passes, joint failures, timeouts or unresolved pairs. All 20 attempts remain in their assigned arms.

Only **1/10 AutoCARP attempts** showed adoption. In slot 001 Mistral read the science skill and called `check_artifacts` once after writing its activation answer. No CLI calls were observed. The artifact check alone cannot establish how the numerical answer was obtained. Nine AutoCARP attempts, including the mismatch, showed no skill read, CLI call or MCP call.

## Matched pairs

Each cell below identifies one native and one AutoCARP trial. Differences are AutoCARP minus native, calculated before rounding.

| Host | Model | Task | Native slot | AutoCARP slot | Passed | Δ seconds | Δ tools |
|---|---|---|---|---|---|---:|---:|
| Ana | Mistral | Activation | 000 | 001 | Both | −7.51 | +3 |
| Ana | Mistral | Clamp | 003 | 002 | Native only | +8.14 | 0 |
| Ana | GPT-OSS | Activation | 005 | 004 | Both | −45.81 | 0 |
| Ana | GPT-OSS | Clamp | 006 | 007 | Both | +3.91 | −2 |
| Ana | Glimmer | Activation | 013 | 012 | Both | +46.86 | 0 |
| Ana | Glimmer | Clamp | 014 | 015 | Both | +0.50 | 0 |
| Mac | Gemma | Activation | 008 | 009 | Both | −71.60 | 0 |
| Mac | Gemma | Clamp | 011 | 010 | Both | −17.36 | 0 |
| Mac | Nemotron | Activation | 016 | 017 | Both | +71.76 | +1 |
| Mac | Nemotron | Clamp | 019 | 018 | Both | +53.91 | 0 |

Activation passed 5/5 in each arm. Clamp passed 5/5 native and 4/5 with AutoCARP (−20 percentage points). Mistral passed 2/2 native and 1/2 with AutoCARP. Each other model passed 2/2 per arm. The overall −10 percentage point difference rests on one pair. The same two public tasks recur across models, with one trial per arm and a native ceiling. This descriptive comparison cannot establish a plugin effect, repeatability, calibration, breadth or held-out performance.

## Review of slot 002

The submitted answer correctly excluded F3 and S3, rejected a reduction at both rates and identified stable signs. It overstated all eight charge magnitudes and both windows’ derived differences. The automated mismatch stands. The events show a directory listing and a written answer followed by a readback. They do not establish the cause of the arithmetic error.

Recomputing the negative integral after baseline subtraction gives the following values in nC/cm². Each entry shows **submitted / recomputed**. The recomputed values agree with native slot 003.

| Window (ms) | F1 | F2 | S1 | S2 | Slow delta | Fast delta | Interaction |
|---|---|---|---|---|---|---|---|
| 2–8 | 16.5 / 11.25 | 22 / 15 | 22 / 15 | 11 / 7.5 | −11 / −7.5 | 5.5 / 3.75 | 16.5 / 11.25 |
| 3–7 | 12 / 9 | 16 / 12 | 16 / 12 | 8 / 6 | −8 / −6 | 4 / 3 | 12 / 9 |

For example, the inward F1 values at 2, 3, 5, 7 and 8 ms are 1.5, 3, 3, 0 and 0 µA/cm² after boundary interpolation. The trapezoids contribute 2.25 + 6 + 3 + 0 = 11.25 nC/cm². The inner window retains only 6 + 3 = 9.

## Resources and coverage

| Host | Arm | Passed | Seconds | Seconds per pass | Tools | Complete usage | Input | Output | Total tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ana | Native | 6/6 | 460.09 | 76.68 | 26 | 6/6 | 76,543 | 20,544 | 97,087 |
| Ana | AutoCARP | 5/6 | 466.18 | 93.24 | 27 | 6/6 | 285,768 | 18,358 | 304,126 |
| Mac | Native | 4/4 | 814.53 | 203.63 | 16 | 4/4 | 71,807 | 26,720 | 98,527 |
| Mac | AutoCARP | 4/4 | 851.24 | 212.81 | 17 | 4/4 | 205,697 | 24,667 | 230,364 |
| Both | Native | 10/10 | 1,274.62 | 127.46 | 42 | 10/10 | 148,350 | 47,264 | 195,614 |
| Both | AutoCARP | 9/10 | 1,317.42 | 146.38 | 44 | 10/10 | 491,465 | 43,025 | 534,490 |

Seconds per pass include all attempt durations, including 002. Host totals describe resource consumption. Model assignment differs across hosts, so compare timing within pairs. Among the nine joint successes the mean paired difference was +3.85 seconds and +0.22 calls, with medians of +0.50 seconds and zero calls. Input tokens were higher with AutoCARP in every pair. No monetary cost was estimated.

## Audit trail

The Mac snapshot is a subset of this report. Ana evidence was subsequently recovered. The [plan](ca23-public.md) identifies the candidate, source, wheel, oracle and input manifest. All slot receipts and event hashes were checked. The export preserves host outcome labels and uses the recorded pass flag for comparisons. Durations come from the host indexes.

For both hosts, count unique tool starts matched to ends by call ID within each slot. Sum usage once per assistant message end, covering all 44 native and 45 AutoCARP messages. Ana's index omits reasoning, so the export takes this field from events on both hosts. Reasoning is included in output and never added again. Cache counts were zero. Event totals equal input plus output in every attempt.

| Index | SHA-256 |
|---|---|
| Ana | `882d7c00f34447ef550a357df7db352d19453c933a81d934491a90ec8d79bf2a` |
| Mac | `df6435d58ddd20b1ca50140c9785dd5065e5beedebe2b8f57fd90b5cd28eb73f` |
