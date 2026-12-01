# Performance Characteristics and Measurement

## 1. What is instrumented

Phase 9.1 adds two instrumentation layers. Neither changes simulation behaviour.

### Whole-tick MSPT — `com.utdmod.diag.TickTimeProfiler`

Registered on Fabric `START_SERVER_TICK` / `END_SERVER_TICK`. Every tick is timed; a 72,000-tick
ring buffer (one hour at 20 TPS) is kept. A `[UTD-PERF] mspt ...` line is printed every 1,200
ticks (60 s). Fields: `count`, `mean_ms`, `median_ms`, `p90_ms`, `p95_ms`, `p99_ms`, `max_ms`,
`tps`, `overrun50`, `warning100`, `sample_s`.

Definitions:

- `tps = min(20, 1000 / mean_ms)` for the reported window.
- `overrun50` = ticks longer than 50 ms (the 20 TPS budget).
- `warning100` = ticks longer than 100 ms.

### Resource-regeneration actuator — `com.utdmod.diag.InvocationProfiler`

Four recorders in `ResourceRegenerationActuator`: overall `actuate`, plus `ore`, `crop` and
`surface` sub-operations. Each keeps count, min, mean, median, p90, p95, p99, max and total
milliseconds in microseconds. A `[UTD-PERF] resource_regeneration...` block is printed every
5,000 actuator invocations.

### On-demand report

```
/utdserver perf          # current tick + actuator distributions
/utdserver perf reset    # clear windows before a measured interval
```

## 2. How to measure

1. Start the server and let the world load. Run `/utdserver perf reset`.
2. Record a baseline interval with a defined workload (idle, or a documented movement/mining
   route).
3. Run `/utdserver perf` at the end of the interval and save the raw output.
4. Restart between workloads, or explicitly reset, so windows are not mixed.
5. For a vanilla comparison, use the same world, server properties, gamerules, JVM flags,
   player/bot behaviour and duration. On vanilla, `/tick query` reports mean and P50/P95/P99.

Do not compare a UTD idle window against a vanilla stress window, or samples taken with different
CPU affinity, JVM heap or render distance.

## 3. Reporting rules used in Phase 9.1

- Startup and steady state are reported separately.
- Each result identifies experiment id, timestamp, source commit, jar hash, MC/Fabric/Java
  versions, world id, workload and sample duration.
- Percentiles are computed from the recorded samples, not estimated from a mean.
- A distribution is reported even when it is worse than expected. A code-review argument is not
  accepted as a performance measurement.

## 4. Current measurements

Phase 9.1 measurements are in
`simulation_lab/reference/phase9_1_release_closure/PHASE9_1_PERFORMANCE_REPORT.md` and its raw
subdirectories. That report separates:

- implemented instrumentation (a code fact),
- measured UTD idle and active distributions (experimental facts),
- matched vanilla comparison where performed,
- workloads that were not performed (NOT TESTED).

## 5. Practical expectations

- The dominant actuator cost in earlier phases was a vertical block scan in crop regeneration.
  It now starts at the world-surface height and stops at the first crop column, bounding reads
  to the near-surface layers.
- Actuator invocation timing is expected to be dominated by the eligibility gate (no world
  reads) when a chunk is not eligible.
- Tick cost scales with loaded chunks, player activity and the number of eligible chunks, not
  with total world size.
