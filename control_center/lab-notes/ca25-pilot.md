# CA-25 · Recording-only development pilot

**29 December 2026 · Prospective protocol · CA-25-public-v1** · [Evidence index](evidence.md) · [CA-24 results](ca24-results.md)

Can the lightweight configuration support a correct, completed answer with a verifiable contribution from the measurement helper? Compare it with native Pi and full AutoCARP on fresh attempts using the two previously exposed CA-24 packets. Each tier has **one exposed task and one observation per model and arm**. Four matched sets of three attempts give 12 slots.

## Arms and fixed conditions

All arms use Pi 1.9.0 with read, write, edit and bash. Verify the intended tool exposure separately from actual use.

| Plan arm | Configuration | Total tools |
|---|---|---:|
| native | Four base tools | 4 |
| autocarp | Full AutoCARP skills and 21 MCP tools alongside the base tools | 25 |
| lightweight | No AutoCARP skills. Only `mcp__autocarp__measure` added through workspace-local `autocarp-mcp --recording-only` | 5 |

Each attempt has 300 seconds, 120 tool calls and a repeated-call cap of eight. No retries. Both hosts use the same task files, oracle and prompt as [CA-24](ca24-pilot.md).

> Read task.md and analyze the supplied files in the current workspace. Complete the task exactly as specified and write answer.json in the workspace root. Do not modify the inputs. No simulations, network access or package installation. Use the available tools as appropriate.

## Frozen order

Read each row from left to right. Slot IDs identify trial 1 within each host schedule.

| Model and host | Tier and task | First | Second | Third |
|---|---|---|---|---|
| Mistral on Ana | 2 · transfer | 000 native | 001 autocarp | 002 lightweight |
| Mistral on Ana | 3 · restitution | 003 lightweight | 004 native | 005 autocarp |
| Gemma on Mac | 2 · transfer | 006 lightweight | 007 autocarp | 008 native |
| Gemma on Mac | 3 · restitution | 009 autocarp | 010 native | 011 lightweight |

## Decision rule

**All four lightweight slots (002, 003, 006, 011) must individually satisfy all three conditions before wider consideration.** The manager independently audits each condition. Record the supporting evidence and any uncertainty per slot.

1. **Acceptance.** The attempt finishes within the frozen rules and passes the pinned oracle. Report artifact correctness separately. A correct saved answer at timeout remains a timeout.
2. **Substantive use.** Trace a successful measurement call from the supplied input through its returned value to a calculation, comparison or decision in the submitted answer. Identify the specific contribution and any work performed directly by the agent. Discovery, a skill read, an attempted call or a post-write existence check alone cannot qualify.
3. **Integrity.** Verify the released assignment, tool and skill configuration, input hashes, isolation, allowed actions, limits, cleanup and evidence chain. Document interruptions and deviations.

Any failed or unresolved condition blocks expansion. Retain all 12 assignments, including errors, bypasses, timeouts, interruptions and invalid attempts. Flag missing evidence explicitly. Preserve original verdicts without replacement, imputation or best-run selection. Comparator outcomes cannot offset a failed lightweight condition.

## Reporting before interpretation

- **Separate Tier 2 and Tier 3.** Show both model-level triplets and acceptance out of two per arm within each tier. Report completion, saved-answer correctness, timeouts, observed helper use, substantive contribution and integrity separately. Describe discordances within each matched set. The four-slot decision is the only cross-tier assessment.
- **Resources.** Record elapsed seconds, tool calls, distinct failed call IDs per attempt, skill reads, helper names, calls, errors and bypasses. For each tier and arm include all attempt time, even failures, in seconds per acceptance when timing is complete and at least one attempt passed.
- **Joint completions.** Within each model and tier, report elapsed and tool differences for lightweight minus native, lightweight minus full and full minus native when both attempts finished. Show acceptance alongside completion and identify joint passes separately. Give eligible counts and leave unmatched contrasts unavailable.
- **Tokens.** Report input and output separately for the first model request and for the whole attempt, with coverage for each measure by tier and arm. Use the first request’s own reported usage, never a later substitute. Count each assistant response once. Keep cache and reasoning fields separate without double counting. Leave incomplete totals unknown. The [offline fixture](ca24-fixture.md) measured bytes, which cannot substitute for token counts.
- **Scope.** Keep these observations separate from CA-24, where both Gemma restitution attempts timed out despite correct artifacts and no treatment demonstrated substantive use. Model and host vary together. Configuration changes affect both skill exposure and tool inventory. The design cannot isolate their individual effects, estimate repeatability or support calibration, breadth, held-out or generalization claims.

## Frozen evidence

The plan pins model profiles, prompt, task file hashes, budgets and all assignments. The benchmark files and oracle match the CA-24 packet hashes. Append release and terminal audit identifiers when available.

| Record | Git revision or SHA-256 |
|---|---|
| Plan | `2ced0fcd9dfc97aa6b235300d1d102b9513ad72b382339c6526bb5c3b4187057` |
| Source | `6c35bd3b929986ae6172f09049c05562c9dd294e` |
| Candidate | `a580eaf80644baba5e7cac858fc160c90314c79a` |
| Wheel | `09b53735d4f84565ee72ee257c789416665df9fcaf5b9afd4f4f0cc1f7f52ce9` |
| Oracle | `abce8a4f1ec04c239302a8c08ff3b5fbfda760f447290e2d3edb171219c5c2bc` |
