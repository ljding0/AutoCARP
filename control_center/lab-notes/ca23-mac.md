# CA-23 · Mac interim results

**Historical snapshot.** [Both hosts are now audited in the terminal report](ca23-results.md).

[Original public development plan](ca23-public.md) · [Eight verified attempts](ca23-mac-attempts.csv) · [Notebook](index.html)

**Native Pi and AutoCARP each passed 4/4 Mac attempts. No plugin adoption was observed in any of the four AutoCARP attempts.** Each recorded zero MCP calls, AutoCARP CLI calls and skill reads. The comparison measures assignment to the plugin arm. These passes provide no evidence that an agent used a helper to solve the tasks.

This interim report covers only the Mac portion of the original design. Ana evidence retrieval is blocked by lost SSH access. Its outcomes remain unknown and are excluded from this report. No attempt was replaced.

## Matched outcomes

All four pairs passed in both arms. Each model passed both tasks in each arm, and both models passed each task in each arm. There were no discordances, joint failures or timeouts. With one trial per model and task, these ceiling results cannot establish equivalence.

| Model | Task | Native slot | AutoCARP slot | Native seconds | AutoCARP seconds | Difference (s) | Tools native / AutoCARP |
|---|---|---|---|---:|---:|---:|---:|
| Gemma | Activation | 008 | 009 | 264.42 | 192.83 | −71.60 | 4 / 4 |
| Gemma | Clamp | 011 | 010 | 247.71 | 230.34 | −17.36 | 4 / 4 |
| Nemotron | Activation | 016 | 017 | 120.02 | 191.77 | +71.76 | 4 / 5 |
| Nemotron | Clamp | 019 | 018 | 182.38 | 236.29 | +53.91 | 4 / 4 |

Differences use AutoCARP minus native before rounding. AutoCARP attempts finished sooner in both Gemma pairs and later in both Nemotron pairs. All pairs qualify for the joint-success comparison.

## Mac resource coverage

| Arm | Attempt seconds | Seconds per acceptance | Tool calls | Complete token usage | Input tokens | Output tokens |
|---|---:|---:|---:|---:|---:|---:|
| Native Pi | 814.53 | 203.63 | 16 | 4/4 | 71,807 | 26,720 |
| AutoCARP | 851.24 | 212.81 | 17 | 4/4 | 205,697 | 24,667 |

Duration, tool counts and token usage cover all eight attempts. Times sum process durations. The CSV retains reported reasoning and cache fields separately. Input counts were higher in the AutoCARP arm for each pair. The records do not establish a cause or a monetary cost.

## Verification

All eight slot assignments match the original plan. Receipt hashes, file digests, automated verdicts, event hashes, durations, tool counts and usage were checked against the Mac evidence. Acceptance refers to the automated checks on supplied data.

| Record | SHA-256 |
|---|---|
| Mac completion | `7dcd4a5b418b7da29d2e39d5c1cb7494bdcb4aa8952ea29c90545b09726c7467` |
| Mac results | `df6435d58ddd20b1ca50140c9785dd5065e5beedebe2b8f57fd90b5cd28eb73f` |
