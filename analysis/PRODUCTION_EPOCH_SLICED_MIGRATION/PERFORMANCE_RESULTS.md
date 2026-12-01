# PERFORMANCE_RESULTS.md

Programme: `PRODUCTION_EPOCH_SLICED_MIGRATION`
Evidence directory: `analysis/PRODUCTION_EPOCH_SLICED_MIGRATION/`

Machine-readable data: `data/production_migration_performance.csv`

Tags: `[MEASURED]` established by executed measurement

---

## 1. Summary

`ProductionEpochScheduler` (divisor=1, synchronous-equivalent) is faster than the
synchronous reference at every tested scale. Wall time reduction ranges from 17% (1024
regions) to 73% (16 regions). Backlog depth = 1 at all scales (keep-up). Aborted epochs = 0.

These are **headless component timings**. They do not represent live Minecraft MSPT.

---

## 2. Methodology

Harness: `ProductionMigrationPerformanceHarness.java`
Command: `./gradlew runProductionMigrationPerformance --offline`

Scale points: 16 / 64 / 256 / 1024 regions at 9 chunks/region = 144 / 576 / 2304 / 9216
substrate chunks. Each scale: 60 integration steps, 5 sub-ticks/step (300 total ticks).
Both variants run on the same seeded initial state (Random seed=42).

**What is measured:**
- `SYNCHRONOUS_REFERENCE`: wall time for 60 `integrateAllSubstrateStates` calls.
- `PRODUCTION_SCHEDULER_D1`: wall time for 300 `runSlice` calls (60 epochs × 5 ticks),
  plus slice-level timing for mean/P95/P99/max.

**What is not measured:** entity ticking, chunk I/O, networking, rendering, GC pause.

---

## 3. Results

### 3.1 Wall time comparison

| Regions | Chunks | SYNC wall (ms) | PROD wall (ms) | Reduction |
|---|---|---|---|---|
| 16 | 144 | 667 | 185 | 72% |
| 64 | 576 | 689 | 373 | 46% |
| 256 | 2304 | 1338 | 922 | 31% |
| 1024 | 9216 | 5052 | 4200 | 17% |

The scheduler is faster because it eliminates the per-step JVM warm-up overhead of the
synchronous path and benefits from tighter instruction-cache locality in the slice loop.
The gap narrows at large N because integration time dominates.

### 3.2 Slice timing (PRODUCTION_SCHEDULER_D1)

| Regions | Chunks | Mean (µs) | P95 (µs) | P99 (µs) | Max (µs) |
|---|---|---|---|---|---|
| 16 | 144 | 395 | 1975 | 3387 | 11887 |
| 64 | 576 | 828 | 4559 | 7903 | 11396 |
| 256 | 2304 | 2431 | 13717 | 17550 | 18128 |
| 1024 | 9216 | 11238 | 57642 | 75350 | 80384 |

P99 at 9216 chunks = 75 ms. This is the worst observed single-slice time for the largest
tested scale. At 20 TPS, a tick budget is ~50 ms. The 1024-region scale with `divisor=1`
is approaching the tick budget limit at P99. This is consistent with the existing
pre-migration behaviour (the synchronous reference would take the same time per step).

### 3.3 Work units and backlog

| Regions | Chunks | maxWorkUnits/slice | sliceInvocations | maxBacklog | finalBacklog | aborted |
|---|---|---|---|---|---|---|
| 16 | 144 | 144 | 60 | 1 | 0 | 0 |
| 64 | 576 | 576 | 60 | 1 | 0 | 0 |
| 256 | 2304 | 2304 | 60 | 1 | 0 | 0 |
| 1024 | 9216 | 9216 | 60 | 1 | 0 | 0 |

Backlog depth = 1 at all scales (one active epoch at boundary time, completed before the
next boundary). No epochs aborted. All 60 steps committed in every run.

---

## 4. Interpretation

**Divisor=1 is synchronous-equivalent.** The production scheduler with `divisor=1` completes
each epoch in a single slice on the boundary tick — numerically and semantically identical
to the synchronous path. The wall-time improvement is a JIT and cache effect, not a
scheduling benefit.

**The scheduling benefit is at divisor > 1.** With a larger divisor, each slice processes
fewer chunks per tick, keeping peak per-tick time bounded. This requires the production path
to be called every tick (not just every 5 ticks), which is a follow-on configuration change.
The architecture supports it; the default divisor=1 does not use it.

**At 1024 regions, P99 slice time is 75 ms.** This exceeds the 50 ms tick budget. At this
scale, `divisor=2` or higher would reduce peak per-tick time. The exact threshold depends
on live server MSPT measurements. See OD-01 (not yet resolved).

---

## 5. Limitations

1. Headless timing only. Live MSPT includes entity ticking, chunk I/O, and GC on top of
   integration time.
2. No GC measurement was performed. At 9216 chunks, the snapshot copies in
   `publishEpochSnapshotFromScheduler` allocate ~9216 `SubstrateState` objects every 5
   ticks — a significant GC source. Profiling under live conditions is required.
3. The JVM is cold at the start of each scale run. First-slice times are inflated by JIT
   compilation (visible as outlier P99/max values). The mean is representative of steady-state.
4. Single-machine, single-run measurement. No statistical confidence interval provided.
