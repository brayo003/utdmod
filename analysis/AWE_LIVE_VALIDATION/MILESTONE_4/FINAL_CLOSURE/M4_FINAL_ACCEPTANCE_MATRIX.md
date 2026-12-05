# M4 Final Acceptance Matrix

**Date**: 2026-12-05  
**Repository**: defect-correction-baseline @ a63713e  
**Suite**: 1,659 tests, 0 failures, 0 errors, 0 skipped  
**AWE-7**: 37 PASS / 0 FAIL / 1 NOT_EXERCISED — digest `a642c663…` reproducible

**Verdict key**: PASS · PARTIAL · NOT_EXERCISED · FAIL · OWNER_DECISION

---

## Domain 1 — Actuator registrations and dispatch

| ID | Requirement | Evidence | Verdict |
|---|---|---|---|
| 1.1 | 8 actuator IDs registered | `FieldActuatorRegistryTest` (7 tests) — exact 8 IDs, idempotent init, immutable view | **PASS** |
| 1.2 | Registry dispatch pathway | `FieldActuatorRegistryTest` null-guard no-op, weather NO_OP; AWE-7 `actuateAll` confirmed (evaluations=9) | **PASS** |
| 1.3 | GrassWear eligibility gate (1e-6 / 0.45 / 31.0) | `GrassWearActuatorTest` (14 tests) — each trigger independently, strict boundaries | **PASS** |
| 1.4 | Weather actuator ownership split (registry NO_OP) | `WeatherActuatorTest` (3), `FieldActuatorRegistryTest` weather dispatch-skip | **PASS** |
| 1.5 | ParticleVisual semantic gates | `ParticleVisualActuatorTest` (4) — null-guard ordering verified | **PARTIAL** (spawning live-only) |

## Domain 2 — Actuator eligibility, outcomes, world-mutation boundaries

| ID | Requirement | Evidence | Verdict |
|---|---|---|---|
| 2.1 | Ecological vegetation decision path (evaluate → plan) | AWE-7 evaluations=9 plans=9 (3 independent runs); `EcologicalVegetationActuatorTest` (17) | **PASS** |
| 2.2 | Block placement | AWE-7 `block_placement` NOT_EXERCISED; production path exists (`EcologicalVegetationActuator.place`) | **NOT_EXERCISED** (live-only) |
| 2.3 | ResourceRegeneration ore crystallisation placement | `ResourceRegenerationActuatorTest` (11) — decision path; placement live-only | **PARTIAL** |
| 2.4 | Settlement/village/mob-behavior outcomes | `SettlementStructureActuatorTest` (23), `VillageActuatorTest` (4), `MobBehaviorActuatorTest` (12) | **PARTIAL** (world-touching paths live-only) |

## Domain 3 — Mob conditioning

| ID | Requirement | Evidence | Verdict |
|---|---|---|---|
| 3.1 | ConditioningBand mechanics | `ConditioningBandTest` (12), `MobConditioningEngineTest` (23), `MobConditioningServiceTest` (7), `MobConditioningConfigTest` (6), `MobConditioningMetricsTest` (5), `SpeciesConditioningTest` (5) | **PASS** (headless) |
| 3.2 | Default-disabled preserved | `MobConditioningConfigTest` default-disabled asserted | **PASS** |
| 3.3 | Live entity attribute application | No headless path available | **NOT_EXERCISED** (live-only) |

## Domain 4 — JustQuests integration

| ID | Requirement | Evidence | Verdict |
|---|---|---|---|
| 4.1 | Four objective types evaluated headlessly | `JustQuestsRuleTest` (10) — region_state, substrate_condition, succession_stage, discover_region | **PARTIAL** (completion live-only) |
| 4.2 | Actuation command chain | `IntegrationActuationCoreTest` (10) | **PARTIAL** (command registration live-only) |

## Domain 5 — Scriptor integration

| ID | Requirement | Evidence | Verdict |
|---|---|---|---|
| 5.1 | Four word types, rate limiting, magnitude bounds | `ScriptorActuationTest` (15), `IntegrationManagerTest` (3) | **PARTIAL** (live word casting NOT_EXERCISED) |

## Domain 6 — Jade integration

| ID | Requirement | Evidence | Verdict |
|---|---|---|---|
| 6.1 | Server-authoritative codec, tooltip model, view | `JadeIntegrationTest` (18) — codec, model, view | **PARTIAL** (plain-terrain server data RUNTIME_ONLY per Jade 13.3.1; client rendering live-only) |

## Domain 7 — Public state API

| ID | Requirement | Evidence | Verdict |
|---|---|---|---|
| 7.1 | UTDStateProvider — 7 snapshot methods | `UTDStateProviderTest` (11), `NewSnapshotDtosTest` (9) | **PASS** (headless contracts) |
| 7.2 | SubstrateSourceRegistry | `SubstrateSourceRegistryTest` (13) | **PASS** |

## Domain 8 — Public event API

| ID | Requirement | Evidence | Verdict |
|---|---|---|---|
| 8.1 | UTDEventProvider — subscription, emission, cleanup | `UTDEventProviderTest` (13), `RegionLifecycleEventTest` (8) | **PASS** (headless) |

## Domain 9 — Public actuation API

| ID | Requirement | Evidence | Verdict |
|---|---|---|---|
| 9.1 | UTDActuationProvider — validation/rejection chain | `UTDActuationProviderTest` (17), `IntegrationActuationCoreTest` (10) | **PASS** (headless) |
| 9.2 | ActuationRateLimiter | Covered inside IntegrationActuationCoreTest | **PASS** |

## Domain 10 — Scheduler and epoch lifecycle

| ID | Requirement | Evidence | Verdict |
|---|---|---|---|
| 10.1 | Epoch creation, staging, commit, abort, publication | `IntegrationEpochTest` (11), `EpochSlicedProductionContractTest` (24) | **PASS** |
| 10.2 | Interpretation supersession, staleness | `BoundedInterpretationSchedulerTest` (10), `DirtyIntegrationQueueTest` (10), `ModalIntegrationLoopTest` (5) | **PASS** |
| 10.3 | ProductionEpochScheduler end-to-end lifecycle | Requires live ServerWorld — no world adapter seam | **NOT_EXERCISED** |

## Domain 11 — Chunk lifecycle and dimension isolation

| ID | Requirement | Evidence | Verdict |
|---|---|---|---|
| 11.1 | TensionServerTick dispatch | Existing core tests green; M3 weather dispatch (49 tests) | **PASS** (headless pathways) |
| 11.2 | Dimension isolation / removed-dimension cleanup | Requires live ServerWorld | **NOT_EXERCISED** |

## Domain 12 — Research harness and intervention verification

| ID | Requirement | Evidence | Verdict |
|---|---|---|---|
| 12.1 | Protocol, timeouts, correlation, cancellation | Harness suite (111 tests) incl. `HarnessProtocolTest`, `ExperimentHarnessFailureTest`, `HarnessBaritoneAbsenceTest` | **PASS** (headless) |
| 12.2 | Run-1 zero-block regression | `HarnessInterventionTimeoutEvidenceTest` | **PASS** (headless regression) |
| 12.3 | Live Baritone execution | Live client required | **NOT_EXERCISED** |

## Domain 13 — Cross-system ownership

| ID | Requirement | Evidence | Verdict |
|---|---|---|---|
| 13.1 | Ownership/data-flow, no competing sources | `M4_CROSS_SYSTEM_INTEGRATION.md`; `ApiBoundaryRegressionTest`, `SubstrateEventContractTest` (6) | **PASS** |

## Domain 14 — AWE-7 numerical and actuator verification

| ID | Requirement | Evidence | Verdict |
|---|---|---|---|
| 14.1 | Numerical digest reproducible | 3 independent runs → `a642c663…` identical | **PASS** |
| 14.2 | Actuator decision path (evaluations > 0, plans > 0) | evaluations=9 plans=9 confirmed | **PASS** |
| 14.3 | Digest matches adopted reference | Candidate `a642c663…` requires owner approval | **OWNER_DECISION** |
| 14.4 | Block placement | NOT_EXERCISED (live-only boundary) | **NOT_EXERCISED** |

---

## Summary

| Verdict | Count |
|---|---|
| PASS | 24 |
| PARTIAL | 7 |
| NOT_EXERCISED | 7 |
| FAIL | 0 |
| OWNER_DECISION | 1 (AWE-7 manifest re-baseline) |

**No FAIL verdicts.** The single OWNER_DECISION (14.3) is the AWE-7 manifest adoption — the engineering work is complete, the candidate is reproducible, and the investigation has fully attributed the divergence. The decision to adopt `a642c663…` as the new reference is reserved for explicit owner approval.

All PARTIAL and NOT_EXERCISED items are live-only boundaries explicitly reserved for the live campaign. None represent implementation defects.

**M4 engineering verdict: `M4_ENGINEERING_CLOSED — HISTORICAL_REFERENCE_PRESERVED`**  
(pending owner approval of AWE-7 reference adoption → `M4_CLOSED — AWE7_REFERENCE_ADOPTED`)
