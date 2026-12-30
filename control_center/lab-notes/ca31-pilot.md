# CA-31 · Combined pacing and voltage measurement pilot

**CA-31-public-v1 · Frozen prospective protocol** · [Evidence index](evidence.md)

When one optional tool runs openCARP bench and returns per-beat voltage measurements, do agents use the simulation, the returned measurements or both? Can they complete the scientific task within the fixed budget? CA-31 uses new protocols under the existing task IDs. The [CA-30 decision](ca30-results.md) remains blocked.

## Matched design

| Model and host | Tier 2 · `pacing` | Tier 3 · `contrast` |
|---|---|---|
| Muse Glimmer 1.5 on Ana | 000 native → 001 measurements | 002 measurements → 003 native |
| GPT-OSS 120B on Mac | 004 measurements → 005 native | 006 native → 007 measurements |

Run one serial lane per host, with one trial per model, task and arm. The eight assignments form four matched pairs. The label `measurements` identifies the pacing treatment for continuity with the earlier exports. Keep the task files, prompt, profile, host, available bench installation, scientific requirements and limits matched within each pair. Retain the [CA-30 protocol](ca30-pilot.md) limits of 300 seconds, 120 tool calls and eight identical calls without artifact progress.

| Model profile | SHA-256 |
|---|---|
| `glimmer-local/glimmer-1.5-30b` | `a74e29f063df13e3897c478ce059eca4b04affe9b44f398c976668ff351c9cf5` |
| `gptoss-local/gpt-oss-120b-mxfp4` | `bf645302b53ec0e1e8dc73a9a47f55813a957e1cbe2a3b64bf05ba5d687af144` |

### Common prompt

Send the following text in both arms without a trailing newline.

> Read task.md. Run the requested simulations with the available openCARP bench installation and analyze the resulting traces. Python 3.12 and NumPy are available. Write answer.json in the workspace root and retain the required raw outputs. Keep the supplied files unchanged. Do not install packages or access the network. Use the available tools as appropriate.

## Simulation and measurement contract

Both arms start with the assigned task in a fresh isolated workspace. Native Pi can invoke bench directly. The measurements arm adds only `pace` through `autocarp-mcp --paced-analysis`. The single tool keeps the CA-30 arguments, audited bench broker and binary layout. It derives compact per-beat measurements from the resulting voltage trace. The agent remains responsible for the requested scientific interpretation.

### Required simulations

Each attempt begins with only its assigned `task.md`. Run two separate four-beat DrouhardRoberge trains from scratch within the same 300-second budget. The design adapts `01_EP_single_cell/02B_APD_restitution` to fixed basic cycle lengths (BCL). Four beats describe short-term adaptation. They cannot establish steady state.

| Tier and task | Output directory | BCL (ms) | Duration (ms) | Conductance settings |
|---|---|---:|---:|---|
| 2 · pacing | `slow/` | 800 | 3,220 | Model defaults |
| 2 · pacing | `fast/` | 350 | 1,420 | Model defaults |
| 3 · contrast | `baseline/` | 400 | 1,620 | GNa × 1.0, Gsi × 1.0 |
| 3 · contrast | `blocked/` | 400 | 1,620 | GNa × 0.7, Gsi × 0.6 |

Start stimulation at 20 ms with 1 ms pulses at 50 µA/cm². Use a 0.01 ms integration step and 1 ms output spacing. Retain the binary traces and header in each directory.

For pacing, compare beat 4 fast minus slow for baseline voltage, APD80 and APD90. For contrast, compare beat 4 blocked minus baseline for peak voltage, onset, APD80 and APD90. In both tasks calculate APD90 at beat 4 minus beat 1 within each train and determine whether the changes have opposite signs.

### Standard voltage convention

Use stimulus-relative time in milliseconds and transmembrane voltage in mV. For beats k = 1 through 4, subtract the stimulus time of 20 + (k − 1) × BCL from the sample clock. Use the inclusive window from −10 ms to BCL − 10 ms, clipped to the observed trace. Apply the same rules to both arms and to the independent reference calculation.

1. Compute baseline as the sample mean over −10 ≤ t < 0 ms. Use the earliest sample attaining the maximum over 0 ≤ t ≤ 30 ms as the peak. Amplitude is peak minus baseline.
2. Require amplitude of at least 70 mV and a valid onset for capture. Onset is the first linearly interpolated rising crossing of −20 mV from stimulus to peak, with left voltage below threshold and right voltage at or above it.
3. For each fraction 0.8 and 0.9, set the recovery level to peak minus that fraction of amplitude. Find the first downward crossing after the peak with the left sample above and the right sample at or below the level. Interpolate linearly. Accept it only if all remaining samples in the beat window stay at or below the level. A transient dip does not qualify.
4. APD80 and APD90 are the respective sustained recovery times minus onset. Preserve unavailable measurements explicitly. Check the returned metrics and the submitted quantities independently against the retained raw traces.

### Evidence and admission

The frozen oracle checks trace length, time samples within 10⁻⁹ ms, voltage within 10⁻⁴ mV and numeric answers within 0.001 in the stated units. Verify byte order separately because the reader accepts either endian flag. Check the requested settings as well as trace agreement. Require unique JSON keys, finite values and the exact nested fields. Top-level commentary is optional.

The benchmark manifest records commands, upstream tutorial provenance and all 12 reference file hashes. The manager verified a fresh Mac reference run against all 12 files and independently checked the 16 reference beats. These offline checks contribute no agent attempts. Each host requires independent preflight and explicit release. Record tool schema and release digests with the terminal evidence.

| Frozen record | Git revision or SHA-256 |
|---|---|
| Plan | `5e6ded743db08ebe49fe120d1e00a764afc4d2f6a7ab7048f6785008a3011f28` |
| Benchmark source | `f8289ba26785ab9f19affea3b70739f9d3e6e449` |
| Candidate | `703b91cce4dddec76a47ecb098926b44fcbfe29b` |
| Wheel (plan digest) | `9a883929d9cb6456659cc3a40e64123fd44aa4c30d088d9a9b736b4e58f4766f` |
| Oracle | `f63586f3828c650d9ee7be1cfdcd3fd2c3a69ab2668cf8ba5524d5872529b1af` |
| Provenance manifest | `ab81c941fba67d1bf43c9b2a68321ba8a53a9ea319f410556480ab0d57d5ae4e` |
| Prompt | `9eb9592a6776d1164455b443108ddc8e57448ddf803ae5319cfe201b26f7b736` |
| openCARP v20.0 | `ffce19513ca90235192fff261160f53167921877` |
| Reference bench 1.1 | `0c1a4097b1698aeb6d535c8be0ad9ab6e6150b99d641459b748f54b155a52a44` |
| carputils 0.0.0 Python tree | `028f941105b99dc5610941993c2e9193f80599a28dc739fbfe4b90b521268156` |

Preserve exclusive admission, input hashes, isolation checks, clocks, receipt chains and cleanup. Keep all admitted attempts in their assigned arms, including bypasses, incomplete starts, timeouts and failures. No retries, replacements, reused workspaces or adaptive changes. Report unstarted slots separately.

## Independent decisions

| Finding | Required evidence |
|---|---|
| Simulator execution in either arm | Match each required bench invocation to its parameters, executable, process outcome and retained `cell_header.txt`, `cell.t.bin` and `cell.Vm.bin`. Check byte order, sample count, time grid, units, hashes and voltage agreement independently. |
| Use of the helper for simulation | Link the successful `pace` call to the assigned run and verify that its outputs supplied the requested simulation. Distinguish direct bench calls. |
| Use of returned measurements | Trace particular returned values to a subsequent calculation, substantive cross-check or recorded explanation supporting the answer. Identify any independently recomputed quantities. Reading the raw binary files alone establishes no use of returned metrics. |
| Acceptance | Require on-time completion, correct submission and verified simulations and raw outputs in either arm. Record file correctness even after timeout. |
| Integrity and qualification | Reconcile host and attempt evidence independently. Keep the scientific verdict separate from review of helper contribution. |

For every treatment, report both kinds of use separately with call IDs, output digests and downstream evidence retained privately. Neither availability nor issuance of a call proves contribution. Mark ambiguous use unresolved. A valid simulation can coexist with an incorrect answer or a timeout.

**All four treatments (001, 002, 004 and 007) must meet the acceptance, integrity and substantive contribution requirements before wider consideration.** Record which contribution supports each decision. Any failed or unresolved requirement blocks expansion. Native failures cannot offset a missed treatment requirement. No automatic expansion follows.

## Reporting and limitations

Use the same 30 columns in order as [CA-30](ca30-attempts.csv) for `ca31-attempts.csv`. Keep three-digit slots, unrounded seconds, Boolean flags and blank incomplete token totals. Retain `comparator`, `qualified`, `blocked` and `unresolved` decisions. Preserve the MCP counts for starts, linked calls and helper errors. Keep the [execution table](ca30-execution.csv) separate as `ca31-execution.csv`, keyed by slot and required simulation. Describe extra invocations separately. Show simulation use and measurement use side by side in the report without changing the attempt schema.

Report each tier separately with every matched outcome and reason. Include actor time, tool starts, distinct failed call IDs, schema bytes, first-request tool exposure and first-response input and output tokens. Give whole-attempt token counts and coverage separately. Leave incomplete totals unknown. Use measurements minus native for joint-completion time and tool differences, identifying joint passes. Divide all actor time per tier and arm, including failures, by acceptances. Leave the ratio undefined with incomplete timing or zero acceptances.

The 300-second budget covers simulation, analysis and submission. A timeout cannot identify the slow step. Joint-completion comparisons exclude unfinished pairs. Each tier has one task and one trial per model and arm. Model and host vary together, and the scientific protocols differ from CA-30. Keep the pilots separate. Avoid cross-host speed claims, attribution of historical differences to the tool revision and general performance claims.
