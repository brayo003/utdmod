# INTEGRATION_RECOMMENDATION.md

Scope: a technically justified adoption decision for two locally downloaded Fabric mods against UTD's completed General Mobs Phase 1 implementation. This is a static decision; **no runtime compatibility is claimed** (`[UNTESTED]` for all runtime behaviour).

Tag legend: `[VERIFIED]` · `[DOCUMENTED]` · `[INFERRED]` · `[UNTESTED]`.

---

## 1. Decision

**DEFER adoption of both mods pending individual live tests.** If and only if a candidate passes the individual test plan, the **only** candidate that should be advanced is **Mob AI Tweaks, with specific configuration restrictions**. **MobAwareness is not recommended for adoption** — not as a companion to UTD.

| Option | Decision |
|--------|----------|
| Adopt MobAwareness | **No** |
| Adopt Mob AI Tweaks | **Not now** — defer until individual live tests pass; then adopt *with restrictions* |
| Adopt both with restrictions | **No** |
| Adopt neither | Acceptable today (A remains the reference and is unmodified) |
| Defer pending live tests | **Yes — recommended primary position** |

---

## 2. Why defer rather than adopt outright

- No runtime behaviour of either mod under UTD was observed; every conclusion is static. The task explicitly forbids claiming runtime compatibility from static inspection. `[UNTESTED]`
- Condensation of risk: both add goals and both drive navigation on mobs UTD also influences (`UTD_OVERLAP_AND_CONFLICT_MATRIX.md` §2–§3). This is inherently a runtime-measurable interaction, not a statically provable one.
- The loader floors of **both** mods exceed UTD's declared loader (`0.15.10`): Mob AI Tweaks needs `>=0.15.11`, MobAwareness needs `>=0.19.3`. Whether the instance's installed loader satisfies these is `[UNTESTED]` and is the first thing the live plan must establish.

Deferring costs nothing: UTD's General Mobs layer is opt-in (`mob_conditioning_enabled=false` by default `[VERIFIED]`) and A is already a coherent, self-consistent baseline.

---

## 3. If either mod would undermine UTD's vanilla-AI-authoritative architecture — the exact mechanisms

### 3.1 MobAwareness — mechanism that undermines the architecture `[VERIFIED]`

1. **Goal injection into the authoritative selector.** `MonsterGoalMixin` (`@Mixin(class_1308 HostileEntity)`) uses `@Inject(method="<init>", at=@At("TAIL"))` to call `GoalSelector.add(priority, goal)` (`method_6277`) on **every `Monster`**, adding `AttractedToArtificialLightGoal` (p8), `AttractedToPlayerSoundGoal` (p7), `BaseRaidGoal` (p4). UTD's architecture is "vanilla AI remains authoritative; conditioning is a bounded influence, not a replacement system" and deliberately **never adds goals**. MobAwareness inserts an independent, always-present goal layer that UTD cannot observe or arbitrate. `[VERIFIED]`
2. **Continuous navigation writes defeat UTD's edge/idle policy.** UTD writes navigation only when the band is newly engaged or when `navigation.isIdle()` is true (`shouldWriteNavigation`). MobAwareness' goals repath on their own timers (light goal every 20 ticks; search every 40), keeping the navigation non-idle and able to overwrite a UTD corridor target. This is precisely the "repeated navigation overwrites" pattern UTD's Phase-1 repair removed. `[VERIFIED]`
3. **Scope mismatch.** MobAwareness affects *all* monsters; UTD conditions only zombie/skeleton. The two therefore act on overlapping sets with different cadences and different intents. `[VERIFIED]`
4. **Load-time gate + licence.** `fabricloader >=0.19.3` (vs declared `0.15.10`) `[VERIFIED]`; ARR forbids derivative/integration work `[VERIFIED]`.

### 3.2 Mob AI Tweaks — mechanism of concern `[VERIFIED]`

1. **Villager navigation double-write.** `VillagerEntityMixin` injects `VillagerEatItemToHealGoal` (p2) and `VillagerSpecificRoleGoal` (p1) into villagers' goal selector; both can drive villager movement. UTD designates `VillageActuator` as the **sole** owner of villager conditioning, and it also writes villager navigation (`navigation.stop()`, `navigation.startMovingTo(...)`). Two uncoordinated writers on villager navigation is the clearest direct conflict. `[VERIFIED]`
2. **Vanilla-goal edits on UTD species.** `AbstractZombieEntityMixin.initGoals` (adds a sit goal), `AbstractSkeletonEntityMixin.initGoals/shootAt` — both add/modify goals on zombies/skeletons that UTD moves via attribute modifiers. Co-influence, not a direct write conflict. `[VERIFIED]`
3. **Targeting/follow-range compounding.** `ActiveTargetGoalMixin.canStart` recomputes effective follow range; UTD raises `GENERIC_FOLLOW_RANGE`. The value MAT computes is the value UTD modifies → compounded targeting range. `[VERIFIED]`

Mob AI Tweaks does **not** add a *new always-on reactive AI* the way MobAwareness does; it rewrites/extends existing vanilla behaviour. This is a meaningful risk difference: MAT's changes are the kind of "vanilla AI improvement" UTD's architecture can tolerate as long as the specific overlapping behaviours are disabled, whereas MobAwareness' design goal is a *competing* AI.

---

## 4. Why Mob AI Tweaks is the better complement (if any adoption occurs)

| Factor | MobAwareness | Mob AI Tweaks |
|--------|--------------|---------------|
| Adds a competing reactive AI | yes `[VERIFIED]` | no — edits/extends vanilla `[VERIFIED]` |
| Licence | ARR (no reuse/integration) `[VERIFIED]` | MIT `[VERIFIED]` |
| Overlap with UTD-owned mechanisms (attributes/UUIDs, villager ownership) | none — but conflicts via goals+nav | one (villager nav) — disableable `[VERIFIED]` |
| New persistent/global state | yes (sound tracker singleton) `[VERIFIED]` | none notable `[VERIFIED]` |
| Loader floor gap vs `0.15.10` | large (`0.19.3`) `[VERIFIED]` | small (`0.15.11`) `[VERIFIED]` |
| Config granularity for the overlaps | per-feature + per-mob `[VERIFIED]` | species-scoped toggles `[VERIFIED]` |

Net: **Mob AI Tweaks is the better complement; MobAwareness presents the greater conflict risk.**

---

## 5. "Can either be used without changing UTD's architecture?"

- **Mob AI Tweaks:** *potentially yes*, **provided** the villager toggles (`villagers_eat_food`, `villagers_have_special_roles`) are disabled to preserve `VillageActuator`'s sole ownership, and the loader floor is satisfied. UTD source, tests, config and Gradle dependencies would not need to change; UTD remains unmodified. `[INFERRED]` → `[UNTESTED]` at runtime.
- **MobAwareness:** **no.** Keeping it "as UTD intends" would require turning its features off (which is equivalent to not adopting it); leaving them on introduces a competing goal layer and continuous navigation writes, contradicting UTD's vanilla-AI-authoritative constraint. `[VERIFIED]` (mechanisms).

Neither mod was added as a Gradle dependency, and no code was copied from either. `[VERIFIED]`

---

## 6. Should they be tested individually before together?

**Yes.** Test order must be **A (UTD alone baseline) → C (UTD + Mob AI Tweaks) → then consider B/D only if justified.** MobAwareness should not be tested together with Mob AI Tweaks before each has been tested alone, because two goal/navigation writers would make any anomaly un-attributable. See `LIVE_COMPATIBILITY_TEST_PLAN.md`.

---

## 7. Adoption preconditions (all must hold)

1. Runtime Fabric Loader satisfies the candidate's floor (≥ `0.15.11` for MAT; ≥ `0.19.3` would be required for MobAwareness). `[UNTESTED]`
2. For MAT: `config/mob-ai-tweaks/general_config.txt` explicitly disables `villagers_eat_food` and `villagers_have_special_roles` (villager-ownership protection), and any other overlap toggles intended off. `[VERIFIED]` lever exists.
3. The live tests in `LIVE_COMPATIBILITY_TEST_PLAN.md` demonstrate UTD's invariants are preserved (no target/goal injection attributable to UTD, UTD attribute modifiers still applied/removed correctly, vanilla-AI authoritativeness intact, no MSPT regression beyond an agreed budget). `[UNTESTED]`
4. No MobAwareness binary is bundled (ARR). `[VERIFIED]`

---

## 8. Bottom line

- Better complement to UTD: **Mob AI Tweaks** (MIT, no competing-AI design, species-scoped disables) — adopted **only after** individual live tests and **with** villager toggles disabled.
- Greater risk of conflicting with UTD: **MobAwareness** (goal injection into every `Monster` + continuous navigation writes + ARR + `>=0.19.3` loader floor).
- Usable without changing UTD's architecture: Mob AI Tweaks, with restrictions, possibly; MobAwareness, no.
- Test individually first: yes.
- Exact live tests required: see `LIVE_COMPATIBILITY_TEST_PLAN.md`.
