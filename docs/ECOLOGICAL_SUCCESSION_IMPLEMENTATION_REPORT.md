# Progressive Ecological Succession — Implementation Report

**Project:** UTD — Minecraft Fabric 1.20.4
**Artifact:** `utdmod-1.4.0-road-ecology.jar`
**Candidate SHA-256:** `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`
**Repository HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`)

## Status legend

`IMPLEMENTED` · `AUTOMATED-TEST VALIDATED` · `PRELIMINARY RUNTIME VALIDATED` ·
`NOT TESTED — FINAL GAMEPLAY DEFERRED` · `FAIL` · `BLOCKED`

This report covers workstream B (progressive ecological succession). The comprehensive final
gameplay campaign is **explicitly deferred** (spec PART VII).

---

## 1. Previous architecture and identified limitations

The pre-existing ecology was a region-level, threshold-triggered policy: `RegionEcologyManager`
selected a coarse `EcologyPolicy` (GROWING / STRAINED / FRACTURED / ANCIENT / RECOVERY) from
substrate pressure and periodically mutated blocks. The audit (`docs/ECOLOGICAL_SUCCESSION_AUDIT.md`)
established that: (a) change was a discrete switch, not a progression; (b) four of the six
`RegionHistory` counters (`firesStarted`, `structuresBuilt`, `animalsKilled`, `cropsHarvested`)
had no direct ecological influence; (c) an entire region shared one condition; (d) there was no
local/transition structure and no bounded neighbour influence.

## 2. New succession architecture — IMPLEMENTED, AUTOMATED-TEST VALIDATED

Three layers, kept separate so each is independently testable:

| Layer | Class | Responsibility |
|---|---|---|
| Pure model | `ecology.SuccessionModel` | stage ladders, hysteresis, transition rules |
| State | `ecology.SuccessionState` | validated/clamped progression variables + NBT |
| Interpretation | `ecology.DisturbanceInterpreter` | six counters → normalized energy + per-type breakdown |
| Spatial | `ecology.LocalEcologyState`, `ecology.SpatialEcology` | per-chunk local state, aggregation, transitions, neighbour influence |
| Live manager | `ecology.RegionEcologyManager` | event stamping, per-step progression, mutation |

`SuccessionModel` deliberately does **not** replace `EcologyPolicy`; the policy remains the coarse
broad condition, while the succession model adds the fine progression.

## 3. Intermediate degradation stages — IMPLEMENTED, AUTOMATED-TEST VALIDATED

Ladder: `HEALTHY → EARLY_DISTURBANCE → DEGRADED → SEVERELY_DEGRADED → FRACTURED`, driven by a
continuous severity index `degradationProgress ∈ [0, 4]` (bands `[0,1) … ≥4`). Because disturbance
is an **increment**, a large increment can jump several bands while a small one moves a fraction of
a band — progression speed depends on intensity and duration, not on forced stepping.

## 4. Intermediate recovery stages — IMPLEMENTED, AUTOMATED-TEST VALIDATED

Ladder: `EARLY_RECOVERY → DEVELOPING_RECOVERY → ESTABLISHED_RECOVERY → MATURE_RECOVERY`, driven by
`recoveryProgress`. Recovery is modulated by `regenerationPotential`; recovery support can rebuild
regeneration directly (so FRACTURED is not permanent). Renewed disturbance interrupts recovery
(`recoveryProgress` reset to 0). On completion the unit settles back to `HEALTHY`.

## 5. Progression variables and thresholds — IMPLEMENTED, AUTOMATED-TEST VALIDATED

`MAX_PROGRESS = 4.0`, `UPDATE_INTERVAL_TICKS = 4`, `STAGE_HYSTERESIS = 0.25`,
`DEGRADATION_RATE = 1.0`, `STABILITY_RESISTANCE = 0.6`, `RECOVERY_RATE = 0.25`,
`RECOVERY_DEGRADATION_RELIEF = 0.7`, `DEFAULT_STABILITY = 0.5`; per-field loss/restore rates for
ground disturbance, vegetation, regeneration and stability. Every write is clamped, so no caller
or corrupt save can place the state out of range. **Rates are provisional** pending the deferred
gameplay campaign.

## 6. Disturbance interpretation — IMPLEMENTED, AUTOMATED-TEST VALIDATED

`DisturbanceInterpreter` converts **deltas** of the six counters into normalized energy and a
per-type breakdown. `REFERENCE = 6.0`, `MAX_PER_STEP = 2.0`, `COUNTER_COUNT = 6`. Missing/overshort
arrays and negative deltas are treated as zero; the first observation yields no disturbance (not
the lifetime total).

## 7. Disturbance-specific responses — IMPLEMENTED, AUTOMATED-TEST VALIDATED

Types are **not** equivalent. Weights: `FORESTRY 1.0`, `MINING 0.12`, `FIRE 2.0`,
`CONSTRUCTION 0.08`, `HUNTING 0.25`, `FARMING 0.08`. The dominant type of a step (deterministic
enum-ordinal tie-break) selects the local surface treatment, so fire/forestry/hunting/construction/
farming leave distinguishable marks.

## 8. Spatial ecological representation — IMPLEMENTED, AUTOMATED-TEST VALIDATED

`LocalEcologyState` is a chunk-keyed unit reusing `SuccessionState` plus a bounded
`localDisturbance` accumulator, a `dominantType`, and `lastUpdateTick`. The six regional counters
are **not** duplicated into every local unit. `SpatialEcology.summarize(...)` aggregates local units
into a region summary (mean severity/vegetation/regeneration + dominant stage, deterministic ties).

## 9. Ecological mosaics and transition zones — IMPLEMENTED, AUTOMATED-TEST VALIDATED

`SpatialEcology.effectiveStage(own, neighbourSeverities, weight)` blends a unit's severity with the
bounded mean of its neighbours' severities. Transitions **emerge**: a large clearing keeps a severe
centre, a milder/recovering perimeter and undisturbed vegetation beyond; a lone disturbed chunk
relaxes toward recovery. Uniform neighbourhoods change nothing (`TRANSITION_DELTA = 1e-6` guard).

## 10. Neighbouring-region influence — IMPLEMENTED, AUTOMATED-TEST VALIDATED

Both influence terms are capped at `NEIGHBOUR_INFLUENCE_MAX = 0.5` with
`DEFAULT_NEIGHBOUR_WEIGHT = 0.35` and `MAX_NEIGHBOURS = 4`, so influence attenuates rather than
cascading. Influence is a function of neighbours' **current ecological state**, never substrate
tension.

## 11. World mutation safety — IMPLEMENTED, AUTOMATED-TEST VALIDATED

All ecological surface mutation goes through `TerrainMutationSafety`:
`isEcologyEligibleSurface` → `isNaturalSoil`; recovery uses the TOCTOU-guarded
`restoreGroundToGrass`, which refuses non-recoverable ground and **never mutates `DIRT_PATH`**
(the road's established surface). See the integration report for the shared contract.

## 12. Persistence and migration — IMPLEMENTED, AUTOMATED-TEST VALIDATED

`RegionPersistentState` (schema `SCHEMA_VERSION = 2`, `MIN_SUPPORTED_SCHEMA_VERSION = 1`,
`MAX_RECORDS = 4096`, `MAX_LOCAL_UNITS = 32768`, `RETENTION_GRACE_MS = 7 days`) stores region
`SuccessionState` and chunk-local units. Migration: pre-succession records load as healthy defaults;
out-of-range/non-finite values are clamped; unknown stage names derive a stage from the progress
variables; uninterpretable records are quarantined and re-emitted verbatim. `RegionManager.hydrate`
restores both region and local units once per process.

## 13. Performance measurements — INSTRUMENTED, PRELIMINARY

The live manager steps exactly one region per `REGION_STEP = 4` ticks and one local unit per that
step, with `MAX_LOCAL_UNITS` caps and `LOCAL_DISTURBANCE_DECAY = 0.5`; neighbour sampling is capped
at `SpatialEcology.MAX_NEIGHBOURS`. No full-region/full-chunk scans per tick. See
`PERFORMANCE_AND_INSTRUMENTATION.md` in the evidence directory.

## 14. Automated test results — AUTOMATED-TEST VALIDATED

Task-relevant suites (all passing): `SuccessionModelTest` 23, `SuccessionStateTest` 13,
`EcologySuccessionTest` 13, `LocalEcologyStateTest` 13, `SpatialEcologyTest` 17,
`RegionEcologyDisturbanceTest` 15, `RegionEcologyLocalLifecycleTest` 10,
`RegionHistoryCounterTest` 7, `RegionEcologyCacheLifecycleTest` 5,
`RegionPersistentStateSuccessionTest` 5, `RegionPersistentStateLocalEcologyTest` 8,
`TerrainSystemIntegrationTest` 9. Full suite: **860 tests / 114 suites / 0 failures / 0 errors / 0 skipped**.

## 15. Controlled runtime experiment results — NOT TESTED — FINAL GAMEPLAY DEFERRED

No controlled ecological gameplay campaign was run. Only a bounded disposable server smoke test
(candidate loads and command paths respond) was performed — see the integration report §9.

## 16. Before-and-after screenshots — NOT PROVIDED

No screenshots were produced. Fabricating them is prohibited (spec PART VII line 2557). The
`screenshots/` directory holds only a `NOTE.md` explaining this; the visual campaign is deferred.

## 17. Known limitations

See `REMAINING_GAPS.md`. Key: all rates/weights are provisional; no in-game calibration.

## 18. Remaining implementation gaps

See `REMAINING_GAPS.md`.

## 19. Changed-file inventory

See `simulation_lab/reference/terrain_system_integration/SUMMARY.json`
(`changed_file_inventory`) and the integration report §12.

## 20. Final build artifact and SHA-256

`build/libs/utdmod-1.4.0-road-ecology.jar` — SHA-256
`1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`.
Phase 9 and Phase 9.1 evidence/artifacts were **not** overwritten (one caveat is disclosed in
`simulation_lab/reference/terrain_system_integration/PROVENANCE/PHASE9_1_EVIDENCE_CORRECTION.md`).
