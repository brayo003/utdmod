# Phase 9 — Performance Optimization

**Status:** Implemented and headlessly tested; aggregate soak measured; per-invocation post-fix
distribution not measured
**File:** `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
**Related:** `TensionEvents.java` (hot logging), `ExperimentLogger.java` (integration timing)

---

## 1. Changes [measured from source diff]

### 1.1 Heightmap-bounded crop scan

Before:

```
for each of 16 columns:
    for y = 320 down to 48:
        read block state
```

After:

```
for each of 16 columns:
    topY = world.getTopPosition(WORLD_SURFACE, x, z)
    for y = topY down to 48:
        read block state
```

- Same 16 columns.
- Same crop types (`WHEAT`, `CARROTS`, `POTATOES`).
- Same growth-step rule (`min(5, max(1, floor(potential*10)))`).
- Same age property handling and same result tri-state.
- The scan now starts at the surface instead of the world ceiling, which removes the empty
  upper-air reads on ordinary terrain.

### 1.2 Debug-gated hot logging

Per-evaluation `[CAUSAL-CHAIN]` INFO logging in the resource path is gated behind the existing
diagnostic flag. Normal operation no longer formats and writes those lines. Diagnostic runs can
still enable them.

### 1.3 Integration timing instrumentation

The existing modal integration timing records wall-clock `nanoTime` around the modal pass over
loaded chunks and reports mean/p99/max per 600 samples. Phase 9 used this already-present
instrumentation; it did not add a new production timer for the actuator.

## 2. Semantic preservation

The optimization does not:

- reduce the number of columns or crop types;
- skip eligible crops;
- change growth steps or age caps;
- change ore deposition, thresholds or cooldowns;
- change the number of world effects to make timings look better.

A crop above Y=48 but below the heightmap surface is still scanned; a crop at the surface is
scanned first. The surface query is a read, not a chunk force-load.

## 3. Tests [measured]

- `ResourceRegenerationActuatorTest` — outcome reporting, thresholds, null safety, crop scan
  behavior, heightmap-bounded path.
- `ActuatorEvaluationTelemetryTest` — telemetry fields and decision provenance.
- Full suite: **723 tests / 104 classes / 0 failures / 0 errors / 0 skipped**.

## 4. Measured performance

| Metric | Result |
|---|---:|
| Direct integration-step median window mean | 2.7895 µs |
| p90 window mean | 7.389 µs |
| Worst window mean | 15.636 µs |
| Maximum window p99 | 266.673 µs |
| Single-sample maximum | 3.03 ms (startup/world-load window) |
| Soak tick rate | 20.00 TPS |
| Maximum FIELD log gap | 3 s over the full 35.5-minute soak; the two largest gaps occurred while the graphical client JVM was launching |

Full details and the missing actuator distribution are in
`PHASE9_RESOURCE_REGENERATION_PROFILE.md`.

## 5. What is not proven

- The post-fix resource-regeneration per-invocation distribution was not captured. The claim is
  "the avoidable vertical scan and hot logging were removed", not "the 830.7 ms tail is proven
  gone".
- The 3.03 ms sample is not attributed to resource regeneration.
- The soak did not force a resource-regeneration stress period; it exercised loaded chunks and
  movement at a fixed platform.
- MSPT and tick-duration percentiles are not instrumented in this build; TPS and log cadence are
  the available server-thread measures.

## 6. Gate

| Gate | Verdict |
|---|---|
| Optimization implemented without semantic change | PASS |
| Tests pass | PASS |
| Aggregate performance measured | PASS |
| Post-fix actuator distribution | NOT TESTED |
| Severe stall reproduced | NO (not observed) |

## 7. Measured evidence vs interpretation

**Measured:** code change, test results, integration timings, soak cadence.

**Interpretation:** that the heightmap bound addresses the identified cost. The performance
claim is deliberately limited to the measured integration cost and the removed scan, not to a
proven actuator tail distribution.
