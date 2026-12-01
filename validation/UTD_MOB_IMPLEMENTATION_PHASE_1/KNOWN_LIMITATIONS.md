# Known Limitations

Evidence classes: **[SRC]** · **[TEST]** · **[INFER]** · **[RUNTIME-UNVERIFIED]**.

This phase deliberately stops before live Minecraft validation. The following are explicit, unclosed limitations, so nothing here is over-claimed.

---

## 1. Runtime behaviour is unverified (by design)

Everything that requires a live `ServerWorld` is **[RUNTIME-UNVERIFIED]**:

- Attribute-modifier application/removal against a real `EntityAttributeInstance`.
- Navigation writes producing sensible movement; the value of the chosen speeds.
- The `ENTITY_UNLOAD` handler actually firing, and the latch shrinking in a real session.
- Breeding gating (`setBreedingAge`, `lovePlayer`) effects.
- No MSPT/TPS/tick-time, entity-count scaling, or `maxDurationNanos` under load.
- No confirmation that a mob actually changes observable behaviour.

The tasks that would close these (launching Minecraft, creating a world, running Baritone, live MSPT) are **explicitly prohibited this phase** (task Section 15).

---

## 2. Villager conditioning is delegated, not re-implemented

The General Mobs layer **recognises** villagers as an approved species but does **not** apply conditioning to them — it defers to the existing registered `VillageActuator` to avoid double-conditioning. **[INFER]**

**Open question for the owner:** if the intent was for the General Mobs layer to own villager conditioning, that is a new decision requiring the villager channels to be re-mapped into this layer and `VillageActuator` to be reconciled. As-is, "villager supported" means "conditioned via the existing dedicated actuator", not "conditioned by this layer".

---

## 3. Modal reachability depends on shipped config, contradicting the audit's default

The audit states the modal path is `INACTIVE` by default (`UTDConfig.modalEnabled = false`). The shipped `utd-mod-config.properties` sets `modal_enabled=true`, so at runtime the modal path **may** be active and `interpretation.modalSemantics` **may** be non-null. **[SRC]**

The engine is safe either way (null modal → modal band cannot engage). But whether the hostile modal band actually engages in a session is **[RUNTIME-UNVERIFIED]**. This config/audit mismatch should be confirmed before drawing conclusions about modal behaviour.

---

## 4. Interpreted-channel noise is not characterised

Hysteresis makes the layer churn-free with respect to the *interpreted* channel value. Whether the interpreted channel itself oscillates (e.g. modal toggling on/off at a producer level) is out of scope and unmeasured. If `modalSemantics` is itself toggled upstream, the layer would follow it faithfully (with hysteresis on each band) but the upstream churn is not addressed here.

---

## 5. Cost is bounded, not measured

`PERFORMANCE_REPORT.md` establishes bounded-by-construction and instrumentation presence, **not** acceptable cost. The claim "performance is acceptable" is **NOT EXERCISED**.

---

## 6. `SpeciesConditioning.of` is source-verified, not unit-tested

`of(MobEntity)` reads the `EntityType` registry, which requires a Minecraft bootstrap; world-free tests cannot exercise it. It is verified by source inspection (exact-type comparison). The enum/group/attribute mapping **is** unit-tested. **[SRC]** / resolver **[RUNTIME-UNVERIFIED]**.

---

## 7. Not addressed (out of scope, unchanged)

- `TensionMobHooks` remains disabled; the three `com.utdmod.ai` goals remain dead code.
- Wraith/serpent raw-`SubstrateState` reads remain.
- `TensionSerpentEntity` attribute-registration gap remains (audit §H–J).
- No road/ecology/rendering/worldgen/substrate changes were made.
- No third-party framework (SmartBrainLib, AI Improvements, etc.) was introduced.

These are recorded so they are not mistaken for regressions caused by this phase.

---

## 8. Overall verdict and what remains before live validation

**Overall: INCONCLUSIVE** — capped by the weakest critical gate.

| Gate | Verdict |
|---|---|
| A — Architectural integrity | **PASS** |
| B — Functional implementation | **PASS** |
| C — Runtime reachability | **PASS** |
| D — Automated verification | **PASS** |
| E — Performance safeguards | **PASS (implementation) / NOT EXERCISED (runtime cost)** |
| F — Implementation audit | **PASS** |

Because Gate E's "performance is actually acceptable" sub-claim requires the prohibited live measurement, it is **NOT EXERCISED**, and the overall verdict cannot exceed **INCONCLUSIVE**.

### What remains before live Minecraft validation completes the picture
1. Launch a server with `mob_conditioning_enabled=true` and observe: modifier add/remove counts, navigation-write counts, state transitions, and `maxDurationNanos` from `MobConditioningMetrics`.
2. Confirm ENTITY_UNLOAD latch cleanup and no stale modifiers after unload/reload/death.
3. Confirm no oscillation in a live, noisy substrate.
4. Confirm MSPT/entity-count cost is acceptable (the explicitly-deferred measurement).
5. Resolve the villager-ownership question (§2) and the modal-config mismatch (§3).
