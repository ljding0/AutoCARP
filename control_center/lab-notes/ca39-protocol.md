# CA-39 · Mistral development protocol

CA-39 starts with one lab-hosted Mistral 5 Flash profile on one serial lane. It compares three configurations on four previously exposed workflows. The twelve planned attempts form two six-attempt blocks. Block 1 is frozen for the Mac serial lane. Block 2 remains a proposal. [CA-38 interpretation](ca38-interpretation.md)

## Arms and common inputs

| Arm | Configuration |
|---|---|
| Native | Native Pi with the base tools, simulator and Python |
| Incumbent | The CA-38 installed package with its default exposure |
| Candidate | The offline-verified package with compact routing, execution, analysis and delivery surfaces |

Use the same task bytes, visible output contract, prompt, Mistral profile, host and simulator access across the arms for a workflow. Ordinary discovery is common across arms. Before release, pin task and grader hashes, profile and host, package and startup exposure, limits, reference evidence, and the approved order. Capture the actual first request to confirm exposure.

The common contract gives required answer keys and nesting, units, workspace files, and evidence and deadline requirements. Check structural delivery and scientific acceptance separately. Independently reproduce the exposed workflows through direct and installed paths before release. The candidate must preserve the requested configuration and provide an exact native route when its focused interface cannot execute the protocol.

## Proposed blocks and order

| Block | Exposed workflow | Role | Arm order | Seconds per attempt |
|---|---|---|---|---:|
| 1 | CA-32 supported pacing | Supported cell execution with linked measurements and file delivery | Native → Candidate → Incumbent | 300 |
| 1 | CA-21 voltage-clamp I–V with CA-22 clarifications | Exact native fallback and analysis | Incumbent → Candidate → Native | 360 |
| 2 | CA-21 Niederer convergence with CA-22 clarifications | Tissue execution | Candidate → Incumbent → Native | 600 |
| 2 | CA-21 O’Hara hERG block with CA-22 clarifications | Conductance and peak-window conventions | Native → Incumbent → Candidate | 360 |

The proposed actor ceilings are 33 minutes for block 1 and 48 minutes for block 2. Setup, offline controls and review require separate time. Preserve the proposed 300-second checkpoint on longer tasks. Each workflow receives one attempt per arm. [CA-32 protocol](ca32-pilot.md) · [CA-21 replication records](ca21-results.md) · [CA-22 clarifications](../../evaluation/ca22/README.md)

## Release and reporting

Each block requires independent review of the applicable host paths and plan plus explicit release. Before block 2, audit all six block 1 assignments and record every failure. Require a verified candidate delivery with linked helper contribution on supported pacing, a verified exact fallback execution on voltage clamp, and independent clearance of the remaining offline paths. Preserve started slots and their outcomes. If a gate fails, reproduce the failing step offline and record any later revision as a separate cohort.

For each slot record the first verified simulation route, exact execution and provenance, measurement validity, helper contribution, complete file time, normal exit and frozen acceptance. Distinguish successful tool responses and verified contribution to the deliverable. Exact native fallback can earn acceptance under the same scientific and delivery checks.

Report candidate versus native and candidate versus incumbent separately by workflow and block. Retain all assigned attempts, including timeouts, nonuse and incomplete submissions. Report actor seconds, tool calls, first-request exposure and complete input plus output tokens with arm and paired coverage. Show cache fields separately when recorded. Give eligible time and token contrasts for all matched pairs and for joint passes, with missing totals left blank.

The four exposed workflows support development diagnosis. A fresh independent cohort is needed to evaluate a release claim.

## Block 1 offline verification

The pinned model listing matched Mistral 5 Flash. The official Mac preflight passed all six assignments under frozen plan `15af598b23fec9ad819b21391e7b15a2192390231a10fe5bbf0e8c00723473bd` and preflight `a0a4ba80bf03450e591fd60c4f2c52bc092e84d6d8df92accfac25ac6acf95d7`. Independent review matched all six startup receipts and replayed all six complete attempts through scripted Pi responses, with 18 real simulations and 66 matching required file hashes. All six answers passed independent grading.

The reviewer found a timeout cleanup error after the Pi root had already exited. The corrected supervisor retained terminal evidence in all nine cutoff controls, including timely delivery before timeout. The reporting check leaves whole-attempt tokens blank when active turns lack provider accounting. No scored requests were issued. [Offline product demo](../stages/ca-39/product-offline.html)
