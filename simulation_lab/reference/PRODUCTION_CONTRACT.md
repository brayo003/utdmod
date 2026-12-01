# UTD Production Contract

**Status:** Phase 3 — pinned, machine-verified, compared against a direct production oracle, and
extended with headless region, path, persistence, actuator and event-pathway verification.
**Authority:** the production Java sources in `src/main/java`. The reference simulator must not
redefine any equation. This document describes what the reference consumes and how it is verified.

> **Phase 2 addition:** `ProductionOracle` executes the real
> `ChunkTensionData.integrateAllSubstrateStates`, `ChunkTensionManager` input methods,
> `ResearchPerturbationBridge` aspect application, and `TensionManager.recompute` against a
> constructor-bypassed `ServerWorld`/`MinecraftServer`. Golden fixtures compare that execution to
> the reference runner to floating-point roundoff. See `reports/PHASE_2_FIDELITY_REPORT.md`.
>
> **Phase 3 addition:** `RegionProductionOracle` executes the real `RegionManager.refresh`;
> `PathProductionOracle` executes the real path decision layer; `PersistenceVerifier` round-trips
> the production NBT codec; `ActuatorProductionOracle` invokes the real package-private actuator
> decision helpers; `EventPathwayVerifier` executes real aspect/magnitude/API paths. World
> mutation, Fabric entry hooks and real save-file I/O remain CLASS D / NOT VERIFIED. See
> `reports/PHASE_3_READINESS_REPORT.md`.

---

## 1. Baseline

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Fidelity baseline | the **working tree**, not HEAD |
| Pre-change dirty/untracked entries | 249 |
| Original root `build.gradle` SHA-256 | `0c52ce073429daccff99e72692ffe3ef8843f3b9c03722cfb9683e3315a15518` |
| Phase 1 root `build.gradle` SHA-256 | `4ec5d5aadae424a968b894a1868f153059593128f89ae522e81d22d032fa2d17` |
| Phase 2 root `build.gradle` SHA-256 | `2f18211b11361d17066b035f4483dff2e1bb7ff1911e9fd625d6139065bff50b` |
| Phase 3 pre-change dirty/untracked entries | 251 |
| Phase 3 root `build.gradle` SHA-256 | `f7529a013e337a14337186e584864496562aa9621041e668bf258d1e8cdb9e50` |
| Contract manifest | `simulation_lab/reference/contract/source_hashes.txt` |
| Manifest SHA-256 (unchanged in Phase 3) | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Pinned sources | 30 |

Phase 2 added two `JavaExec` tasks (`verifyPhase2Arithmetic`, `verifyProductionParity`) to
`build.gradle`. Phase 3 added the reference-side verification tasks (`verifyPhase3Regions`,
`verifyPhase3Paths`, `verifyPhase3Persistence`, `verifyPhase3Actuators`, `verifyPhase3Events`,
`verifyPhase3Experiments`, `verifyPhase3`). The contract manifest and all 30 source hashes are
unchanged; the manifest hash above is preserved intentionally. No production source, default or
equation was modified in Phase 3.

The working tree contains user modifications and deletions. The reference runner does **not**
reset, clean, add or otherwise touch them. The contract manifest is deliberately curated to the
equation / orchestration dependencies actually consumed; unrelated dirty files are excluded.

The twelve Phase 0 core hashes were re-verified against the working tree and all matched before
implementation.

### Consumed sources that are dirty relative to HEAD

The following consumed production files carry pre-existing user modifications. The **working-tree**
version is authoritative and its hash is pinned; HEAD is not the fidelity baseline.

| Consumed file | Git status |
|---|---|
| `src/main/java/com/utdmod/core/RegionManager.java` | modified |
| `src/main/java/com/utdmod/core/TensionServerTick.java` | modified |
| `src/main/java/com/utdmod/event/TensionEvents.java` | modified |
| `src/main/java/com/utdmod/field/GrassWearActuator.java` | modified |
| `src/main/java/com/utdmod/research/ResearchPerturbationBridge.java` | modified |
| `src/main/java/com/utdmod/tension/AspectType.java` | modified |
| `src/main/java/com/utdmod/tension/ChunkTensionManager.java` | modified |
| `src/main/java/com/utdmod/tension/TensionThresholds.java` | modified |

`src/main/java/com/utdmod/core/ActionBarQueue.java` is untracked and preserved, but it is not
consumed by the reference runner and is therefore not part of the equation contract.

---

## 2. Consumed production sources

Every path below is hashed in `contract/source_hashes.txt`. Paths are relative to the repository
root.

### Core equation authority

| Path | Role |
|---|---|
| `config/UTDConfig.java` | Production switches and gameplay-tuning overrides |
| `tension/FieldDerivative.java` | A/M/D/B/S derivatives, erosion, organisation |
| `tension/FieldStepContext.java` | Gate/exposure context bundle |
| `tension/SubstrateState.java` | Euler update, timers, gates, EWMA, clamps, persistence |
| `tension/ParameterSet.java` | Validated production parameters and `INTEGRATION_DT_SECONDS` |
| `tension/CouplingMatrix.java` | A/M/D/B cross-coupling |
| `tension/SubstrateTransport.java` | Pairwise incoming flux, absolute throughput, radius |
| `tension/SpatialStencil.java` | 8-neighbour gradients/laplacians/curvature |
| `tension/RegionalBaseline.java` | Persistent regional target, Moore neighbourhood |
| `tension/SubstrateObservationModel.java` | Local tension `T(x)` |
| `tension/TensionThresholds.java` | Threshold constants |
| `tension/ModalParams.java` | Modal filter parameters |
| `tension/ModalState.java` | Aspect intensity/exposure integration |
| `tension/AspectType.java` | Aspect identifiers and ordering |

### Orchestration / inputs referenced for parity

| Path | Role |
|---|---|
| `tension/ChunkTensionData.java` | `integrateAllSubstrateStates`, impulse queue, modal pass |
| `tension/ChunkTensionManager.java` | Mining base magnitudes/rate multiplier, forestry spread |
| `core/TensionServerTick.java` | 5 / 20 / 200-tick hook cadence, movement magnitudes |
| `core/TensionManager.java` | Global mean tension aggregation |
| `core/Region.java`, `core/RegionManager.java` | Region model/lifecycle (not executed in Phase 1) |
| `field/GrassWearActuator.java` | Persistence-adjacent field dependency |
| `event/TensionEvents.java` | Event magnitudes and gating |
| `research/AspectContributionTable.java` | Aspect vectors per perturbation type |
| `research/PerturbationType.java` | Production perturbation categories |
| `research/ResearchPerturbationBridge.java` | Player-input acceptance path |

### Headless interpretation / replay foundation

| Path | Role |
|---|---|
| `interpretation/SubstrateInterpretationEngine.java` | Read-only semantic interpretation |
| `interpretation/SubstrateSemantics.java` | Semantic output schema |
| `interpretation/DepthNormalization.java` | Depth normalisation used by semantics |
| `replay/OfflineFieldReplay.java` | Existing headless Euler replay (parity oracle) |
| `replay/SemanticReplayEvent.java` | Existing replay event type |

---

## 3. Update ordering (production vs reference)

Production entry point: `ChunkTensionData.integrateAllSubstrateStates(ServerWorld, Iterable<ChunkPos>)`.
Reference entry point: `ReferenceIntegrator.step(SyntheticGrid, long, long)`.

| # | Operation | Production implementation | Reference implementation | Fidelity |
|---|---|---|---|---|
| 1 | Candidate collection | `ChunkTensionData.collectLoadedIntegrationCandidates`, `TensionServerTick.tickSubstrate` | `SyntheticGrid.integrationCandidates()` | PARTIAL — same predicate (persisted **and** loaded), synthetic world |
| 2 | Tick-start snapshot | `SubstrateState.snapshotCopy()` for every persisted state; candidate positions added if absent | `SyntheticGrid.snapshotStates()` | PARTIAL — identical copy semantics, synthetic storage |
| 3 | Mining-rate decay | `recentMiningRate.replaceAll(* 0.980)`, remove `< 0.01` | `ReferenceIntegrator.decayMiningRates()` | PARTIAL — arithmetic reproduced from production |
| 4 | Per-cell spatial operators | `SpatialStencil.fromChunkNeighbors`, `SubstrateTransport.computeIncoming`, `computeAbsoluteThroughput` | same production classes, snapshot lookup | EXACT (equation) / PARTIAL (neighbour population) |
| 5 | Regional target | `RegionalBaseline.mooreNeighborhoodTarget` + modal aspect lookup | same production class + modal map | EXACT (equation) / PARTIAL (modal population) |
| 6 | Aspect exposure | `ModalState.meanExposure()` | same production class | EXACT if modal state exists |
| 7 | Impulse consumption | `ChunkTensionData.consumeInstantaneousImpulse` (read + remove) | `ReferenceIntegrator.consumeImpulse` (read + remove) | PARTIAL — same semantics, reimplemented queue |
| 8 | Gameplay bias | `if (substrateGameplayTuningEnabled) external += bias * localTension` | identical conditional; runner refuses tuning-enabled runs | EXACT for defaults (`false`) |
| 9 | State update | `SubstrateState.integrateCopy` → `applyUnifiedFieldStep` | same production method | EXACT |
| 10 | Buffered apply | all `nextStates` written after the loop | `SyntheticGrid.apply(nextStates)` after the loop | PARTIAL — same double-buffer semantics |
| 11 | Modal pass | `ModalState.integrateStep(new ModalParams())` after substrate apply | same production call after apply | PARTIAL — same order, synthetic scheduling |
| 12 | Global aggregation | `TensionManager.recompute` mean/max/variance/active-fraction/depth/memory/A over loaded substrate chunks, every tick | `SyntheticGrid.globalTension()` for the mean; oracle executes the full `TensionManager.recompute` | PARTIAL for the reference mean (reimplemented, parity-proven); EXACT for the oracle |
| 13 | 20-tick region refresh | `RegionManager.refresh` | `RegionProductionOracle` executes the production method (Phase 3A) | EXACT (region aggregation) / NOT VERIFIED (world feedback) |
| 14 | 200-tick diagnostics | `RegionDiagnosticsManager.refresh` | not executed | MISSING — outside the F01–F14 dependency graph |
| 15 | Telemetry / actuators / chunk-state transitions | `ExperimentLogger`, `InterpretationService`, actuators | actuator decision helpers via `ActuatorProductionOracle`; world mutation not executed | PARTIAL (decisions) / CLASS D (mutation) |

**Important:** rows marked EXACT mean the named production method executes unchanged. Rows marked
PARTIAL mean the reference reproduces Minecraft-bound orchestration or population semantics; they
are not claimed to be live-world parity until verified against the production call sequence.

### 3.1 Phase 2 production oracle

`ProductionOracle` closes the orchestration-parity gap without modifying production code:

- `OracleWorld extends ServerWorld` supplies `isChunkLoaded` and a seeded
  `PersistentStateManager`; it is instantiated with `Unsafe.allocateInstance` so no Minecraft
  constructor or world load occurs.
- `OracleServer extends MinecraftServer` supplies the world list needed by
  `TensionManager.recompute`.
- Registry bootstrap is `SharedConstants.createGameVersion()` plus reflection setting
  `Bootstrap.initialized = true`. Full `Bootstrap.initialize()` fails headlessly with
  `IllegalAccessError` in `SimpleRegistry`.
- `TensionTraceClock.setServerTick(5)` is held during oracle integration so
  `ExperimentLogger.logSubstrateSnapshot` early-returns; telemetry is not part of the numerical
  contract.

The oracle executes, unchanged:

1. `ChunkTensionData.collectLoadedIntegrationCandidates`;
2. `ChunkTensionData.integrateAllSubstrateStates`;
3. `ChunkTensionManager.addMiningTension` / `addForestryTension` / `addSlaughterTension`;
4. `ResearchPerturbationBridge.applyAspectContributions`;
5. `TensionManager.recompute`.

`ProductionParityHarness` runs the same configuration through the oracle and the reference runner
and writes per-quantity golden CSVs plus `parity_results.csv`. Expected values are never taken
from the reference runner. Current result: **28 / 28 fixtures PASS**, max absolute difference
`5.551e-17`, max relative difference `8.153e-15`.

### 3.2 Phase 3 mechanism oracles

Phase 3 adds mechanism-specific oracles. None of them rewrites a production equation; each either
executes the production method or records an explicit CLASS D boundary.

| Oracle | Production code executed | Result |
|---|---|---|
| `RegionProductionOracle` + `RegionParityHarness` | `RegionManager.refresh`, `Region` aggregation/classification/inheritance | 13 fixtures / 21 refreshes / 441 comparisons / 0 failures |
| `PathProductionOracle` + `PathParityHarness` | production corridor strength, neighbour selection, eligibility/tendency gates, `CREATE_ROAD`, direction, cooldowns | 16 fixtures / 631 comparisons / 0 failures |
| `PersistenceVerifier` | `ChunkTensionData.writeNbt/fromNbt`, `ModalState.writeNbt/fromNbt` | 12 cases / 97 checks / 0 failures |
| `ActuatorProductionOracle` + `ActuatorParityHarness` | package-private actuator decision helpers (ore threshold/geometry/cooldown, crop/surface gate arithmetic) | 4 fixtures / 71 comparisons / 0 failures |
| `EventPathwayVerifier` | `AspectContributionTable`, `ResearchPerturbationBridge.applyAspectContributions`, `ChunkTensionManager.add*Tension`, `SubstrateEventValidator`, `SubstrateEventSink` | 10 pathways / 311 checks / 0 failures |
| `ExperimentFramework` | specification/config/override/manifest validation only | 14 specifications / 179 checks / 0 failures; no sweep |

Explicitly not executed: block/entity mutation (`setBlockState`), Fabric event registration,
actual world save-file I/O, client rendering and player feedback. Those are CLASS D / NOT VERIFIED.

---

## 4. Integration cadence and timebase

| Property | Production | Reference |
|---|---|---|
| Server tick | 20 TPS | loop counter `1..ticks` |
| Substrate integration | every 5 ticks (`tickCounter % 5 == 0`) | `ReferenceTickLoop.isIntegrationTick(tick, 5)` |
| Integration timebase | `ParameterSet.INTEGRATION_DT_SECONDS = 0.25` s | same constant |
| Derivatives | per-integration-step increments (not multiplied by `dt`) | same production code |
| Timer increment | `+0.25` per integration step | production `applyUnifiedFieldStep` |
| Region refresh | every 20 ticks | counted only |
| Diagnostics | every 200 ticks | counted only |
| Global metric | every server tick | computed from post-integration state |
| Simulation time | server ticks / 20 | `serverTick / 20.0` |
| Integration time | 0.25 s per step | `integrationStep * 0.25` |

Server-tick time and integration-step time are separate columns in every record.

---

## 5. State variables and persistence boundaries

`SubstrateState` fields:

| Field | Meaning | Persisted | Reference initial value |
|---|---|---|---|
| `activation` (A) | transient activation | yes | 0.0 |
| `memory` (M) | persistent memory | yes | 0.0 |
| `transport` | last incoming transport mirror | yes | 0.0 |
| `fieldDepth` (D) | accumulated field depth | yes | 0.0 |
| `baseline` (B) | local baseline | yes | 0.0 |
| `externalInput` | last consumed external impulse | yes | 0.0 |
| `readiness`, `radius`, `capacity` | derived observables | yes | recomputed |
| `peakActivation`, `convergence` | diagnostics | yes | 0.0 |
| `structuralResistance` (S) | structural resistance, neutral 0.5 | yes | 0.5 |
| `memoryTimerSeconds` | above-threshold A exposure (game seconds) | yes | 0.0 |
| `stabilityTimerSeconds` | stable-condition exposure (game seconds) | yes | 0.0 |
| `burstEwma` | smoothed discrete bursts | yes | 0.0 |
| `activationExposure` | low-pass A | yes | 0.0 |
| `flowExposure` | low-pass absolute flow | yes | 0.0 |

The reference initialises through the production constructor and
`SubstrateState.restoreFromPersistence(...)`. It does **not** implement NBT
serialization; persistence fidelity is limited to the state-transfer API.

Persistence boundaries represented in Phase 1:

- persisted state of a **loaded** chunk → integration candidate;
- persisted state of an **unloaded** chunk → visible to neighbour lookups, not integrated;
- no persisted state → neighbour is `null` / omitted (never a loaded zero-state neighbour);
- transient impulses are consumed once per integration step.

---

## 6. Parameter defaults (production, `ParameterSet`)

Captured automatically in every run as `parameters.txt` with SHA-256
`19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` for the default set.

Key defaults:

| Parameter | Value |
|---|---|
| `INTEGRATION_DT_SECONDS` | 0.25 |
| `D` | 0.012 |
| `lambda` | 0.0006 |
| `v2ActivationDecay` | 0.45 |
| `v2ActivationFastGain` | 0.18 |
| `v2ActivationRelaxationGain` | 0.18 |
| `v2BaselineRelaxation` | 0.0005 |
| `v2ClampMax` | 4.0 |
| `memoryFormationThreshold` | 0.02 |
| `memoryQualificationSeconds` | 10.0 |
| `memoryFormationRampSeconds` | 5.0 |
| `sNeutral` | 0.5 |
| `sBuildGain` | 0.0015 |
| `sImpulseGain` | 12.0 |
| `sImpulseThreshold` | 0.06 |
| `sBurstGain` | 1.5 |
| `sBurstRateThreshold` | 0.04 |
| `sBurstEwmaTauSeconds` | 5.0 |
| `sRecenterRate` | 1.1574074074074073e-5 |
| `sStabilityQualificationSeconds` | 120.0 |
| `sStabilityRampSeconds` | 180.0 |
| `sStableActivationMin` | 0.08 |
| `sStableActivationMax` | 1.0 |
| `sStableMemoryMin` | 0.03 |
| `sStableDepthMin` | 0.05 |
| `baselineRegionalPullRate` | 0.002 |
| `baselineRegionRadius` | 1 |
| `tensionActivationWeight` | 0.40 |
| `tensionMemoryWeight` | 0.25 |
| `tensionDepthWeight` | 0.20 |
| `tensionReadinessWeight` | 0.10 |
| `tensionCapacityWeight` | 0.05 |
| `activationExposureTauSeconds` | 30.0 |
| `flowExposureTauSeconds` | 20.0 |

The full effective parameter set and the coupling matrix are written to `parameters.txt` and hashed
per run. `UTDConfig.substrateGameplayTuningEnabled` is `false` by default; the reference runner
aborts if it is `true`.

---

## 7. Timer and gate semantics

All gates are computed **inside** `SubstrateState.applyUnifiedFieldStep`; the reference never feeds a
gate back into the dynamics.

### Memory qualification

- Uses **pre-step** A.
- `A >= memoryFormationThreshold` → `memoryTimerSeconds += 0.25`, else reset to `0`.
- `memoryGate = clamp01((timer - 10.0) / 5.0)` once `timer >= 10.0`, else `0`.

### Stability qualification

- Stable iff `0.08 <= prevA <= 1.0`, `prevM >= 0.03`, `prevD >= 0.05`,
  and the **post-update** `burstEwma < 0.04`.
- Stable → `stabilityTimerSeconds += 0.25`, else reset to `0`.
- `stabilityGate = clamp01((timer - 120.0) / 180.0)` once `timer >= 120.0`, else `0`.

### Burst EWMA

`alpha = min(1, 0.25 / 5.0) = 0.05`; `burstEwma += (max(0, externalInput) - burstEwma) * alpha`.

### Observation-only gate mirrors

`Gates.rampGate`, `Gates.erosion`, `Gates.coherence` and `Gates.organization` exist solely to expose
gate values after each step. They are **not** authoritative and are not used by the integrator.
`ReferenceSelfTest.observation_gate_mirrors_match_production` compares them reflectively with
`FieldDerivative.computeFieldErosion` / `computeFieldOrganization`; any production drift fails the
self-test.

---

## 8. Clamping

Applied by production `applyUnifiedFieldStep` after every Euler update:

| Variable | Range |
|---|---|
| A, M, D, B | `[0, v2ClampMax]` = `[0, 4.0]` |
| S | `[0, 1]` |
| transport | `max(0, incomingTransport)` |
| exposure / EWMA / timers | non-negative (set by update; restored with `max(0, …)`) |

`UTDConfig.substrateGameplayTuningEnabled` can add clamp overrides; the reference refuses to run
with tuning enabled.

---

## 9. Spatial dependencies

- 4-neighbour cardinal directions for transport flux and forestry spread.
- 8-neighbour Moore neighbourhood for the regional baseline (`baselineRegionRadius = 1`).
- `SpatialStencil.fromChunkNeighbors` computes activation/memory/depth gradients, Laplacians and
  curvature from the tick-start snapshot.
- Unloaded persisted neighbours still contribute to transport/stencil/regional target; truly absent
  neighbours are omitted.

---

## 10. Minecraft-specific dependencies (not reproduced)

The following are Minecraft-bound and are **not** executed or claimed:

- server/world/chunk loading and `ServerWorld.isChunkLoaded`;
- real world save-file I/O (the NBT codec itself is executed against a synthetic
  `PersistentStateManager` in Phase 3C);
- TTL pruning and contamination memory (outside the F01–F14 dependency graph);
- Fabric event registration (`PlayerBlockBreakEvents`, `UseBlockCallback`, sleep/death events);
- `ServerPlayerEntity` movement/sprint/swim/elytra detection;
- research gating (`ResearchConfig`) and `ResearchPerturbationBridge` acceptance;
- block/entity mutation (`setBlockState`, entity attributes, village/weather writes);
- client rendering, particles, HUD, action-bar messages and player feedback;
- random processes (spawns, probabilistic events).

Phase 3 executes safely headlessly: `RegionManager.refresh`, the path decision layer, the
production persistence codec, package-private actuator decision helpers, event magnitude/aspect
arithmetic and the external substrate event API. It does **not** claim live-world parity for
anything above the CLASS D boundary.

Inputs are supplied as scheduled numeric impulses with production magnitudes; the reference does
not replay player or world events. The `ProductionOracle` and Phase 3 oracles supply deterministic
adapters for `isChunkLoaded` and `PersistentStateManager`, but they remain synthetic: no real chunk
storage, player manager or event bus is loaded.

---

## 11. Contract verification

`ContractVerifier.verify(repoRoot, manifest)`:

1. hashes the manifest itself (recorded as `contract.sha256`);
2. parses `<sha256>  <path>` lines;
3. hashes every referenced source in the working tree;
4. fails on any missing file, changed hash, malformed line, or empty manifest.

`ReferenceMain` runs this check **before** loading a config. A mismatch exits with code `2` and
prints every changed source. `ReferenceSelfTest` verifies both acceptance and rejection.

The manifest is never updated implicitly. Refresh is a separate, explicitly confirmed action:

```bash
./gradlew refreshReferenceContract -PconfirmContractRefresh=true
```

`ContractRefresh` prints every added/changed/removed source before rewriting the manifest.

---

## 12. Known divergences and open work

1. Orchestration is reproduced by the reference runner and separately proven against the
   production oracle to floating-point roundoff **for the simulated event set**. It is not a
   live-world execution: no Fabric event, player or server tick loop runs.
2. Region aggregation/classification/inheritance and path numerical decisions are now executed
   and verified headlessly. Region diagnostics, block/entity mutation, client feedback and
   real save-file I/O remain MISSING/NOT VERIFIED.
3. The modal aspect map is production code but its live scheduling is synthetic; production
   modal persistence is exercised by the Phase 3C codec verifier.
4. The reference runner records global mean only. The oracle proves the full
   `TensionManager.recompute` population (mean/max/variance/active/depth/memory/A) matches on the
   fixtures; the extra metrics are not yet written into `trajectory.csv`.
5. No Minecraft process was launched, so Minecraft integration fidelity is NOT VERIFIED.
6. Input gating and event acceptance are assumed authorized; reference inputs bypass `ResearchConfig`.
7. Movement/sleep/portal/enchant/ritual/bulk/deep-mining magnitudes and aspect vectors are verified,
   but their live Fabric entry hooks remain PARTIAL.
8. Phase 3 defines and validates F01–F14 but executes **no scientific sweep**; readiness is a
   definition-level claim, not a result.
9. Phase 4 requires explicit authorization; see
   `reports/PHASE_3_READINESS_REPORT.md` §N for the exact sequence and prerequisites.
