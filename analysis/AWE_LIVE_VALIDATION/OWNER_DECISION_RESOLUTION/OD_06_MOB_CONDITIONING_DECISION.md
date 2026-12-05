# OD-06 — Mob Conditioning Default

**Date**: 2026-12-05  
**Status**: `OWNER_APPROVED` — Option 3 adopted 2026-12-05  
**Production code changed**: NO  
**Minecraft launched**: NO

---

## 1. Source trace — actual default

**File**: `src/main/java/com/utdmod/mob/MobConditioningConfig.java`

```java
public static volatile boolean enabled = false;
```

Default property fallback:
```java
enabled = Boolean.parseBoolean(props.getProperty(KEY_ENABLED, "false"));
```

Property key: `mob_conditioning_enabled` (documented constant `KEY_ENABLED`).

The default is **hardcoded `false`**. Loading from a properties file without the key also yields
`false`. The class javadoc states: "Default is `false` (conservative): with the switch off,
the actuator performs no work and vanilla mob behaviour is preserved exactly."

**Test assertion** (`MobConditioningConfigTest.defaultIsDisabled()`):
```java
assertFalse(MobConditioningConfig.enabled,
    "the conditioning layer must default off so vanilla behaviour is the out-of-the-box state");
```
This test passes in the current 1,659-test suite (0 failures).

---

## 2. What "disabled" means

**File**: `src/main/java/com/utdmod/mob/MobConditioningService.java`, `conditionChunk()`:

```java
if (!MobConditioningConfig.enabled) {
    return ActuatorOutcome.NO_CHANGE; // disabled: vanilla behaviour, zero conditioning work
}
```

When disabled:
- **No conditioning calculations are performed** — the method returns immediately
- **No attribute modifiers are applied**
- **No navigation writes are made**
- **Zero allocation** (the early return precedes all entity iteration)
- Vanilla mob behaviour is preserved exactly

This is a complete bypass — not a soft reduction. Disabling is not equivalent to setting
conditioning parameters to zero; it skips the entire subsystem.

---

## 3. What "enabled" does — engine and service behaviour

**File**: `MobConditioningEngine.java`

The engine evaluates three entity groups:

| Group | Bands evaluated | Mechanical changes |
|---|---|---|
| PASSIVE (cow, sheep, pig) | AVOID, MIGRATE, EXPLORE, WANDER, BREED | Navigation destination writes (edge-triggered, idle-only); breeding cooldown lift |
| HOSTILE (zombie, skeleton) | AVOID (conflict), STRESS, MODAL | Attribute modifiers (MOVEMENT_SPEED, FOLLOW_RANGE, ATTACK_SPEED/SPEED) + navigation preference |
| VILLAGER | AVOID, MIGRATE, EXPLORE (trade), BREED | Navigation preference; breeding state |

Attribute modifiers applied by the hostile path:

| UUID | Name | Attribute | Condition |
|---|---|---|---|
| `6d2c3b1d-…-0001` | `utd_stress_speed` | `MOVEMENT_SPEED` | BAND_STRESS engaged (non-attack-speed species) |
| `6d2c3b1d-…-0002` | `utd_stress_follow` | `FOLLOW_RANGE` | BAND_STRESS engaged |
| `6d2c3b1d-…-0003` | `utd_modal_speed` | `MOVEMENT_SPEED` | BAND_MODAL engaged |
| `6d2c3b1d-…-0004` | `utd_modal_follow` | `FOLLOW_RANGE` | BAND_MODAL engaged |
| `6d2c3b1d-…-0005` | `utd_stress_attack` | `ATTACK_SPEED` | BAND_STRESS (attack-speed species) |

All modifiers use `ADDITION` operation. All are **temporary** (`addTemporaryModifier`).

---

## 4. Modifier lifecycle — no persistence, no accumulation

**File**: `MobConditioningService.java`, `setModifier()`:

```java
// When value <= 0.0 (band disengaged):
if (existing != null) {
    instance.removeModifier(id);
    return -1;
}
// When unchanged:
if (Math.abs(existing.getValue() - value) < MODIFIER_EPSILON) {
    return 0; // never rewrite an equal modifier
}
```

Key properties:
- Modifiers are removed explicitly when the band disengages (stress/modal drop below exit threshold)
- Modifiers are **not accumulated** — equal values are skipped, unequal values replace (remove + add)
- On entity unload, the LATCH entry is removed (`ServerEntityEvents.ENTITY_UNLOAD`)
- On server stop, `clear()` is called (`ServerLifecycleEvents.SERVER_STOPPING`)
- Entity attribute modifiers added with `addTemporaryModifier` are **not persisted to NBT** — they
  do not survive a server restart

**After restart**: on the first conditioning pass for a loaded entity with no prior latch entry,
`prev = 0` (no bands engaged). The engine re-evaluates from scratch. If conditioning conditions
are still met, modifiers are re-applied. No "ghost modifiers" can persist across restarts.

**Risk of duplicate modifiers**: the stable UUIDs prevent this. The `setModifier` method removes
the existing modifier before adding a new value. The same UUID can only have one instance per
attribute.

---

## 5. Determinism under equivalent inputs

`MobConditioningEngine.evaluate()` is a **pure, allocation-free total function**: given the same
`SubstrateSemantics`, `IntentType`, `ModalSemantics`, `SpeciesConditioning`, and previous bitmask,
it always returns the same new bitmask. There is no internal state.

The hysteresis (ConditioningBand) is maintained in the LATCH (the previous bitmask), which is
deterministic given a fixed history of substrate states.

---

## 6. Unexercised / insufficiently validated bands

**File**: `MobConditioningEngineTest.java` (23 tests), `MobConditioningServiceTest.java` (7 tests),
`ConditioningBandTest.java` (12 tests)

Headlessly validated:
- All band entry/exit thresholds for PASSIVE, HOSTILE, VILLAGER
- Modal scale computation (MODAL_SCALE_FLOOR, MODAL_SCALE_SPAN)
- Navigation write policy (shouldWriteNavigation)
- Attribute magnitude computation (stressSpeedAdd, stressFollowAdd, stressAttackAdd, modalSpeedAdd)
- Breeding cooldown policy (shouldLiftBreedingCooldown)
- Modifier lifecycle (apply, skip-if-equal, remove)
- Latch size tracking

**Not headlessly validated** (live-only):
- Actual navigation goal execution (Vanilla AI response to `startMovingTo`)
- In-game attribute modifier visibility (`/data get entity`)
- Breeding event triggered after cooldown lift
- Mob AI response to FOLLOW_RANGE changes
- Performance under realistic entity density

---

## 7. Campaign requirements for OD-06

From `demo/slim/live_campaign` §S5-E:
- Step 1–4: test with `mob_conditioning_enabled=false` (verify no UTD modifiers present)
- Steps 5–13: enable `mob_conditioning_enabled=true`, verify modifier application and removal
- Campaign §S1 line 619: "mob_conditioning_enabled (default false — do NOT change until Section 8)"

The campaign explicitly requires testing the default-disabled state first (steps 1–4), then the
enabled state (steps 5–13). These are sequential in a single session — the owner does not need to
run two separate server instances.

---

## 8. Policy options

### Option 1 — Keep disabled by default (current)

**Technical consequences**: vanilla mob behaviour is the out-of-the-box state; zero performance
cost when disabled; conditioning system is opt-in.

**Gameplay consequences**: players and server operators who want substrate-driven mob behaviour
must explicitly enable it. The feature is invisible by default.

**Evidence supports**: the system is designed and documented as opt-in; the class javadoc, the
default constant, and the test assertion all state disabled is the conservative default.

**What remains unverified**: live modifier application and removal, navigation behaviour, entity
density performance.

**Live evidence required**: S5-E (attribute mapping), S5-F (causal chain), to confirm the
implementation behaves correctly when enabled.

---

### Option 2 — Enable by default

**Technical consequences**: every server running UTD would apply mob conditioning on first tick.
Any mod compatibility issues with attribute modifier UUIDs or navigation goal interference would
affect all users, not just those who opted in.

**Gameplay consequences**: vanilla mob behaviour is permanently altered without player choice.
Breeding, speed, and follow range changes are always active in conditioned chunks.

**Evidence supports**: the engine logic is correct headlessly; the modifier lifecycle prevents
accumulation and duplication.

**What remains unverified**: live entity density performance; navigation interference with other
mods; whether the magnitude constants (MAX_STRESS_SPEED_ADD=0.15, MODAL_SPEED_ADD=0.12) are
balanced for live gameplay.

**Live evidence required**: S5-E and S5-F must pass with enabled=true before this option can be
considered validated.

**Risk**: cannot be undone without either deploying a configuration change or a new mod version.
Any bugs under enabled=true affect all users by default.

---

### Option 3 — Disabled by default, treat as opt-in experimental (recommended)

Identical to Option 1 technically, but with a documented path to changing the default:

- Keep `enabled = false` as the production default
- Complete S5-E and S5-F in the live campaign with `enabled=true`
- If those experiments confirm correct attribute mapping, modifier lifecycle, and acceptable
  performance, the owner may then approve enabling by default in a subsequent release
- Document the feature as opt-in experimental in the release notes

**Technical consequences**: none — this is the current state.

**Gameplay consequences**: none for the current campaign.

**Evidence supports**: follows the documented design intent ("conservative default"); satisfies
the campaign's requirement to test disabled first.

**What remains unverified**: same live-only items as Option 1.

---

## 9. Recommendation

**Recommended**: **Option 3 — Disabled by default; treat as opt-in experimental.**

**Rationale**:
- The design intent documented in `MobConditioningConfig.java` is explicitly conservative
  ("vanilla behaviour is preserved exactly" when disabled).
- S5-E and S5-F have not been executed in live Minecraft. No evidence exists that live attribute
  application, modifier removal, or navigation writes behave correctly under real Vanilla AI.
- Enabling by default before those experiments pass would skip the validation step entirely.
- The campaign's S5-E procedure already requires testing disabled first; this recommendation is
  consistent with that procedure.
- If S5-E and S5-F pass, enabling by default becomes a low-risk decision on a solid evidence base.

**OD-06 does not require a code change.** The current default is already `false`. What it requires
is an explicit owner acknowledgment that the disabled default is intentional and will not be
changed until the live campaign evidence supports it.

---

## 10. Owner approval

| Field | Value |
|---|---|
| **Status** | `RECOMMENDATION_READY` |
| **Current default** | `false` (hardcoded in `MobConditioningConfig.java`; verified by `MobConditioningConfigTest.defaultIsDisabled()`) |
| **Recommended option** | Option 3 — retain disabled-by-default; treat enabled conditioning as opt-in experimental |
| **Alternative** | Option 2 — enable by default (requires S5-E and S5-F to pass first) |
| **Owner decision** | ☐ APPROVE Option 3 (keep disabled default) / ☐ APPROVE Option 2 (enable by default) / ☐ SPECIFY ALTERNATIVE |
| **Approval date** | _(to be filled by owner)_ |
| **Implementation authorization** | No code change required for Option 3. Option 2 requires separate authorization to change the production default. |
| **Blocks** | S5-E and S5-F must be run with `enabled=true` regardless of this decision; this decision only determines whether the default changes. |
| **Does NOT block** | S1–S4, S5-G, S5-H, S6 |

---
**RATIFICATION NOTE (2026-12-05)**: Owner approved Option 3. Default remains `false`. S5-E tests disabled state first, then enabled.
