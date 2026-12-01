# P3 — server tick health (idle vs active gameplay)

Method: RCON `tick query` sampled every 2 s for 60 s in each window (26 samples/window).
`tick query` reports a 100-tick rolling window: mean tick time, P50/P95/P99 and target TPS.
The active window ran real Baritone `#mine spruce_log`; the idle window had the player
stationary.

| Metric | Idle | Loaded (real mining) |
|---|---:|---:|
| Samples | 26 | 26 |
| Target TPS (all samples) | 20.0 | 20.0 |
| Mean tick time, average | 7.70 ms | 8.87 ms |
| Mean tick time, worst sample | 8.9 ms | 13.8 ms |
| P50, average | 7.09 ms | 7.84 ms |
| P95, worst sample | 15.4 ms | 33.4 ms |
| P99, worst sample | 49.3 ms | 52.3 ms |

No sample fell below 20 TPS. Active mining raised mean tick time by ~1.2 ms and the worst
P99 by ~3 ms, but stayed far below the 50 ms budget (worst mean 13.8 ms). **P3 PASS.**

Caveat: `tick query` is vanilla's 100-tick window, not a long-run histogram; the server also
emitted its own 1-hour `[UTD-PERF]` windows (mean 7.6–8.9 ms, p99 24.8–25.0 ms) which agree
with the sampled result. Client-side frame rate is not part of P3 (client was deliberately
capped at 20 FPS for host stability).

Raw: `60_PERFORMANCE/P3_idle.json`, `P3_loaded.json`.
