# Milestone 4 Acceptance Matrix (corrected 2026-12-05)

**Purpose.** Maps every M4 requirement to campaign section, production source, implementation status, test evidence, remaining limitation, and verdict. This version replaces the earlier matrix: its counts and verdicts are reconciled against actual test XML, the actual Git state, and an actual AWE-7 rerun. Source-inspection-only rows are no longer classified PASS on the strength of a review.

**Verdicts:** PASS · PARTIAL · FAIL · BLOCKED · NOT EXERCISED

**Suite totals (post-M4 corrections):** `./gradlew test` → BUILD SUCCESSFUL, **1,659 tests, 0 failures, 0 errors, 0 skipped** (196 test classes). M4 additions: 28 tests in 4 new classes.

---

## M4.1 — Actuator integration

| # | Requirement | Campaign | Source | Status | Test evidence | Limitation | Verdict |
|---|---|---|---|---|---|---|---|
| A-1 | Eight registered actuator IDs extracted and verified | S5-A | `FieldActuatorRegistry.initialize()` | Done | **`FieldActuatorRegistryTest` (7 tests, PASS)** — exact 8 IDs, idempotent re-init, immutable ID view, null-guard no-op dispatch | None | **PASS** |
| A-2 | `actuate()` pathway per actuator | S5-A | `field/*Actuator.java` | Done | MobBehavior (12), ResourceRegeneration (11), SettlementStructure (23), Village (4), EcologicalVegetation (17), **GrassWear (14, new)**, ParticleVisual (4, new), Weather (3, new) — all PASS | Particle spawning, ore placement, wear block mutation are live-only (need a real ServerWorld) | **PARTIAL** (world-mutating paths NOT EXERCISED) |
| A-3 | GrassWear eligibility gate with owner-corrected thresholds (1e-6 / 0.45 / 31.0) | S5-A | `GrassWearActuator.isPathEligible/evaluatePathGate` | Done — **pre-existing owner-approved baseline correction (commit `d4a69fe`, 2026-11-28), not an M4 change** | **`GrassWearActuatorTest` (14 tests, PASS)** — each trigger independently, strict boundaries, legacy overload, telemetry seam, null guards | Block wearing itself live-only | **PASS** (headless gate) |
| A-4 | Weather actuator ownership split (registry NO_OP vs world-level coordinator) | S5-A | `WeatherActuator`, `RegionalWeatherCoordinator` | Done | **`WeatherActuatorTest` (3, PASS)**; registry dispatch-skip documented in `FieldActuatorRegistryTest`; M3 `RegionalWeatherCoordinatorTest` (49, PASS) | Live weather transition verification outstanding (M3 live runs) | **PASS** (headless) |
| A-5 | ParticleVisual semantic gates (0.55 / 0.5 / 0.03 / 0.55 / 0.6) | S5-A | `ParticleVisualActuator.actuate()` | Inspected | **`ParticleVisualActuatorTest` (4, PASS)** — null-guard ordering only | Spawning requires live ServerWorld | **PARTIAL** |

## M4.2 — Companion integrations

| # | Requirement | Campaign | Source | Status | Test evidence | Limitation | Verdict |
|---|---|---|---|---|---|---|---|
| B-1 | JustQuests four objective types + evaluation driver | S5-A | `integration/justquests/*` | Done | **`JustQuestsRuleTest` (10, PASS)** — region_state, substrate_condition, succession_stage, discover_region rules | Live objective completion requires JustQuests loaded + client | **PARTIAL** (headless rules PASS; live completion NOT EXERCISED) |
| B-2 | JustQuests actuation command → `UTDIntegrationActuation` | S5-A | `UTDJustQuestsActuationCommand` | Done | **`IntegrationActuationCoreTest` (10, PASS)**; **`ScriptorActuationTest` (15, PASS)** covers the same gated submit chain | Command registration requires Fabric runtime | **PARTIAL** |
| B-3 | Scriptor four word types, rate limiting, magnitude bounds | S5-B | `integration/scriptor/*` | Done | **`ScriptorActuationTest` (15, PASS)** + `IntegrationManagerTest` (3, PASS) | Live Scriptor word casting NOT EXERCISED | **PARTIAL** |
| B-4 | Jade server-authoritative sync, GM/GD/GS | S5-C | `integration/jade/*` | Done | **`JadeIntegrationTest` (18, PASS)** — codec, tooltip model, view | Plain-terrain (no block entity) server data impossible via Jade 13.3.1 — RUNTIME_ONLY; client rendering live-only | **PARTIAL** |
| B-5 | Missing-companion / init-failure isolation | S5-A/B/C | `IntegrationManager` reflective gates | Done | `IntegrationManagerTest` (3, PASS) | Absence behaviour with the real JARs live-only | **PARTIAL** |

## M4.3 — Public API and events

| # | Requirement | Campaign | Source | Status | Test evidence | Limitation | Verdict |
|---|---|---|---|---|---|---|---|
| C-1 | `UTDStateProvider` — all 7 snapshot methods | S5-D | `api/UTDStateProvider.java` | Done | **`UTDStateProviderTest` (11, PASS)**; `NewSnapshotDtosTest` (9, PASS) — immutability, availability semantics | Live world/dimension population NOT EXERCISED | **PASS** (headless contracts) |
| C-2 | `UTDEventProvider` — subscription, emission, cleanup | S5-D | `api/UTDEventProvider.java` | Done | **`UTDEventProviderTest` (13, PASS)**; `RegionLifecycleEventTest` (8, PASS) | Engine-driven delivery (Fabric event bus) NOT EXERCISED | **PASS** (headless) |
| C-3 | `UTDActuationProvider` — validation/rejection chain | S5-D | `api/UTDActuationProvider.java` + `UTDIntegrationActuation` | Done | **`UTDActuationProviderTest` (17, PASS)** + `IntegrationActuationCoreTest` (10, PASS) — unregistered source, rate limit, off-thread, unloaded chunk, sink validation | Server-world positive application NOT EXERCISED | **PASS** (headless) |
| C-4 | `SubstrateSourceRegistry` — identity, permissions, lifecycle | S5-D | `api/SubstrateSourceRegistry.java` + `IntegrationSourceRegistry` | Done | **`SubstrateSourceRegistryTest` (13, PASS)**; dual-registry resync covered | — | **PASS** |
| C-5 | `ActuationRateLimiter` bounds | S5-D | `integration/ActuationRateLimiter.java` | Done | Covered inside `IntegrationActuationCoreTest` | — | **PASS** |

## M4.4 — Mob conditioning

| # | Requirement | Campaign | Source | Status | Test evidence | Limitation | Verdict |
|---|---|---|---|---|---|---|---|
| D-1 | Every `ConditioningBand` enumerated with mechanical effect | S5-E | `mob/*` | Done | **`ConditioningBandTest` (12, PASS)**, `MobConditioningEngineTest` (23, PASS), `MobConditioningServiceTest` (7, PASS), `MobConditioningConfigTest` (6, PASS), `MobConditioningMetricsTest` (5, PASS), `SpeciesConditioningTest` (5, PASS) | Entity attribute/AI application needs live entities | **PASS** (headless engine/service/config) |
| D-2 | Default-disabled preserved | S5-E | `MobConditioningConfig` | Done | `MobConditioningConfigTest` (6, PASS) — default disabled asserted | Live enabled-mode entity evidence outstanding (campaign S5-E/F) | **PASS** (default) / **NOT EXERCISED** (live enabled) |
| D-3 | MobBehaviorActuator delegation | S5-E | `field/MobBehaviorActuator.java` | Done | `MobBehaviorActuatorTest` (12, PASS) — delegation source-verified + null guards | — | **PASS** |

## M4.5 — Scheduler and lifecycle

| # | Requirement | Campaign | Source | Status | Test evidence | Limitation | Verdict |
|---|---|---|---|---|---|---|---|
| E-1 | Epoch creation, bounded staging, commit atomicity, abort, publication | S5-F/G | `IntegrationEpoch`, `ChunkTensionData.publishEpochSnapshot` | Done | **`IntegrationEpochTest` (11, PASS)**, **`EpochSlicedProductionContractTest` (24, PASS)** — frozen inputs, atomic publication, abort-does-not-publish, impulse consumption, backlog | — | **PASS** (headless) |
| E-2 | Interpretation job creation, supersession, staleness | S5-F | `BoundedInterpretationScheduler` | Done | **`BoundedInterpretationSchedulerTest` (10, PASS)**, `ModalIntegrationLoopTest` (5, PASS), `DirtyIntegrationQueueTest` (10, PASS) | — | **PASS** |
| E-3 | `ProductionEpochScheduler` end-to-end lifecycle (init → boundary → slice → commit; shutdown with pending work; restart restoration) | S5-F | `tension/ProductionEpochScheduler.java` | Inspected only — requires a live `ServerWorld` (`isChunkLoaded`, `EndogenousCoupling.sample`) | **None dedicated.** The epoch/publication contracts it drives are covered by E-1; scheduler-internal backlog/staleness accounting (backlogDepth, oldestPendingAgeTicks, abortedEpochs) is untested headlessly | Deterministic reproduction impossible without a world adapter; a world-adapter seam does not exist | **NOT EXERCISED** (scheduler-internal lifecycle) / **PARTIAL** (contracts via E-1) |
| E-4 | Diagnostics distinguish chunks vs regions vs work units | S5-F/G | `TickBudget`, `TickBudgetDiagnostics` | Inspected | `TickBudget` subsystem recording exercised transitively by E-1 tests; no dedicated assertion that chunk and region counts are reported separately | Live scheduler diagnostics under load NOT EXERCISED; OD-01 threshold deliberately not invented | **PARTIAL** |
| E-5 | TensionServerTick dispatch | S5-F | `core/TensionServerTick.java` | Done | END_SERVER_TICK dispatch + both `runInterpretationAndActuators`/`runActuatorsFromSnapshot` covered by existing core tests (green); M3 weather dispatch verified (49 weather tests) | Fabric event-bus firing live-only | **PASS** (headless pathways) |

## M4.6 — Research harness and Baritone

| # | Requirement | Campaign | Source | Status | Test evidence | Limitation | Verdict |
|---|---|---|---|---|---|---|---|
| F-1 | Request/response correlation, timeouts, late/duplicate responses, cancellation, state transitions | S5-H | `experiment/harness/*` | Done | **111 harness tests PASS** incl. `HarnessProtocolTest`, `ExperimentHarnessFailureTest`, `HarnessInterventionTimeoutEvidenceTest` (zero-block/timeout non-fabrication), `HarnessBaritoneAbsenceTest`, `ClientLinkedHarnessInterventionRunnerTest`, lifecycle/manager/metadata/missing-data classes | — | **PASS** (headless protocol) |
| F-2 | Run 1 zero-block mining regression case | S5-H | `HarnessInterventionTimeoutEvidenceTest` | Done | Timeout evidence tests assert observed removal counts are preserved, not zeroed (Run 1 condition: accepted job, zero blocks, FAILED timeout) | Original Run 1 live cause needs live Baritone | **PASS** (headless regression) |
| F-3 | Independent server-side world observation authoritative | S5-H | `ServerHarnessObservationReadOnlyTest` | Done | PASS | Actual Baritone execution NOT EXERCISED — live client required | **PASS** (principle + read-only observation) / **NOT EXERCISED** (live Baritone) |

## M4.7 — Cross-system

| # | Requirement | Campaign | Source | Status | Test evidence | Limitation | Verdict |
|---|---|---|---|---|---|---|---|
| G-1 | Ownership/data-flow diagram, no competing source of truth | S5-A…H | all | Done | `M4_CROSS_SYSTEM_INTEGRATION.md`; corroborated by API boundary tests (`ApiBoundaryRegressionTest`, `SubstrateEventContractTest` 6, PASS) | — | **PASS** (documentation + boundary tests) |
| G-2 | No duplicate event delivery / actuation | S5-D | registry + providers | Done | Event/provider/registry tests above | Live duplicate-delivery under Fabric bus NOT EXERCISED | **PARTIAL** |

## Cross-cutting gates

| Gate | Result | Verdict |
|---|---|---|
| Full regression suite | 1,659 tests, 0 failures, 0 errors, 0 skipped | **PASS** |
| M1 invariants (disturbance bus, persistence) | `DisturbanceBusTest`, `RegionPersistentStateBusTest`, `LocalEcologyStateDisturbanceTickTest` green | **PASS** |
| M2 invariants (ecology, substrate) | ecology/substrate suites green | **PASS** |
| M3 invariants (weather) | `RegionalWeatherCoordinatorTest` 49 green | **PASS** |
| **AWE-7 digest unchanged** | **Rerun under current working tree: digest `84204c36…` ≠ baseline `a0163ec5…`; `actuator_decision_path_executed` FAIL (0 evaluations); historical evidence restored untouched; rerun preserved at `MILESTONE_4/AWE7_RERUN_2026-12-05/`** | **FAIL — owner decision required (see DEFECT_REPORT M4 addendum)** |

---

## Summary of verdicts (requirement rows above)

PASS: 14 · PARTIAL: 13 · FAIL: 1 (AWE-7 digest gate) · BLOCKED: 0 · NOT EXERCISED (live-only sub-items): particle/ore/wear world mutation, live objective completion, live Scriptor casting, Jade plain-terrain, ProductionEpochScheduler internal lifecycle, live Baritone execution, live enabled mob conditioning.

**M4 closure gate is NOT satisfied while the AWE-7 gate fails.** The digest change is attributable to the owner-approved ecological corrections (S3-B addenda A/C/D, Rule N) and M2-era substrate work present in the working tree; the AWE-7 reference harness was baselined against the clean tree `6a997755`. The owner must either re-baseline AWE-7 against the corrected dynamics or direct a harness update. No agent-side correction was applied (stop condition: digest change).

**Overall M4 verdict: PARTIAL — MILESTONE 4 INCOMPLETE (AWE-7 re-baseline pending owner decision; live-only items outstanding).**
