# Performance and Instrumentation (ecology)

**Status:** INSTRUMENTED · PRELIMINARY (no calibrated gameplay measurement performed)

---

## 1. Bounded scheduling

| Mechanism | Bound |
|---|---|
| Region step | exactly one region per `REGION_STEP = 4` ticks |
| Local step | exactly one local unit per that step |
| Local-unit caps | `RegionPersistentState.MAX_LOCAL_UNITS = 32768`, `ecology MAX_LOCAL_UNITS = 32768` |
| Record caps | `RegionPersistentState.MAX_RECORDS = 4096` |
| Local disturbance decay | `LOCAL_DISTURBANCE_DECAY = 0.5` |
| Neighbour sampling | ≤ `SpatialEcology.MAX_NEIGHBOURS = 4` |
| Scans | none — no full-region or full-chunk scans per tick |

## 2. Instrumentation

- Existing ecology instrumentation (per-operation timings surfaced through the shared perf path).
- `DisturbanceInterpreter.Breakdown` exposes per-step energy and per-type split for diagnostics.
- `SpatialEcology.Summary` exposes region-level aggregate condition for diagnostics.

## 3. Observed

- During the bounded preliminary smoke run, the server reached READY and the perf/command paths
  responded. No sustained ecology workload was driven (no gameplay).

## 4. Residual / gaps

- No distribution of ecological step durations under sustained multi-region activity
  (**NOT TESTED — FINAL GAMEPLAY DEFERRED**).
- All rate constants are provisional and require gameplay calibration.
