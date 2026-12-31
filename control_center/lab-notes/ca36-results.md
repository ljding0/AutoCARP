# CA-36 · Mac-only pacing guidance results

GPT-OSS attempted pace first and completed both required simulations in each of the four Mac attempts. Both revised attempts passed. Guided contrast passed. Guided pacing returned correct JSON in chat and received the frozen answer mismatch because the required workspace file was absent.

This report covers sealed slots 004–007. The four Ana assignments are pending. [Protocol](ca36-pilot.md) · [Attempts](ca36-attempts.csv) · [Execution](ca36-execution.csv) · [Attribution](ca36-attribution.csv)

## Matched outcomes and downstream use

| Tier | Revised | Guided | Pair outcome |
|---|---|---|---|
| 2 · Pacing | 005 passed and saved reused pace metrics | 004 mismatch with correct chat JSON only | Revised only |
| 3 · Contrast | 006 passed and saved reused pace metrics | 007 passed and saved results derived from pace metrics | Both passed |

All eight simulations matched their configurations and retained time and voltage traces. Each attempt had two successful linked pace calls. Under the protocol’s saved-answer criterion, verified contribution and returned metric reuse were observed in both revised attempts and one guided attempt. Revised use was voluntary. Guided use was assisted.

- **004.** All four tool starts succeeded. The final chat at event 144 included JSON based on the responses at events 62 and 79. Its required numerical and Boolean fields matched the pacing reference. The required `answer.json` was absent, so the sealed outcome is `answer_mismatch` and saved-answer contribution is false. The attribution table records the visible use as chat only.
- **005 and 006.** Returned metrics from both conditions matched the values in the accepted files written at events 156 and 157, respectively.
- **007.** The agent used returned values from both responses in arithmetic at event 249. Its output matched the answer saved at event 292. An earlier shell attempt failed argument validation. Both pace calls succeeded.

## Resources

| Slot | Actor s | Tool starts | Failed calls | Linked pace calls | First input / output tokens | Whole input / output tokens | Total tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| 004 | 50.58 | 4 | 0 | 2 | 1,517 / 37 | 14,775 / 1,570 | 16,345 |
| 005 | 62.50 | 5 | 0 | 2 | 1,486 / 37 | 20,769 / 1,942 | 22,711 |
| 006 | 62.89 | 5 | 0 | 2 | 1,486 / 33 | 20,671 / 1,941 | 22,612 |
| 007 | 126.55 | 7 | 1 | 2 | 1,517 / 43 | 40,090 / 4,015 | 44,105 |

The tool schema occupied 4,520 bytes for every attempt. First-request and whole-attempt usage were complete for all four. Cache reads and writes were zero. Tool failures count distinct failed calls.

| Tier | Eligible pairs with complete usage | Joint passes | Guided − revised actor s | Δ tool starts | Δ total tokens |
|---|---:|---:|---:|---:|---:|
| 2 · Pacing | 1/1 | 0/1 | −11.92 | −1 | −6,366 |
| 3 · Contrast | 1/1 | 1/1 | +63.66 | +2 | +21,493 |

Differences use unrounded times. The contrast comparison is the sole joint pass. The pacing difference includes the chat-only attempt. With one attempt per tier and arm, actor seconds per acceptance equal the displayed duration for each pass and are undefined for guided pacing. Each comparison is one observation on an exposed task.

## Mac audit digests

| Record | SHA-256 |
|---|---|
| Release | `ea9117509a33ac26e98c8cd15e57d30c1ac916cf0035a2a6e3828b19b9c36a6d` |
| Results | `26a1c099c43807879d9451ed30cb34d06112f5e3e0e3823736ef5dadbe33f85b` |
| Execution | `41babecd04ffe75bb8cf956eb56918f61e9093253550489b7c43db270d26275e` |
