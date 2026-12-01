# Phase 9 — Resource-Regeneration Profile

**Status:** Cause identified and fixed; post-fix per-invocation distribution NOT TESTED; direct
integration-step cost measured
**Historical outlier:** 4 of 57,025 invocations > 10 ms, maximum ≈ 830.7 ms (Phase 8)

---

## 1. Measured historical baseline [Phase 8 evidence]

| Metric | Value |
|---|---:|
| Resource-regeneration invocations | 57,025 |
| Invocations > 10 ms | 4 |
| Maximum | ≈ 830.7 ms |
| Server TPS | ≈ 20 |

The outlier was rare but large enough to require investigation; average TPS did not excuse it.

## 2. Source-level cause [measured by code inspection]

`ResourceRegenerationActuator.regenerateCrops` iterated 16 columns (4×4) and, for each, walked
Y from the world ceiling (~320) down to Y=48:

- approximately 16 × 272 = **4,352 block-state reads** per eligible evaluation;
- additional `getBlockState`/`setBlockState` per crop found;
- a per-evaluation `[CAUSAL-CHAIN]` INFO log in the mining/resource path amplified I/O cost when
  the log level and class were exercised.

The operation runs on the server thread during actuator evaluation. A rare world-state
combination (eligible chunk plus expensive column reads, possibly amplified by logging or
allocation) matches the observed shape: many cheap calls, occasional large wall-clock tail.

**Interpretation:** this is a cause supported by the code path and the Phase 8 timing shape. It
is not a claim that the 830.7 ms sample was reproduced and attributed byte-for-byte.

## 3. Correction

- Crop scan now starts at the column's `WORLD_SURFACE` height map position instead of Y=320.
  It still scans down to Y=48 and still evaluates the same 16 columns and the same crop types.
- Hot per-evaluation INFO logging was debug-gated, so normal operation does not pay for
  formatting/I/O.
- No block-effect count, growth-step rule or eligibility threshold was changed.

## 4. Measured Phase 9 timing

### 4.1 Direct UTD integration step

The production integration loop records wall-clock `System.nanoTime()` around the modal pass over
loaded chunks. Phase 9 live runs produced **101 field summaries × 600-sample windows**.

| Statistic | Value |
|---|---:|
| Summary windows | 101 |
| Samples per window | 600 |
| Median window mean | **2.7895 µs** |
| p90 window mean | **7.389 µs** |
| Worst window mean | **15.636 µs** |
| Max window p99 | **266.673 µs** |
| Single-sample maximum | **3,031.616 µs (3.03 ms)** |

The 3.03 ms single sample occurred during a startup/world-load window; it is not attributed to
resource regeneration without evidence. Across normal windows, means are microseconds and p99 is
tens of microseconds.

### 4.2 Resource-regeneration invocation distribution

| Required metric | Status |
|---|---|
| Invocation count | NOT TESTED post-fix (semantic telemetry records evaluations, not durations) |
| Min/median/p90/p95/p99/max duration | **NOT TESTED post-fix** |
| Counts >1/5/10/50/100 ms | **NOT TESTED post-fix** |
| Direct integration-step duration | **MEASURED** (Section 4.1) |

The production JAR does not expose a per-invocation resource-regeneration timer, and Phase 9 did
not add one late in the release cycle. Therefore the post-fix actuator distribution is explicitly
**NOT TESTED**, not inferred from the integration-step numbers.

### 4.3 Server-thread responsiveness during the soak

The soak server logged a FIELD line every 20 ticks. Across the measured session:

- 727 FIELD lines;
- tick delta per line exactly 20;
- mean tick rate **20.00 TPS**;
- maximum wall gap between FIELD lines **1 s**;
- no gap ≥ 3 s.

This rules out a recurrent multi-hundred-millisecond stall visible at one-second log resolution.
It does not resolve sub-second stalls and is not a substitute for the missing per-invocation
distribution.

## 5. Severe-stall assessment

- No Phase 9 recurrence of an 800 ms-class stall was observed in the live logs.
- No `OutOfMemoryError`, crash, `hs_err_pid` or kernel OOM evidence appeared.
- The one 3.03 ms integration sample is far below the historical 830.7 ms outlier.
- The post-fix resource-regeneration tail remains unmeasured; this is a known evidence gap.

## 6. Gate assessment

| Gate | Verdict |
|---|---|
| Outlier cause identified | PASS |
| Fix preserves gameplay semantics | PASS (code inspection + tests) |
| Post-fix per-invocation distribution | **NOT TESTED** |
| Direct integration-step cost measured | PASS |
| No unexplained severe stall in soak | PASS (at log resolution) |

## 7. Measured evidence vs interpretation

**Measured:** the Phase 8 counts, the code path, Phase 9 integration timings, soak cadence.

**Interpretation:** that the vertical scan is the dominant avoidable cost and that the heightmap
bound removes it. The post-fix package lacks a distribution that would prove the tail is gone;
that gap is stated rather than papered over.

## 8. Evidence

- `evidence/reports_meta/modal_integration_timing.json`
- `evidence/logs/build_after_threshold.log` (no build warnings from this change)
- `evidence/logs/soak_hold2.log` (to be finalized after the soak)
- server `logs/utd_experiments/*/experiment.jsonl` field summaries
