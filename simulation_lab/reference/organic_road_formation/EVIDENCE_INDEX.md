# Organic Road Formation — Evidence Index

**Candidate JAR:** `build/libs/utdmod-1.4.0-road-ecology.jar` — `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`
**Repository HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e`

---

## 1. Files in this directory

| File | Purpose | Status |
|---|---|---|
| `ORGANIC_ROAD_IMPLEMENTATION_REPORT.md` | implementation record | COMPLETE |
| `MOVEMENT_SPATIAL_LEDGER_REPORT.md` | `SpatialTrafficLedger` design + tests | COMPLETE |
| `PROGRESSIVE_WEAR_MODEL.md` | `RoadWearModel` stages/effective value/composition | COMPLETE |
| `ROAD_GEOMETRY_VALIDATION.md` | how geometry emerges; what is validated vs deferred | COMPLETE |
| `TERRAIN_COMPATIBILITY_REPORT.md` | eligibility + protection | COMPLETE |
| `DECAY_AND_RECOVERY_REPORT.md` | exposure decay vs durable-wear recovery | COMPLETE |
| `PERFORMANCE_REPORT.md` | bounded scheduling + instrumentation | COMPLETE |
| `PERSISTENCE_AND_MIGRATION_REPORT.md` | sparse NBT + migration | COMPLETE |
| `CONTROLLED_EXPERIMENT_RESULTS.md` | controlled experiment record | NOT TESTED — DEFERRED |
| `REGRESSION_TEST_RESULTS.md` | full-suite + gate results | COMPLETE |
| `REMAINING_GAPS.md` | open gaps | COMPLETE |
| `SUMMARY.json` | machine-readable summary | COMPLETE |
| `EVIDENCE_INDEX.md` | this file | COMPLETE |

## 2. Source files in scope

New: `tension/SpatialTrafficLedger.java`, `field/RoadWearModel.java`, `field/RoadWearMetrics.java`,
`core/TerrainMutationSafety.java`.
Modified: `core/TensionServerTick.java`, `tension/ChunkTensionData.java`,
`field/GrassWearActuator.java`, `interpretation/SpatialBehaviorHelper.java`.

## 3. Tests

`com.utdmod.tension.SpatialRoadWearTest` (22), `com.utdmod.tension.TraversalLedgerTest` (16),
`com.utdmod.core.MovementDiscontinuityTest` (5), `com.utdmod.core.TerrainSystemIntegrationTest` (9).
Full suite: 114 suites / 860 tests / 0 failures / 0 errors / 0 skipped.

## 4. Artifact hashes

| Artefact | SHA-256 |
|---|---|
| `utdmod-1.4.0-road-ecology.jar` | `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e` |
| `utdmod-1.4.0-road-ecology-sources.jar` | `0b98c60660bf0a5641c2260404391589d8c05a9d366fbbf48666458c56f0b279` |
| `utdmod-1.3.jar` (baseline) | `afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a` |
| `utdmod-1.3.1-phase9.1.jar` (baseline) | `9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d` |

## 5. Not provided (deliberately)

Raw live movement telemetry and before/after screenshots — the gameplay campaign is deferred and
fabrication is prohibited (spec PART VII line 2557).

## 6. Shared/related evidence

- Consolidated summary: `simulation_lab/reference/terrain_system_integration/SUMMARY.json`
- Consolidated index: `simulation_lab/reference/terrain_system_integration/EVIDENCE_INDEX.md`
- Implementation narrative: `docs/ORGANIC_ROAD_IMPLEMENTATION_REPORT.md`
- Evidence-clobber disclosure: `simulation_lab/reference/terrain_system_integration/PROVENANCE/PHASE9_1_EVIDENCE_CORRECTION.md`
