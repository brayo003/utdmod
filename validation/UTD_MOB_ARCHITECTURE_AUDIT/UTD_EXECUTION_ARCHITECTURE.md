# UTD Execution Architecture (Source-Derived)

**Audit:** UTD — Comprehensive Mob Behaviour Architecture, API Coupling and Enhancement Framework Audit (Section B)
**Type:** read-only, source-grounded. No production file was modified.
**Baseline:** repo `/home/lenovo/Git/new_world`, branch `main`, HEAD `6a997755b235f5bd84590bc8d583b8cd8560973e`, remote `git@github.com:brayo003/utdmod.git`.
**Environment:** Java 17.0.17; Minecraft 1.20.4; Fabric (Yarn mappings); build artifact `build/libs/utdmod-1.4.0-road-ecology.jar` sha256 `110283ff44c3bd111482e3a2a8493571146811a3718f1f79d2a25337fd5e75be`.
**Evidence tags:** `VERIFIED IN SOURCE` (read directly from the files cited below), `REGISTERED` (wired at init), `RUNTIME VALIDATED`/`UNTESTED`/`INACTIVE` as marked.

---

## 1. Purpose

Establish, from the actual source, exactly how a per-chunk substrate field becomes an observation, a semantic output, a gameplay intent, a cached interpretation snapshot, and finally an actuator action — and where an entity (mob) can legitimately read or be affected by it. This document is the backbone for deliverables 02–07.

---

## 2. The ten-stage execution graph (VERIFIED IN SOURCE)

| # | Stage | Source anchor | What actually happens |
|---|---|---|---|
| 1 | **Persistent substrate state** | `tension/ChunkTensionData.java`, `tension/SubstrateState.java` | `ChunkTensionData extends PersistentState` owns the authoritative per-chunk dynamical field: `Map<ChunkPos, SubstrateState>` plus `chunkStates`, `recentMiningRate`, `stormActive`, `contaminationPeak/Level`, `traversalExposure/AxisX/AxisZ`, `spatialTraffic`, `modalStates`, `lastAccessMs`, `quarantinedChunks`. Persisted as NBT via `writeNbt`/`fromNbt`, field-contract version 4. |
| 2 | **Integration + update scheduling** | `core/TensionServerTick.java` (`tickSubstrate`), `tension/ChunkTensionData.integrateAllSubstrateStates` | Every **5 ticks** (`tickCounter % 5 == 0`) `tickSubstrate` runs per world: `collectLoadedIntegrationCandidates(isChunkLoaded)` → `integrateAllSubstrateStates(world, positions)`. Integration uses a **gather/apply double buffer**: a snapshot of `SubstrateState` is copied, every derivative is computed against the snapshot, then results are written back. Neighbour state is read from the snapshot, never from half-updated live state. |
| 3 | **Neighbourhood / spatial interpretation** | `tension/SpatialStencil.java`, `tension/SubstrateTransport.java`, `tension/RegionalBaseline.java` | `SpatialStencil.fromChunkNeighbors` builds a von-Neumann 4-neighbour gradient/laplacian/curvature bundle over cardinal chunk neighbours. `SubstrateTransport.computeIncoming` / `computeAbsoluteThroughput` provide inter-chunk flux. `RegionalBaseline.mooreNeighborhoodTarget` provides a Moore-neighbourhood baseline target. |
| 4 | **Semantic derivation** | `interpretation/SubstrateInterpretationEngine.computeSemantics` | Pure function: from `SubstrateState` + snapshot + stencil → `SubstrateSemantics` (schema v1). Produces the 20 semantic channels (ecologicalStress, environmentalStability, migrationPressure, corridorStrength, territorialPressure, recoveryState, prosperityPotential, explorationTendency, conflictTendency, settlementTendency, roadFormationTendency, tradeTendency, expansionTendency, collapseTendency, …) plus normalised field summaries and transport bias. |
| 5 | **Gameplay intent inference** | `SubstrateInterpretationEngine.inferIntent` + `interpretation/InterpretationThresholds.java` + `interpretation/BehaviorSelector.java` | Ordered priority gates over `InterpretationThresholds` produce a candidate `GameplayIntent` (`IntentType` ∈ EXPLORE, WANDER, CONTINUE_MINING, ENGAGE_COMBAT, CREATE_SETTLEMENT, CREATE_ROAD, INITIATE_TRADE, EXPAND_TERRITORY, RECOVER, COLLAPSE). `BehaviorSelector` applies per-chunk persistence hysteresis before the intent is emitted. |
| 6 | **Interpretation snapshot + access API** | `interpretation/InterpretationService.java`, `interpretation/ChunkInterpretation.java` | `InterpretationService.interpretWorld(world, positions)` builds one immutable `ChunkInterpretation` per loaded candidate chunk and stores the batch in `static Map<ServerWorld, Map<ChunkPos, ChunkInterpretation>> LATEST`. Accessors: `get(world,pos)`, `latestForWorld(world)`, `clearWorld(world)`. |
| 7 | **Actuator registration** | `field/FieldActuatorRegistry.initialize()` | Clears and re-registers 7 actuators in order: `mob_behavior`, `village`, `weather`, `resource_regeneration`, `particle_visual`, `grass_wear`, `settlement_structure`. Called once from `UTDMod.onInitialize()` (line 93). |
| 8 | **Actuator scheduling + invocation** | `field/FieldActuatorRegistry.actuateAll(ServerWorld, ChunkInterpretation)` | For each loaded candidate chunk, after interpretation, every registered actuator is invoked (except `"weather"`, which is skipped by an explicit id check). Each call is guarded by null checks + `isChunkLoaded`, timed, wrapped in `try/catch(Throwable)`, and logged through `ExperimentLogger.logActuatorInvocation`. **Cadence: every 5 ticks, per chunk, in registration order.** |
| 9 | **Entity / world interaction** | `field/MobBehaviorActuator`, `field/VillageActuator`, `field/ResourceRegenerationActuator`, `field/GrassWearActuator`, `field/SettlementStructureActuator`, `field/ParticleVisualActuator`; plus `interpretation/RegionalWeatherCoordinator`, `core/TensionManager` (custom entity spawns), `ecology/TensionSpawnEcology` | Actuators mutate the world/entities **only from the interpretation bundle** (`ChunkInterpretation`). See 03 and 05. |
| 10 | **Persistence + synchronisation** | `ChunkTensionData.writeNbt/fromNbt`; `core/RegionManager.persistNow`; `network/TensionSyncPacket`, `network/SubstrateOverlayPacket`, `network/PresentationSyncPacket`; `interpretation/WorldPresentationState.update` | Field + traversal + modal + contamination state is persisted per chunk. Region identity is persisted at `SERVER_STOPPING`. Presentation/tension sync runs every 20 ticks. |

---

## 3. Source-derived pipeline diagram

```
                        EVERY SERVER TICK  (TensionServerTick.onEndServerTick)
  player/entity events ──► impulses / traversal / modal inputs  (ChunkTensionData.*)
        │
        ├─ tickCounter % 5 == 0 ─────────────────────────────────────────────►  [SUBSTRATE TICK]
        │        for each ServerWorld sw:
        │           candidates = ChunkTensionData.collectLoadedIntegrationCandidates(isChunkLoaded)
        │           ChunkTensionData.integrateAllSubstrateStates(sw, candidates)   (gather/apply double-buffer)
        │              ├─ snapshotCopy() of every SubstrateState
        │              ├─ SpatialStencil.fromChunkNeighbors(pos, center, snapshot)
        │              ├─ SubstrateTransport.computeIncoming / computeAbsoluteThroughput
        │              ├─ RegionalBaseline.mooreNeighborhoodTarget
        │              └─ SubstrateState.integrateCopy(...)  ──► nextStates ──► substrateStates.put
        │           interpretations = InterpretationService.interpretWorld(sw, candidates)
        │              └─ per chunk: computeSemantics(...) ─► inferIntent(...) ─► BehaviorSelector.select(...)
        │                          ─► new ChunkInterpretation(...) ─► LATEST[world][pos]
        │           RegionalWeatherCoordinator.applyWorldWeather(sw, interpretations)   (world-level, not actuator)
        │           WorldPresentationState.update(sw, interpretations)
        │           for each candidate chunk pos:
        │              FieldActuatorRegistry.actuateAll(sw, interpretations.get(pos))   ──► [ACTUATORS]
        │                 └─ for each actuator (skip id=="weather"):
        │                       actuator.actuate(sw, interpretation)  ──► ActuatorOutcome
        │              updateChunkStateFromMetric(...)  (ChunkState + storm flag)
        │              tickContaminationMemory(...)
        │
        ├─ every tick       : TensionManager.recompute; tickWraithSpawns; tickSerpentSpawns
        ├─ tickCounter % 20 : RegionManager.refresh; player region events; client sync (TensionSync/SubstrateOverlay)
        ├─ tickCounter % 40 : HUD action-bar readout
        └─ tickCounter % 200: RegionDiagnosticsManager.refresh
```

---

## 4. Required architectural findings

### 4.1 Which classes own authoritative state
- **`ChunkTensionData`** (persistent, per-world) — the single owner of the per-chunk substrate field and all derived-per-chunk ledgers (traversal, spatial traffic, contamination, modal, storm flag, TTL access).
- **`SubstrateState`** — the only evolving dynamical field (A/M/transport/D/baseline/external input + aux timers). Local tension is *not* stored; it is computed on demand.
- **`TensionManager`** — world/global scalar tension (recomputed every tick from substrate).
- **`RegionManager` / `Region` / `RegionState`** — persistent regional identity/aggregates.
- **`InterpretationService.LATEST`** — a *cache*, not authoritative state; rebuilt every substrate tick.

### 4.2 Which classes derive interpretations
- `SubstrateObservationModel` (pure observation: localTension, readiness, potential, danger) — **no dynamics**.
- `SubstrateInterpretationEngine.computeSemantics` / `inferIntent` — pure derivation.
- `ModalInterpretationEngine` (only when `UTDConfig.modalEnabled`).
- `BehaviorSelector` — persistence/hysteresis selection.

### 4.3 Which outputs are cached vs recomputed
- **Recomputed every 5 ticks:** `SubstrateSemantics`, `GameplayIntent`, `ChunkInterpretation`, `SpatialStencil` bundle.
- **Cached:** `InterpretationService.LATEST` (world→chunk→bundle), `BehaviorSelector.SELECTORS` (per-world persistence counters). `RegionalWeatherCoordinator` and `WorldPresentationState` read the fresh batch.
- **Persisted (survive restart):** the substrate field, traversal ledger, spatial traffic ledger, contamination, modal state, chunk state, TTL access — but **not** the interpretation cache, semantics, intents, or `LATEST`.

### 4.4 How an actuator obtains an interpretation
`FieldActuatorRegistry.actuateAll(world, interpretation)` passes the already-built `ChunkInterpretation` **by parameter**. Actuators *never* read raw `SubstrateState` from `ChunkTensionData` directly for their decision (they read `interpretation.substrate`, `interpretation.semantics`, `interpretation.primaryIntent`, `interpretation.modalSemantics`, `interpretation.traversalExposure`). The only exception is `GrassWearActuator`, which also reads the persisted `SpatialTrafficLedger` via `ChunkTensionData.getServerState(world).getSpatialTraffic(pos)` — a movement ledger, not raw field state.

### 4.5 How actuators are scheduled
Single driver: `TensionServerTick.tickSubstrate` → `FieldActuatorRegistry.actuateAll` per candidate chunk. There is no per-actuator timer; cadence is inherited from the 5-tick substrate pass. `WeatherActuator` is registered but **skipped in `actuateAll`** (id check); world weather is applied once per pass by `RegionalWeatherCoordinator.applyWorldWeather`.

### 4.6 Unit of operation
- Substrate integration: **per chunk** (loaded candidates), every **5 ticks**.
- Semantics/intent: **per chunk**, every 5 ticks.
- Actuators: **per chunk**, every 5 ticks, iterating **entities inside the chunk area** (`MobBehaviorActuator`/`VillageActuator` query `world.getEntitiesByClass(..., chunkArea)`).
- Weather: **per world**, every 5 ticks.
- Wraith/serpent spawns: **per world**, every tick (probabilistic).

### 4.7 Loaded-chunk and neighbouring-snapshot handling
- Candidates = substrate-state keys filtered by `sw.isChunkLoaded(x,z)`; a chunk with no substrate state never enters the pass.
- Neighbours are read from the **snapshot**; missing neighbours are silently skipped inside `SpatialStencil`/`computeCorridorStrength`/`computeTransportBias`, so a border chunk with unloaded neighbours degrades to a zero-gradient/zero-strength reading (no force-loading).
- `UTDEnvironmentApi.snapshot` explicitly **never force-loads** a chunk and returns `Availability.NO_REGION` / `CHUNK_UNLOADED`.
- TTL pruning: `ChunkTensionData.pruneInactive(45 min)` runs every ~5 min, with extensions for high tension and contamination.

### 4.8 How an actuator safely accesses entities
- Only two actuators touch mobs: `MobBehaviorActuator` (all `MobEntity` except `VillagerEntity`, null-navigation skipped) and `VillageActuator` (`VillagerEntity`).
- Both read entities via `world.getEntitiesByClass(Class, Box chunkArea, predicate)` — a bounded query scoped to `ChunkPos.getStartX/Z() .. +16`.
- Every actuator entry point performs `isChunkLoaded` before any world mutation.
- `actuateAll` wraps every call in `try/catch(Throwable)` and records `FAILED` — a throwing actuator cannot abort the pass.

### 4.9 How systems avoid duplicate work
- One interpretation per chunk per pass, shared by all actuators (no re-derivation).
- `actuateAll` is the single invocation point (no actuator self-schedules).
- `MobBehaviorActuator`/`VillageActuator` use fixed **attribute-modifier UUIDs**, so repeated per-pass application updates the same modifier rather than stacking.
- Resource regeneration and settlement use per-chunk **cooldowns** (`ORE_DEPOSIT_COOLDOWN_TICKS = 600`, `FRONTIER_COOLDOWN_TICKS = 6000`) to rate-limit world mutation.
- Grass wear is idempotent against the persisted traffic ledger (durable-wear ratchet) and bounded by `RoadWearModel.COLUMNS_PER_CELL`.

### 4.10 Which APIs are public / internal / experimental / suitable for extension
See deliverable 02 for the full catalogue. Summary:
- **Public/stable:** `api/UTDEnvironmentApi` (v1), `api/SubstrateEvent` + `SubstrateEventSink`/`SubstrateEventValidator`.
- **Public-by-convention (used cross-package, not a versioned API):** `InterpretationService`, `ChunkInterpretation`, `SubstrateSemantics`, `GameplayIntent`, `IntentType`, `SpatialBehaviorHelper`, `FieldActuator`, `FieldActuatorRegistry`, `SubstrateState`, `ChunkTensionData`.
- **Internal/experimental:** `experiment/*` (harness, ledger), `research/*`, `replay/*`, `diag/*`, `network/*` packets.

### 4.11 Semantics vs presentation conveniences
- **Semantics (field-derived):** `SubstrateSemantics` channels, `GameplayIntent`, `ModalSemantics`.
- **Presentation conveniences:** `ParticleVisualActuator` (SMOKE/HAPPY_VILLAGER/CLOUD/COMPOSTER/ASH), `WorldPresentationState`, action-bar text, `SubstrateOverlayPacket`. These are cosmetic and must not be treated as semantic evidence.

### 4.12 Validated vs unexercised
- **RUNTIME VALIDATED (by prior campaigns, referenced not re-run):** substrate integration, region lifecycle, road/ecology actuators, resource regeneration, persistence. (Prior evidence lives in `validation/UTD_ROAD_ECOLOGY_CLOSURE/`, `validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION/`.)
- **REGISTERED but effectively INACTIVE:** `WeatherActuator` (skipped in `actuateAll`), `TensionMobHooks` (registration commented out at `UTDMod.java:61`), the three `com.utdmod.ai` goals (never attached).
- **UNTESTED in this audit:** live mob behaviour coupling at runtime (no live session was run; see deliverable 10).

---

## 5. Notes / anomalies observed in source (not modified)

1. `TensionSerpentEntity` attributes are **never registered** — `ModEntityAttributes.registerTensionSerpentAttributes()` is an empty stub, and `FabricDefaultAttributeRegistry` is only called for `TENSION_WRAITH`. Yet `TensionManager.triggerSerpentEvent` and `TensionServerTick.tickSerpentSpawns` create and `spawnEntity` a `TENSION_SERPENT`. (Risk: attribute lookup at spawn; see deliverable 05 §Custom entities.)
2. `WeatherActuator.actuate` is a constant `NO_CHANGE`; the registered actuator exists for telemetry-compatibility only.
3. `MobBehaviorActuator` and the disabled `TensionMobHooks` share the **same** attribute-modifier UUIDs (speed/follow), so enabling both would target the same modifiers — consistent, but they are two different write paths to the same attribute.

These are reported for completeness; the audit does not change them.
