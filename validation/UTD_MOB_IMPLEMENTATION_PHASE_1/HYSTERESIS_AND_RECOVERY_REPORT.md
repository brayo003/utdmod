# Hysteresis and Recovery Report

Evidence classes: **[SRC]** · **[TEST]** · **[INFER]** · **[RUNTIME-UNVERIFIED]**.

Source: [ConditioningBand.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/ConditioningBand.java), [MobConditioningEngine.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningEngine.java), [MobConditioningService.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningService.java).

---

## 1. The hysteresis primitive

`ConditioningBand(enter, exit)` is a record enforcing `exit <= enter`; NaN thresholds are rejected at construction. Resolution:

```
engaged(value, currentlyEngaged):
  NaN(value)            -> currentlyEngaged         (missing data ≠ state change)
  currentlyEngaged      -> value >= exit
  else                  -> value >= enter
```

The single band is `O(1)`, allocation-free and world-free. **[SRC]** [TEST]

**Purpose of each threshold class:**
- **enter** — the value at which an inactive effect activates (must be crossed upward).
- **exit** — the (lower) value at which an active effect deactivates; because it is lower, a value hovering on the activation boundary cannot flip the effect every evaluation.
- **margin = enter − exit** — the width of the dead-band; a documented residual against churn.

---

## 2. Activation & deactivation semantics

| Behaviour | Rule | Test |
|---|---|---|
| Activate | `value >= enter` while inactive | ✅ `activatesAtEnterThreshold_whenInactive` |
| Deactivate | `value < exit` while active (exit is inclusive) | ✅ `deactivatesBelowExit_whenActive` |
| Retain | between exit and enter → unchanged either direction | ✅ `hysteresis_retainsStateBetweenThresholds` |
| Equal thresholds allowed | flat band (no hysteresis) is legal | ✅ `equalThresholds_areAllowed` |
| NaN | retains current state | ✅ `nanValue_retainsEngagedState` / `…DisengagedState` |
| Invalid construction | `exit>enter` or NaN rejected | ✅ `exitAboveEnter_isRejected`, `nanEnter/Exit_isRejected` |

**[SRC]** [TEST]

---

## 3. Oscillation suppression

A sequence that repeatedly straddles the enter threshold but never drops below exit must stay engaged once engaged:

`{0.50, 0.49, 0.51, 0.48, 0.50, 0.47, 0.52}` with `(enter,exit)=(0.50,0.40)` → remains engaged. **[TEST]** (`oscillation_aroundEnterThreshold_doesNotChatter`)

Full-range case: engage at 0.60 → disengage only below 0.40 → a mid value (0.45) does **not** re-engage. **[TEST]** (`oscillation_acrossFullRange_disengagesOnlyBelowExit`)

**Separate activation/deactivation thresholds** are used for every band (`MOB_CONDITIONING_PROFILE_SPEC.md` §3), so no band uses a single bare threshold. **[SRC]**

---

## 4. Stable state retention & modifier idempotence

- The **latch** (`entityUuid → 7-bit mask`) is the only per-entity state; the engine returns the new mask and the service applies the *difference*. **[SRC]**
- **Modifier application is idempotent** (`setModifier`): if a modifier with the same stable UUID exists and its magnitude is within `1e-6`, **nothing is written** (returns 0). Only a genuine magnitude change removes-and-readds. Repeated identical passes produce **zero** modifier applications. **[SRC]**
- **Stable identities:** five fixed UUIDs (spec §5); re-application can never duplicate a modifier because the UUID is the key. **[SRC]**

> **Repeated modifier application is avoided** because the update is driven by the *effective state* (band engagement + clamped magnitude), not by the tick. When the state is unchanged, `setModifier` returns 0 and the metrics for applications/removals do not move. **[SRC]**

---

## 5. Recovery (explicit restoration of baseline)

Recovery is **explicit**, not implicit: when a band disengages, the corresponding modifier is removed.

| Recovery path | Mechanism |
|---|---|
| Stress band disengages | `stress*Add(...0.0)` → `setModifier` sees `value<=0` and `existing!=null` → `removeModifier` (returns −1) |
| Modal band disengages | modal magnitude forced to 0 → modifier removed |
| Missing interpretation | mask retained (no spurious change), so recovery does not fire on absent data — only on a measured drop below exit |
| All bands clear | new mask == 0 → latch entry removed; entity carries no UTD modifiers |

**[SRC]** — the `removeModifier` branch is the recovery path the audit flagged as missing in the old implementation (`setModifier` returns −1 exactly when a modifier is removed).

**No stale conditioning:** because modifiers are `addTemporaryModifier`, they are dropped by vanilla on entity death/unload/world reload regardless; and the latch is removed on those events (§6). On a reload the next pass re-derives the correct state idempotently. **[SRC]** / **[RUNTIME-UNVERIFIED]** (the actual removal-after-reload behaviour is a runtime observation).

---

## 6. Lifecycle transitions handled

| Transition | Handling | Evidence |
|---|---|---|
| **Unload** | `ServerEntityEvents.ENTITY_UNLOAD` → `LATCH.remove(uuid)` | [SRC] (registered this phase) |
| **Server stop** | `ServerLifecycleEvents.SERVER_STOPPING` → `clear()` | [SRC] [TEST] (`clearEmptiesTheLatch`) |
| **Death / reload** | temporary modifiers vanish with the entity; latch gone on unload/stop; re-derived next pass | [SRC] / [RUNTIME-UNVERIFIED] |
| **Chunk transition** | conditioning is per-chunk: a mob in a newly-loaded chunk is evaluated fresh; a mob leaving has its latch entry removed on unload | [SRC] |
| **Duplicate prevention** | fixed UUIDs + latch removal on unload/zero-mask | [SRC] |

> **Wiring repair:** the ENTITY_UNLOAD/SERVER_STOPPING registration was found imported-but-**uncalled** during this phase's verification and was subsequently wired in `UTDMod.onInitialize()` (§ `REGISTRATION_AND_EXECUTION_AUDIT.md`). Before the repair the latch could retain entries for unloaded entities; after it, entries are removed at the unload edge. **[SRC]**

---

## 7. Threshold catalogue (with purpose)

| Band | enter/exit | Why this pair |
|---|---|---|
| PASSIVE_FLEE | 0.65 / 0.55 | flee only under sustained stress; 0.10 dead-band stops flee/normal flicker |
| PASSIVE_MIGRATE | 0.55 / 0.45 | migration is a strong response; needs clear pressure |
| PASSIVE_EXPLORE | 0.45 / 0.35 | exploratory drift at moderate tendency |
| PASSIVE_BREED_* | 0.55/0.45 & 0.45/0.35 | breeding needs **both** prosperity and stability; two bands, each hysteretic |
| PASSIVE_WANDER | 0.02 / 0.01 | ambient corridor wander at near-zero strength |
| HOSTILE_STRESS | 0.50 / 0.40 | OR with territory; modifier only under genuine pressure |
| HOSTILE_TERRITORY | 0.30 / 0.20 | lower bar for territorial follow-range |
| HOSTILE_CONFLICT | 0.55 / 0.45 | conflict navigation reserved for real conflict |
| HOSTILE_MODAL | 0.40 / 0.30 | matches the modal curve floor `MODAL_SCALE_FLOOR=0.40` |

All bands have a non-zero margin except where deliberately flat. **[SRC]**

---

## 8. What is *not* asserted

- **[RUNTIME-UNVERIFIED]** that no oscillation occurs under a real, noisy substrate signal. The math is proven churn-free for the *interpreted* channel; the interpreted channel's own noise is a separate, unmeasured concern.
- **[RUNTIME-UNVERIFIED]** the exact ordering of unload vs. the final conditioning pass in every session lifecycle (dual-world-in-one-JVM pattern noted in `UTDMod`). The design (per-chunk re-derivation) is robust to ordering, but this was not observed live.
