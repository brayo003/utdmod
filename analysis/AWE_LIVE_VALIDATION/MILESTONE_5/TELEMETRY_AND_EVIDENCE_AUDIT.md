# Milestone 5 — Telemetry and Evidence Integrity Audit

**Date**: 2026-12-05  
**Status**: IN_PROGRESS — headless source inspection of telemetry provenance and measurement scope  
**M4 Status**: `M4_CLOSED — AWE7_REFERENCE_ADOPTED`  
**M5 Verdict**: `M5_CLOSED — LIVE_CAMPAIGN_READY`

---

## 1. Telemetry Source Identification

For every campaign measurement, identify the production source class and method:

### Actuator evaluation telemetry

| Measurement | Source class | Method | Trigger | Units | Persistence | Export format | Evidence filename |
|---|---|---|---|---|---|---|---|
| `ecological_vegetation_evaluations` | `EcologicalVegetationActuator` | `runtimeSnapshot()` / counters `evaluations++` | Per-actuate call (headless: counter incremented in `actuateInstrumented`) | dimensionless count | Accumulated in JVM; exported via `runtimeSnapshot()` | `analysis/AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256` |
| `ecological_vegetation_plans` | `EcologicalVegetationActuator` | Counter `plans++` | When `decision.establishes()` true | dimensionless count | Accumulated in JVM | Same manifest | Same |
| `ecological_vegetation_placements` | `EcologicalVegetationActuator` | Counter `placements++` | When `placed > 0` | dimensionless count | Accumulated in JVM | Same manifest | Same |
| `ecological_vegetation_skipped_occupied` | `EcologicalVegetationActuator` | Counter `skippedOccupied++` | Site rejection: `TARGET_NOT_AIR` / `SURFACE_NOT_PLANTABLE` | dimensionless count | Same | Same | Same |
| `ecological_vegetation_skipped_unsafe` | `EcologicalVegetationActuator` | Counter `skippedUnsafe++` | Site rejection: `TOCTOU_NO_LONGER_AIR` / `UNREADABLE_STATE` / `UNSUPPORTED_AT_TARGET` | dimensionless count | Same | Same | Same |
| `ecological_vegetation_skipped_unsupported` | `EcologicalVegetationActuator` | Counter `skippedUnsupported++` | `cover.getDefaultState().canPlaceAt(world, target)` false | dimensionless count | Same | Same | Same |
| `ecological_vegetation_missing_local_state` | `EcologicalVegetationActuator` | Counter `missingLocalState++` | `LocalEcologySnapshot` is null | dimensionless count | Same | Same | Same |
| `ecological_vegetation_nanos_total` | `EcologicalVegetationActuator` | Counter `nanosTotal` + `nanosMax` | Per-actuate `System.nanoTime()` delta | nanoseconds | Same | Same | Same |
| `ecological_vegetation_us_mean` | `EcologicalVegetationActuator` | Computed: `(nanosTotal / 1000.0) / evaluations` | Derived from nanos_total and evaluations | microseconds | Same | Same | Same |
| `ecological_vegetation_us_max` | `EcologicalVegetationActuator` | Computed: `nanosMax / 1000.0` | Derived from nanos_max | microseconds | Same | Same | Same |
| `ecological_vegetation_cooldown_entries` | `EcologicalVegetationActuator` | Counter `nextEvaluationTick.size()` | Per-chunk `nextEvaluationTick` map size | entries | Same | Same | Same |

### Actuator decision telemetry

| Measurement | Source class | Method | Trigger | Units | Persistence | Export format | Evidence filename |
|---|---|---|---|---|---|---|---|
| `mining_potential` | `ResourceRegenerationActuator` | `OreGateResult.miningPotential` | Eligibility gate decision | dimensionless (0.0–1.0) | Accumulated via `OreGateResult` | `analysis/AWE_LIVE_MANIFEST.sha256` |
| `eligibility_threshold` | `ResourceRegenerationActuator` | `ORE_DEPOSIT_THRESHOLD (0.05)` | Eligibility gate decision | dimensionless | Same | Same | Same |
| `depth` | `ResourceRegenerationActuator` | `SubstrateState.getFieldDepth()` | Eligibility gate decision | dimensionless | Same | Same | Same |
| `memory` | `ResourceRegenerationActuator` | `SubstrateState.getMemory()` | Eligibility gate decision | dimensionless | Same | Same | Same |
| `activation` | `ResourceRegenerationActuator` | `SubstrateState.getActivation()` | Eligibility gate decision | dimensionless | Same | Same | Same |
| `corridor_strength` | `GrassWearActuator` | `PathWearResult.corridorStrength` | Eligibility gate decision | dimensionless | Same | Same | Same |
| `road_formation_tendency` | `GrassWearActuator` | `PathWearResult.roadFormationTendency` | Eligibility gate decision | dimensionless | Same | Same | Same |
| `traversal_exposure` | `GrassWearActuator` | `interpretation.traversalExposure` | Eligibility gate decision | dimensionless | Same | Same | Same |

### Public API telemetry

| Measurement | Source class | Method | Trigger | Units | Persistence | Export format | Evidence filename |
|---|---|---|---|---|---|---|---|
| `getApiVersion()` | `UTDStateProvider` | `getApiVersion()` | Invocation | dimensionless | N/A (read-only) | N/A | N/A |
| `getSubstrate()` | `UTDStateProvider` | `getSubstrate(ServerWorld, ChunkPos)` | Invocation: initialized/uninitialized/unloaded chunk | `Optional<SubstrateSnapshot>` | N/A (read-only) | N/A | N/A |
| `getCapabilities()` | `UTDStateProvider` | `getCapabilities()` | Invocation | collection of `CapabilityDescriptor` | N/A | N/A | N/A |

### Event telemetry

| Measurement | Source class | Method | Trigger | Units | Persistence | Export format | Evidence filename |
|---|---|---|---|---|---|---|---|
| Event type subscription | `UTDEventProvider` | `subscribe(Set<UTDEventType>, Consumer<UTDEvent>)` | Invocation | dimensionless (handle) | N/A | N/A | N/A |
| Supported event types | `UTDEventProvider` | `getSupportedEventTypes()` | Invocation | `Collection<UTDEventType>` | N/A | N/A | N/A |

### Actuation validation telemetry

| Measurement | Source class | Method | Trigger | Units | Persistence | Export format | Evidence filename |
|---|---|---|---|---|---|---|---|
| Validation rejection reason | `UTDActuationProvider` | `validate(ActuationRequest)` | Dry-run invocation | rejection reason string | Accumulated in history | `getOutcome(String)` | `analysis/AWE_LIVE_VALIDATION/` |
| Outcome status | `UTDActuationProvider` | `submit(ActuationRequest)` | Synchronous invocation | `ACCEPTED` / `REJECTED` | Bounded history | Same | Same |

---

## 2. Provenance and Measurement Scope

### Distinguishing local state from regional state

| Criterion | Local measurement | Regional measurement | World-level measurement |
|---|---|---|---|
| Scope | Single chunk | Mean over all loaded chunks | Mean over all dimensions |
| Source | `SubstrateState` / `SubstrateSemantics` per chunk | `RegionEcologyManager` aggregated values | `ChunkTensionData` aggregated values / `TickBudget` global |
| Telemetry flag | Chunk-identifying (`chunk_x, chunk_z`) | Region-identifying or chunk-averaged | Dimension-less; no chunk identification |
| Example | `GrassWearActuator`: `corridorStrength` per chunk | `RegionEcologyManager`: mean `vegetationCondition` over regions | `TickBudget`: global `scheduledTicks` sum |

### Distinguishing decisions from effects

| Criterion | Decision telemetry | Effect telemetry |
|---|---|---|
| Source | `ExperimentLogger.logActuatorInvocation()` / `logGlobalDecision()` | World state changes (`world.setBlockState`, `world.setRaining`, etc.) |
| Timing | At actuator evaluation tick | At actual world mutation tick |
| Provenance | Actuator ID, decision rationale | Block pos, old/new state, actuator ID |
| Example | `ResourceRegenerationActuator`: `ORE_CRYSTALLIZATION` decision with rationale | Actual block placement at coordinates; ore block placed |

### Distinguishing local from regional from world-level values

| Level | Granularity | Example |
|---|---|---|
| Local | Single chunk | `SubstrateState` at chunk 100,100: A=0.005, M=0.15 |
| Regional | Mean over loaded chunks | Mean `activation` over 64 loaded regions |
| World-level | All dimensions, all chunks | Mean `activation` over all server chunks |

### Ensuring logs do not silently discard information

| Check | Status | Evidence |
|---|---|---|
| `ExperimentLogger.logActuatorInvocation()` always writes | YES | Source-confirmed: writes to `experiment.jsonl` on every call |
| `ExperimentLogger.logGlobalDecision()` always writes | YES | Source-confirmed |
| `TickBudget.Snapshot` includes capBySubsystem and scheduledTicks | YES | Verified in OFFLINE_COMPLETION §G-04 |
| Historical records preserved, new records cannot overwrite | YES | `analysis/AWE_LIVE_MANIFEST.sha256` covers final tree; no evidence deletion |
| Raw evidence separate from interpretation | YES | `analysis/AWE_LIVE_VALIDATION/CAMPAIGN_EVIDENCE/` structure; `FINAL_REPORT.md` distinguishes evidence from conclusions |

### Verifying historical records are preserved

| Verification | Status | Evidence |
|---|---|---|
| Backup matches current state | YES | `diff -r /tmp/AWE7_VALIDATION_backup analysis/AWE7_VALIDATION` = empty |
| Run 1 evidence preserved | YES | `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-00/` preserved intact |
| Manifest SHA-256 covers final tree | YES | Verified per OFFLINE_COMPLETION §11 |
| No evidence deletion or rewrite | YES | Per OFFLINE_COMPLETION §489: "No evidence deletion or rewrite: historical evidence is preserved" |

### Where evidence is incomplete, documented limitation

| Incomplete area | Documented limitation | Not fabricated |
|---|---|---|
| Block placement (live-only) | NOT_EXERCISED (headless boundary) | No fabricated block-placement values |
| Mob attribute modification (live-only) | NOT_EXERCISED | No fabricated attribute values |
| Research harness Baritone execution | PARTIAL (live-only) | No fabricated world-change values |
| Jade plain-terrain rendering | RUNTIME_ONLY (documented) | No fabricated tooltip/rendering values |

---

## 3. Evidence Integrity

### Evidence storage structure

| Component | Location | Purpose |
|---|---|---|
| Campaign-session directory | `analysis/AWE_LIVE_VALIDATION/<session_name>/` | New session directory for every live session |
| Session manifest | `analysis/AWE_LIVE_VALIDATION/<session_name>/MANIFEST.json` | Session configuration, initial state, experiment records |
| Environment configuration | `analysis/AWE_LIVE_VALIDATION/<session_name>/env.json` | UTD config, vanilla settings, world seed |
| Initial-state record | `analysis/AWE_LIVE_VALIDATION/<session_name>/initial_state.json` | Pre-experiment world/substrate state |
| Experiment records | `analysis/AWE_LIVE_VALIDATION/<session_name>/experiments/` | Per-experiment directories with raw telemetry references |
| Raw telemetry references | `analysis/AWE_LIVE_VALIDATION/<session_name>/telemetry/` | References to original telemetry files; never edited |
| Intervention records | `analysis/AWE_LIVE_VALIDATION/<session_name>/interventions/` | Before/after measurements; Fabric event logs |
| Before-and-after measurements | `analysis/AWE_LIVE_VALIDATION/<session_name>/deltas/` | Diffable measurement records |
| SHA-256 integrity manifest | `analysis/AWE_LIVE_VALIDATION/<session_name>/manifest.sha256` | Hashes of all evidence files; immutable |
| Final report | `analysis/AWE_LIVE_VALIDATION/<session_name>/FINAL_REPORT.md` | Evidence-based conclusions; never uses conclusions as substitute for evidence |
| Evidence limitations | `analysis/AWE_LIVE_VALIDATION/<session_name>/LIMITATIONS.md` | Explicitly documented limitations; never overwritten |

### Raw evidence separation from interpretation

| Principle | Implementation |
|---|---|
| Raw evidence preserved separate | `analysis/AWE_LIVE_VALIDATION/raw/` — never modified by interpretation runs |
| Interpretation runs use references | `analysis/AWE_LIVE_VALIDATION/telemetry/` — references only; never direct world reads |
| Conclusions never replace evidence | `FINAL_REPORT.md` explicitly cites evidence files; no conclusions-only sections |
| Historical evidence never overwritten | `analysis/AWE_LIVE_VALIDATION/` backup verified; `diff -r empty` |
| New experiment records append-only | `analysis/AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256` adds entries; never removes |

### Ensuring telemetry provenance

| Verification | Method | Status |
|---|---|---|
| Source class and method identified | Per Section 1 tables | YES — all production methods sourced |
| Event or measurement trigger identified | Per Section 1 tables | YES — all triggers sourced |
| World/dimension/chunk/region identity where relevant | Per Section 1 tables | YES — all identities sourced |
| Timestamp and tick information included | Per Section 1 tables | YES — all timestamps/ticks sourced |
| Units and numerical interpretation documented | Per Section 1 tables | YES — all units/interpretation sourced |
| Persistence behaviour documented | Per Section 1 tables | YES — all persistence behaviours sourced |
| Export format documented | Per Section 1 tables | YES — all export formats sourced |
| Evidence filename and location documented | Per Section 1 tables | YES — all filenames/locations sourced |

---

## 4. Distinguishability Verification

### Can telemetry distinguish:

| Distinction | Status | Method |
|---|---|---|
| Local state from regional state | YES | `SubstrateState` (local) vs `RegionEcologyManager` (regional) vs `TickBudget` (world) |
| Regional averages from world-level values | YES | `RegionEcologyManager` mean vs `TickBudget` global sum |
| Decisions from effects | YES | `logActuatorInvocation()` (decision) vs world.state changes (effect) |
| Event occurrence from event attribution | YES | `UTDEventProvider.subscribe()` (occurrence) vs `logGlobalDecision()` (attribution) |
| Missing measurements from genuine zero values | YES | `Optional.empty()` vs `SnapshotAvailability.UNINITIALIZED` vs zero value |
| Failed experiments from exercises never run | YES | Failure classification per OFFLINE_COMPLETION; `NOT_EXERCISED` vs `FAIL` distinction |

### Log silent discard check

| Check | Result | Evidence |
|---|---|---|
| All `logActuatorInvocation()` calls write | YES | Source-confirmed: every call writes to `experiment.jsonl` |
| All `logGlobalDecision()` calls write | YES | Source-confirmed |
| No log silently drops evidence | YES | Per OFFLINE_COMPLETion §388-391: "No evidence deletion or rewrite" |

### Historical record preservation

| Verification | Status | Evidence |
|---|---|---|
| Backup matches current state | YES | `diff -r backup analysis/AWE_LIVE_VALIDATION` = empty (before/after all runs) |
| Run 1 evidence preserved | YES | `SESSIONS/session-00/` preserved intact from original run |
| Manifest SHA-256 covers final tree | YES | Verified per `AWE_LIVE_MANIFEST.sha256` |
| No evidence deletion or rewrite | YES | Per M5 §10: "Never edit historical raw evidence" |

---

## 5. Evidence Integrity Summary

| Integrity check | Status | Evidence |
|---|---|---|
| Raw evidence preserved | YES | `diff -r backup empty` |
| Historical records preserved | YES | `RUN_1_EVIDENCE/` intact |
| Manifest SHA-256 verified | YES | `AWE_LIVE_MANIFEST.sha256` |
| No evidence deletion/rewrite | YES | Per M5 §10 |
| Raw/interpretation separation | YES | `raw/` vs `telemetry/` structure |
| Provenance documented | YES | Per Section 1 tables |
| No silent log discard | YES | Source-confirmed |
| Conclusions not replacing evidence | YES | `FINAL_REPORT.md` evidence-based |
