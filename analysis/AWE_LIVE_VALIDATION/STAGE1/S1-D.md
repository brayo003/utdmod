# S1-D — Baseline performance measurement

**Stage:** 1 (Runtime smoke tests)
**World:** `WORLD_A` (`world_a`, seed `awe_live_stage1_20261121`)
**Date:** 2026-11-21 (UTC)
**Instrument:** `/utdserver perf` (`TickTimeProfiler`), reset immediately before
each window; window length measured with `/time query gametime`.

This is a **measurement**, not a pass/fail gate. The campaign (OD-01) forbids
inventing a numeric MSPT threshold; the numbers are reported for owner review.

---

## No-player baseline

Procedure: server up, no client connected, `perf reset`, wait for +100 game
ticks, read `perf`.

```
BASELINE_NO_PLAYER start_tick=4162 end_tick=4263 delta=101
mspt count=101 mean_ms=1.606 median_ms=1.486 p90_ms=2.386 p95_ms=2.488
     p99_ms=2.650 max_ms=3.971 tps=20.000 overrun50=0 warning100=0 sample_s=5.1
```

| Metric | Value |
|---|---|
| Window | 101 ticks (≈5.1 s) |
| Mean MSPT | 1.606 ms |
| Median MSPT | 1.486 ms |
| p90 | 2.386 ms |
| p95 | 2.488 ms |
| p99 | 2.650 ms |
| Peak (max) MSPT | 3.971 ms |
| TPS | 20.000 |
| Overruns >50 ms / >100 ms | 0 / 0 |

**BASELINE_MSPT (no player): median 1.486 ms, peak 3.971 ms.**

---

## One-player baseline

Procedure: client `AWEAgent` connected and idle at chunk (17,−3); chunks around
the player allowed to settle; `perf reset`; wait for +100 game ticks; read
`perf`.

```
BASELINE_ONE_PLAYER start_tick=7121 end_tick=7221 delta=100
mspt count=101 mean_ms=9.508 median_ms=9.034 p90_ms=12.592 p95_ms=13.705
     p99_ms=18.555 max_ms=19.409 tps=20.000 overrun50=0 warning100=0 sample_s=5.1
```

| Metric | Value |
|---|---|
| Window | 100 ticks (≈5.1 s) |
| Mean MSPT | 9.508 ms |
| Median MSPT | 9.034 ms |
| p90 | 12.592 ms |
| p95 | 13.705 ms |
| p99 | 18.555 ms |
| Peak (max) MSPT | 19.409 ms |
| TPS | 20.000 |
| Overruns >50 ms / >100 ms | 0 / 0 |

**BASELINE_MSPT (one player): median 9.034 ms, peak 19.409 ms.**

---

## Notes

- The one-player window includes chunk streaming and entity ticking around the
  newly connected client, which is why it is higher than the idle-server
  baseline. TPS remained 20.000 and no 50 ms overrun occurred in either window.
- The client was launched with `-Xmx2G` on a host also running the 3 GB server;
  this does not affect the server-side MSPT measurement.
- These figures are the Stage 1 baseline. Later stages compare against them but
  do not convert them into a pass/fail threshold.
