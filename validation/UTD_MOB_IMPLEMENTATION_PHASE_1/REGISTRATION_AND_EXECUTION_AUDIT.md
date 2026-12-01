# Registration and Execution Audit

Evidence classes: **[SRC]** · **[TEST]** · **[INFER]** · **[RUNTIME-UNVERIFIED]**.

Task Section 7 requires keeping distinct: **class exists** ≠ **compiles** ≠ **registered** ≠ **called** ≠ **executes**. This report records each separately, with the source evidence for every required path.

---

## 1. Registration / call-path table

| # | Class / method | Exists | Compiles | Registered | Called | Executes |
|---|---|---|---|---|---|---|
| 1 | `MobBehaviorActuator` (`"mob_behavior"`) | ✅ | ✅ | ✅ `FieldActuatorRegistry.initialize()` | ✅ via `actuateAll` (5-t schedule) | **[RUNTIME-UNVERIFIED]** (needs a world) |
| 2 | `MobConditioningService.conditionChunk` | ✅ | ✅ | n/a | ✅ called by (1) | **[RUNTIME-UNVERIFIED]** |
| 3 | `MobConditioningEngine.evaluate` | ✅ | ✅ | n/a | ✅ called by (2) | ✅ pure (also [TEST]) |
| 4 | `MobConditioningConfig.load` | ✅ | ✅ | n/a | ✅ `UTDMod.loadConfig()` | ✅ [TEST] |
| 5 | `MobConditioningService.registerLifecycle` | ✅ | ✅ | ✅ `ServerEntityEvents.ENTITY_UNLOAD`, `ServerLifecycleEvents.SERVER_STOPPING` | ✅ `UTDMod.onInitialize()` | **[RUNTIME-UNVERIFIED]** |
| 6 | `MobConditioningMetrics.*` | ✅ | ✅ | n/a | ✅ called by (2) | ✅ [TEST] |
| 7 | `SpeciesConditioning.of` | ✅ | ✅ | n/a | ✅ called by (2) | **[RUNTIME-UNVERIFIED]** (reads `EntityType` registry) |

---

## 2. Source evidence (exact call sites)

**Actuator registered** — [FieldActuatorRegistry.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java) `initialize()`:
```
register(new MobBehaviorActuator());   // id "mob_behavior"
```
**[SRC]**

**Actuator driven** — `actuateAll` iterates `ACTUATORS.values()`, skips `"weather"`, and invokes `actuate(world, interpretation)` per loaded candidate chunk (every 5 t via `TensionServerTick.tickSubstrate`). **[SRC]**

**Adapter → service** — [MobBehaviorActuator.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/MobBehaviorActuator.java):
```java
if (world == null || interpretation == null || interpretation.semantics == null) return THRESHOLD_NOT_MET;
return MobConditioningService.conditionChunk(world, interpretation);
```
**[SRC]**

**Config loaded** — [UTDMod.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/UTDMod.java) `loadConfig()`:
```java
MobConditioningConfig.load(props);
```
**[SRC]**

**Lifecycle registered** — [UTDMod.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/UTDMod.java) `onInitialize()`, immediately after `FieldActuatorRegistry.initialize()`:
```java
FieldActuatorRegistry.initialize();
// Per-entity conditioning latch cleanup (ENTITY_UNLOAD) + server-stop reset. ...
MobConditioningService.registerLifecycle();
TensionServerTick.register();
```
**[SRC]**

---

## 3. Repair made this phase

A whole-repository grep for `registerLifecycle` initially returned **only the declaration**:
```
src/main/java/com/utdmod/mob/MobConditioningService.java:64:  public static void registerLifecycle() {
```
i.e. the method existed and compiled, but was **never called** — the exact trap named in Section 7. Consequence before the repair: the ENTITY_UNLOAD/SERVER_STOPPING latch cleanup would not run, risking stale latches across unload/reload.

**Action:** added the call in `UTDMod.onInitialize()` (§2). Re-verified: `registerLifecycle` is now invoked on the live init path. **[SRC]**

> This is reported transparently because Section 7 forbids counting a class as functional merely because it compiles. The General Mobs layer had one such gap, now closed.

---

## 4. Reachability of complete path (as verified in source)

```
UTDMod.onInitialize()
  → FieldActuatorRegistry.initialize()            (registers MobBehaviorActuator as "mob_behavior")
  → MobConditioningService.registerLifecycle()    (ENTITY_UNLOAD + SERVER_STOPPING)
TensionServerTick.tickSubstrate() (every 5 t)
  → FieldActuatorRegistry.actuateAll(world, interpretation)
      → MobBehaviorActuator.actuate(world, interpretation)       [skip "weather" only]
          → MobConditioningService.conditionChunk(world, interpretation)
              → gate: MobConditioningConfig.enabled
              → chunkAABB query → SpeciesConditioning.of(mob)
              → MobConditioningEngine.evaluate(...)
              → applyPassive / applyHostile → (nav write / attribute modifier)
              → MobConditioningMetrics.*
```

Every arrow is a real source call. **[SRC]**

---

## 5. Interpretation-API integration (verified)

`MobConditioningService.conditionChunk` consumes `interpretation.semantics`, `interpretation.primaryIntent.type`, `interpretation.modalSemantics`, `interpretation.chunkPos`. It does **not** call `InterpretationService.get` per entity and does **not** read `SubstrateState`. The `interpretationLookups` metric counts one lookup per chunk pass (the interpretation is passed in, i.e. it was resolved once upstream). **[SRC]**

---

## 6. Configuration → execution coupling

The switch is the **first** statement of `conditionChunk`; when false, no world object is dereferenced (proven by `disabled_returnsNoChangeWithoutTouchingTheWorld`, which passes `null, null`). Therefore config genuinely controls execution, not merely a display flag. **[SRC]** [TEST]

---

## 7. Not executed / not registered (and deliberately so)

| Item | Status | Note |
|---|---|---|
| `event/TensionMobHooks` | INACTIVE (registration still commented) | out of scope; shares UUIDs with this layer, writes idempotently by UUID if ever enabled |
| `ai/TensionHostileEscalationGoal`, `TensionEndermanBehaviorGoal`, `WraithAvoidancePenaltyGoal` | INACTIVE dead code | not touched (Section 6 forbids indiscriminate goal attachment) |
| `WeatherActuator` | registered but skipped in `actuateAll` | pre-existing; unchanged |

**[SRC]**

---

## 8. Gate C assessment

| Requirement | Verdict |
|---|---|
| Required classes registered | **PASS** — `"mob_behavior"` registered first in `initialize()` |
| Required call paths active | **PASS** — full path is real source; lifecycle call repaired |
| Configuration controls actual execution | **PASS** — switch is the first gate |
| No implementation counted functional merely because it compiles | **PASS** — the compile-only gap (`registerLifecycle`) was found and fixed |

**Gate C = PASS** (source-level). The *runtime execution* of the world-touching steps remains **[RUNTIME-UNVERIFIED]** and belongs to the live phase.
