# Equation and Orchestration Fidelity Matrix

**Phase:** 3 — Phase 2 production-oracle parity plus Phase 3 region, path, persistence, actuator,
event-pathway and experiment-framework verification.
**Legend**

| Class | Meaning |
|---|---|
| **EXACT** | The production method executes unchanged, or the reference is proven production-equivalent to floating-point roundoff. |
| **PARTIAL** | Production arithmetic or ordering is reproduced, or only part of the production path is exercised. Not live-world parity. |
| **APPROXIMATE** | Deliberate numerical simplification. |
| **MISSING** | Not implemented in the reference; observations are explicitly unavailable. |
| **NOT VERIFIED** | No runtime evidence; live-world behaviour is outside the headless claim. |
| **CLASS D** | Requires a live Minecraft/Fabric runtime or world mutation; excluded from headless claims. |

> Reusing a class does not by itself make the surrounding orchestration EXACT. Each row states
> precisely what is authoritative and what remains unverified. Phase 3 never promotes a mechanism
> to EXACT merely because it compiles or because a fixture reuses production classes.

---

## 1. Field dynamics

| Mechanism | Production authority | Reference path | Class | Notes |
|---|---|---|---|---|
| Activation derivative `dA` | `FieldDerivative.computeUnified` | same method | EXACT | Same coupling matrix, susceptibility, decay, transport terms |
| Memory derivative `dM` | `FieldDerivative.computeUnified` | same method | EXACT | Memory formation/decay/diffusion |
| Field-depth derivative `dD` | `FieldDerivative.computeUnified` | same method | EXACT | Ledger, growth factor, erosion, diffusion |
| Baseline derivative `dB` | `FieldDerivative.computeUnified` | same method | EXACT | Local drive, regional pull, relaxation |
| Structural-resistance derivative `dS` | `FieldDerivative.computeUnified` | same method | EXACT | Build, recenter, impulse and burst loss |
| Euler update | `SubstrateState.applyUnifiedFieldStep` | `SubstrateState.integrateCopy` | EXACT | `state = clamp(prev + derivative)` |
| Clamping | `applyUnifiedFieldStep` | production method | EXACT | A/M/D/B `[0,4]`, S `[0,1]`, transport `>=0` |
| Burst EWMA | `applyUnifiedFieldStep` | production method | EXACT | `alpha = 0.25/5 = 0.05` |
| Activation/flow exposure filters | `applyUnifiedFieldStep` | production method | EXACT | Low-pass filters with production taus |
| Memory timer + gate | `applyUnifiedFieldStep` | production method | EXACT | Pre-step A, +0.25 s per step |
| Stability timer + gate | `applyUnifiedFieldStep` | production method | EXACT | Pre-step A/M/D + post-update EWMA |
| Coherence / organisation in dynamics | `FieldDerivative.computeUnified` | production method | EXACT | Internally computed by production |
| Coupling matrix | `ParameterSet` / `CouplingMatrix` | production objects | EXACT | Captured in parameter hash |

## 2. Spatial mechanisms

| Mechanism | Production authority | Reference path | Class | Notes |
|---|---|---|---|---|
| 8-neighbour stencil | `SpatialStencil.fromChunkNeighbors` | same method | EXACT (equation) | Neighbour population is synthetic → PARTIAL overall |
| Pairwise incoming transport | `SubstrateTransport.computeIncoming` | same method | EXACT (equation) | Tick-start snapshot lookup |
| Absolute throughput | `SubstrateTransport.computeAbsoluteThroughput` | same method | EXACT (equation) | |
| Transport radius | `SubstrateTransport.computeTransportRadius` | production `refreshDerivedObservables` | EXACT | |
| Regional baseline target | `RegionalBaseline.mooreNeighborhoodTarget` | same method | EXACT (equation) | Aspect-history lookup from synthetic modal map |
| Persistent regional contribution | `RegionalBaseline.persistentContribution` | same method | EXACT | |
| Loaded-vs-unloaded neighbour semantics | `ChunkTensionData` snapshot + `isChunkLoaded` | `SyntheticGrid` | PARTIAL | Persisted unloaded states still visible; absent states omitted |
| Tick-start double buffering | `integrateAllSubstrateStates` | `ReferenceIntegrator.step` | PARTIAL | Same ordering, reimplemented loop |

## 3. Orchestration and cadence

| Mechanism | Production authority | Reference path | Class | Notes |
|---|---|---|---|---|
| 5-tick integration trigger | `TensionServerTick.onEndServerTick` | `ReferenceTickLoop.isIntegrationTick` | PARTIAL | Same modulo rule; no server hook |
| 0.25 s timebase | `ParameterSet.INTEGRATION_DT_SECONDS` | same constant | EXACT | |
| 20-tick region refresh | `RegionManager.refresh` | `RegionProductionOracle` executes the production method | EXACT (region aggregation) | 13 fixtures / 21 refreshes / 441 comparisons; world diagnostics not executed |
| 200-tick diagnostics | `RegionDiagnosticsManager.refresh` | not executed | MISSING | Not required by F01–F14; documented outside the dependency graph |
| Global tension | `TensionManager.recompute` | `SyntheticGrid.globalTension`; oracle executes production | PARTIAL (reference mean) / EXACT (oracle) | Mean parity proven; full metric population proven in oracle |
| Global variance/max/storm state | `TensionManager` | oracle captures all recompute metrics | PARTIAL | Variance/max/active/depth/memory/A parity on fixtures; not yet in `trajectory.csv` |
| Chunk-state transitions | `TensionServerTick.updateChunkStateFromMetric` | state codec executed; transition body not | PARTIAL | Ordinal round-trip and invalid→STABLE verified; live transition function not exercised |
| Contamination memory | `ChunkTensionData.tickContaminationMemory` | — | MISSING | Not required by F01–F14 |
| TTL pruning | `ChunkTensionData.pruneInactive` | — | MISSING | Not required by F01–F14 |
| Persistence (NBT) | `ChunkTensionData` NBT codec | exact production write/read | EXACT (codec) / PARTIAL (file I/O) | 12 cases / 97 checks; synthetic `PersistentStateManager`, not a real world save |

## 4. Inputs and perturbations

| Mechanism | Production authority | Reference path | Class | Notes |
|---|---|---|---|---|
| Movement magnitudes | `TensionServerTick.trackPlayerMovement` | `InputType` + source anchors | PARTIAL | Values pinned by source anchor; live player-state detection absent |
| Mining base magnitudes | `ChunkTensionManager.addMiningTension` | production method executes | EXACT | Base block map and rate multiplier verified |
| Mining rate multiplier / decay | `ChunkTensionManager` + `ChunkTensionData` | production method + reference loop | PARTIAL | `applied = base*(1+rate*0.12)`, rate `+1`, decay `0.980`, drop `<0.01` |
| Forestry spread | `ChunkTensionManager.addForestryTension` | production method executes | EXACT | `0.42 × base` to four cardinal neighbours; halo materialization verified |
| Combat / portal / enchant / ritual / bulk / sleep magnitudes | `TensionEvents`, `ChunkTensionManager` | production constants reflected; aspect application executes | EXACT (magnitude constant + aspect) / PARTIAL (entry hook) | Split fidelity in §11 |
| Aspect contribution vectors | `AspectContributionTable.forPerturbationType` | same method | EXACT | 11 vectors checked element-by-element |
| Research gating | `ResearchConfig` / `ResearchPerturbationBridge` | — | MISSING | Inputs assumed authorized |
| Impulse accumulation | `addInstantaneousImpulse` (`Double::sum`) | production method executes | EXACT | Consumed once per integration |
| Impulse consumption | `consumeInstantaneousImpulse` | production method executes | EXACT | Read-and-remove once per step |
| Player/world events | Fabric callbacks | event catalogue only | PARTIAL / CLASS D | Entry registration requires a live server |

## 5. Modal / aspects

| Mechanism | Production authority | Reference path | Class | Notes |
|---|---|---|---|---|
| Aspect integration | `ModalState.integrateStep` | same method | EXACT | Modal pass after substrate apply |
| Aspect parameters | `ModalParams` | production object | EXACT | Defaults |
| Aspect intensity/exposure observation | `ModalState.getIntensity/getExposure` | same methods | EXACT if modal enabled | Explicitly unavailable when disabled |
| Modal scheduling from inputs | `ChunkTensionData.addModalContribution` | production bridge executes | EXACT (application) / PARTIAL (schedule) | Aspect vectors and accumulator writes verified |
| Modal persistence | `ModalState.writeNbt/fromNbt` | exact production codec | EXACT | Optional `modal` tag only when `UTDConfig.modalEnabled`; v1→v2 migration verified |

## 6. Observation and interpretation

| Mechanism | Production authority | Reference path | Class | Notes |
|---|---|---|---|---|
| Local tension `T(x)` | `SubstrateObservationModel.computeLocalTension` | same method | EXACT | |
| Semantic interpretation | `SubstrateInterpretationEngine.computeSemantics` | same method | EXACT (read-only) | Used for corridor/road diagnostics |
| Gate/coherence/organisation columns | private production helpers | `Gates` mirrors | PARTIAL | Reflectively compared to production; never fed back |
| Unavailable fields | — | `StepRecord.unavailable` | EXACT (explicit) | Empty CSV cells + reason list, never zero |
| Region columns | `RegionManager` | region harness, not the trajectory schema | PARTIAL | Region fixtures verified; `trajectory.csv` still emits unavailable region columns |
| Path columns | path decision layer | path harness, not the trajectory schema | PARTIAL | Numerical decision verified; block mutation NOT VERIFIED |

---

## 7. Phase 3A — regions

Production authority: `com.utdmod.core.RegionManager` and `com.utdmod.core.Region`.
Execution: `RegionProductionOracle` constructs a fake server world and calls the real
`RegionManager.refresh`; `RegionParityHarness` matches regions by canonical chunk-set key, never by
ID, because production allocates IDs per refresh.

| Mechanism | Production authority | Reference path | Class | Evidence |
|---|---|---|---|---|
| Candidate selection | `RegionManager.refresh` | production method | EXACT | 13 fixtures / 21 refreshes |
| Loaded eligibility | `RegionManager.refresh` | production method | EXACT | unloaded boundary fixture |
| 4-connectivity | `RegionManager` cardinal offsets | production method | EXACT | diagonal-only fixture forms two regions |
| Creation / threshold | `T > CHUNK_REGION_FORMATION_THRESHOLD (0.02)` | production method | EXACT | threshold-boundary fixture |
| Region IDs / refresh | per-refresh `nextId++` | production method | EXACT (per-refresh) | IDs are not persistent; inheritance is chunk-overlap based |
| Centroid / size | `Region` aggregation | production + independent reference | EXACT | 441 comparisons |
| Mean / max tension | `Region` aggregation | production method | EXACT | |
| Age / maturity | `RegionManager` | production method | EXACT | growth/disappearance fixtures |
| State classification | `Region.classifyState` | production method | EXACT | DORMANT / GROWING / STRAINED / FRACTURED / ANCIENT; fractured fixture → FRACTURED |
| Inheritance | `previousRegionByChunk` best overlap | production method | EXACT | split / merge / state-inheritance fixtures |
| Disappearance / reformation | `RegionManager` | production method | EXACT | reformation fixture |
| Region diagnostics | `RegionDiagnosticsManager` | not executed | MISSING | Not required by F01–F14 |
| Player-facing region feedback | client/UI | not executed | NOT VERIFIED / CLASS D | |

## 8. Phase 3B — paths

Production authority: `com.utdmod.interpretation` path/corridor code and
`com.utdmod.field.GrassWearActuator`; block mutation requires a real Minecraft world.

| Mechanism | Production authority | Reference path | Class | Evidence |
|---|---|---|---|---|
| Corridor strength | production interpretation | `PathProductionOracle` / `ReferencePathModel` | EXACT | 16 fixtures / 631 comparisons |
| Neighbour selection | production interpretation | production decision layer | EXACT | symmetric/asymmetric fixtures |
| Transport differences | production interpretation | production decision layer | EXACT | |
| Eligibility thresholds | `CORRIDOR_STRENGTH_THRESHOLD = 1e-6` | production decision layer | EXACT | below/at/above threshold fixtures |
| Tendency threshold | `ROAD_FORMATION_THRESHOLD = 0.45` | production decision layer | EXACT | high-tendency no-gradient fixture |
| `CREATE_ROAD` intent | production interpretation | production decision layer | EXACT | explicit CREATE_ROAD fixture |
| Activation/persistence gates | `activation >= 0.005`, `persistenceTicks >= 3` | production decision layer | EXACT | activation and persistence fixtures |
| Existing path detection | production interpretation | production decision layer | EXACT | existing-path fixture |
| Direction selection | production interpretation | production decision layer | EXACT | cardinal direction |
| Cooldowns | production actuator/orchestrator | production decision layer | EXACT | |
| Loaded/unloaded boundary | production loaded predicate | production decision layer | EXACT | loaded-boundary fixture |
| Block mutation request | `GrassWearActuator` | `PathMutationEmulator` | NOT VERIFIED / CLASS D | `GRASS_BLOCK→DIRT_PATH`, `DIRT→COARSE_DIRT` modelled, not executed |
| Path wear / world placement | production `setBlockState` | not executed | NOT VERIFIED / CLASS D | Block registry unavailable headlessly |

## 9. Phase 3C — persistence

Execution: `PersistenceVerifier` writes and reads production `ChunkTensionData` NBT through a fake
`PersistentStateManager`; `UTDConfig.modalEnabled` is enabled temporarily and restored.

| Mechanism | Production authority | Class | Evidence |
|---|---|---|---|
| Substrate field round-trip | `ChunkTensionData.writeNbt/fromNbt` | EXACT | all fields, 12 cases / 97 checks |
| Modal round-trip | `ModalState.writeNbt/fromNbt` | EXACT | modal tag present only when enabled |
| Transient impulses | `instantaneousImpulses` | EXACT | not persisted |
| Missing activation | `fromNbt` | EXACT | substrate skipped, no state created |
| Missing resistance | `fromNbt` | EXACT | defaults to `0.5` |
| Explicit zero resistance | `fromNbt` | EXACT | preserved as `0.0` |
| Non-finite values | `fromNbt` sanitization | EXACT | sanitized to finite defaults |
| Legacy `localTensions` | `fromNbt` migration | EXACT | accepted |
| v1→v2 modal migration | `ModalState.fromNbt` | EXACT | migrated |
| Contract-id alias | `fromNbt` | EXACT | accepted |
| Chunk-state ordinal | `ChunkState` codec | EXACT | invalid ordinal → `STABLE` |
| Loaded candidate filtering | `collectLoadedIntegrationCandidates` | EXACT | loaded/persisted predicate |
| Real world save-file I/O | Minecraft `PersistentStateManager` | PARTIAL / NOT VERIFIED | synthetic directory only |

## 10. Phase 3D — actuators

Execution: `ActuatorProductionOracle` reflectively invokes package-private production decision
helpers; `ActuatorParityHarness` compares them with `ActuatorDecisionModel`. World mutation is
never executed.

| Mechanism | Decision class | Mutation class | Evidence |
|---|---|---|---|
| Grass wear | CLASS A (decision arithmetic) | CLASS D | decision gate and corridor step arithmetic catalogued |
| Resource regeneration — ore | EXACT (decision) | CLASS D | strict `> 0.05` threshold, Y `-1..-32`, vein `1..4` |
| Resource regeneration — crops | CLASS B (model vs hand-derived) | CLASS D | `RECOVER || successionPotential > 0.42` |
| Resource regeneration — surface | CLASS B | CLASS D | same gate; surface block writes not executed |
| Crystallisation feedback | PARTIAL (notification/visual) | CLASS D | feedback of ore regeneration, not a separate substrate actuator |
| Mob behaviour | CLASS B | CLASS D | threshold catalogue; entity mutation not executed |
| Village | CLASS B | CLASS D | threshold catalogue; village mutation not executed |
| Weather | NOT IMPLEMENTED in the active actuator path | CLASS D | registered but skipped by `FieldActuatorRegistry` |
| Particle visual | CLASS B | CLASS D | client rendering not executed |
| Settlement structure | CLASS B | CLASS D | frontier cooldown catalogue; block writes not executed |

Verified details: ore threshold is strict (`0.05` exactly ineligible), cooldown is 600 ticks
inclusive, cleanup removes entries strictly older than 1200 ticks, and geometry targets are
`-1..-32` with vein size `1..4`.

## 11. Phase 3E — event pathways

Fidelity is split so partial verification is never overstated:

- **magnitude** — production arithmetic executed (`EXACT_EXECUTED`), production constant read by
  reflection (`CONSTANT_REFLECTED`), or source-anchor only (`SOURCE_ANCHORED`);
- **aspect** — production `AspectContributionTable` and modal application executed
  (`EXACT_EXECUTED`);
- **entry** — live Fabric registration/hook, which always requires a runtime (`PARTIAL`).

| Pathway | Magnitude | Aspect | Entry | Overall |
|---|---|---|---|---|
| Movement | `SOURCE_ANCHORED` (0.0015 / 0.0022 / 0.0020 / 0.0035, Nether ×1.25) | EXACT (all-zero vector) | PARTIAL | PARTIAL |
| Sleep | `CONSTANT_REFLECTED` (−0.020) | EXACT (BIOLOGICAL 0.02) | PARTIAL | PARTIAL |
| Portal | `CONSTANT_REFLECTED` (0.050) | EXACT (COMBATIVE 0.03, ARCANE 0.02) | PARTIAL | PARTIAL |
| Enchant | `CONSTANT_REFLECTED` (0.010) | EXACT (ARCANE 0.08) | PARTIAL | PARTIAL |
| Ritual | `CONSTANT_REFLECTED` (0.030) | EXACT (ARCANE 0.08) | PARTIAL | PARTIAL |
| Bulk build | `CONSTANT_REFLECTED` (0.010; 30 placements / 5000 ms) | EXACT (EXTRACTIVE 0.04) | PARTIAL | PARTIAL |
| Deep mining | `CONSTANT_REFLECTED` (0.0015; Y<20; every 200 ticks) | EXACT (EXTRACTIVE 0.06) | PARTIAL | PARTIAL |
| Forestry | `EXACT_EXECUTED` (0.025 mature / 0.015 sapling; 0.42 cardinal) | EXACT (EXTRACTIVE 0.05, BIOLOGICAL 0.03) | PARTIAL | PARTIAL |
| Combat | `EXACT_EXECUTED` (0.015 / 0.06 / 0.08 / 0.20) | EXACT (COMBATIVE 0.10 / 0.20) | PARTIAL | PARTIAL |
| External API | `EXACT_EXECUTED` (cap 2.0) | EXACT (cap 1.0) | EXACT_EXECUTED | `EXECUTED_HEADLESS` |

10 pathways / 311 checks. The external API boundary (`SubstrateEventSink`/`SubstrateEventValidator`)
is fully executed headlessly. Live event registration remains CLASS D.

## 12. Phase 3F/3G/3H — experiment framework

`ExperimentFramework` validates every F01–F14 specification without executing a family:

| Mechanism | Class | Evidence |
|---|---|---|
| 15-point specification schema | EXACT (validated) | 14/14 specifications, 179 checks |
| CLASS separation | EXACT (validated) | 13 CLASS A, 1 CLASS B, 0 C, 0 D |
| Config parsing and existence | EXACT (validated) | `ReferenceConfig` parses every reference-config family |
| Guarded CLASS_B overrides | EXACT (validated) | `ParameterOverrideSession` copy-and-swap + restore |
| Reproducibility manifests | EXACT (recorded) | contract/spec/config/initial/schedule/parameter hashes |
| Mechanism-derived readiness | EXACT (validated) | every family READY only when all required mechanisms are READY |
| Scientific sweep | NOT RUN | `sweep.status = NOT_RUN`; no `trajectory.csv` |

## 13. Phase 2 oracle evidence

`ProductionOracle` executes production orchestration directly. `ProductionParityHarness` compares
it to the reference runner per quantity.

| Fixture group | Fixtures | Compared values | Result |
|---|---|---|---|
| Phase 2 golden | 21 | 13,524 | PASS |
| Phase 1 regression | 7 | 26,078 | PASS |
| **Total** | **28** | **39,602** | **28 / 28 PASS** |

Maximum absolute difference `5.551e-17`; maximum relative difference `8.153e-15`. See
`reports/PHASE_2_FIDELITY_REPORT.md` and `reports/phase2/` for the evidence.

Defects closed by Phase 2:

| Defect | Fix |
|---|---|
| Mining typed block id ignored without an explicit override | typed `blockId` is authoritative |
| Forestry out-of-grid neighbours dropped | materialized as persisted, unloaded halo states |

## 14. Summary

| Class | Phase 3 position |
|---|---|
| EXACT | Field dynamics, spatial arithmetic, region aggregation/classification/inheritance, path numerical decisions, persistence codec, actuator decision arithmetic, event magnitudes/aspects, experiment framework validation, Phase 2 orchestration parity |
| PARTIAL | Live event detection, region/path trajectory columns, real save-file I/O, reference global mean, chunk-state transition body, actuator/crop gate where production is inline |
| APPROXIMATE | 0 — no deliberate numerical simplification was introduced |
| MISSING | Region diagnostics, contamination memory, TTL pruning, weather actuator path, research gating — none required by F01–F14 |
| NOT VERIFIED / CLASS D | Live Minecraft integration, block/entity mutation, client rendering, Fabric entry hooks, actual world save files |

**Bottom line:** the numerical core, Phase 2 orchestration, Phase 3 region/path decisions,
persistence codec, actuator decisions and event magnitude/aspect pathways are production-exact
within the scope above. F01–F14 definitions are complete and READY, but **no F01–F14 scientific
sweep has been executed**, and live-world mutation remains NOT VERIFIED.
