# Species Integration Report

Evidence classes: **[SRC]** · **[TEST]** · **[INFER]** · **[RUNTIME-UNVERIFIED]**.

The approved species set is exactly the six named by the architecture audit (Section E): **Cow, Sheep, Pig, Zombie, Skeleton, Villager** — pinned by an automated test (`approvedSpeciesSet_isExactlyTheSixAuditedSpecies`). **[SRC]** [TEST]

Species are resolved by **exact `EntityType`** in [SpeciesConditioning.of](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/SpeciesConditioning.java), never by superclass, so variants (drowned/husk/stray/zombie-villager) are never captured. **[SRC]** (The resolver itself reads the `EntityType` registry, which needs a live bootstrap; the enum/group/attribute mapping is unit-tested, the resolver is source-verified — see `KNOWN_LIMITATIONS.md`.)

---

## 1. Cow / Sheep / Pig — PASSIVE

| Aspect | Detail |
|---|---|
| Interpreted inputs | `ecologicalStress`, `migrationPressure`, `explorationTendency`, `corridorStrength`, `prosperityPotential`, `environmentalStability`; intent `EXPLORE`/`WANDER`/`ENGAGE_COMBAT` |
| Conditioning profile | flee / migrate / explore / wander ladder (at most one movement intent) + breeding band |
| Permitted behavioural changes | one edge-triggered navigation preference (`startMovingTo`) per engagement; breeding gating (`setBreedingAge(0)` when mature; `lovePlayer(null)` when in love) |
| Attribute changes | **none** — passives receive no UTD attribute modifier |
| Recovery | nav preference not re-issued when the band disengages; the mob simply returns to vanilla wandering; breeding gating stops |
| Vanilla AI interactions | navigation only, and only when idle or on the engagement edge; targeting/panic/follow are untouched |
| Unsupported conditions | no attribute conditioning; no target injection; no goal attachment |

**Why magnitude parity across the three [INFER]:** the audit found no source-grounded species-specific *behavioural* difference among cow/sheep/pig; inventing one would violate "do not invent species-specific behaviour". They therefore share the PASSIVE profile. This is a documented, justified decision, not an omission. **[SRC]**

---

## 2. Zombie — HOSTILE

| Aspect | Detail |
|---|---|
| Interpreted inputs | `ecologicalStress`, `territorialPressure`, `conflictTendency`, `modal.combativeIntensity`; intent `ENGAGE_COMBAT` |
| Conditioning profile | `BAND_STRESS` (speed + follow), `BAND_MODAL` (speed + follow), `BAND_AVOID` (conflict navigation) |
| Permitted behavioural changes | bounded movement-speed and follow-range modifications; modal boost; one edge-triggered conflict navigation preference |
| Attribute changes | `GENERIC_MOVEMENT_SPEED` (`utd_stress_speed`, cap +0.15), `GENERIC_FOLLOW_RANGE` (`utd_stress_follow`, cap +12.0, and `utd_modal_follow`), `GENERIC_MOVEMENT_SPEED` (`utd_modal_speed`, cap +0.12) |
| Recovery | all three modifiers removed when their bands disengage |
| Vanilla AI interactions | **no** target injection, **no** `setTarget(null)`; attack/combat goals untouched |
| Unsupported conditions | no attack-speed change (that is the skeleton's channel) |

---

## 3. Skeleton — HOSTILE (species-specific difference)

| Aspect | Detail |
|---|---|
| Interpreted inputs | same as zombie |
| Conditioning profile | same bands as zombie |
| Permitted behavioural changes | bounded **attack-speed** and follow-range modifications; modal boost; conflict navigation |
| Attribute changes | `GENERIC_ATTACK_SPEED` (`utd_stress_attack_speed`, cap +0.50), `GENERIC_FOLLOW_RANGE` (`utd_stress_follow` + `utd_modal_follow`), `GENERIC_MOVEMENT_SPEED` (`utd_modal_speed`) |
| Recovery | removed on disengagement |
| Vanilla AI interactions | untouched targeting/combat logic; the modifier just scales the existing attack cadence |

**Species-specific mapping proof [TEST]:** `attributeTarget_isSpeciesSpecificNotGeneric` asserts `ZOMBIE.attributeTarget() == MOVEMENT_SPEED` **and** `SKELETON.attributeTarget() == ATTACK_SPEED` and that they differ — i.e. the layer does **not** apply one generic response to all hostiles. **[SRC]** [TEST]

The movement-vs-attack split matches the intent recorded in the (inactive) `TensionHostileEscalationGoal` cited by the audit. **[INFER]**

---

## 4. Villager — VILLAGER (delegated)

| Aspect | Detail |
|---|---|
| Resolved? | Yes — `SpeciesConditioning.VILLAGER` exists and is resolved for parity/testing |
| Applied by the General Mobs layer? | **No** — `conditionChunk` skips the VILLAGER group |
| Attribute changes | `AttributeTarget.NONE` |
| Where conditioning actually happens | the existing, registered, runtime-reachable `VillageActuator` (audit §B) |
| Rationale | avoid duplicating an existing dedicated path and its conflicting writes |

**Honest scoping [INFER]:** "Villager" is *supported* in the sense that the approved species is recognised and its conditioning is live via `VillageActuator`; it is **not** re-implemented inside the General Mobs layer. If the intent was for the General Mobs layer itself to drive villager conditioning, that would require a new, explicit decision (and would risk double-conditioning). This is flagged in `KNOWN_LIMITATIONS.md`.

---

## 5. Explicitly excluded species

Chickens, wolves, spiders, bees, dolphins, wandering traders, and all variants (drowned, husk, stray, zombie-villager) are **deliberately excluded** and keep vanilla behaviour exactly. Exclusion is the safe default; the audit identified flying/aquatic/tamed/raider variants as mis-fit for generic conditioning. `SpeciesConditioning.of` returns `null` for them and they are skipped before any work. **[SRC]**

---

## 6. Per-species capability matrix

| Species | Movement nav | Follow range | Attack speed | Modal | Breeding gating | Target injection |
|---|---|---|---|---|---|---|
| Cow | ✅ (edge) | — | — | — | ✅ | ❌ |
| Sheep | ✅ (edge) | — | — | — | ✅ | ❌ |
| Pig | ✅ (edge) | — | — | — | ✅ | ❌ |
| Zombie | ✅ (edge) | ✅ | — | ✅ | — | ❌ |
| Skeleton | ✅ (modal) | ✅ | ✅ | ✅ | — | ❌ |
| Villager | delegated to `VillageActuator` | — | — | — | — | ❌ |

"edge" = written only when vanilla navigation is idle or on the engagement edge. **[SRC]** [TEST]
