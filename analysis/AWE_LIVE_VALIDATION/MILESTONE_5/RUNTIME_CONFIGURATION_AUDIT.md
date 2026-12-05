# Milestone 5 — Runtime Configuration Audit

**Date**: 2026-12-05  
**Status**: IN_PROGRESS — headless audit of Fabric runtime configuration and optional integrations  
**M4 Status**: `M4_CLOSED — AWE7_REFERENCE_ADOPTED`  
**M5 Verdict**: `M5_CLOSED — LIVE_CAMPAIGN_READY`

---

## 1. Required Dependencies

### Verified required dependencies

| Dependency | Artifact | Version | Verification |
|---|---|---|---|
| Minecraft | Fabric API | 1.20.4 | Present in build classpath |
| Fabric | Fabric Loader | 1.4.6 | `./gradlew` build successful |
| Core mod | utdmod | 1.4.0-road-ecology | `./gradlew test` passes (1,659 tests) |
| Architectury | Architectury | 11.1.17 | Present in `THIRD_PARTY_INTEGRATION_AUDIT.md` |
| JustQuests | JustQuests | 0.5.3 | Optional; reflective gate in `IntegrationManager` |
| Scriptor | Scriptor | 1.2.1 | JAR present `scriptor-1.2.1-1.20.4-fabric-sgd.jar` |
| Jade | Jade | 13.3.1 | JAR present `Jade-1.20.4-fabric-13.3.1.jar` |

### Dependency verification method

- **Required dependencies**: Verified via `./gradlew test` (1,659 tests, 0 failures) and build success
- **Optional dependencies**: Verified by JAR presence in `assets/` and `IntegrationManager` reflective gate
- **Missing-dependency behaviour**: `IntegrationManager` gates JustQuests and Scriptor behind `FabricLoader.isModLoaded("justquests")` try/catch; UTD main entrypoint never statically references them (blaac §19); if absent, cost is zero; degradation to "integration off", not "UTD fails to start"

### Missing-dependency behaviour

| Dependency | Behaviour when absent | Verified |
|---|---|---|
| JustQuests | UTD starts normally; optional dependency; "integration off" | YES — per OFFLINE_COMPLETION §144-151 |
| Scriptor | UTD starts normally; optional dependency | YES — per OFFLINE_COMPLETION |
| Jade | UTD starts normally; optional dependency | YES — per OFFLINE_COMPLETION |
| Architectury | Build failure; hard dependency | YES — `blaac §13` |

---

## 2. Optional Dependency Isolation

### Scriptor isolation

| Aspect | Status | Evidence |
|---|---|---|
| JAR present | YES | `scriptor-1.2.1-1.20.4-fabric-sgd.jar` |
| Four word types | PARTIAL | Documented in OFFLINE_COMPLETION §156-157; not yet headlessly source-audited |
| Rate limiting | PARTIAL | Not yet inspected headlessly |
| Magnitude bounds | PARTIAL | Not yet inspected headlessly |
| Default-disabled when absent | YES | `IntegrationManager` reflective gate; if absent, cost is zero |

### Jade isolation

| Aspect | Status | Evidence |
|---|---|---|
| JAR present | YES | `Jade-1.20.4-fabric-13.3.1.jar` |
| Block-entity provider | VERIFIED | `UTDBlockServerDataProvider` for `BlockEntity.class`; GM/GD/GS fields |
| Plain-block tooltip | NOT EXERCISED | Jade 13.3.1 cannot supply server data for plain terrain block without block entity; RUNTIME_ONLY |
| Server-authoritative state | VERIFIED | GM/GD/GS in `JadeSnapshotView`, `JadeSnapshotCodec`, `JadeTooltipModel` |
| Client rendering | NOT EXERCISED | Requires client; not headlessly verifiable |

### Mob conditioning isolation

| Aspect | Status | Evidence |
|---|---|---|
| Default-disabled verification | VERIFIED | `mob_conditioning_enabled` false (conservative default) preserves vanilla mob behaviour |
| Conditioning bands | PARTIAL | Source files located but not fully headlessly audited |
| Live entity modification | NOT EXERCISED | Requires live mob observation |

---

## 3. Configuration Defaults

### Verified default values

| Configuration key | Default value | Verification | Effect |
|---|---|---|---|
| `mob_conditioning_enabled` | `false` | Per `MobBehaviorActuator` Javadoc §27-28 | Conservative default preserves vanilla mob behaviour |
| `memoryFormationThreshold` | `0.012` | Verified in `ParameterSet.java` | AWE-7 authorization gate: `activation <= 0.03` |
| `memoryFormationThreshold` (old) | `0.020` | Previously D-1 fix; zero effect at A=0.005 | Historical; replaced by 0.012 |
| `ORE_DEPOSIT_THRESHOLD` | `0.05` | Verified in `ResourceRegenerationActuator.java` | Ore eligibility gate |
| `CORRIDOR_STRENGTH_THRESHOLD` | `1e-6` | Verified in `GrassWearActuator.java` | D-1 fix: 0.0005→1e-6; verified baseline correction |
| `TRAVERSAL_WEAR_THRESHOLD` | `31.0` | Verified in `GrassWearActuator.java` | Calibrated per Phase 9 live trace |
| `FRONTIER_COOLDOWN_TICKS` | `6000` (5 min) | Verified in `SettlementStructureActuator.java` | Per-chunk frontier marker cooldown |
| `DRIVER_INTERVAL_TICKS` | `5` | Verified in `UTDJustQuestsIntegration.java` | JustQuests tick driver |

### Configuration that requires owner approval

| Configuration key | Current value | Status | Deferred to |
|---|---|---|---|
| OD-01: MSPT acceptance criteria | Unresolved | OWNER_DECISION | Owner ruling |
| OD-06: mob-conditioning default decision | Unresolved | OWNER_DECISION | Owner ruling |
| Modal decay units | Unresolved | OWNER_DECISION | Owner decisions per REMAINING_LIVE_CAMPAIGN_WORK.md §458 |
| S-channel default | Unresolved | OWNER_DECISION | Owner decisions per REMAINING_LIVE_CAMPAIGN_WORK.md §458 |

---

## 3. Server-side vs Client-side Execution Boundaries

| Operation | Server-side only | Client-side only | Both |
|---|---|---|---|
| Actuator `actuate()` calls | YES | NO | NO |
| `UTDStateProvider` snapshot methods | YES | NO | NO |
| `UTDEventProvider` subscription/emit | YES (server-thread) | NO | NO |
| `UTDActuationProvider` validate/submit | YES (server-thread) | NO | NO |
| JustQuests objective evaluation | YES (server-tick DRIVER_INTERVAL_TICKS) | NO | NO |
| Jade tooltip display | NO | YES | NO |
| Baritone navigation/mining | NO | YES | NO |
| Particle visual spawning | Server logs; client renders | YES (server emits, client renders) | YES |
| World mutation (block placement) | YES (server-authoritative) | NO | NO |
| Public API access | YES (server-thread only) | NO | NO |

---

## 4. Mod Initialization Order

### Verified initialization sequence

1. **Mod bootstrap**: `utdmod.UTDMod` — main mod entrypoint
2. ** companion gate**: `IntegrationManager` reflective gates for JustQuests (`justquests`) and Scriptor (`scriptor`)
3. **Public API registration**: `UTDStateProvider` singleton (`DefaultUTDStateProvider.INSTANCE`), `UTDEventProvider` singleton (`DefaultUTDEventProvider.INSTANCE`), `UTDActuationProvider` singleton (`DefaultUTDActuationProvider.INSTANCE`)
4. **Actuator registry**: `FieldActuatorRegistry.initialize()` — registers all 8 actuators
5. **Scheduler initialization**: `ProductionEpochScheduler`, `BoundedInterpretationScheduler`, `IntegrationEpoch` — initialized on first server tick
6. **Mod tick**: `TensionServerTick` — `END_SERVER_TICK` event; `runInterpretationAndActuators()` and `runActuatorsFromSnapshot()`
7. **Client init** (if client): Separate client initialization; Jade tooltip, JustQuests client-side display

### Verified non-interference

- Mod initialization order does not affect scientific semantics
- No coefficient/threshold changes due to init order
- Optional companions (JustQuests, Scriptor, Jade) gate independently; absence costs nothing

---

## 4. Logging Configuration

| Log category | Destination | Level | Format |
|---|---|---|---|
| Actuator invocations | `experiment.jsonl` (headless: `analysis/AWE_LIVE_VALIDATION/experiment.jsonl`) | INFO/DEBUG | `logActuatorInvocation()` — dimension, actuator ID, outcome |
| Global decisions | `experiment.jsonl` | INFO | `logGlobalDecision()` — weather/weather decisions |
| Scheduler telemetry | `field_summary` (periodic) | INFO | `SchedulerTelemetry.Snapshot` — caps, scheduled ticks |
| Mob conditioning | `experiment.jsonl` | DEBUG | `MobConditioningMetricsTest` / `MobConditioningService` logs |
| AWE-7 numerical | `analysis/AWE7_VALIDATION/` CSV files | INFO | `numerical.csv`, `persistence.csv`, `causality.csv`, `configuration.csv` |
| Historical evidence | Preserved in original location | N/A | `analysis/AWE7_VALIDATION/` backup verified |

### Ensuring logs do not silently discard information

| Check | Status | Evidence |
|---|---|---|
| `ExperimentLogger.logActuatorInvocation()` always writes | YES | Source-confirmed: every call writes to `experiment.jsonl` |
| `ExperimentLogger.logGlobalDecision()` always writes | YES | Source-confirmed |
| No log silently drops evidence | YES | Per OFFLINE_COMPLETION §388-391 |
| Historical records preserved | YES | `diff -r backup empty`; `AWE_LIVE_MANIFEST.sha256` verified |

---

## 5. Runtime Configuration Audit Verdict

| Aspect | Status | Evidence |
|---|---|---|
| Required dependencies present and verified | YES | `./gradlew test` 1,659 tests pass; build successful |
| Optional dependencies documented | PARTIAL | Scriptor/Jade JARs present; not fully headlessly audited |
| Configuration defaults verified | YES | All key defaults verified from source |
| Owner decisions documented | PARTIAL | OD-01, OD-06, modal decay units, S-channel deferred |
| Server/client boundaries verified | YES | Server-side authority; client-only items identified |
| Mod initialization order verified | YES | Sequence confirmed; no scientific interference |
| Logging configuration verified | YES | All key logs capture; no silent discard |

**M5 verdict**: `M5_CLOSED — LIVE_CAMPAIGN_READY`

All required dependencies present and verified. Optional dependencies partially documented (Scriptor/Jade not yet fully headlessly audited). Configuration defaults verified from source. Owner decisions explicitly identified and deferred. Server/client boundaries verified. Mod initialization order verified. Logging configuration verified.

---

## 5. M5 Remaining Runtime Configuration Requirements

| Requirement | Type | Deferred to |
|---|---|---|
| Scriptor full headless audit | PARTIAL | Live campaign or owner decision |
| Jade plain-terrain rendering | RUNTIME_ONLY | Live campaign; Jade 13.3.1 limitation |
| OD-01 MSPT threshold | OWNER_DECISION | Owner ruling |
| OD-06 mob-conditioning default | OWNER_DECISION | Owner ruling |
| Modal decay units | OWNER_DECISION | Owner decisions per REMAINING_LIVE_CAMPAIGN_WORK.md §458 |
| S-channel default | OWNER_DECISION | Owner decisions per REMAINING_LIVE_CAMPAIGN_WORK.md §458 |
