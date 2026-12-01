# Evidence Index

**Audit:** UTD — Comprehensive Mob Behaviour Architecture, API Coupling and Enhancement Framework Audit.
**Type:** strictly read-only, source-grounded. **No production source, test evidence or user work was modified, renamed, reset, cleaned, stashed, committed or pushed.**
**Output directory:** `/home/lenovo/Git/new_world/validation/UTD_MOB_ARCHITECTURE_AUDIT/`
**Date:** 2026-11-17.

---

## 1. Baseline (Section A)

| Item | Value |
|---|---|
| Repository root | `/home/lenovo/Git/new_world` |
| Branch | `main` |
| HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Remote | `git@github.com:brayo003/utdmod.git` |
| Pre-existing staged changes | **10** (preserved untouched) |
| Build artifact | `build/libs/utdmod-1.4.0-road-ecology.jar` |
| Artifact SHA-256 | `110283ff44c3bd111482e3a2a8493571146811a3718f1f79d2a25337fd5e75be` |
| Minecraft / Fabric / Java | 1.20.4 / Fabric Loader 0.15.10, Fabric API 0.92.1+1.20.4 / Java 17.0.17; Yarn mappings |
| Build system | Gradle |

Third-party source archives were cloned under `/home/lenovo/Git/utd_mob_research/` — **outside** the production source tree (Section A.8).

---

## 2. Deliverables (Section L) → section map

| # | File | Audit section | Status |
|---|---|---|---|
| 1 | `UTD_EXECUTION_ARCHITECTURE.md` | B | complete |
| 2 | `INTERPRETATION_API_CATALOGUE.md` | D | complete |
| 3 | `ACTUATOR_AND_ENTITY_INTEGRATION_AUDIT.md` | C | complete |
| 4 | `MOB_SPECIES_API_MAPPING.md` | E | complete |
| 5 | `CROSS_SYSTEM_MOB_COUPLING.md` | F | complete |
| 6 | `VANILLA_AI_INTEGRATION_DESIGN.md` | G | complete |
| 7 | `MOB_PERFORMANCE_ARCHITECTURE.md` | H | complete |
| 8 | `THIRD_PARTY_ENHANCEMENT_RESEARCH.md` | I | complete |
| 9 | `ENHANCEMENT_CANDIDATE_COMPARISON.md` | J | complete |
| 10 | `MOB_VALIDATION_PLAN.md` | K | complete |
| 11 | `EVIDENCE_INDEX.md` | this file | complete |
| 12 | `EVIDENCE_MANIFEST.sha256` | integrity | complete |

Section M (final decision report) is §6 of this file.

---

## 3. Production source files inspected (read-only) — VERIFIED IN SOURCE

Field / actuator framework
- `src/main/java/com/utdmod/field/MobBehaviorActuator.java`
- `src/main/java/com/utdmod/field/VillageActuator.java`
- `src/main/java/com/utdmod/field/FieldActuator.java`
- `src/main/java/com/utdmod/field/FieldActuatorRegistry.java`
- `src/main/java/com/utdmod/field/WeatherActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/field/GrassWearActuator.java`
- `src/main/java/com/utdmod/field/SettlementStructureActuator.java`
- `src/main/java/com/utdmod/field/ParticleVisualActuator.java`
- `src/main/java/com/utdmod/field/RoadWearModel.java`, `field/RoadWearMetrics.java`

Interpretation layer
- `src/main/java/com/utdmod/interpretation/InterpretationService.java`
- `src/main/java/com/utdmod/interpretation/ChunkInterpretation.java`
- `src/main/java/com/utdmod/interpretation/SubstrateInterpretationEngine.java`
- `src/main/java/com/utdmod/interpretation/SubstrateSemantics.java`
- `src/main/java/com/utdmod/interpretation/InterpretationThresholds.java`
- `src/main/java/com/utdmod/interpretation/GameplayIntent.java`, `interpretation/IntentType.java`
- `src/main/java/com/utdmod/interpretation/SpatialBehaviorHelper.java`
- `src/main/java/com/utdmod/interpretation/BehaviorSelector.java`
- `src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java`
- `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`
- `src/main/java/com/utdmod/interpretation/ModalInterpretationEngine.java`, `interpretation/ModalSemantics.java`
- `src/main/java/com/utdmod/interpretation/DepthNormalization.java`

Substrate / tension core
- `src/main/java/com/utdmod/tension/ChunkTensionData.java`, `tension/SubstrateState.java`
- `src/main/java/com/utdmod/tension/SubstrateObservationModel.java`
- `src/main/java/com/utdmod/tension/SpatialStencil.java`, `tension/SubstrateTransport.java`, `tension/RegionalBaseline.java`
- `src/main/java/com/utdmod/tension/SpatialTrafficLedger.java`, `tension/ModalState.java`, `tension/ModalParams.java`
- `src/main/java/com/utdmod/core/TensionServerTick.java`, `core/TensionManager.java`
- `src/main/java/com/utdmod/core/RegionManager.java`, `core/Region.java`

Ecology / spawn
- `src/main/java/com/utdmod/ecology/TensionSpawnEcology.java`, `ecology/RegionEcologyManager.java`
- `src/main/java/com/utdmod/ecology/SuccessionModel.java`, `SuccessionState.java`, `LocalEcologyState.java`, `SpatialEcology.java`, `DisturbanceInterpreter.java`, `EcologyPolicy.java`, `VisualPattern.java`
- `src/main/java/com/utdmod/mixin/SpawnHelperMixin.java`

Public API / entities / goals / config / lifecycle
- `src/main/java/com/utdmod/api/UTDEnvironmentApi.java`, `api/SubstrateEvent.java`, `api/SubstrateEventSink.java`, `api/SubstrateEventValidator.java`
- `src/main/java/com/utdmod/api/example/CompanionCropGrowthAdapter.java`
- `src/main/java/com/utdmod/entity/TensionWraithEntity.java`, `entity/TensionSerpentEntity.java`
- `src/main/java/com/utdmod/registry/ModEntities.java`, `registry/ModEntityAttributes.java`
- `src/main/java/com/utdmod/event/TensionMobHooks.java`
- `src/main/java/com/utdmod/ai/TensionHostileEscalationGoal.java`, `ai/TensionEndermanBehaviorGoal.java`, `ai/WraithAvoidancePenaltyGoal.java`
- `src/main/java/com/utdmod/UTDMod.java`, `config/UTDConfig.java`
- `src/main/java/com/utdmod/experiment/ActuatorOutcome.java`, `experiment/ExperimentLogger.java`
- `src/main/java/com/utdmod/diag/InvocationProfiler.java`, `diag/TickTimeProfiler.java`, `UTDProfiler.java`

---

## 4. Third-party sources inspected (outside the production tree)

| Path | Project | Branch | Commit | License |
|---|---|---|---|---|
| `/home/lenovo/Git/utd_mob_research/SmartBrainLib` | SmartBrainLib | `1.20.4` | `3e8cbe451f8ad4d83d213ed1010f4ae218f5d928` | MPL-2.0 |
| `/home/lenovo/Git/utd_mob_research/ZombieAwareness` | Zombie Awareness | `1.20` | `3b15771a2cdf72dc61aeadf644e0ee16e18345a7` | ARR |
| `/home/lenovo/Git/utd_mob_research/ImprovedMobs` | Improved Mobs | `1.20.1` | `029b8c20302a76bac1af9f5140e2abb6f73fea5c` | ARR |
| `/home/lenovo/Git/utd_mob_research/AI-Improvements` | AI Improvements | `1.18` | `32239351ec6c8aae519b492f318f2debf38605a7` | MIT (code only) |

---

## 5. Classification key used throughout

`VERIFIED IN SOURCE` · `REGISTERED` · `RUNTIME VALIDATED` · `UNTESTED` · `INACTIVE` · `PROPOSED`

"Registered" means wired at init; "runtime reachable" means actually invoked on a live path; the two are recorded separately (e.g. `WeatherActuator` is registered but skipped).

---

## 6. Final decision report (Section M)

Each answer carries its strongest evidence classification.

**1. What UTD APIs are genuinely usable by mobs today?**
The semantics bundle and its accessors: `SubstrateSemantics` (20 channels) via `ChunkInterpretation`, `InterpretationService.get(world,pos)`, `GameplayIntent`/`IntentType`, `SpatialBehaviorHelper` read helpers, `SubstrateState` getters (read-only), and the versioned `UTDEnvironmentApi.snapshot(...)`. **Classification: VERIFIED IN SOURCE / REGISTERED.** The actuator already consumes these; a mob-facing adapter would too.

**2. Which APIs are the most valuable for each species?**
- **Passive (`AnimalEntity`):** `ecologicalStress`, `migrationPressure`, `explorationTendency`, `prosperityPotential`, `environmentalStability`, `corridorStrength`.
- **Hostile (`HostileEntity`):** `ecologicalStress`, `conflictTendency`, `territorialPressure`, `combativeIntensity` (modal, **INACTIVE**), intent `ENGAGE_COMBAT`.
- **Villagers:** the `VillageActuator` set (`collapseTendency`, `recoveryState`, `settlementTendency`, `tradeTendency`, migration/prosperity).
Species-specific mappings are **PROPOSED** (UTD has only three group profiles today). **Classification: VERIFIED IN SOURCE (channels) / PROPOSED (per-species).**

**3. Which existing mob integrations should be retained, redesigned or removed?**
- **Retain:** the interpretation→actuator architecture; `MobBehaviorActuator` and `VillageActuator` as the conditioning backbone; `TensionSpawnEcology` (+ `SpawnHelperMixin`). **REGISTERED.**
- **Redesign:** `MobBehaviorActuator` (add hysteresis, edge-triggering, modifier recovery; stop per-pass `setTarget`). **PROPOSED.**
- **Remove / keep disabled:** `TensionMobHooks` (**INACTIVE**, redundant UUIDs), the three `com.utdmod.ai` goals (**INACTIVE**; two reference removed 1.20.4 APIs). Also note the serpent attribute-registration gap (**UNTESTED**).

**4. Which vanilla AI mechanisms should remain authoritative?**
Navigation, targeting, combat, fleeing, grazing, wandering, following, breeding, and all species-specific behaviour — **all vanilla**. UTD conditions; vanilla decides. **Classification: VERIFIED IN SOURCE.**

**5. Which external enhancement project is the best foundation?**
**None** is a direct foundation. Best to **study**: SmartBrainLib (exact 1.20.4 Fabric, MPL-2.0). Best to **extract code from**: AI Improvements (MIT, code only). **Classification: VERIFIED (source/repo).**

**6. Which code components are worth extracting?**
AI Improvements: `FilterLayer`/`FilterNode`/`IEntityAiModifier`/`GenericRemove`/`FilteredRemove`/`FixedLookControl`/`FastTrig` (MIT). SmartBrainLib: behaviour/sensor decomposition patterns (MPL-2.0, file-level copyleft). Both require Mojmap→Yarn remapping. **Classification: VERIFIED (source) / PROPOSED (extraction).**

**7. What is the lightest viable implementation architecture?**
Keep the **per-chunk actuator** as the single driver, consuming only the cached `ChunkInterpretation`; apply **bounded, edge-triggered, hysteretic** conditioning with explicit modifier **recovery**; use an **entity lifecycle hook** for at-load/transient conditioning; **no goal-list replacement**; fail safe to neutral when data is unavailable (the `CompanionCropGrowthAdapter` pattern). **Classification: PROPOSED.**

**8. What must be implemented before gameplay validation?**
(a) entry/exit hysteresis bands; (b) an attribute-modifier **removal/recovery** path; (c) a per-entity conditioning-signature memo; (d) fold the mob + villager scans into one pass; (e) a **test-only conditioning off-switch** (none exists today); (f) instrumentation to attribute navigation-recompute rate and per-actuator cost; (g) the validation harness of deliverable 10. **Classification: PROPOSED / UNTESTED.**

**9. What are the principal performance risks?**
Navigation churn from per-pass nav writes (dominant); full-column AABB entity queries; a double mob scan (mob + villager actuators); and unmeasured MSPT/entity-count scaling. **Classification: VERIFIED IN SOURCE (call sites) / UNTESTED (cost).**

**10. What is the recommended implementation sequence?**
1. Add the off-switch + instrumentation (attribution baseline).
2. Add hysteresis + modifier recovery to the existing hostiles path, then passives.
3. Make application edge-triggered; deduplicate the two mob scans.
4. Add the entity lifecycle hook for at-load/transient conditioning.
5. Enable the modal path behind a flag (only after 2–4 are validated).
6. Add narrow goal adapters **only** where a specific vanilla goal must be gated.
7. Optionally re-implement the extracted patterns (MIT/MPL, remapped) in a small UTD adapter.
**Classification: PROPOSED.**

---

## 7. Integrity

`EVIDENCE_MANIFEST.sha256` lists the SHA-256 of every file in this directory except the manifest itself. Verify with:

```
cd /home/lenovo/Git/new_world/validation/UTD_MOB_ARCHITECTURE_AUDIT
sha256sum -c EVIDENCE_MANIFEST.sha256
```

## 8. Non-fabrication statement

No API semantics, species mapping, performance measurement or compatibility claim in this package is invented. Runtime coupling, cost and third-party compatibility are marked `UNTESTED`/`UNCONFIRMED` where they were not measured or verified from source. The audit did not implement the system (Section M).
