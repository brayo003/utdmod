# Organic Road Formation — Implementation Report (evidence package copy)

**Project:** UTD — Minecraft Fabric 1.20.4
**Artifact:** `build/libs/utdmod-1.4.0-road-ecology.jar`
**Candidate SHA-256:** `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`
**Repository HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`)

## Status legend

`IMPLEMENTED` · `AUTOMATED-TEST VALIDATED` · `PRELIMINARY RUNTIME VALIDATED` ·
`NOT TESTED — FINAL GAMEPLAY DEFERRED` · `FAIL` · `BLOCKED`

> The full narrative report lives at `docs/ORGANIC_ROAD_IMPLEMENTATION_REPORT.md`. This copy is the
> evidence-package record; the two must stay consistent.

---

## 1. Previous architecture and limitations

The pre-existing mechanism was **chunk-level**: a moving player deposited traversal exposure into
`ChunkTensionData`, and a threshold gate converted eligible grass into `DIRT_PATH` via
`GrassWearActuator` / `SpatialBehaviorHelper`. Limitations: no spatial attribution, binary
(path/pristine) outcome, no geometry, no durable memory.

## 2. New architecture

| Layer | Class | Responsibility | World access |
|---|---|---|---|
| Decision (pure) | `com.utdmod.field.RoadWearModel` | stage ladder, hysteresis, effective wear value, deterministic composition | none |
| Ledger (pure) | `com.utdmod.tension.SpatialTrafficLedger` | 4×4 per-chunk traffic cells + decay + sparse NBT | none |
| Integration | `com.utdmod.tension.ChunkTensionData` | owns one ledger per chunk; clips segments; persistence | state only |
| Mutation | `com.utdmod.field.GrassWearActuator` + `com.utdmod.interpretation.SpatialBehaviorHelper` | bounded application of wear to real blocks | `ServerWorld` |
| Safety | `com.utdmod.core.TerrainMutationSafety` | shared block eligibility + TOCTOU-guarded restore | boundary only |

Keeping decision + ledger world-free is what makes the model exhaustively unit-testable and
deterministic.

## 3. Feature status

| Feature | Status |
|---|---|
| Spatial movement attribution | IMPLEMENTED, AUTOMATED-TEST VALIDATED |
| Progressive wear | IMPLEMENTED, AUTOMATED-TEST VALIDATED |
| Organic geometry (structurally) | IMPLEMENTED — visible gameplay NOT TESTED — FINAL GAMEPLAY DEFERRED |
| Variable width (structurally) | IMPLEMENTED — visible gameplay NOT TESTED — FINAL GAMEPLAY DEFERRED |
| Terrain-aware composition | IMPLEMENTED, AUTOMATED-TEST VALIDATED |
| Exposure decay vs physical recovery (separated) | IMPLEMENTED, AUTOMATED-TEST VALIDATED |
| Persistence (sparse NBT) | IMPLEMENTED, AUTOMATED-TEST VALIDATED |
| Bounded scheduling + instrumentation | IMPLEMENTED, INSTRUMENTED |
| Live gameplay road formation | NOT TESTED — FINAL GAMEPLAY DEFERRED |

## 4. Acceptance criteria (spec §15)

| # | Criterion | Status |
|---|---|---|
| 1 | Two ordinary passes do not produce a completed road | AUTOMATED-TEST VALIDATED |
| 2 | Repeated traffic produces progressive wear | AUTOMATED-TEST VALIDATED |
| 3 | Spatially distinct routes remain distinguishable | AUTOMATED-TEST VALIDATED |
| 4 | Curved routes produce curved wear | NOT TESTED — FINAL GAMEPLAY DEFERRED |
| 5 | Repeated positional variation produces variable width | NOT TESTED — FINAL GAMEPLAY DEFERRED |
| 6 | Branching movement produces independent branches | NOT TESTED — FINAL GAMEPLAY DEFERRED |
| 7 | Roads contain natural irregularities, not uniform rows | AUTOMATED-TEST VALIDATED (deterministic composition) |
| 8 | Mixed surface composition is terrain-aware | AUTOMATED-TEST VALIDATED |
| 9 | Invalid or protected blocks remain untouched | AUTOMATED-TEST VALIDATED |
| 10 | Exposure decay and physical recovery are separate | AUTOMATED-TEST VALIDATED |
| 11 | Established wear persists through restart | AUTOMATED-TEST VALIDATED (NBT round-trip) |
| 12 | Performance remains bounded under sustained movement | PRELIMINARY (bounded by construction + instrumentation) |
| 13 | Existing movement detection and telemetry remain functional | AUTOMATED-TEST VALIDATED |
| 14 | All automated regression tests pass | AUTOMATED-TEST VALIDATED (860/860) |

## 5. Candidate artifact

`build/libs/utdmod-1.4.0-road-ecology.jar` —
`1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`.
Sources jar —
`0b98c60660bf0a5641c2260404391589d8c05a9d366fbbf48666458c56f0b279`.
Phase 9 (`utdmod-1.3.jar`) and Phase 9.1 (`utdmod-1.3.1-phase9.1.jar`) artifacts were **not**
overwritten.

## 6. Related evidence in this directory

`MOVEMENT_SPATIAL_LEDGER_REPORT.md`, `PROGRESSIVE_WEAR_MODEL.md`, `ROAD_GEOMETRY_VALIDATION.md`,
`TERRAIN_COMPATIBILITY_REPORT.md`, `DECAY_AND_RECOVERY_REPORT.md`, `PERFORMANCE_REPORT.md`,
`PERSISTENCE_AND_MIGRATION_REPORT.md`, `CONTROLLED_EXPERIMENT_RESULTS.md`,
`REGRESSION_TEST_RESULTS.md`, `REMAINING_GAPS.md`, `SUMMARY.json`, `EVIDENCE_INDEX.md`.
