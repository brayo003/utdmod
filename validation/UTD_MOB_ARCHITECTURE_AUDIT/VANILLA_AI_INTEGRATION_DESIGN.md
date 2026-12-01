# Vanilla-AI Integration Design (Intended Mob Architecture)

**Audit:** Section G — define the intended mob architecture (UTD-conditioned vanilla AI).
**Type:** design only. **No code is written or changed by this audit.** Everything in this document is tagged `PROPOSED`; it describes how the *existing* UTD architecture should condition mobs, not new machinery to build now.

---

## 1. Design principle

> **Vanilla Minecraft remains authoritative for behaviour. UTD supplies environmental conditioning through interpreted state.**

| Concern | Owner | Evidence |
|---|---|---|
| Navigation, pathing | **Vanilla** (`getNavigation()`) | `VERIFIED IN SOURCE` |
| Targeting / aggression | **Vanilla** (target goals) | `VERIFIED IN SOURCE` |
| Combat, fleeing, grazing, wandering, following, breeding, species-specific behaviour | **Vanilla** (goal selectors) | `VERIFIED IN SOURCE` |
| Per-chunk environmental signal | **UTD** (`ChunkInterpretation`) | `VERIFIED IN SOURCE` |
| Bounded conditioning of the above | **UTD** (actuator, `PROPOSED` refined) | `PROPOSED` |

The current `MobBehaviorActuator` already respects the *ownership* split (it never replaces a mob), but it violates the *least-invasive* goal: it writes a navigation target onto eligible mobs **every 5 ticks with no hysteresis**, and it calls `setTarget(null)`/`setTarget(nearest)` directly, competing with vanilla targeting (deliverable 03 §A.5, §A.9).

---

## 2. Integration patterns evaluated (Section G list)

| Pattern | Fits UTD? | Assessment (`PROPOSED`) |
|---|---|---|
| **Conditional goal activation** | Partially | Goal-level gating is only possible by attaching/removing goals, which needs an entity hook or a Goal wrapper. UTD has **no** live goal adapters today (the three `ai/*` goals are dead). Use sparingly. |
| **Goal priority / control-aware adapters** | No (as default) | Inserting goals into vanilla selectors is exactly the invasive approach the brief warns against. Reserve for a small number of justified behaviours. |
| **Bounded goal-parameter modification** | **Yes — preferred** | Modify *magnitudes* (speed modifier, follow-range modifier, breeding age) that vanilla goals already consume. This is what the actuator already does for hostiles; extend the discipline to passives. |
| **Target-selection conditioning** | Partially | Restrict to *influencing* target choice (e.g. suppress a target only under a sustained, deep condition), never per-pass `setTarget`. |
| **Navigation-target preference** | **Yes, if rate-limited** | Prefer setting a *corridor target* only on a **state transition** (edge), not every pass; otherwise leave vanilla navigation alone. |
| **Event-driven behaviour updates** | **Yes — preferred for transients** | `ENTITY_LOAD` (lifecycle) and intent-**change** edges, not per-tick. |
| **Cached per-entity / per-chunk interpretation** | **Yes — required** | Reuse `InterpretationService.get(...)` (already cached per chunk per 5-tick pass) and a **small per-entity memo** of the last applied conditioning signature. |
| **Group-level interpretation** | Justified narrowly | Spawn ecology already does group/population coupling (`TensionSpawnEcology`). Group AI (herds/packs) is `PROPOSED`, low priority. |

**Chosen architecture (least invasive):** keep the **per-chunk actuator as the single conditioning driver**, and change its *application discipline*:
1. **Read** the cached `ChunkInterpretation` (no new derivation, no duplicate maths).
2. **Compute a bounded conditioning profile** for the species group.
3. **Apply only on a change of profile** (edge-triggered), with **entry/exit hysteresis**.
4. **Restore** previous modifiers when the profile clears (recovery).

---

## 3. Translation of UTD conditions into bounded behavioural effects

Each effect must be **bounded**, **reversible**, and **hysteretic**. `PROPOSED` shape (illustrative structure, not a tuned constant set):

| UTD output | Bounded effect | Applied via | Recovery |
|---|---|---|---|
| `ecologicalStress` high (sustained) | flee weight (bounded speed multiplier) | attribute modifier / single nav target on edge | remove modifier when stress falls below **exit** band |
| `migrationPressure` high | corridor travel preference | corridor target on edge | resume vanilla wandering when below exit band |
| `prosperityPotential` + `environmentalStability` high | breeding allowed | `setBreedingAge(0)` (idempotent) | vanilla breeding governs from there |
| `territorialPressure` high (hostile) | follow-range modifier (bounded cap) | `GENERIC_FOLLOW_RANGE` modifier (fixed UUID) | remove modifier on exit |
| `conflictTendency` high (hostile) | aggression/approach preference | target *conditioning* (not per-pass `setTarget`) | vanilla targeting resumes |
| `combativeIntensity` (modal, if enabled) | bounded combat boost | modal modifiers (fixed UUIDs) | remove when modal clears |
| `collapseTendency` (villager) | hold position / pause breeding | nav.stop() + breeding age | resume on recover/settlement |

**Entry/exit hysteresis (`PROPOSED`):** every channel that gates an effect gets a **start** threshold and a lower **stop** threshold (exactly the pattern already proven in `RegionalWeatherCoordinator`: e.g. THUNDER 0.62→0.55). This removes the current oscillation risk at e.g. `ecologicalStress ≈ 0.65` (deliverable 03 §A.9).

**Recovery (`PROPOSED`):** because current modifiers use fixed UUIDs and `addTemporaryModifier`, the correct recovery is an explicit **modifier removal** when the exit band is crossed, so a mob that leaves a stressed chunk returns to its vanilla base stats. Today the actuator only *adds*; it never removes.

---

## 4. Is the actuator architecture appropriate for all mob behaviours?

**No — it is appropriate for most, but not all.** Assessment by behaviour class (`PROPOSED`):

| Behaviour class | Appropriate mechanism | Why |
|---|---|---|
| Continuous environmental conditioning (speed, follow range, breeding, corridor bias) | **Existing per-chunk actuator** | These are exactly what the actuator already writes; keep them, add hysteresis + recovery. |
| Instantaneous per-entity state at spawn/load (initial attributes, cull) | **Entity lifecycle hook** (`ENTITY_LOAD`) | The actuator runs per 5-tick chunk pass and cannot address a mob the moment it loads before the next pass. `TensionSpawnEcology` already uses `ENTITY_LOAD`. |
| Behaviours that require gating a *specific vanilla goal* (e.g. suppressing a single goal under a deep condition) | **Small Goal adapter** (last resort) | Only goals can gate goals. Use a minimal, control-aware wrapper; do **not** replace the goal list. |
| Population-level (spawn rates, pack composition) | **Spawn ecology** (already present) | Already implemented and registered. |
| Per-tick AI replacement / Brains | **Reject** | Contradicts "vanilla stays authoritative" and the "avoid fighting vanilla AI every tick" instruction. |

**Conclusion:** the per-chunk actuator should remain the backbone for **continuous** conditioning; **entity lifecycle hooks** should carry **transient/at-load** conditioning; **goal adapters** should be a **narrow, exceptional** tool, not the default. Group-level interpretation is justified only where spawn ecology already operates.

---

## 5. Anti-patterns this design forbids (from the brief)

- ❌ Continuous forced movement every tick/pass → ✔ edge-triggered navigation preference only.
- ❌ Repeated goal-selector replacement → ✔ no goal-list rebuild; at most a minimal wrapper.
- ❌ Fighting vanilla AI every tick → ✔ condition magnitudes/edges, then defer to vanilla.
- ❌ Local re-derivation of interpretation maths in mob classes → ✔ consume `ChunkInterpretation` only (Section D: "Do not create duplicate interpretation mathematics inside mob classes").
- ❌ Unbounded/irreversible effects → ✔ bounded caps + explicit removal on exit band.

---

## 6. Species coverage of the design

The design is **group-level by default** (passive ladder / hostile ladder / villager), matching UTD's current three-profile reality (deliverable 04 §6). **Per-species differentiation is `PROPOSED`, not present.** Where species mis-fit is clear (tamed wolves/cats/horses; flying bees/phantoms/ghasts/blazes; aquatic dolphins/fish; `PROPOSED` exclusions in deliverable 04 §6), the design should prefer **exclusion or an explicit species profile**, never the generic ladder.

---

## 7. Findings (Section G)

1. **Least-invasive architecture = the existing per-chunk actuator, corrected**: edge-triggered application, entry/exit hysteresis, and explicit modifier recovery. (`PROPOSED`)
2. **Vanilla stays authoritative** for navigation, targeting, combat, fleeing, grazing, wandering, following, breeding and species behaviour.
3. **Entity lifecycle hooks are necessary** for at-load/transient conditioning the 5-tick actuator cannot reach; `TensionSpawnEcology` already proves the hook works.
4. **Goal adapters are necessary only in narrow cases**; whole-goal-list replacement is rejected.
5. **Group-level interpretation is justified only where spawn ecology already operates**; herd/pack AI is out of scope for a first implementation.
