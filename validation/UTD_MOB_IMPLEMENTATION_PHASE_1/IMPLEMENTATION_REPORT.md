# UTD General Mobs — Phase 1 — Implementation Report

**Task:** "UTD GENERAL MOBS — PHASE 1 IMPLEMENTATION AND AUTOMATED VERIFICATION".
**Scope:** source implementation + pre-game automated verification only. **No Minecraft client or server was launched. No live gameplay validation was performed.**
**Output directory:** `/home/lenovo/Git/new_world/validation/UTD_MOB_IMPLEMENTATION_PHASE_1/`
**Date (UTC):** 2026-11-17T21:53:49Z
**Baseline:** branch `main`, HEAD `6a997755b235f5bd84590bc8d583b8cd8560973e`.

Every statement below carries one of four evidence classes, used consistently across the whole package:

| Class | Meaning |
|---|---|
| **[SRC]** | Verified by reading current source (path + line). |
| **[TEST]** | Verified by an automated test that actually ran (see `AUTOMATED_TEST_REPORT.md`). |
| **[INFER]** | Architectural inference from the audit + source; not itself executed. |
| **[RUNTIME-UNVERIFIED]** | Assumed to hold only at runtime; **not** proven in this phase. |

---

## 1. What was implemented

A dedicated, bounded **General Mobs conditioning layer** under `com.utdmod.mob`, wired to the existing field-actuator execution path. Vanilla AI remains authoritative: the layer only applies bounded attribute modifiers (with explicit removal on recovery), an edge-triggered navigation preference that never overrides an in-progress path, and breeding gating.

| Component | File | Role | Evidence |
|---|---|---|---|
| Hysteresis primitive | [ConditioningBand.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/ConditioningBand.java) | enter/exit band, NaN-retaining | [SRC] [TEST] |
| Species table | [SpeciesConditioning.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/SpeciesConditioning.java) | approved-species resolver + attribute target | [SRC] [TEST] |
| Conditioning engine | [MobConditioningEngine.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningEngine.java) | pure, deterministic, bounded mask + magnitudes | [SRC] [TEST] |
| Feature switch | [MobConditioningConfig.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningConfig.java) | independent `mob_conditioning_enabled` | [SRC] [TEST] |
| Instrumentation | [MobConditioningMetrics.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningMetrics.java) | observational counters + snapshot | [SRC] [TEST] |
| Runtime driver | [MobConditioningService.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningService.java) | per-chunk conditioning + lifecycle latch | [SRC] [TEST] (gating/latch) / [RUNTIME-UNVERIFIED] (world application) |
| Actuator adapter | [MobBehaviorActuator.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/MobBehaviorActuator.java) | thin adapter keeping the `"mob_behavior"` key | [SRC] |

The previous `MobBehaviorActuator` body — bare thresholds, per-pass `setTarget(null)` / `setTarget(nearest)`, unconditional navigation rewrites, and never-removed stress modifiers — was **replaced** (see `ARCHITECTURE_CHANGE_REPORT.md`).

---

## 2. Species supported

Approved set (audit Section E): **Cow, Sheep, Pig, Zombie, Skeleton, Villager** — exactly six, pinned by test. [SRC] [TEST]

| Species | Group | Attribute target | Conditioning applied by the General Mobs layer |
|---|---|---|---|
| Cow / Sheep / Pig | PASSIVE | n/a (movement via navigation) | ✅ movement + breeding gating |
| Zombie | HOSTILE | `GENERIC_MOVEMENT_SPEED` | ✅ stress speed/follow + modal + conflict nav |
| Skeleton | HOSTILE | `GENERIC_ATTACK_SPEED` | ✅ stress attack/follow + modal + conflict nav |
| Villager | VILLAGER | `NONE` | Delegated to the existing registered `VillageActuator` (not re-applied here) |

**Villager delegation [INFER]:** the architecture audit states villagers are already conditioned by the dedicated, registered, runtime-reachable `VillageActuator`. Re-conditioning villagers in the General Mobs layer would duplicate that path and risk conflicting writes; the layer therefore **resolves** villagers (for parity and testing), records them as an approved species, and **skips application** for the VILLAGER group. This is a deliberate anti-duplication decision, not an unimplemented feature. If villager conditioning is ever moved into the General Mobs layer, that is a new audit decision.

Species are resolved by **exact `EntityType`**, never by superclass, so variants (drowned/husk/stray/zombie-villager) are **not** silently captured. [SRC]

---

## 3. Interpretation APIs actually used

All conditioning inputs are the **already-computed** interpreted bundle on `ChunkInterpretation` — the engine re-derives no substrate mathematics and reads no raw `SubstrateState`. [SRC]

| API | Use |
|---|---|
| `ChunkInterpretation.semantics` (`SubstrateSemantics`) | all engagement channels + magnitude inputs |
| `ChunkInterpretation.primaryIntent.type` (`IntentType`) | intent overrides (`ENGAGE_COMBAT`, `EXPLORE`, `WANDER`, `INITIATE_TRADE`, `COLLAPSE`) |
| `ChunkInterpretation.modalSemantics` (`ModalSemantics.combativeIntensity`) | hostile modal band + scale |
| `ChunkInterpretation.chunkPos` | chunk AABB + loaded check |
| `InterpretationService` (indirect) | the interpretation is produced upstream and cached; the layer consumes the cache, it does not call `get` per entity |
| `SpatialBehaviorHelper.corridorTarget` / `fleeFromCorridor` | bounded navigation target derived from local + neighbour semantics |
| `ActuatorOutcome` | actuator return contract |

**Not used:** raw `SubstrateState`, `UTDEnvironmentApi.snapshot`, direct field maths. [SRC]

---

## 4. Channel → band summary

### Passive (cow/sheep/pig)
`ecologicalStress` → flee band; `migrationPressure` → migrate; `explorationTendency` → explore; `corridorStrength` → wander; `prosperityPotential` **AND** `environmentalStability` → breeding. Priority ladder flee > migrate > explore > wander ensures **at most one** movement intent. [SRC] [TEST]

### Hostile (zombie/skeleton)
`ecologicalStress` **OR** `territorialPressure` → stress modifiers; `conflictTendency` → conflict navigation; `modal.combativeIntensity` → modal boost. [SRC] [TEST]

Full thresholds, caps and modifier identities: `MOB_CONDITIONING_PROFILE_SPEC.md`.

---

## 5. Registrations and execution paths (active)

| Path | State | Evidence |
|---|---|---|
| `FieldActuatorRegistry.initialize()` → `register(new MobBehaviorActuator())` (key `mob_behavior`) | active | [SRC] |
| `actuateAll` per-chunk every 5 t → `MobBehaviorActuator.actuate` → `MobConditioningService.conditionChunk` | active | [SRC] |
| `MobConditioningConfig.load(props)` in `UTDMod.loadConfig()` | active | [SRC] |
| `MobConditioningService.registerLifecycle()` (ENTITY_UNLOAD latch cleanup + SERVER_STOPPING reset) | **added this phase** (was missing) | [SRC] |

Detail and the "class exists vs registered vs called vs executes" distinction: `REGISTRATION_AND_EXECUTION_AUDIT.md`.

---

## 6. Configuration

New, independent switch `mob_conditioning_enabled` (default `false`) in [utd-mod-config.properties](file:///home/lenovo/Git/new_world/src/main/resources/utd-mod-config.properties). Deliberately **separate from the pinned `UTDConfig`** and independent of every other experimental system (modal, telemetry). Enabling General Mobs never enables an unrelated feature. [SRC] [TEST]

---

## 7. Automated verification summary

| Command | Exit | Result |
|---|---|---|
| `./gradlew clean test build` | **0** | BUILD SUCCESSFUL |
| full `./gradlew test` | **0** | 127 suite files, **976 tests, 0 failures, 0 errors, 0 skipped** |
| `com.utdmod.mob.*` subset | **0** | 6 suite files, **55 tests, 0 failures** |

Exact commands, per-class counts and the honest limits of what the tests prove: `AUTOMATED_TEST_REPORT.md`.

---

## 8. Acceptance-gate verdicts (full rationale in each report)

| Gate | Verdict | Weakest evidence |
|---|---|---|
| A — Architectural integrity | **PASS** | condition only via interpreted bundle; no raw-variable shortcuts; vanilla authoritative |
| B — Functional implementation | **PASS** (with one scoped delegation) | villager conditioning delegated to existing actuator |
| C — Runtime reachability | **PASS** | registration + call paths active and verified in source; lifecycle registration repaired |
| D — Automated verification | **PASS** | 976/0; behavioural (world-touching) paths NOT EXERCISED by tests |
| E — Performance safeguards | **PARTIAL → FAIL for the "no redundant work" sub-claim at runtime** | bounded by design + [TEST] for scheduling policy; runtime cost UNMEASURED |
| F — Implementation audit | **PASS** | all changed files accounted for; manifest verifies; pinned files untouched |

**Overall verdict: INCONCLUSIVE** — the weakest *critical* gate is **E**, because the requirement explicitly forbids claiming performance is acceptable merely because scheduling/caching exist, and the phase explicitly prohibits the live MSPT/entity-count measurement that would discharge it. See `PERFORMANCE_REPORT.md` and the final section of `KNOWN_LIMITATIONS.md`.

> Per the task: *"The final verdict must reflect the weakest critical acceptance gate. A successful build alone is not implementation acceptance."* The build and tests pass, but runtime behaviour (Gate E, and the world-touching parts of D) cannot be closed without the live phase that is explicitly out of scope here.

---

## 9. Files created / modified / deleted

**Created (12):** the 6 main `com.utdmod.mob` classes and the 6 `com.utdmod.mob` test classes listed in §1.
**Modified (3):** `UTDMod.java`, `field/MobBehaviorActuator.java`, `resources/utd-mod-config.properties`.
**Deleted:** none.
**Untouched by design:** `config/UTDConfig.java`, `interpretation/SubstrateSemantics.java`, `core/TensionServerTick.java` (pinned; SHA-256 re-verified against `source_hashes.txt` — see `ARCHITECTURE_CHANGE_REPORT.md` §5).

Diffstat (tracked files): **3 files changed, 63 insertions(+), 173 deletions(-)**.
