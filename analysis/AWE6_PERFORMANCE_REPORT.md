# AWE-6 — Performance Report

**Stage:** AWE-6 — Persistence and Dormant Evolution
**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Date:** 2026-11-19
**Evidence:** `analysis/AWE6_VALIDATION/performance.csv` (machine-readable)

---

## 1. Scope and method

This report measures the **headless production operators** only:

- `DormantEvolution.plan` — pure arithmetic;
- `DormantEvolution.step` — the production `EnvironmentalProcess` + `SuccessionProcess` slices;
- full catch-up drains for 1 h, 24 h, and 7 d of simulated dormancy;
- a returning-region fan-in of 1 / 16 / 64 / 256 units;
- serialized unit size.

Each timed call is preceded by up to 1,000 warm-up iterations. Timings are `System.nanoTime()`
deltas on the build host's JVM. They are **not** a Minecraft tick-time measurement and are not a TPS
claim. No block I/O, chunk I/O, NBT file I/O, or entity/lighting work is included.

Caveat: the timed states are reused across iterations, so long runs saturate; per-slice cost is
therefore reported as a range (steady-state lower bound to first-run cost), not a single constant.

---

## 2. Bounds being measured

| Bound | Value |
|---|---|
| AWE-2 active horizon | 30 simulated s (unchanged) |
| Dormant slice | 0.5 s |
| Work per invocation | 120 simulated s |
| Slices per invocation | 240 |
| Ticks per invocation | 2400 |
| Invocations per unit per tick | 1 |
| Retained local units (hard cap) | 32768 |

A dormant interval is drained at ≤120 s per invocation. A 7-day absence therefore needs at most
5,040 invocations for one unit — but only one invocation runs per unit per *loaded* tick, so a
returning chunk cannot spend an unbounded budget in one tick.

---

## 3. Measured results

| Workload | Iterations | Elapsed | Per operation | Unit |
|---|---:|---:|---:|---|
| `plan` for a 1 h interval | 1,000,000 | 7.13 ms | **7.1 ns** | plan call |
| One 0.5 s production slice | 20,000 | 33.7 ms | **1.69 µs** | slice |
| Maximum catch-up invocation (240 slices, 120 s) | 200 | 46.1 ms | **0.23 ms** | invocation |
| Full 1 h catch-up (30 invocations) | 30 | 6.45 ms | 0.21 ms | invocation |
| Full 24 h catch-up (720 invocations) | 720 | 115.5 ms | 0.16 ms | invocation |
| Full 7 d catch-up (5,040 invocations) | 5,040 | 827.9 ms | 0.16 ms | invocation |
| 1 returning region (max catch-up each) | 1 | 0.18 ms | 0.18 ms | region |
| 16 returning regions | 16 | 2.32 ms | 0.14 ms | region |
| 64 returning regions | 64 | 9.79 ms | 0.15 ms | region |
| 256 returning regions | 256 | 38.5 ms | 0.15 ms | region |
| Serialized `LocalEcologyState` | 1 | — | **344–352 bytes** | uncompressed NBT |

Steady-state per-slice cost derived from the long runs is ≈0.67–0.90 µs; the isolated 0.5 s slice
benchmark is ≈1.7 µs. The spread is state- and JIT-dependent, so the conservative planning figure is
**≤2 µs per slice**.

---

## 4. Interpretation

### 4.1 Per-invocation cost is bounded

The operator cannot do more than 240 slices per call, regardless of how long the chunk was absent:

\[
T_{\text{invocation}} \le 240 \times T_{\text{slice}} \approx 0.15\text{–}0.23\ \text{ms}
\]

A `derivative × Δt` design would make cost grow with absence. This one does not: 1 h, 24 h and 7 d
dormancy have the same per-invocation cost; only the number of deferred invocations changes.

### 4.2 Tick budget

At 20 TPS a tick is 50 ms. One maximum catch-up invocation is ≈0.3–0.5 % of a tick. Even 256 units
all returning at once cost ≈38 ms in this benchmark, which is under one tick but close enough that
**real TPS behaviour must be measured live** rather than inferred here. The live workload also
includes chunk loading, block scans, and the AWE-4/AWE-5 work this benchmark excludes, so the
headless figure is a lower bound on real cost.

### 4.3 Mitigations already in the design

- The AWE-2 cadence gate still admits at most one step per 20 ticks per unit.
- A returning unit drains at most 120 s per invocation; the rest waits for later ticks.
- Only units in *selected, loaded* regions are reached; the round-robin still runs every 4 ticks.
- The hard cap bounds the number of retained units (32768) and therefore the worst-case fan-in.

---

## 5. Persistence cost

- One unit is ≈344–352 bytes uncompressed NBT (352 with a disturbance record). It is written inside
  the existing `RegionPersistentState` gzip file, not a new file.
- `tbase` adds 1 int per unit (4 bytes uncompressed). It is the only new persisted field.
- The local-unit list is capped at 32768 on both write and read, so the durable file has a fixed
  upper bound independent of exploration history.
- Retention now keeps initialized units in memory longer. This trades memory for history; the hard
  cap bounds the trade. Uninitialized cache entries are still evicted after 6000 ticks.

No serialization benchmark was run for the full region file because it depends on live region
counts. The per-unit size is the honest bound.

---

## 6. What this report does not claim

1. **No TPS/MS PT claim.** No Minecraft server was launched.
2. **No live chunk I/O.** Real unload/reload and world-save latency are `NOT EXERCISED`.
3. **No allocation or GC measurement.** Only wall-clock operator time.
4. **No multi-world contention.** The benchmark is single-threaded, as the production tick path is.
5. **No cross-host portability.** Absolute numbers are host/JVM specific; the *bounds* and the shape
   of the cost curve are the durable result.

---

## 7. Reproduce

```bash
./gradlew runAwe6Validation --offline
column -s, -t analysis/AWE6_VALIDATION/performance.csv
```

`performance.csv` records the exact iteration counts and nanosecond totals produced by the run, and
`performance.csv.sha256` is regenerated with the file.
