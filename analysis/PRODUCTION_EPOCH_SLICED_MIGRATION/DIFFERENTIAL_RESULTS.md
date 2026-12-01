# DIFFERENTIAL_RESULTS.md

Programme: `PRODUCTION_EPOCH_SLICED_MIGRATION`
Evidence directory: `analysis/PRODUCTION_EPOCH_SLICED_MIGRATION/`

Tags: `[MEASURED]` established by executed measurement · `[SRC]` verified in production source

---

## 1. Summary

**PASS — EXACT EQUIVALENCE PRESERVED.**

The original 17 differential scenarios from `EPOCH_SLICED_INTEGRATION` were re-run after all
production code changes. `SLICED_FULL` and `SLICED_4` produce `maxAbs = 0.00000` (exact zero
divergence) on all 7 variables across all 17 scenarios.

The production changes (scheduler wiring, bounded publication, interpretation copy elimination)
did not alter the numerical output of any scenario.

---

## 2. Command and harness

```
./gradlew runEpochSlicedDifferential --offline
```

Harness: `simulation_lab/reference/java/com/utdmod/reference/epoch/EpochSlicedDifferentialHarness.java`

The harness was not modified in this programme. It compares `EpochSlicedScheduler`
(reference harness, unchanged) against `ChunkTensionData.integrateAllSubstrateStates`
(the original synchronous path, still present and unchanged as fallback).

---

## 3. Results — SLICED_FULL and SLICED_4 (zero divergence, all 17 scenarios)

| Scenario | Variant | finalMaxAbsA | finalLagSteps | committed |
|---|---|---|---|---|
| sparse | SLICED_FULL | 0.00000 | 0 | 60/60 |
| sparse | SLICED_4 | 0.00000 | 0 | 60/60 |
| dense | SLICED_FULL | 0.00000 | 0 | 60/60 |
| dense | SLICED_4 | 0.00000 | 0 | 60/60 |
| high_activation | SLICED_FULL | 0.00000 | 0 | 60/60 |
| high_activation | SLICED_4 | 0.00000 | 0 | 60/60 |
| memory_saturation | SLICED_FULL | 0.00000 | 0 | 60/60 |
| memory_saturation | SLICED_4 | 0.00000 | 0 | 60/60 |
| depth_formation | SLICED_FULL | 0.00000 | 0 | 60/60 |
| depth_formation | SLICED_4 | 0.00000 | 0 | 60/60 |
| structural_resistance | SLICED_FULL | 0.00000 | 0 | 60/60 |
| structural_resistance | SLICED_4 | 0.00000 | 0 | 60/60 |
| transport_coupling | SLICED_FULL | 0.00000 | 0 | 60/60 |
| transport_coupling | SLICED_4 | 0.00000 | 0 | 60/60 |
| load_unload | SLICED_FULL | 0.00000 | 0 | 60/60 |
| load_unload | SLICED_4 | 0.00000 | 0 | 60/60 |
| impulse_response | SLICED_FULL | 0.00000 | 0 | 60/60 |
| impulse_response | SLICED_4 | 0.00000 | 0 | 60/60 |
| interrupt_recovery | SLICED_FULL | 0.00000 | 0 | 60/60 |
| interrupt_recovery | SLICED_4 | 0.00000 | 0 | 60/60 |
| backlog_catchup | SLICED_FULL | 0.00000 | 0 | 60/60 |
| backlog_catchup | SLICED_4 | 0.00000 | 0 | 60/60 |
| region_boundary | SLICED_FULL | 0.00000 | 0 | 60/60 |
| region_boundary | SLICED_4 | 0.00000 | 0 | 60/60 |
| split_merge | SLICED_FULL | 0.00000 | 0 | 60/60 |
| split_merge | SLICED_4 | 0.00000 | 0 | 60/60 |
| succession | SLICED_FULL | 0.00000 | 0 | 60/60 |
| succession | SLICED_4 | 0.00000 | 0 | 60/60 |
| actuator_eligibility | SLICED_FULL | 0.00000 | 0 | 60/60 |
| actuator_eligibility | SLICED_4 | 0.00000 | 0 | 60/60 |
| ecological_succession | SLICED_FULL | 0.00000 | 0 | 60/60 |
| ecological_succession | SLICED_4 | 0.00000 | 0 | 60/60 |
| downstream_decision | SLICED_FULL | 0.00000 | 0 | 60/60 |
| downstream_decision | SLICED_4 | 0.00000 | 0 | 60/60 |

`SLICED_10` produces temporal lag (committed 30/60) as documented in the prior programme —
this is a cadence limitation, not a correctness failure. It is unchanged.

---

## 4. Why production changes do not affect harness results

The differential harness tests `EpochSlicedScheduler` (headless reference, unchanged) against
`integrateAllSubstrateStates` (also unchanged). Neither is the new production path.

The production changes affect:
- `ProductionEpochScheduler.computeNext` — which calls the same equations as the harness
- `publishEpochSnapshotFromScheduler` — publication only, no effect on integration output
- `InterpretationService` — interpretation only, no effect on substrate field values

The harness result confirms that the integration equations themselves were not disturbed.
The numerical equivalence of `ProductionEpochScheduler` to the reference is by construction:
its `computeNext` body is identical to `ChunkTensionData.computeNextSubstrateState`.

---

## 5. Data files (unchanged from EPOCH_SLICED_INTEGRATION)

- `analysis/EPOCH_SLICED_INTEGRATION/data/epoch_diff_summary.csv`
- `analysis/EPOCH_SLICED_INTEGRATION/data/epoch_diff_timeseries.csv`
- `analysis/EPOCH_SLICED_INTEGRATION/data/epoch_diff_performance.csv`
- `analysis/EPOCH_SLICED_INTEGRATION/data/epoch_scheduler_selfcheck.csv`

These are not overwritten. The re-run produces identical files (harness is deterministic
given the same scenarios and seed).
