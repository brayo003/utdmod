# AWE-0 — Baseline Architecture Map

**Repository:** `/home/lenovo/Git/new_world`
**Branch:** `main`
**Commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Audit date:** 2026-11-18
**Scope:** Part II of `demo/slim/uul`, as extended by `demo/slim/skim`.
**Status of this document:** baseline only. No production behaviour was changed to produce it.

---

## 1. Method and evidence rules

This map was built from the actual source, not from documentation or from the stage list in the
prompt. Every claim below is tied to one of:

| Evidence class | Meaning in this document |
|---|---|
| **Source** | The class/method exists in `src/main/java` at the audit commit. |
| **Registered** | An initializer or event subscription makes it reachable at runtime. |
| **Reachable** | A registered caller can invoke it on a live server tick or on load/save. |
| **Test-covered** | At least one JUnit 5 test under `src/test/java` exercises it. |
| **Headless-verified** | Exercised through the `reference` source set (`simulation_lab/reference/java`) against real production classes. |
| **Live-verified** | Observed on a running Minecraft server in this audit. |

**Live Minecraft was not launched.** Every "runtime" claim in this document is therefore
`NOT EXERCISED` for live gameplay, even where source, registration and tests exist. This is
deliberate: the prompt forbids inferring runtime correctness from class existence, and forbids
launching the game without separate authorization.

Baseline commands and results are recorded in `analysis/AWE_BASELINE_TEST_RESULTS.md`.

---

## 2. Pre-change repository state

| Item | Value |
|---|---|
| HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Branch | `main` |
| Working tree entries at audit start | 339 (`git status --porcelain`) |
| Tracked modifications | include deleted historical reports, modified `bin/` class/resource outputs, modified `analysis/data/*.parquet` |
| Pre-existing untracked | `CHANGELOG.md`, `INNA_EVIDENCE_STAGE/`, `assets/`, parts of `bin/main/`, `src/main/java/com/utdmod/ecology/VisualPattern.java`, `src/test/java/com/utdmod/ecology/RegionEcologyVisualWiringTest.java`, `simulation_lab/reference/contract/source_hashes.txt` |
| Baseline unit tests | 127 result files, **980 tests, 0 failures, 0 errors, 0 skipped** |
| Baseline reference self-test | **16 / 16 PASS** |

The dirty tree is pre-existing user work and was not modified, reset, stashed or committed. New
AWE-0 files are additive only.

---

## 3. Runtime execution spine

Everything world-facing hangs off one server tick handler plus one ecology handler.

```
ServerTickEvents.END_SERVER_TICK
├── TensionServerTick.onEndServerTick            (every tick)
│   ├── tick % 5 == 0   → tickSubstrate()
│   │   ├── ChunkTensionData.collectLoadedIntegrationCandidates()
│   │   ├── ChunkTensionData.integrateAllSubstrateStates()
│   │   │   ├── SpatialStencil.fromChunkNeighbors()
│   │   │   ├── SubstrateTransport.computeIncoming() + computeAbsoluteThroughput()
│   │   │   ├── RegionalBaseline.mooreNeighborhoodTarget()
│   │   │   └── SubstrateState.integrateCopy() → FieldDerivative.computeUnified()
│   │   ├── InterpretationService.interpretWorld()
│   │   ├── RegionalWeatherCoordinator.applyWorldWeather()
│   │   ├── WorldPresentationState.update()
│   │   └── per chunk: FieldActuatorRegistry.actuateAll()
│   │                 ChunkState transition, contamination memory
│   │   └── tick % 6000 == 0 → ChunkTensionData.pruneInactive(45 min wall-clock)
│   ├── tick % 20 == 0  → RegionManager.refresh()
│   │                     └── RegionPersistentState.persist() throttled to 600 ticks (30 s)
│
└── RegionEcologyManager.onEndServerTick        (tick % 4 == 0, one region per gate)
    ├── RegionalSubstrateState.from(region)
    ├── SuccessionModel.update(regional succession, disturbance, recoverySupport)
    ├── selectChunks(region, 2, seeded)
    ├── local SuccessionModel.update() per selected chunk
    └── VisualPattern + direct world.setBlockState mutations
```

Registration order in `UTDMod.onInitialize()`:

1. `FieldActuatorRegistry.initialize()` — populates the actuator map (line 95).
2. `TensionServerTick.register()` — `END_SERVER_TICK` (line 99).
3. `TensionSpawnEcology.register()` (line 100).
4. `RegionEcologyManager.register()` — `END_SERVER_TICK` (line 101), after the substrate hook so
   the same tick sees integrated substrate and a refreshed `RegionManager`.
5. `ExperimentHarnessManager.register()` (line 102).

`RegionEcologyManager.register()` is idempotent; `TensionServerTick.register()` is not guarded but
is called exactly once.

---

## 4. Component inventory

### 4.1 Substrate field (the authoritative solver)

| Component | Responsibility | Key dependencies | Registration / frequency | State ownership | Persistence | Relation to solver | Relation to world mutation |
|---|---|---|---|---|---|---|---|
| `FieldDerivative` | Canonical derivative for A, M, D, B, S. Pure function of local state, stencil, external input, transport, parameters, `FieldStepContext`. | `SpatialStencil`, `ParameterSet`, `FieldStepContext` | Called from `SubstrateState.applyUnifiedFieldStep` every integration step (every 5 ticks) | None (stateless) | None | **Is** the derivative | None |
| `SubstrateState` | Holds A, M, transport, D, B, S plus timers/exposures; Euler-integates on a copy; clamps; computes readiness/radius/capacity | `FieldDerivative`, `SpatialStencil`, `ParameterSet`, `RegionalBaseline` | Instantiated per chunk; integrated every 5 ticks | Per-chunk dynamical state | Written into `ChunkTensionData` NBT (contract v4) | Applies the solver | None |
| `ChunkTensionData` | Per-world `PersistentState`: chunk map, substrate map, impulses, modal state, chunk classification, pruning, gather/apply double buffer | `SubstrateState`, `SubstrateTransport`, `RegionalBaseline`, `SpatialStencil`, `UTDConfig`, telemetry | `END_SERVER_TICK` via `TensionServerTick`; integration every 5 ticks; prune every 6000 ticks | Authoritative per-chunk field + bookkeeping | NBT, `FIELD_CONTRACT_VERSION = 4`, schema migration from v1 | **Owns and schedules** the solver | Indirect: feeds interpretation; no block writes |
| `SpatialStencil` | Finite-difference gradient/Laplacian/curvature over the 8-neighbour chunk ring | `ChunkPos`, neighbour map | Per integration step | None | None | Spatial operator | None |
| `SubstrateTransport` | Pairwise edge flux, depth-scaled local modifiers, absolute throughput | `SubstrateState`, `ParameterSet` | Per integration step | None | None | Transport term inside dA/dD | None |
| `RegionalBaseline` | Moore-neighbourhood persistent target from M, D, fragility; excludes transient A | `SubstrateState`, `ParameterSet` | Per integration step | None | None | Regional B target | None |
| `FieldStepContext` | Per-step gates (memory gate, stability gate, burst EWMA, coherence, exposure) | None | Constructed per integration step | None | None | Conditions the derivative | None |
| `ParameterSet` | All coefficients; runtime singleton | `UTDConfig` | Loaded once per world; `runtime()` cached | Global parameters | Not persisted (code defaults + config) | Parameterizes solver | None |

### 4.2 Interpretation

| Component | Responsibility | Registration / frequency | State | Persistence | Solver relation | World mutation |
|---|---|---|---|---|---|---|
| `InterpretationService` | Batch semantic/intent derivation per loaded substrate chunk | Called every integration step from `tickSubstrate` | Static per-world selector + latest map | None (recomputed) | **Reads** post-step substrate | None |
| `SubstrateInterpretationEngine` | Pure semantics/intent computation from A/M/D/B/readiness/capacity + stencil | Called by `InterpretationService` | None | None | Read-only | None |
| `RegionalWeatherCoordinator` | Aggregate regional evidence; decide/apply weather | Every integration step | Weather decision per world | Via world weather state | Reads interpretations | Mutates weather |
| `WorldPresentationState` | Presentation-facing aggregate | Every integration step | Per-world | None | Reads interpretations | Client-facing only |

`InterpretationService` is the only sanctioned bridge from substrate numbers to meaning. AWE must
extend this layer rather than invent a parallel interpretation.

### 4.3 Actuators

Registered by `FieldActuatorRegistry.initialize()`:

| Actuator id | Class | Registered | Invoked by `actuateAll` | Mutates world | Notes |
|---|---|---|---|---|---|
| `mob_behavior` | `MobBehaviorActuator` | Yes | Yes | Entity effects | Hostile pressure path replaces `TensionMobHooks` |
| `village` | `VillageActuator` | Yes | Yes | Yes | Settlement/village decisions |
| `weather` | `WeatherActuator` | Yes | **No — skipped by id** | Weather | Weather runs through `RegionalWeatherCoordinator` instead. **Registered but bypassed in the actuator loop.** |
| `resource_regeneration` | `ResourceRegenerationActuator` | Yes | Yes | Yes | Converts aged ground/stone at a fixed per-chunk probe column; no road-ownership check (see frozen residual campaign) |
| `particle_visual` | `ParticleVisualActuator` | Yes | Yes | Particles only | Visual |
| `grass_wear` | `GrassWearActuator` | Yes | Yes | Yes | Uses `TerrainMutationSafety` |
| `settlement_structure` | `SettlementStructureActuator` | Yes | Yes | Yes | Structure placement with its own guards |

`actuateAll` skips any chunk not currently loaded and catches per-actuator exceptions so one
failure cannot abort the loop. Every invocation is logged with a nanosecond duration and outcome.

**Critical fact for AWE:** no actuator can originate forcing. Each consumes a
`ChunkInterpretation` derived from substrate state. There is no actuator that writes back into the
substrate solver. AWE-3 must add an endogenous forcing term to `FieldDerivative`; it cannot be
implemented as an actuator.

### 4.4 Ecology / succession (the closest existing analogue to AWE)

| Component | Responsibility | Registration / frequency | State | Persistence | Solver relation | World mutation |
|---|---|---|---|---|---|---|
| `RegionEcologyManager` | Region policy, succession stepping, local chunk succession, visual application | `END_SERVER_TICK`, gated `tick % 4 == 0`, **one region per gate** | Transient maps keyed by region identity and `LocalKey(world,x,z)` | Through `RegionPersistentState` snapshot | Reads `RegionalSubstrateState.from(region)`; never writes substrate | **Direct `world.setBlockState`** through `VisualPattern`, with `TerrainMutationSafety` guards |
| `SuccessionModel` | Pure decision layer: disturbance/recovery → stage, progress, litter, vegetation condition | Called by `RegionEcologyManager` | None | None | None | None |
| `SuccessionState` | Bounded progression variables (degradation [0,4], recovery [0,4], ground disturbance [0,1], vegetation [0,1], regeneration, stability, stage, timestamp) | Held per region / per local unit | Yes | NBT in `RegionPersistentState` schema 2 | None | None |
| `LocalEcologyState` | Chunk-local ecological unit: `SuccessionState` + local disturbance + dominant type + last update tick | Held in transient map | Yes | NBT via `RegionPersistentState.LocalUnitRecord` | None | None |
| `DisturbanceInterpreter` | Converts counter **increments** into bounded disturbance energy and type breakdown | Every region step | None | None | None | None |
| `SpatialEcology` | Neighbour disturbance/recovery influence and effective stage | Every local step | None | None | None | None |
| `VisualPattern` | Deterministic spatial pattern selection for visual application | Every region step | None (pure) | None | None | Indirectly, via manager |
| `TensionSpawnEcology` | Contextual spawn weighting from ecology | `END_SERVER_TICK` | Per-world | None | Reads region ecology | Spawns entities |
| `RegionHistory` | Region event counters (mining, trees, fires, structures, animals, crops) | Updated by events | Yes | NBT | Indirect disturbance input | None |
| `RegionPersistentState` | Durable region identity, history, succession, local units | `RegionManager.refresh` runs every 20 ticks, but durability capture is throttled to `PERSIST_INTERVAL_TICKS = 600` (30 s) and forced at `SERVER_STOPPING` | Yes | Overworld `PersistentState`, schema 2, 7-day grace, 4096 records, 32768 local units | None | None |

**How ecology is actually reached today:** `RegionManager` discovers/refreshes regions from player
presence and world activity. `RegionEcologyManager` iterates `RegionManager.getRegions()` and picks
exactly one region per `REGION_STEP` gate by round-robin. A region is therefore advanced once every
`4 × N` server ticks where `N` is the number of live regions. Regions not in `RegionManager` are not
advanced at all. There is no background regional scan.

**How succession actually behaves today:** `SuccessionModel.update` applies degradation only when
`disturbance > 0` and recovery only when `recoverySupport > 0 && degradationProgress > 0`. With both
zero it **holds** — a stationary equilibrium. `recoverySupport` itself requires
`lowTensionTicks ≥ 40` region steps. This is a disturbance-reactive model, not an autonomous one.
It is the correct substrate to extend for AWE-2.5, and the wrong thing to duplicate.

### 4.5 Persistence and lifecycle

| Store | File / mechanism | What it holds | Key lifecycle risk |
|---|---|---|---|
| `ChunkTensionData` | Per-world `PersistentState`, contract v4 | Substrate A/M/D/B/S, transport, timers, impulses, modal state, chunk state, contamination, traffic, last-access | `pruneInactive` removes substrate and all per-chunk maps after **45 min wall-clock** (extended to 4–6 h at high tension/contamination). Removing state destroys AWE-relevant history unless AWE keeps its own durable record. |
| `RegionPersistentState` | Overworld `PersistentState`, schema 2 | Region identity/world/chunks/age/maturity/state/history/succession; chunk-local ecological units | Capture is a **snapshot of currently live/cached state**: `localUnits.clear()` then re-add from `RegionEcologyManager.snapshotLocalForPersistence()`. A unit evicted from the transient cache (6000-tick retention) is dropped at the next capture unless still live. |
| `RegionEcologyManager` transient maps | In-memory | stress, history, previous state, low-tension ticks, succession, local ecology, last counters/breakdown | Evicted after `IDENTITY_CACHE_RETENTION_TICKS = 6000` ticks without a live identity. No dormant advancement while absent. |
| `ModalState` | Inside `ChunkTensionData` | Aspect intensity/exposure history | Pruned with the chunk. |

**Consequence for AWE-6:** durable autonomous environmental state must not live only inside
`ChunkTensionData` (wall-clock pruning) or only inside transient ecology maps (cache eviction).
It needs its own bounded durable record plus a dormant integrator. This is a design constraint, not
an implementation yet.

---

## 5. Capability classification (the four distinctions)

Legend: **Y** = yes; **N** = no; **B** = bypassed/disabled in the registered path.

| Capability | Source | Registered | Reachable | Test-covered | Headless-verified | Live-verified |
|---|---|---|---|---|---|---|
| Substrate field integration | Y | Y | Y (every 5 ticks) | Y | Y | NOT EXERCISED |
| Substrate persistence (v4) | Y | Y | Y | Y | Partial | NOT EXERCISED |
| Interpretation → intents | Y | Y | Y (every integration) | Y | Y | NOT EXERCISED |
| `mob_behavior` actuator | Y | Y | Y | Y | N/A | NOT EXERCISED |
| `village` actuator | Y | Y | Y | Y | N/A | NOT EXERCISED |
| `weather` actuator | Y | Y | **B** (skipped; coordinator used) | N | N/A | NOT EXERCISED |
| `resource_regeneration` actuator | Y | Y | Y | Y | N/A | NOT EXERCISED |
| `particle_visual` actuator | Y | Y | Y | N | N/A | NOT EXERCISED |
| `grass_wear` actuator | Y | Y | Y | Y | N/A | NOT EXERCISED |
| `settlement_structure` actuator | Y | Y | Y | Y | N/A | NOT EXERCISED |
| Region policy (`selectPolicy`) | Y | Y | Y | Y | N/A | NOT EXERCISED |
| Regional succession step | Y | Y | Y (1 region / gate) | Y | N/A | NOT EXERCISED |
| Local chunk succession | Y | Y | Y (2 chunks / region step) | Y | N/A | NOT EXERCISED |
| Visual ecology mutation | Y | Y | Y | Y | N/A | NOT EXERCISED |
| `TensionMobHooks` | Y | **N** (commented out) | **N** | N | N/A | RUNTIME DISABLED |
| `AutoMiningValidator` | Y | **N** (commented out) | **N** | N | N/A | RUNTIME DISABLED |
| AWE environmental state E | **N** | **N** | **N** | **N** | **N** | NOT IMPLEMENTED |
| AWE endogenous forcing G_endo | **N** | **N** | **N** | **N** | **N** | NOT IMPLEMENTED |
| AWE source attribution | **N** | **N** | **N** | **N** | **N** | NOT IMPLEMENTED |
| AWE dormant environmental integrator | **N** | **N** | **N** | **N** | **N** | NOT IMPLEMENTED |
| AWE ecological succession process variables | **N** | **N** | **N** | **N** | **N** | NOT IMPLEMENTED |

There is **no AWE class, package, config key, test or experiment** at the audit commit. The string
`AWE`, `endogenous`, and `AutonomousWorld` do not appear in `src/main/java` or in the reference
source set. AWE-0 is therefore a true baseline, not a re-entry after prior AWE work.

---

## 6. Existing autonomy gaps, stated precisely

1. **No endogenous source.** In `ChunkTensionData.integrateAllSubstrateStates`, `externalInput`
   comes only from `consumeInstantaneousImpulse(pos)` plus an optional config bias. Both are
   player/experiment driven. No component injects forcing because the world exists.
2. **Zero input is a fixed point.** Verified numerically: A=M=D=B=0, S=0.5 → every derivative is
   exactly `0.0` for 400 integration steps (100 s). See
   `analysis/AWE_EXISTING_FIELD_MATHEMATICS.md` §7.
3. **Perturbations only decay.** A uniform 0.5/0.5/0.2/0.1 state relaxes monotonically; it never
   re-excites. A spatial bump dissipates. No self-sustaining pattern exists.
4. **Succession holds without disturbance.** `SuccessionModel.update` returns unchanged state when
   `disturbance == 0` and `recoverySupport == 0`. A pristine region never matures on its own.
5. **Ecology only advances live regions.** `RegionManager.getRegions()` is populated from player
   presence/world activity. An abandoned region is not stepped.
6. **Ecology mutates the world outside the actuator registry.** `RegionEcologyManager` calls
   `world.setBlockState` directly after `TerrainMutationSafety` eligibility checks. This is an
   existing second mutation path. AWE-5 must integrate with it, not pretend the registry is the only
   writer.
7. **Pruning is wall-clock based.** `pruneInactive` uses `System.currentTimeMillis()`, not game
   time. AWE's dormant evolution must be defined against game time and must not depend on the
   pruning window.
8. **Persistence is snapshot-based, not append-only.** `RegionPersistentState` rebuilds its local
   unit list from live caches at each capture. Long-horizon AWE history needs an explicit durable
   representation.

---

## 7. Design constraints this map imposes on AWE

These are constraints derived from the code, not preferences.

1. **Forcing enters at `FieldDerivative.computeUnified`.** That is the only place where A, M, D, B
   and S derivatives are produced. Adding a source anywhere else would create a second solver.
2. **External and endogenous contributions must be separate arguments/terms.** `external` is
   already attenuated by S (`effectiveExternal`). Endogenous forcing must be attributable, so it
   cannot simply be folded into the same scalar without instrumentation.
3. **State belongs either in `SubstrateState`/`ChunkTensionData` or in a new bounded durable
   record.** It must not be duplicated across both.
4. **Scheduling must stay inside `TensionServerTick`/`RegionEcologyManager`.** No new tick handler
   that scans the world. New global work must be bounded per tick.
5. **Ecology must reuse `SuccessionState` and `LocalEcologyState`.** The succession variables are
   already persisted with migration; adding a parallel state would violate the directive.
6. **World mutation must go through existing safety and budget rules.** `TerrainMutationSafety`,
   loaded-chunk checks, `CHUNKS_PER_REGION`, `BLOCKS_PER_CHUNK` and the per-step selection cap are
   the current budget.
7. **Dormant evolution must reuse the production derivative and substep it.** The reference
   integrator already reproduces the production gather/apply sequence and is the mandated harness.

---

## 8. AWE staging against the actual code

| Stage | Code reality | Entry point to extend |
|---|---|---|
| AWE-0 | This audit. No AWE code. | — |
| AWE-1 Deterministic environmental initialization | Absent. Existing ecology initializes every `SuccessionState` to zero/HEALTHY; no terrain/climate-derived initialization. | `LocalEcologyState` creation in `RegionEcologyManager.getOrCreateLocal`, plus a deterministic sampler from world seed/position/biome |
| AWE-2 Foundational processes + resource turnover | Absent as autonomous processes. `ResourceRegenerationActuator` is a downstream block converter, not a resource process. | New bounded environmental state E + its derivative/step, driven by the same tick spine |
| AWE-2.5 Primary/secondary succession | Reactive only (`SuccessionModel`). Primary succession cannot start without disturbance. | `SuccessionModel.update` call site and state initialization; E→succession coupling |
| AWE-3 Endogenous UTD coupling | Absent. | `FieldDerivative.computeUnified` source term, threaded through `SubstrateState.applyUnifiedFieldStep` and `ChunkTensionData.integrateAllSubstrateStates` |
| AWE-4 Spatial interaction | Substrate transport + `SpatialEcology` neighbour influence exist; ecology has no environmental spatial transport. | `SpatialEcology` + E neighbour coupling |
| AWE-5 Interpretation/actuator integration | Interpretation reads substrate only; no ecology semantics; `VisualPattern` is a separate mutation path. | `SubstrateInterpretationEngine`/`InterpretationService` extension + actuator consumption |
| AWE-6 Persistence/dormant evolution | Snapshot persistence exists; no dormant stepping. | `RegionPersistentState` new record + bounded dormant integrator using `ReferenceIntegrator` semantics |
| AWE-7 Numerical validation | Reference harness exists (contract, parity, determinism). No AWE experiments. | New reference experiment families + S1–S10 |
| AWE-8 Performance gate | Tick profiler exists; no AWE workload measurement. | Scaled reference runs + scheduler budget evidence |

---

## 9. Verdicts for AWE-0 architecture

| Item | Verdict | Basis |
|---|---|---|
| Existing solver identified and mapped | **PASS** | Source + registration + tests + headless reproduction |
| Existing interpretation layer identified | **PASS** | Source + registration + tests |
| Existing actuator registry identified | **PASS** | Source + registration + tests; weather bypass documented |
| Existing ecology/succession layer identified | **PASS** | Source + registration + tests |
| Persistence and pruning behaviour identified | **PASS** | Source + tests; wall-clock pruning and snapshot capture documented |
| AWE implementation present | **NOT IMPLEMENTED** | No AWE symbols in source or reference set |
| Autonomous environmental forcing present | **NOT IMPLEMENTED** | No source term; zero-input fixed point reproduced |
| Live runtime behaviour verified | **NOT EXERCISED** | Minecraft not launched by instruction |

---

## 10. Files read for this map

Production: `FieldDerivative`, `SubstrateState`, `ChunkTensionData`, `ParameterSet`,
`FieldStepContext`, `SpatialStencil`, `SubstrateTransport`, `RegionalBaseline`,
`TensionServerTick`, `InterpretationService`, `SubstrateInterpretationEngine`,
`RegionalWeatherCoordinator`, `FieldActuatorRegistry`, all seven actuators, `RegionEcologyManager`,
`SuccessionModel`, `SuccessionState`, `LocalEcologyState`, `DisturbanceInterpreter`,
`SpatialEcology`, `VisualPattern`, `RegionHistory`, `RegionPersistentState`, `RegionManager`,
`TerrainMutationSafety`, `UTDMod`, `UTDConfig`.

Reference: `ReferenceIntegrator`, `ReferenceRunner`, `ReferenceConfig`, `SyntheticGrid`,
`SyntheticChunk`, `ReferenceTickLoop`, `ContractVerifier`, `ExperimentFramework`.

Tests: `ZeroInputBaselineTest`, `FieldDerivativeParityTest`, `FieldContractDynamicsTest`,
`SuccessionModelTest`, `RegionEcologyManagerTest`, `RegionEcologyRegistrationTest`,
`RegionEcologyVisualWiringTest`, `ChunkTensionPersistenceTest`, `ChunkTensionTtlPersistenceTest`.
