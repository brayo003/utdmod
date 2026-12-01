# Vanilla AI Compatibility Report

Evidence classes: **[SRC]** · **[TEST]** · **[INFER]** · **[RUNTIME-UNVERIFIED]**.

Guiding rule (task Section 6): *vanilla AI remains authoritative; conditioning is a bounded influence, not a replacement AI system.*

---

## 1. What the layer is forbidden to do — and does not do

| Prohibited | Status in the new implementation | Evidence |
|---|---|---|
| Attach/register inactive goals | No goal is attached; the layer never calls `goalSelector`. Goal classes in `com.utdmod.ai` remain dead code, untouched. | [SRC] |
| Enable modal-path behaviour by default | No goal path at all; the "modal" here is a bounded attribute modifier gated by config `false` by default. | [SRC] |
| Repeatedly overwrite navigation destinations | Navigation is written **only** when vanilla navigation is idle **or** on the single engagement edge (`shouldWriteNavigation`). | [SRC] [TEST] |
| Inject arbitrary targets | `setTarget(...)` is **never** called. The old `setTarget(nearest)` injection was removed. | [SRC] |
| Interfere with combat/navigation/panic/breeding/follow priorities | Combat & panic goals untouched; breeding is *gated* (set breeding age / lovePlayer) not re-implemented; follow range only scaled by a bounded modifier. | [SRC] |
| Goal-selector churn | No goals added or removed at runtime. | [SRC] |
| Persistent behavioural lockups | Only bounded magnitude modifiers + edge-triggered nav; nothing that traps a mob in a non-vanilla state. | [SRC] / [RUNTIME-UNVERIFIED] |

---

## 2. The navigation-write policy (the principal churn fix)

The audit identified per-pass navigation writes as the dominant churn/performance risk. The new policy is a pure function:

```
shouldWriteNavigation(newlyEngaged, engaged, navigationIdle) = engaged && (newlyEngaged || navigationIdle)
```

- A steady engaged state with a non-idle navigation → **no write** (never fights an in-progress path).
- The engagement edge → one write (to establish the intent).
- Idle navigation while engaged → a write (to keep the intent moving).

Tests: `navWrite_onlyWhenIdleOrOnEngagementEdge`, `navWrite_doesNotRepeatWhileStateIsStableAndMoving` (50 iterations of a steady moving state → **0** additional writes). **[TEST]**

> **Repair context:** the previous implementation issued a write on every eligible pass. That is the single most important behavioural change in this phase. **[SRC]**

---

## 3. Targeting

No targeting is performed by the layer. Removed from the old code:
- `setTarget(null)` (clear) — restored vanilla targeting authority.
- `setTarget(nearestPlayer)` when within 24 blocks — removed; the layer no longer injects targets regardless of the vanilla targeting goal.

Vanilla `ActiveTargetGoal`/`RevengeGoal` etc. decide targets. **[SRC]**

---

## 4. Breeding

- Gating only: `setBreedingAge(0)` when mature, `lovePlayer(null)` when already in love.
- No breeding goal is replaced; the mob still needs the vanilla love/food conditions to breed — the layer only removes the cooldown / signals love, matching the direction the audit recorded.
- Bounded to `AnimalEntity` (cow/sheep/pig). **[SRC]**

---

## 5. Attribute modifications

- Exactly 5 stable-UUID `ADDITION` modifiers (spec §5); additive on top of vanilla base values, never replacing them.
- Idempotent: identical magnitude within `1e-6` → no write.
- Reversible: removed on disengagement (see `HYSTERESIS_AND_RECOVERY_REPORT.md` §5). **[SRC]**

---

## 6. Disabled = vanilla (the strongest compatibility guarantee)

When `mob_conditioning_enabled=false` (the conservative default), `conditionChunk` returns `NO_CHANGE` **before any world access**. No query, no navigation write, no modifier, no allocation of a chunk box. Vanilla behaviour is therefore byte-for-byte preserved. **[SRC]** [TEST] (`disabled_returnsNoChangeWithoutTouchingTheWorld`, `disabled_performsNoInstrumentedWork`)

---

## 7. What is *not* asserted here

- **[RUNTIME-UNVERIFIED]** that no residual goal conflict exists in practice. The layer demonstrably issues no goal operations and a bounded number of nav writes, but whether vanilla goals *react* well to those nav writes can only be observed live.
- **[RUNTIME-UNVERIFIED]** that the edge-triggered nav writes produce sensible mob trajectories; the policy is proven churn-free, not behaviourally optimal.
- **[INFER]** that leaving `TensionMobHooks` disabled avoids the double-write path the audit described (same UUIDs). Since it remains disabled and this layer writes idempotently by UUID, either state is safe, but this is reasoning, not measurement.
