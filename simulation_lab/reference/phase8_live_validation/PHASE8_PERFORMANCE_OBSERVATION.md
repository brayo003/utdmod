# PHASE 8 PERFORMANCE OBSERVATION

**Status:** Passed (no measurable throughput degradation)
**Environment:** 1 player, ≤17 integrated chunks, `-Xms1G -Xmx2G`, Java 17

This is an **observation**, not a benchmark: one host, one player, no baseline comparison build,
no tick-duration profiler. It answers "does UTD visibly degrade the server?" — nothing stronger.

---

## 1. Server throughput

TPS obtained from `time query gametime` deltas (vanilla advances gametime 1:1 with ticks).

| Condition | Samples | TPS range | Mean |
|---|---|---|---|
| Idle (no player) | 12 intervals × 5 s | 19.89 – 20.08 | ≈20.02 |
| Loaded (bot holding chunks, 17 integrated) | 8 intervals × 5 s | 19.89 – 20.09 | ≈20.02 |

- No interval fell below 19.89 TPS.
- The 19.89/20.08 alternation is sampling quantisation (105 or 106 ticks per ~5.28 s wall
  interval), not micro-stutter.
- `max chunks_scheduled` in `integration_step` records: **17** (run 2 and run 3), versus 2 in
  run 1's smaller test area. The field cost scaled with 17 chunks without moving TPS outside the
  quantisation band.

**Measurement limitation:** `integration_step` records contain `chunks_scheduled` but **no
duration field**, so per-step cost could not be measured directly. TPS is the only throughput
proxy available without adding instrumentation (which was out of scope).

---

## 2. Memory and CPU

| Metric | Value |
|---|---|
| JVM RSS, first loaded sample | 2,354.8 MB |
| JVM RSS, steady state | 2,361.5 – 2,362.1 MB |
| RSS growth across 40 s of load | ≈ +7 MB (0.3%) |
| Heap flags | `-Xms1G -Xmx2G` |
| Process CPU under load | 34–66% of one core |

RSS sits slightly above `-Xmx2G` because it includes metaspace, code cache, thread stacks and
direct buffers; no leak is implied by a +7 MB drift over 40 s. A longer soak would be needed to
say anything about steady-state retention.

`psutil.Process.cpu_percent` is per-process, so 100% = one full core. The 65.6% sample coincides
with chunk loading on player join (the first sample reads 0.0% because `cpu_percent` needs a prior
sample).

### 2.1 Disclosure: first idle sampling used the wrong PID

The first idle pass selected PID `247412`, which is the **tmux wrapper**, not the JVM (RSS
3.9 MB, CPU 0.0%). Those numbers were discarded. The measurements above come from re-running
against the real JVM (`pgrep -f '^/usr/lib/jvm/.*/java .*fabric-server-launch.jar'` → PID
`247413`, RSS 2,294.6 MB at discovery). The discarded pass is recorded here so the corrected
figures are not mistaken for a suspiciously small footprint.

---

## 3. Actuator execution cost

Run 3, 57,025 invocations per actuator (1 player, 17 chunks):

| Actuator | Mean | p50 | p95 | p99 | Max | >10 ms |
|---|---|---|---|---|---|---|
| `grass_wear` | 50.1 µs | 38.6 µs | 108.6 µs | 165.7 µs | 7.24 ms | 0 |
| `resource_regeneration` | 347.2 µs | 272.6 µs | 689.7 µs | 990.1 µs | **830.7 ms** | 4 |
| `settlement_structure` | 1.7 µs | 0.9 µs | 5.4 µs | 13.9 µs | 0.79 ms | 0 |
| `village` | 2.9 µs | 2.0 µs | 7.3 µs | 16.5 µs | 1.20 ms | 0 |
| `mob_behavior` | 4.0 µs | 2.6 µs | 10.8 µs | 25.7 µs | 1.81 ms | 0 |
| `particle_visual` | 1.2 µs | 0.5 µs | 3.4 µs | 11.9 µs | 1.18 ms | 0 |

Run 2 for comparison: `grass_wear` mean 54.6 µs / p95 113 µs / max 7.19 ms;
`resource_regeneration` mean 387.8 µs / p95 790 µs / max 87.0 ms. The two runs agree on the
typical cost, so the distribution is stable across restarts.

### 3.1 The 830.7 ms outlier

- 4 of 57,025 `resource_regeneration` invocations exceeded 10 ms — **0.007%**.
- The maximum (830.7 ms) is ~2,400× the median. It is consistent with a chunk-load / worldgen
  stall inside the ore-placement path (height search + `setBlockState` on a loading chunk), not
  with routine operation.
- It did not move TPS: the sampling window containing it still reported 19.89–20.09 TPS, because a
  single ~0.8 s freeze is absorbed within one second-scale interval and does not shift 5 s deltas
  appreciably.
- It is recorded as a **tail-latency risk** for future profiling, not as a regression. No
  optimisation was applied during Phase 8, because that would change production behaviour.

---

## 4. Lifecycle timings

| Operation | Duration |
|---|---|
| First cold boot (worldgen + spawn prep) | 74.49 s |
| Second boot | 26.34 s |
| Third boot (warm on-disk chunks) | 12.82 s |
| `save-all flush` | < 1 s reported; level save completed before reply |
| `/stop` full save | **≈3 s** (17:31:12 → 17:31:15) |

The clean stop wrote all three dimensions and reported `All dimensions are saved`, so the 3 s is a
complete save, not a partial one.

---

## 5. What this report does **not** claim

- No comparison against vanilla-without-UTD, so it does not quantify UTD's overhead in isolation.
- No memory-leak conclusion; 40 s is far too short and GC was not instrumented.
- No multi-player or high-chunk-radius scaling.
- No client-side FPS or rendering measurement (graphical client not launched).

---

## 6. Verdict

**Passed** for the stated conditions: ~20 TPS idle and under load with 17 integrated chunks,
stable RSS, 34–66% of one core, typical actuator cost 1–350 µs. One 830 ms tail outlier in
`resource_regeneration` is documented as a profiling lead.
