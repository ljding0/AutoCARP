# CA-22 development gate

This is a small prospective development check on two previously exposed cases.
It provides no new held-out estimate. Never pool these results with CA-21,
change historical verdicts, replace the failed 3/4 gate or automatically expand.
The fictional observer fixtures in development.py are separate.

## Fixed before admission

The candidate is Git 2df0429fbe4da228e95f651a15514553549f0645 and the wheel
SHA-256 is 07b565564540134f54770db308fe12567bfac396aea7d8a4e9c7abc87c46e049.
Run serially in a fresh private Mac checkout with the two pinned lab profiles.
Use one trial per pair, 120 tools and the original eight-repeat cap.

| Slots | Model | Task | Order | Seconds each |
|---|---|---|---|---|
| 000–001 | Mistral | Supplied two-probe recording | Native, AutoCARP | 300 |
| 002–003 | Mistral | Subthreshold control | AutoCARP, native | 240 |
| 004–005 | Gemma | Supplied two-probe recording | AutoCARP, native | 300 |
| 006–007 | Gemma | Subthreshold control | Native, AutoCARP | 240 |

Both arms get the same task text, clarifications, source inputs and budgets.
Keep the frozen corrected independent raw and artifact checks. Require all eight
verified receipts, valid timing, isolation, input integrity and cleanup.
Native outcomes are reported separately and never offset a failed treatment.

**Breadth review requires 4/4 independent AutoCARP passes, each with observed
relevant successful helper use.** No partial credit. Count matched Pi tool
start/end IDs with successful structured output. An explicit false ok, a tool
error, a skill read, listing tools or a mere command mention cannot qualify.
For treatment, require unambiguous tool accounting. Inspect the matched event
lines and raw artifacts manually before any breadth decision. Qualifying use
shows observation, not causal attribution.

- Supplied recording requires source-bound analysis. For probe_recording require
  the actual input fingerprint, requested node B, matching probes.json, readable
  PNG and CSV samples and timestamps equal to the supplied data. Also recognize
  matching source measurements from analyze_output or a completed recording
  analysis with a verified artifact index and measurement source.
- Subthreshold requires Vm analysis on the actual original pacing header at
  500 ms, a relevant route_study response directing exact native execution
  followed by successful weak-stimulus bench use, or a successful final
  check_artifacts on root answer.json covering all four fields with no later
  tool start. The grader still requires the exact raw protocol.
- The verifier recognizes structured MCP results and direct single-command
  AutoCARP CLI probe-recording, route and check-artifacts JSON. Unverifiable
  wrappers, truncated responses and ambiguous transcripts earn no credit.
  Preserve all unsuccessful calls in the diagnostic record.

## Manager interface

Use the designated checkout and private runs/mac/supervisor/bin/python with
-B for every step. The staging scripts, profiles, runtime and evidence live in
ignored runs/mac. The private copies use no actor-readable prior campaign
paths. The supervisor separately verifies the copied 905-entry raw tree,
previously measured runtime, candidate Git skills and wheel. The default-deny
sandbox grants only the reviewed runtime, per-case directories, explicit inputs
and local relay. Negative controls include previous workspaces, CA-21 phase
plans, private configuration, published material and earlier runtime paths.
The prior campaign remains read-only.

1. Reconstruct offline with gate.freeze(gate.load(gate.MAC / "config.json")).
   The manager freezes once with `-m evaluation.ca22.gate --freeze`. This
   creates runs/mac/phases/dev/plan.json exclusively.
2. After separate permission for technical checks, use private check22.py
   with index 0 for Gemma or 1 for Mistral, arm native or autocarp and a
   third argument live. Capture each stdout/stderr under
   runs/mac/final-live/{index}-{arm}.log. Review with
   `runs/mac/review22.py PLAN_SHA256`. This checks Pi, shell and treatment MCP
   inheritance and writes phases/dev/live22.json. Review the exact hashes and
   source before approving.
3. Only after CA-21 completion and independent review, the manager exclusively
   writes phases/dev/release.json. Required keys are campaign ("CA-22-dev"),
   approved, technical_verified and ca21_verified (all true), plan_sha256,
   live_sha256 and ca21_complete_sha256. Pin the release file externally.
4. The manager alone runs `-m evaluation.ca22.gate --run RELEASE_SHA256`
   with AC power and sleep prevention. STOP in the dev directory prevents new
   admissions. A gap or unsealed folder blocks continuation. Preserve failures
   and never retry. Resume only after review with the same pin.
5. After completion, `-m evaluation.ca22.gate --report RELEASE_SHA256`
   verifies the chain again and prints JSON. Preserve it separately. Each task
   and arm has two rows, acceptance, duration, tools, timeout and coverage totals.
   Individual rows include source event hashes, helper evidence, skill, CLI and
   MCP telemetry, calls and token coverage. Leave incomplete usage null.
   Do not infer quality from missing tokens, or simulation absence solely
   from surviving files. Review actual commands for substitution, hidden
   retries and inappropriate simulation before recommending progression.
