# Villager Ownership Audit (Phase 1.1 — Issue 1)

**Repository:** `/home/lenovo/Git/new_world`
**Task:** Establish exactly which system owns villager conditioning; check for duplicated, conflicting
or missing behaviour; confirm whether delegation satisfies the General Mobs architecture; change
ownership only if source evidence demonstrates a real defect.
**Evidence classes:** `[SRC]` verified in source · `[TEST]` automated test · `[INFER]` inference ·
`[RUNTIME-UNVERIFIED]` runtime claim not exercised (no server launch this phase).

---

## 1. Verdict

**PASS** — `VillageActuator` is the sole owner of villager conditioning. The General Mobs layer
explicitly *skips* villagers. There is no duplicated write, no conflict, and no missing behaviour.
**No ownership change was made** (none is warranted by source evidence).

---

## 2. Ownership — established from source

### 2.1 The two candidate owners

| Component | File | Registered as | Runs |
|---|---|---|---|
| `VillageActuator` | `src/main/java/com/utdmod/field/VillageActuator.java` | `"village"` (`getId()` L115-117) | registered in `FieldActuatorRegistry.initialize()` L64; invoked by `actuateAll` per interpreted chunk |
| `MobBehaviorActuator` (→ `MobConditioningService`) | `src/main/java/com/utdmod/field/MobBehaviorActuator.java`, `com/utdmod/mob/MobConditioningService.java` | `"mob_behavior"` (`getId()` L41-43) | registered L63; `actuate` delegates to `MobConditioningService.conditionChunk` (L37) |

Both are invoked from the same call site: `TensionServerTick.tickSubstrate` → `FieldActuatorRegistry.actuateAll`
(`TensionServerTick.java` L267-271) every **5 server ticks** (`tickCounter % 5 == 0`, L133). `[SRC]`

### 2.2 Which one acts on a villager

`MobConditioningService.conditionChunk` selects entities via `SpeciesConditioning.of(mob)` and then:

```java
if (species == null || species.group() == SpeciesConditioning.Group.VILLAGER) {
  continue; // not an approved general species, or owned by the dedicated VillageActuator
}
```

(`MobConditioningService.java` L119-122) `[SRC]`

So a `VillagerEntity` resolves to `SpeciesConditioning.VILLAGER` (`SpeciesConditioning.java` L72) and is
**skipped before any read or write** by the General Mobs layer.

`VillageActuator.actuate` selects `VillagerEntity` (`VillageActuator.java` L43-44) and conditions each one
(`actuateVillager`, L57-112). `[SRC]`

**Result:** for any given villager, exactly one system writes state — `VillageActuator`.

### 2.3 What `VillageActuator` writes (villager-owned behaviours)

| Trigger | Action |
|---|---|
| `COLLAPSE` intent / `collapseTendency > 0.7` | `setBreedingAge(6000)` (pause) + `navigation.stop()` (L60-62) |
| `RECOVER` intent / `recoveryState > 0.6` | `setBreedingAge(max(0, age-200))` (L69-74) |
| `CREATE_SETTLEMENT` / `settlementTendency > 0.55` | `setBreedingAge(0)` when `age > 0` (L75-83) |
| `INITIATE_TRADE` / `tradeTendency > 0.5` | `navigation.startMovingTo(corridorTarget)` (L84-92) |
| `migrationPressure > 0.6 && prosperityPotential < 0.35` | `setBreedingAge(6000)` + corridor navigation (L93-99) |
| `ecologicalStress > 0.65` | `navigation.stop()` (L100-104) |
| `prosperityPotential > 0.45 && environmentalStability > 0.4` | `setBreedingAge(0)` when `age > 0` (L105-110) |

`VillageActuator` **never** calls `lovePlayer` / `isInLove` / `canEat` (verified: the only production
occurrence of those symbols in `src/main` is inside `MobConditioningService`). `[SRC]`

---

## 3. Duplicated / conflicting / missing behaviour

- **Duplicated:** none in the execution path. The General Mobs engine *does* contain a villager ladder
  (`MobConditioningEngine.evaluateVillager`, L201-233) and a full villager band set
  (`VILLAGER_HOLD … VILLAGER_STABILITY`, L58-65). Because `conditionChunk` skips VILLAGER, this ladder is
  **never reached in production** — it is exercised only by unit tests (`MobConditioningEngineTest`
  `villagerGroup_evaluatesParityMigrationLadder`). `[SRC]` This is *latent parity code*, not an active
  duplicate writer. It is documented (not removed) because it encodes the "villager appears in the species
  catalogue for parity" contract.
- **Conflicting:** none. No villager field is written by two systems in the same pass.
- **Missing:** none. Every villager behaviour the architecture describes is implemented by
  `VillageActuator`.

---

## 4. Does delegation satisfy the General Mobs architecture?

**Yes. [SRC] + [INFER]**

- The General Mobs layer recognises villagers as an approved *species descriptor*
  (`SpeciesConditioning.VILLAGER`, L32-34) but deliberately does not apply to them
  ("intentionally not re-applied by the General Mobs layer").
- `VillageActuator` is a pre-existing, registered, executing owner of villager behaviour.
- The delegation therefore preserves the single-writer invariant and avoids double-conditioning — which is
  exactly what the Phase-1 `KNOWN_LIMITATIONS.md` §2 recorded as the design intent.

The Phase-1 `KNOWN_LIMITATIONS.md` §2 raised an "open question" (did the owner intend the General Mobs
layer itself to own villagers?). The task statement answers it: *"Change ownership only if source evidence
demonstrates a real defect."* No defect exists, so the answer is: keep delegation. `[SRC]`

---

## 5. Residual observations (no action taken)

1. `VillageActuator` uses `navigation.startMovingTo(...)` directly, without the "never overwrite an
   in-progress path" edge policy that `MobConditioningService` applies
   (`MobConditioningEngine.shouldWriteNavigation`). This is a **pre-existing** `VillageActuator` design
   choice, unrelated to this phase, and explicitly **out of scope**. `[SRC]`
2. `VillageActuator`'s breeding writes (`6000` / `0` / `-200`) are its own bounded scheme; they never touch
   the love state, so the Issue-2 defect does not exist here. `[SRC]`

---

## 6. Conclusion

| Question | Answer |
|---|---|
| Which system owns villager conditioning? | `VillageActuator` (id `"village"`) — sole owner. |
| Duplicated behaviour? | No active duplication (dead parity ladder only). |
| Conflicting behaviour? | No. |
| Missing behaviour? | No. |
| Does delegation satisfy the architecture? | Yes. |
| Ownership changed? | **No** (no defect demonstrated). |

**Verdict: PASS.**
