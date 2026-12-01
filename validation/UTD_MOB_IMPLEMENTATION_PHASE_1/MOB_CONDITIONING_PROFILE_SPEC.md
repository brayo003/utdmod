# Mob Conditioning Profile Specification

Evidence classes: **[SRC]** verified in source · **[TEST]** automated test result · **[INFER]** architectural inference · **[RUNTIME-UNVERIFIED]** unproven runtime assumption.

This document is the exact, authoritative spec of the conditioning layer's **input semantics** and **output modifiers**. It is a contract: any change to a threshold, cap, UUID or mapping is a change to this document.

Source of truth: [MobConditioningEngine.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningEngine.java), [SpeciesConditioning.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/SpeciesConditioning.java), [ConditioningBand.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/ConditioningBand.java).

---

## 1. Input semantics (what feeds the profile)

The profile is a **pure function** of interpreted inputs. The engine never reads raw substrate variables and never touches the world. **[SRC]**

`evaluate(SubstrateSemantics s, IntentType intent, ModalSemantics modal, SpeciesConditioning species, int previousMask) → int newMask`

| Input | Type | Semantics | Missing/NaN handling |
|---|---|---|---|
| `s.ecologicalStress` | `double`, ≥0 | interpreted disturbance | NaN → band retains prior state |
| `s.migrationPressure` | `double`, ≥0 | interpreted migration | NaN → retain |
| `s.explorationTendency` | `double`, ≥0 | interpreted exploration | NaN → retain |
| `s.corridorStrength` | `double`, ≥0 | interpreted corridor/road strength | NaN → retain |
| `s.territorialPressure` | `double`, ≥0 | interpreted hostile territory | NaN → retain |
| `s.conflictTendency` | `double`, ≥0 | interpreted conflict | NaN → retain |
| `s.prosperityPotential` | `double`, ≥0 | interpreted prosperity | NaN → retain |
| `s.environmentalStability` | `double`, ≥0 | interpreted stability | NaN → retain |
| `s.collapseTendency` / `s.recoveryState` / `s.settlementTendency` / `s.tradeTendency` | `double`, ≥0 | villager parity channels | NaN → retain |
| `intent` | `IntentType` nullable | hard intent override | null → no override |
| `modal.combativeIntensity` | `double` (nullable `modal`) | modal combative intensity | null modal → modal band cannot engage; NaN → retain |
| `species` | enum nullable | approved species | **null → returns `previousMask & 127` (no conditioning)** |
| `previousMask` | `int` 0..127 | caller-owned latch | masked to 0..127 |

**Missing data policy [SRC] [TEST]:** NaN never forces engagement *or* disengagement. The band retains the prior state; recovery is explicit, never implicit. `null` semantics/species is not treated as "zero disturbance".

---

## 2. Engagement mask (7 bits, 0..127)

| Bit | Name | Passive | Hostile |
|---|---|---|---|
| 1 | `BAND_AVOID` | flee | conflict navigation |
| 2 | `BAND_MIGRATE` | migrate corridor | — |
| 4 | `BAND_EXPLORE` | explore corridor | — |
| 8 | `BAND_BREED` | breeding enabled | — |
| 16 | `BAND_WANDER` | ambient wander | — |
| 32 | `BAND_STRESS` | — | stress attribute modifiers |
| 64 | `BAND_MODAL` | — | modal combative boost |

`MASK_ALL = 127`. Values fit `0..127`, so the boxed `Integer` latch stays in the JVM `Integer` cache (no allocation in steady state). **[SRC]**

---

## 3. Hysteresis bands (enter, exit) — all `exit <= enter`

### Passive
| Band | enter | exit | Channel |
|---|---|---|---|
| `PASSIVE_FLEE` | 0.65 | 0.55 | `ecologicalStress` |
| `PASSIVE_MIGRATE` | 0.55 | 0.45 | `migrationPressure` |
| `PASSIVE_EXPLORE` | 0.45 | 0.35 | `explorationTendency` |
| `PASSIVE_BREED_PROSPERITY` | 0.55 | 0.45 | `prosperityPotential` (AND) |
| `PASSIVE_BREED_STABILITY` | 0.45 | 0.35 | `environmentalStability` (AND) |
| `PASSIVE_WANDER` | 0.02 | 0.01 | `corridorStrength` |

### Hostile
| Band | enter | exit | Channel | Engages bit |
|---|---|---|---|---|
| `HOSTILE_STRESS` | 0.50 | 0.40 | `ecologicalStress` (**OR**) | `BAND_STRESS` |
| `HOSTILE_TERRITORY` | 0.30 | 0.20 | `territorialPressure` (**OR**) | `BAND_STRESS` |
| `HOSTILE_CONFLICT` | 0.55 | 0.45 | `conflictTendency` | `BAND_AVOID` |
| `HOSTILE_MODAL` | 0.40 | 0.30 | `modal.combativeIntensity` | `BAND_MODAL` |

`BAND_STRESS` uses an **OR** for engagement and only disengages when **both** constituent bands fall below their exits. **[SRC]** [TEST]

### Villager (parity with `VillageActuator` — resolved, not re-applied)
`VILLAGER_HOLD (0.70,0.60)`, `VILLAGER_MIGRATE (0.60,0.50)`, `VILLAGER_RECOVER (0.60,0.50)`, `VILLAGER_SETTLE (0.55,0.45)`, `VILLAGER_TRADE (0.50,0.40)`, `VILLAGER_STRESS (0.65,0.55)`, `VILLAGER_PROSPERITY (0.45,0.35)`, `VILLAGER_STABILITY (0.40,0.30)`. **[SRC]**

### Intent overrides
`ENGAGE_COMBAT` forces the flee/conflict band (passive: flee, hostile: conflict). `EXPLORE` forces explore (passive). `WANDER` forces wander (passive). `COLLAPSE`/`INITIATE_TRADE` participate in the villager ladder. **[SRC]** [TEST]

---

## 4. Output modifiers (bounded magnitudes)

All magnitudes are clamped to an explicit cap and are NaN-safe (`clamp(NaN)=min`). **[SRC]** [TEST]

| Output | Formula | Cap | Channel |
|---|---|---|---|
| `stressSpeedAdd` | `clamp(stress*0.08 + conflict*0.05, 0, 0.15)` | `MAX_STRESS_SPEED_ADD = 0.15` | zombie stress → movement |
| `stressFollowAdd` | `clamp(territory*8.0, 0, 12.0)` | `MAX_STRESS_FOLLOW_ADD = 12.0` | hostile stress → follow |
| `stressAttackAdd` | `clamp(stress*0.30 + conflict*0.20, 0, 0.50)` | `MAX_STRESS_ATTACK_ADD = 0.50` | skeleton stress → attack |
| `modalScale(ci)` | `clamp((ci-0.40)/0.60, 0, 1)` | `[0,1]` | — |
| `modalSpeedAdd(ci)` | `modalScale(ci) * 0.12` | `MODAL_SPEED_ADD = 0.12` | modal → movement |
| `modalFollowAdd(ci)` | `modalScale(ci) * 12.0` | `MODAL_FOLLOW_ADD = 12.0` | modal → follow |

Boundary values verified by test: at maximal input the computed values are exactly **0.13 / 8.0 / 0.50** (the sums of the weighted terms), each ≥ their clamp cap only when the input exceeds unity; all are provably `≤ cap`. **[TEST]**

### Navigation speeds (edge-triggered only)
| Situation | distance | speed |
|---|---|---|
| passive flee | 16.0 | 1.15 |
| passive migrate | 24.0 | 1.0 |
| passive explore | 18.0 | 0.9 |
| passive wander | 10.0 | 0.75 |
| hostile conflict | 20.0 | 1.2 |

**[SRC]**

---

## 5. Attribute modifier identities (stable)

| UUID | Name | Attribute | Operation |
|---|---|---|---|
| `…0000000001` | `utd_stress_speed` | `GENERIC_MOVEMENT_SPEED` | `ADDITION` |
| `…0000000002` | `utd_stress_follow` | `GENERIC_FOLLOW_RANGE` | `ADDITION` |
| `…0000000003` | `utd_modal_speed` | `GENERIC_MOVEMENT_SPEED` | `ADDITION` |
| `…0000000004` | `utd_modal_follow` | `GENERIC_FOLLOW_RANGE` | `ADDITION` |
| `…0000000005` | `utd_stress_attack_speed` | `GENERIC_ATTACK_SPEED` | `ADDITION` |

Applied via `addTemporaryModifier` (vanishes with the entity), with an explicit `removeModifier` when the value drops to ≤0. A magnitude within `1e-6` of the existing value is left untouched (no rewrite). Identities are shared with the disabled `TensionMobHooks`, so re-enabling that path updates, never duplicates, the same modifier. **[SRC]**

---

## 6. Default behaviour & bounds

- **Disabled switch:** `conditionChunk` returns `NO_CHANGE` before any world access — zero work, zero allocation. **[SRC]** [TEST]
- **No interpretation:** engine returns the prior mask unchanged (never "disturbance = 0"). **[SRC]** [TEST]
- **Unknown species:** `SpeciesConditioning.of` returns `null` → completely untouched. **[SRC]**
- **Unbounded scans:** none — the only query is a single chunk-scoped AABB. **[SRC]**
- **Client-only state:** never read; the engine is server-side and world-free. **[SRC]**
