# Headless Runner Design

**Scope:** Phase 2 reference infrastructure plus a direct production execution oracle, extended in
Phase 3 with region, path, persistence, actuator, event-pathway and experiment-framework harnesses.
No Minecraft client or server is launched and no F01–F14 sweep is executed.

---

## 1. Build integration

The runner lives in the root Fabric Loom project, not in the standalone `simulation_lab` build
(which has no production classpath). `build.gradle` gains one isolated source set and three tasks:

```groovy
sourceSets {
    reference {
        java.srcDirs = ['simulation_lab/reference/java']
        resources.srcDirs = ['simulation_lab/reference/resources']
        compileClasspath += sourceSets.main.output + sourceSets.main.compileClasspath
        runtimeClasspath += sourceSets.main.output + sourceSets.main.runtimeClasspath
    }
}

configurations {
    referenceImplementation.extendsFrom implementation
    referenceRuntimeOnly.extendsFrom runtimeOnly
}
```

| Task | Main class | Purpose |
|---|---|---|
| `runReference` | `com.utdmod.reference.ReferenceMain` | Execute one fixture |
| `verifyReference` | `com.utdmod.reference.ReferenceSelfTest` | Phase 1 verification harness |
| `verifyPhase2Arithmetic` | `com.utdmod.reference.Phase2ArithmeticSelfTest` | Independent arithmetic / invariants |
| `verifyProductionParity` | `com.utdmod.reference.ProductionParityHarness` | Golden production-vs-reference comparison |
| `verifyPhase3Regions` | `com.utdmod.reference.region.RegionParityHarness` | Region lifecycle production parity |
| `verifyPhase3Paths` | `com.utdmod.reference.path.PathParityHarness` | Path decision/mutation-surface parity |
| `verifyPhase3Persistence` | `com.utdmod.reference.persistence.PersistenceVerifier` | NBT round-trip, defaults, migration |
| `verifyPhase3Actuators` | `com.utdmod.reference.actuator.ActuatorParityHarness` | Actuator decision/geometry/cooldown checks |
| `verifyPhase3Events` | `com.utdmod.reference.event.EventPathwayVerifier` | Event magnitudes, aspects, API boundary |
| `verifyPhase3Experiments` | `com.utdmod.reference.experiment.ExperimentFramework` | F01–F14 spec/CLASS/manifest validation |
| `verifyPhase3` | `com.utdmod.reference.Phase3Verification` | Combined Phase 3 checks, no sweep |
| `refreshReferenceContract` | `com.utdmod.reference.contract.ContractRefresh` | Explicitly re-pin the source contract |

Production source sets, test configuration, and Minecraft dependencies are unchanged. The
reference source set resolves production classes through `sourceSets.main.output` and the mapped
Minecraft classpath through Loom; it does not duplicate any production class.

Commands:

```bash
./gradlew compileReference
./gradlew verifyReference
./gradlew verifyPhase2Arithmetic
./gradlew verifyProductionParity
./gradlew verifyPhase3
./gradlew verifyPhase3Experiments
./gradlew runReference
./gradlew runReference -PrefArgs="--config simulation_lab/reference/fixtures/single_step.properties"
./gradlew refreshReferenceContract -PconfirmContractRefresh=true   # separate authorization
```

`runReference` is a plain `JavaExec`; it never invokes Loom's `runClient`/`runServer`.

---

## 2. Class map

```
simulation_lab/reference/java/com/utdmod/reference/
├── ReferenceMain          CLI, contract gate, metadata emission
├── ReferenceConfig        deterministic key=value experiment parser
├── ReferenceRunner        tick loop, input application, record assembly
├── ReferenceTickLoop      production cadence rules (5 / 20 / 200 ticks)
├── ReferenceIntegrator    gather/apply orchestration around production classes
├── ReferenceSelfTest      16-check Phase 1 harness
├── Phase2ArithmeticSelfTest  14 independent arithmetic / invariant checks
├── ProductionOracle       real production integration under fake world/server
├── ProductionParityHarness  golden production-vs-reference comparison
├── SyntheticGrid          loaded/materialized/unloaded/halo world
├── SyntheticChunk         one cell's real SubstrateState + ModalState
├── InputType              production input magnitudes + aspect vectors
├── ScheduledInput         resolved deterministic event
├── StepRecord             full observation row, explicit unavailable fields
├── StepCsvWriter          streaming deterministic CSV
├── ParameterSnapshot      parameter capture + SHA-256
├── Gates                  observation-only gate mirrors
├── Hashing                SHA-256 helpers
├── Keys                   packed chunk keys
├── Phase3Verification     combined Phase 3 entry point
├── region/
│   ├── ReferenceRegionModel      independent aggregation/inheritance model
│   ├── RegionProductionOracle    real RegionManager.refresh under a fake world
│   └── RegionParityHarness       13 fixtures, 441 comparisons
├── path/
│   ├── ReferencePathModel        independent decision model
│   ├── PathProductionOracle      real production decision layer
│   ├── PathMutationEmulator      block-transition model (NOT VERIFIED)
│   └── PathParityHarness         16 fixtures, 631 comparisons
├── persistence/
│   └── PersistenceVerifier       exact NBT codec, defaults, migration
├── actuator/
│   ├── ActuatorDecisionModel     independent decision arithmetic
│   ├── ActuatorProductionOracle  real package-private production helpers
│   ├── ActuatorCatalog           9-entry decision/mutation catalogue
│   └── ActuatorParityHarness     4 fixtures, 71 comparisons
├── event/
│   ├── EventPathwayCatalog       10-pathway split-fidelity catalogue
│   └── EventPathwayVerifier      aspects, magnitudes, API boundary
├── experiment/
│   ├── ExperimentClass           CLASS A/B/C/D
│   ├── ExperimentSpec            15-point schema + validation
│   ├── ExperimentSpecRegistry    F01–F14 discovery/coverage
│   ├── ParameterOverrideSession  guarded CLASS_B copy-and-swap
│   ├── ExperimentRunManifest     contract/spec/config/initial/schedule/parameter hashes
│   └── ExperimentFramework       readiness, CLASS separation, config validation
└── contract/
    ├── ContractSources    curated dependency list
    ├── ContractVerifier   fatal pre-run check
    └── ContractRefresh    explicit refresh
```

Equivalent components requested in the authorization:

| Requested | Implementation |
|---|---|
| `ReferenceMain` | `ReferenceMain` |
| `SyntheticGrid` | `SyntheticGrid` + `SyntheticChunk` |
| `SyntheticChunk` | `SyntheticChunk` |
| `ReferenceIntegrator` | `ReferenceIntegrator` |
| `ReferenceTickLoop` | `ReferenceTickLoop` (used by `ReferenceRunner`) |
| `InputSchedule` | `ReferenceConfig` schedule + `ScheduledInput` + `InputType` |
| `StepRecord` | `StepRecord` |
| Output layer | `StepCsvWriter` + `ReferenceMain` metadata |

---

## 3. Execution flow

```
ReferenceMain
  ├─ ContractVerifier.verify(root, manifest)         fatal on mismatch (exit 2)
  ├─ reject UTDConfig.substrateGameplayTuningEnabled
  ├─ ReferenceConfig.load(config, root)
  ├─ ParameterSnapshot.write(parameters.txt)
  ├─ StepCsvWriter(trajectory.csv)
  └─ ReferenceRunner.run(config, contractHash, parameterHash, sink)
        ├─ build SyntheticGrid, set loaded cells, materialize initial states
        ├─ bind ReferenceIntegrator
        ├─ emit step-0 pre-step records for every materialized cell
        ├─ for tick = 1 .. totalTicks
        │    ├─ apply scheduled inputs for this tick
        │    ├─ apply extra aspect events for this tick
        │    ├─ if tick % integrationEvery == 0:
        │    │    └─ ReferenceIntegrator.step(...) → one record per integrated cell
        │    ├─ else if snapshot.mode includes tick: pre-step record
        │    ├─ count 20-tick region hook
        │    └─ count 200-tick diagnostics hook
        └─ final states, global tension, warnings
```

`ReferenceIntegrator.step` mirrors `ChunkTensionData.integrateAllSubstrateStates`:

1. tick-start snapshot of every persisted state;
2. decay mining rates (`×0.980`, drop `<0.01`);
3. for each loaded+materialized candidate, in deterministic `(x, z)` order:
   stencil → incoming transport → absolute throughput → regional target → aspect exposure →
   consume impulse → `integrateCopy` (production Euler/gates/timers/clamps);
4. apply all next states after the loop (double buffering);
5. if modal enabled, `ModalState.integrateStep` for the same candidates;
6. compute global mean tension and interpret semantics for observations.

### 3.1 Production oracle (Phase 2)

`ProductionOracle` is not a second equation implementation. It executes the production methods
themselves:

```
ChunkTensionData.collectLoadedIntegrationCandidates(sw::isChunkLoaded)
ChunkTensionData.integrateAllSubstrateStates(world, candidates)
ChunkTensionManager.addMiningTension / addForestryTension / addSlaughterTension
ResearchPerturbationBridge.applyAspectContributions
TensionManager.recompute(server)
```

The only adapters are constructor-bypassed subclasses:

- `OracleWorld extends ServerWorld` — supplies `isChunkLoaded` and a seeded
  `PersistentStateManager`; created with `Unsafe.allocateInstance` so no world loads.
- `OracleServer extends MinecraftServer` — supplies the world list for `recompute`.

Registry bootstrap is `SharedConstants.createGameVersion()` plus reflection setting
`Bootstrap.initialized = true`; full `Bootstrap.initialize()` fails headlessly with
`IllegalAccessError` in `SimpleRegistry`. `TensionTraceClock.setServerTick(5)` suppresses
telemetry snapshot initialization during integration.

`ProductionParityHarness` runs both executions and writes
`reports/phase2/golden/<fixture>.csv` with production value, reference value, absolute/relative
difference, tolerance and pass/fail, plus `parity_results.csv`.

### 3.2 Phase 3 mechanism harnesses

```
Phase3Verification
  ├─ ContractVerifier.verify                       fatal on mismatch (exit 2)
  ├─ RegionParityHarness.run                       RegionProductionOracle vs ReferenceRegionModel
  ├─ PathParityHarness.run                         PathProductionOracle vs ReferencePathModel
  ├─ PersistenceVerifier.run                       production NBT write/read/migration
  ├─ ActuatorParityHarness.run                     production decision helpers vs model
  ├─ EventPathwayVerifier.run                      aspects, magnitudes, validator/sink
  └─ ExperimentFramework.run                       specs, CLASS separation, configs, manifests
```

Each `run(root, outputDir)` method is also the entry point of its standalone Gradle task. The
combined task prints one line per mechanism and exits nonzero on any failure. The framework writes
`run_manifest.properties` per family but deliberately writes `sweep.status = NOT_RUN`; no family
trajectory is produced.

---

## 4. Synthetic world semantics

| Concept | Implementation |
|---|---|
| Grid | N×N configurable, positions `(0..N-1, 0..N-1)` |
| Neighbours | 4-cardinal and 8-Moore lookups from the same grid |
| Loaded | participates in integration and inputs |
| Materialized | has a persisted `SubstrateState` |
| Unloaded + materialized | visible to neighbour lookups, not integrated (production parity) |
| Unloaded + unmaterialized | absent (`null`), omitted from transport/stencil/regional means |
| Out-of-grid halo | production forestry materializes persisted unloaded states outside the grid; supported in Phase 2 |
| Lazy creation | impulse or modal touch materializes a zero state, matching `getOrCreateSubstrateState` |
| Determinism | all iteration over sorted `(x, z)` positions |

This makes the three cases explicit and testable: absent, persisted-but-unloaded, loaded.

---

## 5. Configuration format

Line-oriented `key = value`, `#` comments, repeated keys allowed.

| Key | Meaning |
|---|---|
| `experiment.id` / `.family` / `.class` | identity and CLASS A–D separation |
| `grid.width` / `grid.height` | grid size |
| `grid.loaded` | `all` or `x,z;x,z;...` |
| `initial.materialize` | `loaded`, `explicit`, or `none` |
| `initial.default` | `A,M,D,B,S` for loaded cells |
| `initial.cell` | `x,z,A,M,D,B,S` |
| `initial.timers` | `x,z,memoryTimer,stabilityTimer,burstEwma,activationExposure[,flowExposure]` |
| `ticks` | server ticks |
| `integration.every` | default 5 |
| `snapshot.mode` | `integration`, `tick`, `both`, `none` |
| `modal.enabled` | default false |
| `input` | `tick,x,z,TYPE[,magnitude[,blockId]]` |
| `input.range` | `start,end,interval,x,z,TYPE[,magnitude[,blockId]]` |
| `input.series` | `start,count,interval,x,z,TYPE[,magnitude[,blockId]]` |
| `aspect` | `tick,x,z,ASPECT,value` (extra modal event) |
| `output.dir` | output directory, relative to repo root |

Input types: `WALK`, `SPRINT`, `SWIM`, `ELYTRA`, `MINING_*`, `DEEP_MINING`, `FORESTRY_*`,
`COMBAT*`, `PORTAL`, `BULK_BUILD`, `ENCHANT`, `RITUAL`, `SLEEP_RELIEF`, `CUSTOM`.

---

## 6. Output layer

`trajectory.csv` is the deterministic artifact. One row per observed cell per snapshot.

- identity: experiment id, family, class;
- provenance: contract hash, parameter hash;
- time: integration step, server tick, simulation seconds;
- state: A, M, D, B, S, external input, impulse, burst EWMA;
- timers and gates: memory/stability timers, memory/stability/coherence gates, organization;
- derivatives and S decomposition: `dA..dS`, `s_build`, `s_recenter`, `s_impulse_loss`, `s_burst_loss`;
- spatial: incoming transport, transport, absolute throughput, regional target,
  gradients/Laplacians, loaded-neighbour count;
- aspects: intensity and exposure per `AspectType`;
- derived: local and global tension, corridor strength, road tendency;
- unavailable: region/path columns empty, `NOT_IMPLEMENTED` state, reason list.

`run_info.properties` contains additional metadata (config hash, record counts, warnings,
timestamps). The UTC timestamp is deliberately isolated there so `trajectory.csv` remains
byte-identical across runs.

---

## 7. Determinism

- sorted chunk iteration everywhere;
- no wall-clock, randomness or hash-map iteration order in the trajectory;
- fixed parameter set via `ParameterSet.runtime()`;
- CSV with stable column order and LF line endings;
- config hash and parameter hash recorded in every row.

Two runs of the same fixture produced identical SHA-256 values (see
`VERIFICATION_REPORT.md`). In Phase 2, two consecutive `verifyProductionParity` runs produced
byte-identical output across all 29 Phase 2 CSV artifacts.

---

## 8. Extension points for F1–F14

- **Observation schema:** add columns without changing existing ones; unavailable fields stay
  explicit.
- **Initial conditions:** per-cell `initial.cell` + `initial.timers` already support non-zero
  A/M/D/B/S and pre-qualified timers.
- **Schedules:** arbitrary repeated inputs/ranges/series and extra aspect events.
- **Families:** fixtures live in `fixtures/`, 15-point definitions and run configs live in
  `experiments/F01..F14`, analysis in `analysis/`.
- **Class separation:** `experiment.class` is mandatory in every record; the framework enforces
  one class per family and rejects CLASS_A overrides.
- **Region/path mechanisms:** `RegionParityHarness` and `PathParityHarness` show how to add
  production-oracle fixtures for a new mechanism. `PathMutationEmulator` is the explicit model
  boundary for runtime-only block writes.
- **Parameter sensitivity:** `ParameterOverrideSession` is the only legal override path; it
  refuses non-CLASS_B callers and restores the production singleton on close.

Future families that need live block/entity mutation require a Minecraft runtime (CLASS D); no
architectural rewrite of the numerical core is needed.

---

## 9. Limitations

The runner is headless and does not launch Minecraft. Phase 2 proves that the reference
mathematically matches the production gather/apply/input/global paths for the simulated event set.
Phase 3 proves region aggregation, path numerical decisions, the persistence codec, actuator
decisions and event magnitude/aspect pathways. Neither phase can claim live-world parity for:

- Fabric event registration and player-state detection;
- block/entity mutation (`setBlockState`, entity attributes, village/weather writes);
- real world save-file I/O (the codec is executed, the file layer is synthetic);
- client rendering, particles, HUD, action-bar feedback;
- region diagnostics and telemetry bodies;
- random spawns and probabilistic events.

The oracle adapters are constructor-bypassed and registry-class-bootstrapped; full
`Bootstrap.initialize()` is unusable headlessly. See `EQUATION_FIDELITY_MATRIX.md` for the
classification of every mechanism and `reports/PHASE_3_READINESS_REPORT.md` for readiness scopes.
