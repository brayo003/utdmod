# Implementation Status

**Phase:** 3 — mechanism verification and experiment-definition readiness.
**Date:** 2026-11-14.
**Rule:** a family is marked READY only when every mechanism it requires is verified and an
interpretable experiment definition exists. Readiness is not a scientific result.
Exposing a state variable is not completion.

Phase 3 adds headless production-oracle verification for regions, path decisions, persistence,
actuator decisions and event pathways, plus the canonical 15-point F01–F14 framework. **No F01–F14
sweep has been executed.** No Minecraft client or server is launched.

---

## 1. Infrastructure

| Component | Status | Evidence |
|---|---|---|
| `reference` Gradle source set | DONE | `./gradlew compileReference` succeeds |
| Headless CLI runner | DONE | `./gradlew runReference` executes, no Minecraft launch |
| Production contract manifest | DONE | 30 sources pinned; `contract.sha256 = 2f1ce0ed…` |
| Contract verifier / mismatch rejection | DONE | self-test `contract.accept`, `contract.reject_on_mismatch` |
| Explicit contract refresh | DONE | `refreshReferenceContract` requires `-PconfirmContractRefresh=true` |
| Synthetic grid (1×1 … N×N) | DONE | `SyntheticGrid`; fixtures use 1×1, 3×1, 5×5, 3×3 |
| Loaded/unloaded/persisted semantics | DONE | self-test `unloaded_neighbor_is_not_zero_state` |
| Deterministic input schedule | DONE | `ReferenceConfig` + `ScheduledInput` + `InputType` |
| Production cadence representation | DONE (5-tick); COUNTED (20/200) | `ReferenceTickLoop` |
| Production state reuse | DONE | `SubstrateState`, `FieldDerivative`, transport/stencil/regional/modal |
| Full observation record | DONE | `StepRecord`, 75 columns |
| Explicit unavailable observations | DONE | region/path empty + `unavailable` reason list |
| Deterministic CSV output | DONE | repeated runs byte-identical |
| Phase 1 self-test harness | DONE | 16/16 pass |
| Production execution oracle | DONE | `ProductionOracle`; real `integrateAllSubstrateStates`, input paths, `recompute` |
| Golden parity harness | DONE | `ProductionParityHarness`; 28/28 fixtures PASS |
| Independent arithmetic harness | DONE | `Phase2ArithmeticSelfTest`; 14/14 PASS |
| Phase 2 fixtures | DONE | 21 fixtures under `fixtures/phase2/` |
| Golden evidence | DONE | `reports/phase2/golden/*.csv`, `parity_results.csv` |
| Region production oracle + parity | DONE | `RegionProductionOracle`, `RegionParityHarness`; 13 fixtures / 21 refreshes / 441 comparisons |
| Region fixtures | DONE | `fixtures/phase3/regions/`; single/two-cell/disconnected/diagonal/threshold/growth/split/merge/disappearance/reformation/inheritance |
| Path decision oracle + parity | DONE | `PathProductionOracle`, `PathParityHarness`; 16 fixtures / 631 comparisons |
| Path mutation emulator | DONE (model only) | `PathMutationEmulator`; NOT VERIFIED against Minecraft |
| Persistence verifier | DONE | `PersistenceVerifier`; 12 cases / 97 checks |
| Actuator decision oracle + catalogue | DONE | `ActuatorProductionOracle`, `ActuatorCatalog`; 4 fixtures / 71 comparisons / 9 entries |
| Event-pathway verifier + catalogue | DONE | `EventPathwayVerifier`, `EventPathwayCatalog`; 10 pathways / 311 checks |
| External substrate event API | DONE | `SubstrateEventValidator`/`SubstrateEventSink` executed headlessly |
| Canonical 15-point experiment schema | DONE | `ExperimentSpec`, `ExperimentClass`; 14/14 specifications validated |
| Experiment framework | DONE | `ExperimentFramework`; 179 checks; no sweep |
| Guarded CLASS_B overrides | DONE | `ParameterOverrideSession`; copy-and-swap + restore |
| Reproducibility manifests | DONE | `ExperimentRunManifest`; contract/spec/config/initial/schedule/parameter hashes |
| F01–F14 experiment families | **DEFINED, NOT EXECUTED** | see below |

### Infrastructure explicitly NOT done

- Live Minecraft/Fabric event registration and player-state detection.
- Block/entity mutation (`setBlockState`, entity attributes, village/weather writes).
- Real world save-file I/O (codec is verified against a synthetic manager).
- Region diagnostics (`RegionDiagnosticsManager`), telemetry bodies, HUD and action-bar feedback.
- Contamination memory and TTL pruning (not required by F01–F14).
- Research gating (`ResearchConfig`).
- Any F01–F14 scientific sweep, analysis, plot or result report.
- Phase 4 execution or authorization.

---

## 2. F01–F14 readiness

Readiness vocabulary is exactly **READY**, **BLOCKED**, **NOT IMPLEMENTED**. READY means an
interpretable experiment can be executed with verified mechanisms; it is not a finding.

| Family | Name | Class | Readiness | Scope / limiting mechanism |
|---|---|---|---|---|
| F01 | S formation, damage and recovery | A | READY | Field integration + substrate modes |
| F02 | Activation dynamics | A | READY | Activation dynamics + clamps |
| F03 | Memory dynamics | A | READY | Memory formation/decay/diffusion/gate |
| F04 | Field Depth dynamics | A | READY | Depth ledger/growth/erosion/diffusion |
| F05 | B and regional coupling | A | READY | Regional baseline + coupling |
| F06 | Spatial transport | A | READY | Pairwise transport + boundaries |
| F07 | Aspect/modal dynamics | A | READY | Modal integration + aspect vectors |
| F08 | Local and global tension | A | READY | Local `T(x)` + loaded global mean |
| F09 | Region lifecycle | A | READY | Production-oracle region lifecycle; world diagnostics excluded |
| F10 | Path formation | A | READY | Numerical eligibility/decision/persistence; block mutation CLASS D excluded |
| F11 | Equilibria and stability | A | READY | Deterministic long runs |
| F12 | Bistability and hysteresis | A | READY | Paired deterministic schedules |
| F13 | Relaxation and recovery | A | READY | Long-horizon decay |
| F14 | Parameter sensitivity | B | READY | Guarded parameter overrides; production-default claims excluded |

No family may be reported as complete on the basis of this phase. F10's block mutation and F09's
world-facing diagnostics are explicitly outside the READY scope.

---

## 3. Evidence snapshots

| Item | Value |
|---|---|
| Phase 1 self-test | 16 passed, 0 failed |
| Phase 2 arithmetic | 14 passed, 0 failed |
| Production parity | 28 / 28 fixtures PASS; 39,602 values; max abs `5.551e-17`; max rel `8.153e-15` |
| Region verification | 13 fixtures / 21 refreshes / 441 comparisons / 0 failures |
| Path verification | 16 fixtures / 631 comparisons / 0 failures |
| Persistence verification | 12 cases / 97 checks / 0 failures |
| Actuator verification | 4 fixtures / 71 comparisons / 0 failures; 9 catalogue entries |
| Event verification | 10 pathways / 311 checks / 0 failures |
| Experiment framework | 14 specifications / 179 checks / 0 failures; CLASS A=13, B=1, C=0, D=0 |
| Phase 3 determinism | 58 report files byte-identical on repeat |
| Phase 2 golden determinism | 29 CSV files byte-identical on repeat |
| Smoke fixture | `phase1_smoke`, 5×5, 200 ticks, 40 steps, 1025 records |
| Smoke trajectory SHA-256 | `9212530b50a23712a6d2ce86e68f533a2132bd0f05ac00ee8a458806d4905058` |
| Contract manifest SHA-256 | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (unchanged) |
| Parameter hash (defaults) | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` |
| Existing test suite | 615 tests / 88 suites, 0 failures |
| Phase 2 report | `reports/PHASE_2_FIDELITY_REPORT.md` |
| Phase 3 report | `reports/PHASE_3_READINESS_REPORT.md` |
| Phase 3 sweep status | **NOT RUN** |

---

## 4. Status vocabulary

- **DONE** — implemented and verified in the current phase.
- **DEFINED, NOT EXECUTED** — specification/config/manifest exist and validate; no sweep has run.
- **READY** — every required mechanism is verified and an interpretable definition exists.
- **BLOCKED** — a required mechanism exists only as CLASS D / runtime-dependent or is otherwise
  unavailable; no interpretable result is possible under the current authorization.
- **NOT IMPLEMENTED** — no experimental execution and no verified mechanism.
- **PARTIAL** — implemented but not verified against live production orchestration.
- **NOT VERIFIED / CLASS D** — requires a live Minecraft/Fabric runtime or world mutation.
