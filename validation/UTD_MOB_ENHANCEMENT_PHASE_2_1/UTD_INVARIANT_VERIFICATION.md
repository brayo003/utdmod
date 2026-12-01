# UTD Invariant Verification — Phase 2.1

Verification of the six critical UTD invariants **against the current source tree** (`/home/lenovo/Git/new_world/src/main/java/com/utdmod/`). This is a read-only source review; no file was modified. Each claim cites file + line + method.

---

## Invariant A — Vanilla AI authority

**Statement:** UTD must not unintentionally replace vanilla goals, targeting, navigation, or combat behaviour.

| Check | Finding | Evidence |
|---|---|---|
| UTD mixin surface | **Only one mixin**, `SpawnHelperMixin` — and it is a *spawn* hook, not AI | `/home/lenovo/Git/new_world/src/main/resources/utdmod.mixins.json` (mixins = `["SpawnHelperMixin"]`); `.../mixin/SpawnHelperMixin.java` (injects `SpawnHelper.spawnEntitiesInChunk` HEAD/TAIL) |
| UTD custom AI goals active? | **No.** `TensionMobHooks.register()` is commented out | `.../UTDMod.java:63` (`// TensionMobHooks.register();`) |
| `com.utdmod.ai` goals active? | **No.** `TensionHostileEscalationGoal` / `TensionEndermanBehaviorGoal` appear only in their own files and one javadoc; never registered | grep for `TensionHostileEscalationGoal|TensionEndermanBehaviorGoal` → only self-references + `SpeciesConditioning.java:23` javadoc |
| Conditioning writes targets? | **No.** No `setTarget(...)` anywhere in the conditioning layer | `.../mob/MobConditioningService.java` (full read: only attribute modifiers + navigation + breeding age) |
| Conditioning javadoc contract | "never replaces, injects, or clears a vanilla target" | `MobConditioningService.java:31-34` |

**Verdict: PASS.** Vanilla AI remains authoritative. (Corroborates Phase 1/1.1/2.0.)

---

## Invariant B — Villager ownership

**Statement:** `VillageActuator` remains the sole owner of UTD villager conditioning; `MobConditioningService` must continue to skip `VILLAGER`.

| Check | Finding | Evidence |
|---|---|---|
| General-Mobs layer skips villagers | **Yes** — skips any species whose group is `VILLAGER` | `.../mob/MobConditioningService.java:120-121` (`if (species == null \|\| species.group() == SpeciesConditioning.Group.VILLAGER) continue;`) |
| VILLAGER descriptor not re-applied | "intentionally not re-applied by the General Mobs layer" | `.../mob/SpeciesConditioning.java:32-34` |
| Dedicated villager owner exists | `VillageActuator` (`getId() = "village"`) | `.../field/VillageActuator.java:25,114-117` |
| Villager owner registered | Yes | `.../field/FieldActuatorRegistry.java:64` |

**Verdict: PASS.**

> **Observation (design note, not a divergence):** `VillageActuator` is executed **unconditionally** by `FieldActuatorRegistry.actuateAll` — it is **not** gated by `mob_conditioning_enabled`. Only `MobBehaviorActuator` (the General-Mobs path) is gated. This means villagers receive UTD conditioning even when General Mobs conditioning is off. This is consistent with "VillageActuator is the sole owner" and is important for test interpretation: **Profile L0 must account for unconditioned-by-switch villager behaviour.** Evidence: `FieldActuatorRegistry.java:33-58` (no `mob_conditioning_enabled` check) vs `MobConditioningService.java:91-93`.

---

## Invariant C — Navigation write discipline

**Statement:** UTD navigation writes remain edge-triggered or restricted to idle navigation.

| Check | Finding | Evidence |
|---|---|---|
| Policy function | `engaged && (newlyEngaged \|\| navigationIdle)` | `.../mob/MobConditioningEngine.java:95-97` |
| Passive path applies policy | Yes | `MobConditioningService.java:192-198` |
| Hostile path applies policy | Yes | `MobConditioningService.java:265-274` |
| Counters exist | `addNavigationWrites` | `.../mob/MobConditioningMetrics.java:59-61` |

**Verdict: PASS.** Navigation is never rewritten while a vanilla path is active; writes occur only on the engagement edge or while idle.

---

## Invariant D — Passive ecological behaviour

**Statement:** MAT must not silently suppress UTD-driven passive animal fleeing or other ecological responses.

| Check | Finding | Evidence |
|---|---|---|
| UTD drives passive flee | `BAND_AVOID` → `SpatialBehaviorHelper.fleeFromCorridor(pos, interp, 16.0)`, speed `1.15` | `MobConditioningService.java:170-174` |
| UTD passive ladder | flee > migrate > explore > wander (one active intent) | `MobConditioningService.java:170-190`; `MobConditioningEngine.java:126-162` |
| MAT overlap | MAT `sneak_to_approach_animals` modifies the vanilla `FleeEntityGoal` gate; MAT **cannot** directly cancel UTD's `startMovingTo` writes, but it changes the vanilla flee behaviour that coexists | `MAT_CONFIGURATION_CATALOGUE.md` §2.2; `FleeEntityGoalMixin` |

**Verdict: PASS (UTD side).** UTD's passive flee is intact in source. The **risk** is external: MAT's flee-gate change could alter observable passive response and confound attribution — see `RESTRICTED_TEST_PROFILE_PROPOSAL.md` (L1 disables it).

---

## Invariant E — Conditioning lifecycle

**Statement:** UTD attribute modifiers remain bounded, idempotent, and removable when conditioning disengages or entities unload.

| Check | Finding | Evidence |
|---|---|---|
| Modifier removal on disengage | `value <= 0.0` → `removeModifier(id)` | `MobConditioningService.java:316-319` |
| Idempotency | re-add skipped when `|existing − value| < 1e-6` | `MobConditioningService.java:323` (`MODIFIER_EPSILON = 1e-6`) |
| Bounded magnitudes | all clamped (e.g. `MAX_STRESS_SPEED_ADD=0.15`) | `MobConditioningEngine.java:67-75, 237-264` |
| Stable modifier UUIDs | fixed UUIDs | `MobConditioningService.java:46-50` |
| Unload cleanup | latch removed on `ENTITY_UNLOAD` | `MobConditioningService.java:64-69` |
| Server-stop cleanup | `clear()` on `SERVER_STOPPING` | `MobConditioningService.java:70-72` |
| Re-derived idempotently | "re-derived (idempotently) on the next pass" | `MobConditioningService.java:40-41` |

**Verdict: PASS.**

> Note: modifiers are applied via `addTemporaryModifier(...)` (`MobConditioningService.java:329-330`) **and** explicitly removed on recovery by `setModifier`, so the bounded modifier set does not accumulate.

---

## Invariant F — Opt-in behaviour

**Statement:** `mob_conditioning_enabled=false` remains the default unless the user explicitly authorizes a test configuration.

| Check | Finding | Evidence |
|---|---|---|
| Default value | `enabled = false` | `.../mob/MobConditioningConfig.java:22` |
| Property default | `getProperty(KEY_ENABLED, "false")` | `MobConditioningConfig.java:30` |
| Zero-work when disabled | `conditionChunk` returns `NO_CHANGE` immediately | `MobConditioningService.java:91-93` |
| Adapter preserves contract | delegate only | `.../field/MobBehaviorActuator.java:32-38` |
| Instance override | **absent** → default `false` applies | `RUNTIME_ARTIFACT_IDENTITY.md` §6 |

**Verdict: PASS.** Effective runtime value is `false`; a test configuration is **not** present and was **not** created.

---

## Summary

| Invariant | Verdict | Divergence from Phase 1/1.1/2.0? |
|---|---|---|
| A — Vanilla AI authority | **PASS** | None |
| B — Villager ownership | **PASS** | None (note: `VillageActuator` runs unconditionally — consistent with prior audits) |
| C — Navigation write discipline | **PASS** | None |
| D — Passive ecological behaviour | **PASS** (UTD side) | None; MAT-side risk documented |
| E — Conditioning lifecycle | **PASS** | None |
| F — Opt-in | **PASS** | None |

**No divergence** from the historical Phase 1/1.1/2.0 audit findings was found in the current source.

---

## Build-vs-runtime identity notes (for traceability)

| Item | Build declaration | Runtime (instance) | Note |
|---|---|---|---|
| Fabric Loader | `loader_version=0.15.10` (`gradle.properties:13`) | **0.18.1** | Distinct concepts; runtime is authoritative for testing |
| UTD mod version | `mod_version=1.3.1-phase9.1` (`gradle.properties:20`) | **1.4.0-road-ecology** (installed JAR) | Installed artifact is authoritative |
| Fabric API | `fabric_version=0.92.1+1.20.4` (`gradle.properties:15`) | **0.97.3+1.20.4** (installed JAR) | Instance uses a newer Fabric API than the Gradle declaration |
