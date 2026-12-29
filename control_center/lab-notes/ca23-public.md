# CA-23 · Public development comparison

**Original plan.** [Terminal report](ca23-results.md) · [Mac interim results](ca23-mac.md) are reported separately. The numbers in the table are planned slot IDs. [Experiment notebook](index.html) · [Evidence index](evidence.md)

## Matched design

Five models each analyze two supplied CSV files, once with native Pi and once with AutoCARP. This gives **10 matched pairs and 20 planned attempts**. Each model starts with native Pi on one task and AutoCARP on the other. The two arms within a pair share the model profile, task inputs, trial and execution host.

| Model | Task | Native slot | AutoCARP slot |
|---|---|---:|---:|
| mistral-5-flash | activation | 000 | 001 |
| mistral-5-flash | clamp | 003 | 002 |
| gpt-oss-120b-mxfp4 | activation | 005 | 004 |
| gpt-oss-120b-mxfp4 | clamp | 006 | 007 |
| gemma-4-31b-it-nvfp4 | activation | 008 | 009 |
| gemma-4-31b-it-nvfp4 | clamp | 011 | 010 |
| glimmer-1.5-30b | activation | 013 | 012 |
| glimmer-1.5-30b | clamp | 014 | 015 |
| nemotron-3.5-super-vl-120b-nvfp4 | activation | 016 | 017 |
| nemotron-3.5-super-vl-120b-nvfp4 | clamp | 019 | 018 |

Both arms use Pi 1.9.0 with limits of 300 seconds, 120 tool calls and a repeated-call limit of 8. Automatic retries are disabled. The shared instruction is reproduced below.

> Read task.md and analyze input.csv in the current workspace. Complete the task exactly as specified and write answer.json in the workspace root. Do not modify either input. No simulations, network access or package installation. Use the available tools as appropriate.

## Terminal reporting rules

1. Reconcile every slot with the released plan and terminal evidence before summarizing. Preserve every attempt, including failures, timeouts, interruptions and plugin bypasses, under its assigned arm. Flag missing or conflicting evidence explicitly. Never replace a result with a later or better attempt.
2. Show both verdicts for every row. Count both passed, native only, AutoCARP only and neither by task and model. Identify unresolved pairs separately. With complete verdicts the acceptance difference in percentage points is 100 × (AutoCARP only − native only) / pairs. Each task contributes five pairs and each model contributes two.
3. Report timeout counts, elapsed seconds and tool calls by arm, with coverage. Include failed attempts in total time per acceptance. Leave the ratio undefined with zero acceptances or incomplete timing. Compare elapsed seconds and tool calls within jointly successful pairs separately, using AutoCARP minus native. Report helper use separately from acceptance. Show token coverage and leave unavailable usage unknown.
4. Preserve automated outcomes alongside any later human review. Publish only sanitized fields. Keep raw replies, logs and machine paths private.

These two public tasks test analysis of supplied data. They cannot establish simulator readiness, calibration, task breadth or held-out performance. A single trial per arm gives no within-task repeatability estimate. Models share tasks and run on different hosts, so interpret timing within pairs. Keep this comparison separate from CA-20, CA-21 and the CA-22 feasibility checks.

## Plan identity

| Record | Revision or SHA-256 |
|---|---|
| Campaign | CA-23-public-v1 |
| Source | `a6bb3fe976b70b2618811f923f13c428a04d0a05` |
| Candidate | `b95e824f8256d8d021302cd304f244fa57e83198` |
| Wheel | `2a0377b6678322e3c8ceb47a9ba657373e66b008df43b4dd3d0ffa27612bf26e` |
| Oracle | `2e57143662541ca5bde99e709432229c9dc356139989ba126927307d1119e34e` |
| Plan including profiles, task hashes and slot order | `69ce4604b1f2f3ed53f62c34b1021e26ef5761d7d10e12f8506fe7e46872852c` |
