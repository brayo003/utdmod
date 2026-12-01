# Breeding Semantics Audit (Phase 1.1 — Issue 2)

**Repository:** `/home/lenovo/Git/new_world`
**Task:** Inspect the actual `setBreedingAge(0)` and `lovePlayer(null)` calls; establish their exact
Minecraft 1.20.4 semantics; determine whether they gate breeding, force love state, refresh breeding
state, or bypass vanilla conditions; check cooldown/food/love-state/repeated-execution implications;
correct any unintended manipulation; add focused automated tests where feasible.
**Evidence classes:** `[SRC]` verified in source (mod + decompiled Minecraft) · `[TEST]` automated test ·
`[INFER]` inference · `[RUNTIME-UNVERIFIED]` runtime claim not exercised.

Authoritative Minecraft sources (decompiled from the Loom-merged sources jar
`.gradle/loom-cache/minecraftMaven/net/minecraft/minecraft-merged-1f338b2c9f/1.20.4-net.fabricmc.yarn.1_20_4.1.20.4+build.2-v2/minecraft-merged-1f338b2c9f-1.20.4-net.fabricmc.yarn.1_20_4.1.20.4+build.2-v2-sources.jar`):
`net/minecraft/entity/passive/AnimalEntity.java`, `net/minecraft/entity/passive/PassiveEntity.java`.

---

## 1. Verdict

**PASS** — one unintended manipulation was identified and corrected: a repeated `lovePlayer(null)` that
refreshed the love state every pass and re-fired breeding particles. `setBreedingAge(0)` was retained as a
bounded, idempotent cooldown lift. Focused unit tests were added; the full build is green. Live gameplay
effect remains `[RUNTIME-UNVERIFIED]`.

---

## 2. Original code under audit

`MobConditioningService.applyPassive` (as shipped at the start of this phase):

```java
if (MobConditioningEngine.has(next, MobConditioningEngine.BAND_BREED)
    && mob instanceof AnimalEntity animal) {
  if (animal.getBreedingAge() > 0) {
    animal.setBreedingAge(0);
    changed = true;
  }
  if (animal.isInLove()) {
    animal.lovePlayer(null);
    changed = true;
  }
}
```

`BAND_BREED` for a passive mob engages only when `prosperityPotential` **and** `environmentalStability`
are both high (`MobConditioningEngine.evaluatePassive`, L155-159). `[SRC]`

---

## 3. Exact Minecraft 1.20.4 semantics `[SRC]`

### 3.1 `setBreedingAge(int age)` — `PassiveEntity` L92-99

```java
public void setBreedingAge(int age) {
    int i = this.getBreedingAge();
    this.breedingAge = age;
    if (i < 0 && age >= 0 || i >= 0 && age < 0) {
        this.dataTracker.set(CHILD, age < 0);
        this.onGrowUp();
    }
}
```

- `breedingAge == 0` → **adult, ready** (no post-breed cooldown).
- `breedingAge > 0` → **post-breed cooldown** counting down; `6000` = `BREEDING_COOLDOWN` (`AnimalEntity`
  L39) ≈ 5 min; the value decrements toward 0 each `tickMovement`.
- `breedingAge < 0` → **baby**; `-24000` = `BABY_AGE` (`PassiveEntity` L26), incrementing toward 0.
- Crossing baby↔adult flips the `CHILD` tracker and calls `onGrowUp()`.

**Classification:** `setBreedingAge(0)` = *refresh/clear the breeding state* — it lifts a cooldown (or, from
a negative value, would forcibly age up a baby). It does **not** begin breeding and does **not** bypass the
food gate; a fed animal still needs a partner and vanilla `MateGoal`.

### 3.2 `lovePlayer(@Nullable PlayerEntity)` — `AnimalEntity` L168-174

```java
public void lovePlayer(@Nullable PlayerEntity player) {
    this.loveTicks = 600;
    if (player != null) { this.lovingPlayer = player.getUuid(); }
    this.getWorld().sendEntityStatus(this, EntityStatuses.ADD_BREEDING_PARTICLES);
}
```

- Sets `loveTicks = 600` (≈ 30 s). `isInLove()` = `loveTicks > 0` (L196-198); `canEat()` = `loveTicks <= 0`
  (L164-166).
- The **only vanilla caller** is `interactMob` (L137-156), and only when the player holds a breeding item
  (`isBreedingItem` = wheat, L132-133), the animal is `breedingAge == 0`, and `canEat()`.
- `mobTick`/`tickMovement` (L51-63) set `loveTicks = 0` whenever `breedingAge != 0`.
- `breed(...)` (L225-238) sets both parents to `breedingAge = 6000` and calls `resetLoveTicks()`.

**Classification:** `lovePlayer(null)` = *force/refresh the love state*. Calling it **bypasses the vanilla
food-gate mechanism** for the love state and, with `player == null`, sets no `lovingPlayer`.

---

## 4. Behaviour of the two original calls

| Call | Gate | Gating effect | Love effect | Food gate | Cooldown | Repeated execution |
|---|---|---|---|---|---|---|
| `setBreedingAge(0)` | `getBreedingAge() > 0` | clears cooldown | none | preserved | lifted | guarded by `>0`; after reset it is `0`, so **idempotent** |
| `lovePlayer(null)` | `isInLove()` | none | **refreshes** `loveTicks → 600` (extends love indefinitely) | **bypassed** as a sustaining mechanism | none | fires **every pass** (every 5 ticks): resets the love timer + `ADD_BREEDING_PARTICLES` each time |

### 4.1 Defect (unintended manipulation) — `lovePlayer(null)`

Because the guard is `isInLove()`, the call does not *create* love from nothing, but it:

1. **refreshes breeding state** — resets the 600-tick love countdown on every pass, so a mob that a player
   once fed **never falls out of love** while conditioning holds; love effectively becomes permanent
   (`[SRC]` `lovePlayer` L169; `[INFER]` consequence of per-pass reset every 5 ticks);
2. **spams particles** — `sendEntityStatus(..., ADD_BREEDING_PARTICLES)` fires on every pass, drawing 7
   heart particles each time (`into handleStatus` L242-248), i.e. a sustained particle emission;
3. **bypasses the vanilla food gate** as a *sustaining* mechanism — the vanilla design lets love expire
   after 600 ticks precisely so breeding requires an ongoing food investment. Refreshing it for free
   removes that cost;
4. **amplifies breeding frequency** — the combination `setBreedingAge(0)` (no cooldown) + permanent love
   materially raises the rate at which vanilla `MateGoal` can complete, without any food.

This is an unintended, unbounded manipulation. `setBreedingAge(0)` alone (cooldown lift) is bounded and
idempotent and is compatible with the documented "breeding enabled" intent of `BAND_BREED`.

---

## 5. Correction applied

`MobConditioningService.applyPassive` now reads:

```java
if (MobConditioningEngine.has(next, MobConditioningEngine.BAND_BREED)
    && mob instanceof AnimalEntity animal) {
  if (shouldLiftBreedingCooldown(animal.getBreedingAge())) {
    animal.setBreedingAge(0);
    changed = true;
  }
}
```

with the policy extracted into a pure, world-free, unit-testable method
(`MobConditioningService.shouldLiftBreedingCooldown`, L293-295):

```java
static boolean shouldLiftBreedingCooldown(int breedingAge) {
  return breedingAge > 0;
}
```

- `lovePlayer(null)` (and the `isInLove()` read) were **removed**. `[SRC]`
- Only a **positive** breeding age (an active cooldown) is acted on; a baby (negative) and a ready adult
  (zero) are untouched. `[SRC]`
- The layer still never *creates* love and never *ages up* a baby — the vanilla food/cooldown semantics own
  the breeding decision. `[SRC]`

**Reason for the gameplay change (documented, per the task constraint):** the removed call forced/refreshed
the love state and bypassed the vanilla food gate; the retained call restores the intended bounded
"cooldown lift" behaviour only.

---

## 6. Focused automated tests added `[TEST]`

In `src/test/java/com/utdmod/mob/MobConditioningServiceTest.java`:

- `breedingPolicy_liftsOnlyAnActivePostBreedCooldown` — `6000 → true`, `1 → true`.
- `breedingPolicy_leavesReadyAdultsAndBabiesUntouched` — `0 → false`, `-24000 → false`, `-1 → false`.
- `breedingPolicy_isIdempotentAcrossRepeatedEvaluation` — after a lift (`0`), a second evaluation is a
  no-op, pinning that the correction cannot repeatedly manipulate breeding state.

These pin the *policy contract*; the world-mutating application (`setBreedingAge` on a live `AnimalEntity`)
remains `[RUNTIME-UNVERIFIED]` (no server launch this phase).

---

## 7. Cross-check: no other love-state manipulation

`Grep` over `src/main/**/*.java` for `lovePlayer|isInLove|resetLoveTicks|setBreedingAge|getBreedingAge|canEat`
returns:

- `VillageActuator.java` — only `setBreedingAge`/`getBreedingAge` (no love calls).
- `MobConditioningService.java` — the corrected `getBreedingAge`/`setBreedingAge` only.

The removed `lovePlayer(null)` was the **only** love-state manipulation in production code. `[SRC]`

---

## 8. Conclusion

| Question | Answer |
|---|---|
| `setBreedingAge(0)` semantics | Refresh/clear breeding state (adult, no cooldown). Bounded; retained. |
| `lovePlayer(null)` semantics | Force/refresh love state (`loveTicks=600`), bypasses food gate, fires particles. Defect; removed. |
| Gate breeding? | No — neither call begins breeding. |
| Force love state? | `lovePlayer` refreshes it each pass; `setBreedingAge` never. |
| Bypass vanilla conditions? | Yes, the removed `lovePlayer(null)` did (food gate + love timeout). |
| Cooldown/food/repeat implications | Cooldown lift is idempotent; love refresh repeated every pass (spam). |
| Corrected? | Yes — only the cooldown lift remains. |
| Tests added? | Yes (3 focused tests). |

**Verdict: PASS** (correction applied & tested; live effect `[RUNTIME-UNVERIFIED]`).
