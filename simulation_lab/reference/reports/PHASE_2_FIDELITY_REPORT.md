# Phase 2 Fidelity Report

**Date:** 2026-11-14
**Branch:** `main` (unchanged)
**HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (unchanged)
**Scope:** production-versus-reference orchestration fidelity, targeted reference-gap closure,
golden fixtures, and Phase 3 entry criteria. **No F1–F14 sweep was started.**
**No Minecraft client or server was launched.** Live integration fidelity remains NOT VERIFIED.

---

## A. Executive result

Phase 2 establishes a *direct* production oracle: the real
`ChunkTensionData.integrateAllSubstrateStates` gather/apply pass, the real
`ChunkTensionManager` mining/forestry/combat input paths, the real
`ResearchPerturbationBridge` aspect application, and the real `TensionManager.recompute`
global aggregation are executed headlessly against a constructor-bypassed `ServerWorld`
and `MinecraftServer`.

Across **28 fixtures** (7 Phase 1 + 21 Phase 2) and **39,602 compared values**
(37,530 cell-state quantities + 2,072 global-metric checks):

| Result | Value |
|---|---|
| Production-versus-reference parity | **28 / 28 PASS** |
| Maximum absolute difference | `5.551115123125783e-17` |
| Maximum relative difference | `8.152982403955336e-15` |
| Independent arithmetic checks | **14 / 14 PASS** |
| Phase 1 regression harness | **16 / 16 PASS** |
| Existing JUnit suite | **615 tests / 88 suites, 0 failures** |
| Phase 1 smoke reproduction | byte-identical, `9212530b…d4905058` |
| Golden output determinism | byte-identical on repeat (29 files) |

Two Phase 1 reference defects were found and corrected:

1. mining inputs with a typed block id but no explicit override were silently remapped to the
   `stone` base;
2. forestry out-of-grid neighbours were dropped instead of being materialized as persisted,
   unloaded halo states.

Both defects were masked by Phase 1's limited fixtures. Fixing them did not change the Phase 1
smoke hash because that fixture does not exercise either path.

**Bottom line:** the numerical substrate and the Minecraft-bound orchestration *for the simulated
event set* are production-equivalent to floating-point roundoff. Live-world event detection,
regions, paths, ecology and persistence codecs remain outside this result.

---

## B. Preservation and provenance

| Item | Before Phase 2 | After Phase 2 |
|---|---|---|
| Branch | `main` | `main` |
| HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Porcelain entries | 251 | 251 |
| Root `build.gradle` SHA-256 | `4ec5d5aadae424a968b894a1868f153059593128f89ae522e81d22d032fa2d17` | `2f18211b11361d17066b035f4483dff2e1bb7ff1911e9fd625d6139065bff50b` |
| Contract manifest SHA-256 | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Pinned production sources | 30 | 30 (unchanged) |

The **contract did not change**. No refresh was performed. `ContractVerifier` reports
`CONTRACT OK entries=30` on every Phase 2 run. The old manifest hash required to be preserved by
the Phase 2 authorization is `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725`.

The `build.gradle` delta is limited to two new `JavaExec` tasks:

- `verifyPhase2Arithmetic` → `com.utdmod.reference.Phase2ArithmeticSelfTest`;
- `verifyProductionParity` → `com.utdmod.reference.ProductionParityHarness`.

No production source, default, dependency or source-set configuration was modified. Nineteen
pre-existing production-file modifications remain untouched (the working tree, not HEAD, is the
fidelity baseline). Untracked `ActionBarQueue.java` and all user deletions remain preserved.

No `git reset`, `clean`, `checkout`, `restore`, `stash`, rebase or broad staging was used.

---

## C. Baseline reproduction

Baseline was re-run **before** Phase 2 implementation acceptance and again after the final code
state. Both agree.

Command:

```bash
./gradlew runReference -PrefArgs="--config simulation_lab/reference/fixtures/phase1_smoke.properties"
```

Output:

```text
CONTRACT OK entries=30 manifestSha256=2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725
EXPERIMENT: phase1_smoke [PHASE1/CLASS_A] grid=5x5 ticks=200 every=5 modal=false
integration.steps=40 records=1025 globalTension=0.000474717213
trajectory.sha256=9212530b50a23712a6d2ce86e68f533a2132bd0f05ac00ee8a458806d4905058
PARAMETERS: 19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97
```

`sha256sum` of `trajectory.csv` is `9212530b50a23712a6d2ce86e68f533a2132bd0f05ac00ee8a458806d4905058`,
matching the Phase 1 recorded value exactly. The 40 steps / 1025 records / global tension
`0.000474717213` all reproduce.

Phase 1 harness after Phase 2 changes:

```text
SELF-TEST SUMMARY: passed=16 failed=0
```

One harness adjustment was required: the source scan that forbids Minecraft runtime tokens now
exempts the two explicitly documented oracle-ish files (`ProductionOracle`, `ProductionParityHarness`)
from *class-name* checks and scans them instead for *launch* tokens (`MinecraftClient`,
`fabric.loader`, `startServer(`, `new ServerWorld(`, `new MinecraftServer(`). No runtime is started.

---

## D. Actual production call graph

Verified against the working tree, not Phase 1 documentation.

```text
TensionServerTick.onEndServerTick(MinecraftServer)
  ├─ tickCounter++
  ├─ TensionTraceClock.setServerTick(tickCounter)
  ├─ TensionActivityLedger.reset()
  ├─ trackPlayerMovement(player)                       // event pathway, not simulated
  ├─ if (tickCounter % 5 == 0) tickSubstrate(server)
  │    └─ for each ServerWorld:
  │         ├─ ChunkTensionData.getServerState(sw)
  │         ├─ collectLoadedIntegrationCandidates(sw::isChunkLoaded)
  │         │    = persisted substrate keys ∧ chunk loaded
  │         ├─ ChunkTensionData.integrateAllSubstrateStates(sw, candidates)
  │         │    ├─ snapshotCopy() every persisted state
  │         │    ├─ computeIfAbsent(candidate, new SubstrateState)
  │         │    ├─ recentMiningRate *= 0.980; remove < 0.01
  │         │    ├─ for each candidate:
  │         │    │   ├─ SpatialStencil.fromChunkNeighbors(snapshot)
  │         │    │   ├─ SubstrateTransport.computeIncoming(snapshot)
  │         │    │   ├─ SubstrateTransport.computeAbsoluteThroughput(snapshot)
  │         │    │   ├─ RegionalBaseline.mooreNeighborhoodTarget(...)
  │         │    │   ├─ modal.meanExposure() (if modal state)
  │         │    │   ├─ consumeInstantaneousImpulse(pos)
  │         │    │   ├─ optional gameplay bias
  │         │    │   └─ SubstrateState.integrateCopy(...)
  │         │    ├─ apply all nextStates
  │         │    ├─ if UTDConfig.modalEnabled: ModalState.integrateStep for loaded candidates
  │         │    └─ telemetry / semantic snapshots (bypassed in oracle)
  │         ├─ InterpretationService.interpretWorld(...)   // not simulated
  │         ├─ RegionalWeatherCoordinator.applyWorldWeather // not simulated
  │         ├─ WorldPresentationState.update                  // not simulated
  │         └─ actuators / chunk-state / contamination        // not simulated
  ├─ if (tickCounter % 20 == 0) RegionManager.refresh(...)    // not simulated
  ├─ TensionManager.recompute(server)                          // every tick
  └─ diagnostics / spawns / HUD / research ticks               // not simulated
```

Input pathways actually executed by the oracle:

| Input | Production method |
|---|---|
| Mining | `ChunkTensionManager.addMiningTension(world, pos, blockId)` |
| Forestry | `ChunkTensionManager.addForestryTension(world, pos, mature)` |
| Combat | `ChunkTensionManager.addSlaughterTension(world, pos, detail)` |
| Movement / sleep / portal / enchant / ritual / bulk / deep / custom | `ChunkTensionData.addInstantaneousImpulse` with the production magnitude |
| Aspects | `ResearchPerturbationBridge.applyAspectContributions(data, pos, type, detail)` |

`ProductionOracle` supplies only a constructor-bypassed `ServerWorld` (loaded membership +
seeded `PersistentStateManager`) and `MinecraftServer` (world list). All temporal, field and
input arithmetic is production code.

The oracle calls `TensionManager.recompute` at tick 0 and after each integration step. Substrate
state cannot change between integration ticks, so this is numerically equivalent to the
production every-tick recompute; the parity harness compares every tick the oracle observes.

### Oracle bootstrap note

`ServerWorld` static initialisation touches Minecraft registries. Full `Bootstrap.initialize()`
fails headlessly with `IllegalAccessError` inside `SimpleRegistry`. The oracle therefore calls
`SharedConstants.createGameVersion()` and sets `Bootstrap.initialized = true` by reflection. This
is registry *class* bootstrap only: no world load, no server start, no tick loop, no client.

---

## E. Orchestration parity

| # | Production operation | Reference operation | Result |
|---|---|---|---|
| 1 | Candidate = persisted ∧ loaded | `SyntheticGrid.integrationCandidates()` | PASS — candidate sets equal on all fixtures |
| 2 | Snapshot before any update | `SyntheticGrid.snapshotStates()` | PASS |
| 3 | Mining decay `0.980`, drop `<0.01` | `ReferenceIntegrator.decayMiningRates()` | PASS |
| 4 | Stencil / incoming / absolute throughput on snapshot | same production classes, snapshot lookup | PASS |
| 5 | Regional Moore target + modal exposure | same production class + modal map | PASS |
| 6 | Consume impulse once per integration step | `consumeImpulse` read-and-remove | PASS |
| 7 | `integrateCopy` double-buffered apply | `SyntheticGrid.apply(nextStates)` | PASS |
| 8 | Modal pass after substrate apply over loaded candidates | same order | PASS |
| 9 | Global `TensionManager.recompute` every tick | `SyntheticGrid.globalTension()` after each integration step | PASS within FP roundoff on every observed tick |
| 10 | Integration only every 5 ticks | `ReferenceTickLoop.isIntegrationTick` | PASS |
| 11 | Inputs applied at server-tick granularity before integration | same | PASS |
| 12 | Forestry centre + 4 cardinal `0.42×`, out-of-grid halo | materialized unloaded halo, not integrated | PASS |
| 13 | Mining typed block base + rate multiplier | typed block id used | PASS |

Every comparison is written per quantity to
`reports/phase2/golden/<fixture>.csv` with production value, reference value, absolute/relative
difference, tolerance and pass/fail. `parity_results.csv` summarises all fixtures.

**Classification:** orchestration parity for the simulated event set is **EXACT within floating-point
roundoff**. It is *not* a claim of live-world parity: no Fabric event, player, server tick loop or
world load was executed.

---

## F. Golden fixture results

### Phase 2 fixtures (21)

| Fixture | Covers | Steps | Compared values | Result |
|---|---|---|---|---|
| `p2_01_zero_input` | zero-input stability | 8 | 992 | PASS |
| `p2_02_single_impulse` | single impulse | 3 | 137 | PASS |
| `p2_03_repeated_impulse` | repeated / queued impulses | 5 | 203 | PASS |
| `p2_04_mining_accumulation` | mining rate accumulation | 4 | 170 | PASS |
| `p2_05_mining_decay` | mining-rate decay over 41 steps | 41 | 1391 | PASS |
| `p2_06_five_tick_cadence` | 5-tick cadence with `snapshot.mode=both` | 4 | 170 | PASS |
| `p2_07_snapshot_ordering` | snapshot isolation (right cell sees pre-step centre) | 3 | 347 | PASS |
| `p2_08_transport_symmetric` | mirror-symmetric transport | 5 | 513 | PASS |
| `p2_09_transport_asymmetric` | asymmetric gradient | 5 | 513 | PASS |
| `p2_10_loaded_unloaded_boundary` | loaded / persisted-unloaded / loaded | 4 | 330 | PASS |
| `p2_11_absent_neighbor` | absent neighbour is `null`, not zero state | 3 | 242 | PASS |
| `p2_12_regional_baseline` | Moore regional baseline | 8 | 2142 | PASS |
| `p2_13_aspect_exposure` | explicit aspect inputs + exposure filter | 5 | 203 | PASS |
| `p2_14_modal_integration` | modal pass with mixed inputs/aspects | 6 | 786 | PASS |
| `p2_15_sleep_relief` | negative sleep relief | 4 | 170 | PASS |
| `p2_16_forestry_spread` | forestry centre + 4 in-grid neighbours | 4 | 1210 | PASS |
| `p2_16b_forestry_halo` | forestry out-of-grid halo states | 3 | 157 | PASS |
| `p2_17_global_aggregation` | loaded-only global mean/variance/max/active | 4 | 820 | PASS |
| `p2_18_gate_reset` | memory timer qualification then reset | 7 | 269 | PASS |
| `p2_19_burst_ewma` | burst EWMA build/decay | 8 | 302 | PASS |
| `p2_20_structural_resistance` | S build, impulse damage, recenter | 16 | 566 | PASS |

### Phase 1 fixtures re-run against the oracle (7)

`fixture_gates`, `fixture_modal_aspects`, `phase1_smoke`, `fixture_single_step`,
`fixture_transport_symmetric`, `fixture_unloaded_boundary`, `fixture_zero_state` all PASS.
`phase1_smoke` is the largest comparison (26,078 values) and still agrees to
`4.337e-19` absolute.

### Expected-value provenance

Golden expectations come from the **production oracle**, never from the reference runner.
Independent arithmetic checks separately derive expectations from documented equations and
production constants:

| Check | Independent expectation |
|---|---|
| `mining_base_mapping` | block→base table |
| `zero_input_stability` | all-zero state remains zero, S stays 0.5 |
| `single_impulse_hand_calculation` | `dA = 0.70·(0.042·(1−0.60·0.5))·0.15 = 0.003087` |
| `mining_rate_accumulation` | `0.042·(1+1.12+1.24) = 0.14112` |
| `five_tick_cadence` | 4 post-integration observations; 0.015 at tick 5 |
| `snapshot_isolation` | right cell incoming = 0 |
| `transport_symmetry` | mirror-image edges equal; centre above neighbours ⇒ net outflow |
| `burst_ewma_decay` | `0.05 → 0.05·0.95 → 0.05·0.95²` |
| `memory_timer_qualification_and_reset` | `9.75 → 10.0 → 10.25 → 0.0` |
| `modal_intensity_arithmetic` | `I = 0.08/1.08`, exposure `= I·0.01` |
| `forestry_centre_impulse` | `0.70·(0.025·0.7)·0.15 = 0.0018375` |
| `global_mean_arithmetic` | weighted `T(x)` and arithmetic mean |
| `structural_resistance_evolution` | S builds above 0.4, large impulse damages, recenters |
| `sleep_relief_decreases_activation` | negative impulse lowers A |

Command and result:

```text
./gradlew verifyPhase2Arithmetic
PHASE 2 ARITHMETIC SUMMARY: passed=14 failed=0
```

### Defect closure

| Defect | Phase 1 behaviour | Production behaviour | Status |
|---|---|---|---|
| Mining block id | `blockIdOverride` only; typed `MINING_DIAMOND` used `stone` base | typed block id base | FIXED |
| Forestry out-of-grid | dropped neighbours | persisted unloaded halo states materialized | FIXED |

Both fixes were validated by parity and did not alter the Phase 1 smoke hash.

---

## G. Timing and input parity

| Property | Production | Reference | Evidence |
|---|---|---|---|
| Server tick | 20 TPS loop | `tick = 1..totalTicks` | — |
| Integration trigger | `tickCounter % 5 == 0` | same rule | `p2_06`, parity steps equal |
| Integration dt | `0.25 s` | same production constant | `p2_06`, `p2_18` timers |
| Inputs before integration | yes, same tick | yes | `p2_04`, `p2_06` |
| Impulse merge | `Double::sum` | same | `p2_03`, `p2_06` |
| One consumption per step | yes | yes | `p2_03`, parity |
| Mining multiplier | `base·(1+rate·0.12)`, rate `+1` | same | `p2_04` = `0.14112` |
| Mining decay | `×0.980`, drop `<0.01` | same | `p2_05`, 41 steps |
| Forestry spread | centre + 4 cardinal `0.42×` | same | `p2_16`, `p2_16b` |
| Sleep relief | `−0.02` | same | `p2_15` |
| Global recompute | every server tick after integration | after each integration step | `p2_17` |

`snapshot.mode=both` exposed a real cadence detail: a tick-level row can carry the *previous*
`integrationStep`. The parity harness now filters on `isIntegrationTick(...) && integrationStep > 0`
so only post-step observations are compared. This is a reporting detail, not a dynamics difference.

---

## H. Fidelity matrix (Phase 2 evidence)

Classification definitions: **EXACT** — production code executes, or production-equivalent verified
to FP roundoff; **PARTIAL** — production arithmetic reproduced but a Minecraft-bound pathway is
not live; **APPROXIMATE** — deliberate numerical simplification; **MISSING** — not implemented;
**NOT VERIFIED** — no runtime evidence.

| Layer | Classification | Evidence |
|---|---|---|
| Field derivatives A/M/D/B/S | EXACT | oracle executes `integrateCopy`/`FieldDerivative` |
| Euler update, clamps, timers, gates, EWMA | EXACT | parity + arithmetic |
| Transport / stencil / regional / modal equations | EXACT | parity on snapshot population |
| Candidate population (persisted ∧ loaded) | EXACT for synthetic world | candidate-set equality |
| Double-buffer ordering | EXACT | `p2_07` |
| Mining / forestry / combat input arithmetic | EXACT | oracle calls production methods; parity |
| Movement / sleep / portal / enchant / ritual / bulk / deep input | PARTIAL | production magnitude + impulse API; event detection absent |
| Global aggregation (mean/max/variance/active/depth/memory/A) | EXACT within FP | `p2_17`, oracle `TensionManager.recompute` |
| Integration cadence | EXACT | steps equal |
| 20-tick region refresh | MISSING | body not executed |
| 200-tick diagnostics | MISSING | body not executed |
| Chunk-state transitions | MISSING | not executed |
| Contamination / storm / TTL pruning | MISSING | not executed |
| Region lifecycle / paths | MISSING | not executed |
| Ecology / actuators / presentation | MISSING | not executed |
| NBT save/load codec | MISSING | state-transfer only |
| Research gating | MISSING | inputs assumed authorized |
| Live player/world event detection | NOT VERIFIED | no Minecraft runtime |
| Telemetry / diagnostics bodies | MISSING | deliberately bypassed |
| Client/server startup | NOT VERIFIED | never launched |

Phase 1 EXACT claims were re-checked; none were downgraded.

---

## I. Missing mechanisms

Not implemented and therefore **outside** the Phase 2 fidelity claim:

- region model/lifecycle (`RegionManager.refresh`), region diagnostics;
- path formation and field wear;
- ecology, succession, ecological actuators, weather coordinator;
- storm state, contamination decay/guards, chunk-state transitions;
- TTL pruning and `PersistentStateManager`/NBT round-trip;
- player input detection (`ServerPlayerEntity` movement, block break/use, sleep, death);
- research gating and event acceptance;
- telemetry bodies, HUD, action-bar, spawn drivers;
- live client/server integration.

These are unchanged from Phase 1 and are not needed for F1–F8 numerical work.

---

## J. Determinism and regression

Determinism command sequence:

```bash
find simulation_lab/reference/reports/phase2 -name '*.csv' | sort | xargs sha256sum > before
./gradlew verifyProductionParity
find simulation_lab/reference/reports/phase2 -name '*.csv' | sort | xargs sha256sum > after
diff before after
```

Result: **byte-identical** across 29 files (28 golden CSVs + `parity_results.csv`).

Regression results:

| Check | Command | Result |
|---|---|---|
| Phase 1 self-test | `./gradlew verifyReference` | **16 / 16 PASS** |
| Phase 2 arithmetic | `./gradlew verifyPhase2Arithmetic` | **14 / 14 PASS** |
| Production parity | `./gradlew verifyProductionParity` | **28 / 28 PASS** |
| JUnit suite | `./gradlew test` | **615 tests / 88 suites, 0 failures** |
| Phase 1 smoke hash | `./gradlew runReference -PrefArgs=...` | `9212530b…d4905058` reproduced |

No regression was observed. The two Phase 2 defect fixes are additive and do not perturb the
Phase 1 fixture.

---

## K. F1–F14 readiness

Phase 2 did **not** start any family sweep. Readiness improved only where the missing execution
path was the substrate orchestration itself.

| Family | Readiness | Phase 2 contribution |
|---|---|---|
| F1 S formation/damage/recovery | READY TO START | S golden fixture + arithmetic |
| F2 Activation dynamics | READY TO START | impulse/cadence/sleep fixtures, parity |
| F3 Memory dynamics | READY TO START | timer qualification/reset fixture |
| F4 Field depth dynamics | READY TO START | depth columns verified by parity |
| F5 B / regional coupling | READY TO START | regional baseline golden |
| F6 Spatial transport | READY TO START | symmetric/asymmetric/boundary fixtures |
| F7 Aspect/modal dynamics | READY TO START | aspect exposure + modal integration golden |
| F8 Local/global tension | READY TO START | global aggregation golden |
| F9 Region lifecycle | NOT READY | regions still MISSING |
| F10 Path formation | NOT READY | paths still MISSING |
| F11 Equilibria/stability | READY TO START | deterministic long runs |
| F12 Bistability/hysteresis | READY TO START | deterministic schedules |
| F13 Relaxation/recovery | READY TO START | decay fixtures |
| F14 Parameter sensitivity | READY TO START | parameter hash + override plumbing |

“READY TO START” means the execution substrate and golden oracle exist. It does **not** mean the
family has been run or verified; none was.

---

## L. Limitations

1. The oracle adapter is constructor-bypassed and registry-class-bootstrapped; full
   `Bootstrap.initialize()` is unusable headlessly (`IllegalAccessError` in `SimpleRegistry`).
2. Movement, sleep, portal, enchant, ritual, bulk-build and deep-mining enter through
   `addInstantaneousImpulse` rather than live event hooks. Only the impulse magnitude and aspect
   vector are production-derived; event detection is PARTIAL.
3. No Fabric event, player, world load, server tick loop or client was executed.
4. Regions, paths, ecology, actuators, presentation, contamination, storms, chunk-state and
   persistence codecs are not executed.
5. Non-simulated hooks (interpretation, weather, presentation, spawns, telemetry) might feed back
   into state in a live server. That feedback is NOT VERIFIED.
6. The synthetic world's `isChunkLoaded` and `PersistentStateManager` are deterministic adapters,
   not real chunk storage.
7. Golden outputs prove equivalence to *this* working-tree production source set, pinned by the
   unchanged contract hash. Any production edit invalidates them until re-verified.

---

## M. Phase 3 specification (proposal)

Phase 3 should begin F1–F8 sweeps, not add more fidelity scaffolding. Entry criteria:

1. `./gradlew verifyReference`, `verifyPhase2Arithmetic`, `verifyProductionParity` all pass.
2. Contract manifest still `2f1ce0ed…`; any production change is reviewed and explicitly
   refreshed with the old hash recorded.
3. No production source modification for the sake of an experiment.

Proposed order and deliverables:

| Step | Family | Deliverable |
|---|---|---|
| 1 | F1 | S build/damage/recovery sweeps; independent trajectories |
| 2 | F2 | activation impulse/decay/gate sweeps |
| 3 | F3 | memory qualification/decay/diffusion sweeps |
| 4 | F4 | depth ledger/exposure sweeps |
| 5 | F5 | regional coupling and B attractor sweeps |
| 6 | F6 | transport gradient/boundary/conservation sweeps |
| 7 | F7 | aspect schedule and modal persistence suites |
| 8 | F8 | local/global distribution and variance suites |

For every family: deterministic fixtures, golden CSV, independent arithmetic where feasible,
production-oracle parity where the family touches substrate dynamics, and a family report that
keeps independent arithmetic, production-class reuse, orchestration parity, determinism and
Minecraft integration fidelity separate.

Regions, paths and ecology (F9, F10) require new infrastructure and must not be marked READY until
that infrastructure exists. Live-world claims remain NOT VERIFIED until a Minecraft runtime is
actually instrumented.

---

## Appendix: Phase 2 artifacts

```text
simulation_lab/reference/java/com/utdmod/reference/
├── ProductionOracle.java            production execution oracle
├── ProductionParityHarness.java     golden production-vs-reference comparison
└── Phase2ArithmeticSelfTest.java    independent arithmetic / invariants

simulation_lab/reference/fixtures/phase2/   21 fixtures
simulation_lab/reference/reports/phase2/
├── golden/<fixture>.csv             per-quantity golden evidence
└── parity_results.csv               fixture summary
```

Commands:

```bash
./gradlew verifyPhase2Arithmetic
./gradlew verifyProductionParity
./gradlew verifyReference
./gradlew test
```
