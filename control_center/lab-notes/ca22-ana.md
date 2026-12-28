# CA-22 · Ana feasibility and directed helper checks

**28 December 2026 · Off-score technical evidence.** These observations are separate from [CA-21](ca21-results.md). The project storage supported staging the tested inputs and writing separate outputs. No storage capacity, sustained throughput or agent speedup estimate follows from these checks.

## Archived two-probe analysis

The [offline demonstration](../stages/ca-22/index.html) used a previously recorded Niederer slab voltage slice. The wheel at `2df0429` produced identical [CSV](../stages/ca-22/traces.csv) and [PNG](../stages/ca-22/traces.png) files through the CLI and MCP stdio. The verifier checked 129,150 field samples and 60 probe values. No new simulation was needed.

The [summary](../stages/ca-22/summary.json) records 30 frames from 6 through 64 ms, sampled every 2 ms. Linear interpolation at the first upward 0 mV crossing gave arrival times of 9.573107 and 41.508533 ms for nodes 2019 and 2285. The 10.440307 mm straight-line distance divided by the 31.935426 ms delay gives **0.326919 m/s** apparent speed. This estimate depends on the probe geometry and sampled trace.

## Standalone timing checks

| Workload | Reference | Concurrent batch | Common overlap | Output check |
|---|---|---|---:|---|
| Archived helper | Four serial calls, 0.1598 s | Four workers, 0.1001 s | 0.0594 s | All eight calls reproduced the speed |
| Single cell | One run, 0.2648 s | Four runs, 0.2654 s | 0.2150 s | All 25 binary field digests matched |
| Tissue cable | One run, 1.0812 s | Two runs, 1.0673 s | 1.0601 s | All three voltage payloads matched |

Only the helper comparison used equal amounts of work in each condition. Each condition was observed once. The simulation timings include process and sandbox startup. The cell check included output writes and possible 50 ms polling granularity. Tissue audit time was excluded. A separate synthetic isolation probe used a different environment.

- **Cell.** Direct openCARP v20-0 bench build `ffce19513ca90235192fff261160f53167921877` used tenTusscherPanfilov, four stimuli at 800 ms intervals, stimulus current 60, duration 1 ms, integration step 0.01 ms and 1 ms output. The reference contained 3,201 samples through 3,200 ms. The first nonnegative frames were 2, 802, 1602 and 2402.
- **Tissue.** The first setup stopped before simulation because the legacy parameter snapshot executable was missing. The team added the pinned parser with comparison enabled. The public 1.5 cm cable used tenTusscherPanfilov, two pulses at 700 ms intervals and an end setting of 1,400.1 ms. Each saved voltage field contained 76 vertices and 1,401 frames from 0 through 1,400 ms. Every vertex had finite values and two upward zero crossings. No APD analysis was performed.

## Live Pi pilots on the archived recording

**Initial pilot.** Mistral finished normally in five model calls. Both arrivals and speed met the absolute tolerance of 1e−10. The CSV matched and the PNG matched the Ana reference digest. Its RGB pixels matched the earlier demo despite different file bytes. GPT-OSS failed after 16 completed assistant messages ending in `toolUse`. System Python encountered a Pillow native extension import error. Local PIL stubs were attempted. Only the CSV remained, with no answer or PNG. Retain this failure.

**Separate compatibility release.** The prompt specified the helper, nodes, threshold, output files and installed Pillow, and disallowed stubs. Interpreter aliases resolved to Python 3.11. Mistral, Glimmer and GPT-OSS produced verified outputs in six, seven and nine model calls respectively. All three reproduced both arrivals and speed within 1e−10 absolute tolerance. This check cannot isolate the cause of recovery, rank models or predict broad task performance.

**Placement decision.** Future work assigns Mistral, Glimmer and GPT-OSS to Ana and Gemma and Spark-backed Nemotron to Mac execution. This does not change the Mac execution record for CA-21. Separate execution and inference hosts when interpreting subsequent timing.

## Evidence pins

| Record | SHA-256 |
|---|---|
| Offline verification | `9048491ba0fdf9ba6d289befa07f0d1512f9710a3e3f85680be33fa9ace3f229` |
| Wheel | `07b565564540134f54770db308fe12567bfac396aea7d8a4e9c7abc87c46e049` |
| Helper timing, local copy | `4e2f6e77d2c6c4b7dec76fd26569a35e4cbd303dfb0b8c93ec1e81a7a614ae5c` |
| Cell audit | `4add50f1f458922146f899a151285a922822f93f18d34e8303d706bea26bd3a4` |
| Cable summary | `c156954901d67568085754db047c6b82342465c1e4275ae2c1bc9853cacbce81` |
| First pilot release | `3e3a0ee5f9af75806a01bbde0699a4359194754a0b90430e7513300db2f6f662` |
| Compatibility release | `6845366c4aa808215e38948a7c6a4f5080cb034fd79f9b844363c414419cd3c6` |
| Compatibility verification | `3fd2e5dcb58ed3f4f3fb2764e2409b15af5f8ef32e4a6783f63daa3e974a13ef` |
