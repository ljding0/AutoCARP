# CA-24 · Offline recording-only fixture

This scripted Pi 1.9.0 check used follow-up candidate `a580eaf80644baba5e7cac858fc160c90314c79a` and wheel SHA-256 `09b53735d4f84565ee72ee257c789416665df9fcaf5b9afd4f4f0cc1f7f52ce9`. The [pilot](ca24-results.md) retained candidate `33f9017` and its frozen schedule. This fixture contributes no attempts to the expansion decision.

| Configuration | Tools exposed | First request body (bytes) |
|---|---:|---:|
| Native Pi | 4 | 5,542 |
| Full plugin with skills | 25 | 42,450 |
| Opt-in recording-only | 5 | 6,178 |
| Full plugin restored | 25 | 42,450 |

Direct file sizes matched the scripted log. Recording-only exposed the four native tools plus the measurement helper. The verifier confirmed the expected trace mean and activation time, rejection of an unsupported operation and restoration of the full tool list. These byte counts describe request size only. They establish no live performance, adoption, token or latency effect.
