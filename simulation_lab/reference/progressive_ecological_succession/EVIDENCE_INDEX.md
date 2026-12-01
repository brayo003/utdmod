# Progressive Ecological Succession — Evidence Index

**Candidate JAR:** `build/libs/utdmod-1.4.0-road-ecology.jar` — `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`
**Repository HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e`

---

## 1. Files in this directory

| File | Purpose | Status |
|---|---|---|
| `ECOLOGICAL_SUCCESSION_IMPLEMENTATION_REPORT.md` | implementation record | COMPLETE |
| `ARCHITECTURE_AND_PROGRESSION.md` | ladders, variables, thresholds, ANCIENT semantics | COMPLETE |
| `DISTURBANCE_INTERPRETATION.md` | six counters, weights, dedup, provenance | COMPLETE |
| `SPATIAL_ECOLOGY.md` | local units, aggregation, mosaics, transitions, bounded influence | COMPLETE |
| `PERSISTENCE_AND_MIGRATION_REPORT.md` | schema 2, migration, atomicity | COMPLETE |
| `PERFORMANCE_AND_INSTRUMENTATION.md` | bounded scheduling + instrumentation | COMPLETE |
| `AUTOMATED_TEST_RESULTS.md` | full-suite + gate results | COMPLETE |
| `CONTROLLED_EXPERIMENT_RESULTS.md` | controlled experiment record | NOT TESTED — DEFERRED |
| `REMAINING_GAPS.md` | open gaps | COMPLETE |
| `SUMMARY.json` | machine-readable summary | COMPLETE |
| `EVIDENCE_INDEX.md` | this file | COMPLETE |
| `screenshots/NOTE.md` | explains absence of screenshots | COMPLETE |

## 2. Source files in scope

New: `ecology/SuccessionModel.java`, `ecology/SuccessionState.java`,
`ecology/DisturbanceInterpreter.java`, `ecology/LocalEcologyState.java`, `ecology/SpatialEcology.java`,
`core/RegionPersistentState.java`.
Modified: `ecology/RegionEcologyManager.java`, `core/RegionManager.java`.

## 3. Tests

`SuccessionModelTest` 23 · `SpatialEcologyTest` 17 · `RegionEcologyDisturbanceTest` 15 ·
`EcologySuccessionTest` 13 · `LocalEcologyStateTest` 13 · `SuccessionStateTest` 13 ·
`RegionEcologyLocalLifecycleTest` 10 · `RegionEcologyCacheLifecycleTest` 5 ·
`RegionHistoryCounterTest` 7 · `RegionPersistentStateTest` 16 ·
`RegionPersistentStateLocalEcologyTest` 8 · `RegionPersistentStateSuccessionTest` 5 ·
`RegionIdentityTest` 10 · `TerrainSystemIntegrationTest` 9.
Full suite: 114 suites / 860 tests / 0 failures / 0 errors / 0 skipped.

## 4. Artifact hashes

| Artefact | SHA-256 |
|---|---|
| `utdmod-1.4.0-road-ecology.jar` | `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e` |
| `utdmod-1.3.1-phase9.1.jar` (baseline) | `9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d` |

## 5. Not provided (deliberately)

Raw gameplay logs, structured measurements, snapshots and screenshots — the campaign is deferred and
fabrication is prohibited (spec PART VII line 2557).

## 6. Shared/related evidence

- Consolidated summary: `simulation_lab/reference/terrain_system_integration/SUMMARY.json`
- Integration report: `docs/UTD_TERRAIN_SYSTEM_INTEGRATION_REPORT.md`
- Ecology audit (pre-work): `docs/ECOLOGICAL_SUCCESSION_AUDIT.md`
- Evidence-clobber disclosure: `simulation_lab/reference/terrain_system_integration/PROVENANCE/PHASE9_1_EVIDENCE_CORRECTION.md`
