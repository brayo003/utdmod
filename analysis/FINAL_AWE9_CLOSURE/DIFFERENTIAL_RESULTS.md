# DIFFERENTIAL_RESULTS.md

Programme: `FINAL_AWE9_CLOSURE`
Evidence directory: `analysis/FINAL_AWE9_CLOSURE/`

Tags: `[MEASURED]`

---

## 1. Summary

**PASS. All 17 scenarios: SLICED_FULL and SLICED_4 maxAbs = 0.00000. Zero divergence.**

Command: `./gradlew runEpochSlicedDifferential --offline`
Run after all FINAL_AWE9_CLOSURE production changes (BoundedInterpretationScheduler wiring,
InterpretationService refactor, TensionServerTick changes, TickBudget PUBLICATION addition).

---

## 2. Results (SLICED_FULL and SLICED_4 — exact zero divergence)

| Scenario | Variant | maxAbsA | lagSteps | committed |
|---|---|---|---|---|
| sparse | SLICED_FULL | 0.00000 | 0 | 60/60 |
| sparse | SLICED_4 | 0.00000 | 0 | 60/60 |
| dense | SLICED_FULL | 0.00000 | 0 | 60/60 |
| dense | SLICED_4 | 0.00000 | 0 | 60/60 |
| coupled | SLICED_FULL | 0.00000 | 0 | 60/60 |
| coupled | SLICED_4 | 0.00000 | 0 | 60/60 |
| boundary | SLICED_FULL | 0.00000 | 0 | 60/60 |
| boundary | SLICED_4 | 0.00000 | 0 | 60/60 |
| multi_region | SLICED_FULL | 0.00000 | 0 | 60/60 |
| multi_region | SLICED_4 | 0.00000 | 0 | 60/60 |
| dormant | SLICED_FULL | 0.00000 | 0 | 60/60 |
| dormant | SLICED_4 | 0.00000 | 0 | 60/60 |
| repeated | SLICED_FULL | 0.00000 | 0 | 60/60 |
| repeated | SLICED_4 | 0.00000 | 0 | 60/60 |
| continuous | SLICED_FULL | 0.00000 | 0 | 60/60 |
| continuous | SLICED_4 | 0.00000 | 0 | 60/60 |
| multi_mutation_same_chunk | SLICED_FULL | 0.00000 | 0 | 60/60 |
| multi_mutation_same_chunk | SLICED_4 | 0.00000 | 0 | 60/60 |
| neighbour_change | SLICED_FULL | 0.00000 | 0 | 60/60 |
| neighbour_change | SLICED_4 | 0.00000 | 0 | 60/60 |
| load_unload | SLICED_FULL | 0.00000 | 0 | 60/60 |
| load_unload | SLICED_4 | 0.00000 | 0 | 60/60 |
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

SLICED_10 produces temporal lag (30/60 committed) as documented — cadence limitation, not a correctness failure.

---

## 3. Why production changes do not affect harness results

The harness tests `EpochSlicedScheduler` (reference harness) against `integrateAllSubstrateStates` (synchronous fallback). Neither is `ProductionEpochScheduler`. The substrate equations are unchanged. Zero divergence is the expected result.

---

## 4. Data files

Historical results (unchanged): `analysis/EPOCH_SLICED_INTEGRATION/data/`
