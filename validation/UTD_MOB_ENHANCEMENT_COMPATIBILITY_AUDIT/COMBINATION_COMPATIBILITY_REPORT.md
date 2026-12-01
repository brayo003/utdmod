# COMBINATION_COMPATIBILITY_REPORT.md

Four configurations are assessed **separately**, statically (no Minecraft was launched).
All verdicts are static; anything behavioural is tagged `[UNTESTED]`.

Tag legend: `[VERIFIED]` · `[DOCUMENTED]` · `[INFERRED]` · `[UNTESTED]`.
Baseline assumption for B/C/D: UTD's General Mobs conditioning is **enabled** (`mob_conditioning_enabled=true`), otherwise there is nothing for the mods to interact with. `[VERIFIED]` (default is `false`).

---

## A. UTD alone

| Aspect | Assessment |
|--------|-----------|
| Compatibility verdict | **COMPATIBLE (self-consistent).** `[VERIFIED]` |
| Known overlaps | none (single system). |
| Potential conflicts | none. |
| Expected behavioural additions | bounded attribute modifiers (zombie movement speed, skeleton attack speed, follow range), edge/idle-only passive navigation, breeding-cooldown lift; villagers owned by `VillageActuator`. `[VERIFIED]` |
| Configuration mitigations | `mob_conditioning_enabled=false` disables all of it (zero work). `[VERIFIED]` |
| Remaining runtime uncertainties | live MSPT cost of the 5-tick pass; whether edge navigation writes are visibly sufficient. `[UNTESTED]` |

A is the reference state. Any adoption decision must be measured against A.

---

## B. UTD + MobAwareness

| Aspect | Assessment |
|--------|-----------|
| Compatibility verdict | **CONFLICTING — not recommended.** `[VERIFIED]` (mechanisms) |
| Load-time gate | MobAwareness declares `fabricloader >=0.19.3`; UTD's declared loader is `0.15.10`. If the runtime loader is < 0.19.3, Fabric refuses to load MobAwareness (and may refuse UTD). `[VERIFIED]` declaration / `[UNTESTED]` runtime. |
| Known overlaps | zombie & skeleton movement (M3, M4); cadence mismatch M5. `[VERIFIED]` |
| Potential conflicts | **M1** goal injection into every `Monster` (competing AI layer); **M2** continuous navigation repathing defeats UTD's edge/idle navigation policy and can overwrite UTD corridor targets. `[VERIFIED]` |
| Expected behavioural additions | mobs investigate player sounds (mining/placing/sprint/fall/eat/combat), are attracted to artificial light, and raid player bases at night. `[VERIFIED]` |
| Configuration mitigations | Set all three master toggles `false` → no goals added (effectively no MobAwareness behaviour). Or keep one feature and add `minecraft:zombie`/`minecraft:skeleton` to that feature's `*DisabledMobs` list to protect UTD's conditioned species. There is **no** per-dimension and no priority-only mitigation. `[VERIFIED]` |
| Remaining runtime uncertainties | whether goal injection changes UTD conditioning efficacy; interaction depth of two navigation writers; real loader acceptance. `[UNTESTED]` |

**Verdict rationale:** MobAwareness is the *higher-risk* mod. Its value proposition (a new reactive AI) is delivered by exactly the mechanism UTD's architecture forbids: adding other goals and routinely writing navigation. Even with per-mob disables it adds goals to *other* monsters (spiders, endermen, witches) that share the world with UTD-conditioned mobs, and the shared `GoalSelector`/navigation subsystems are the same ones UTD depends on remaining authoritative. `[VERIFIED]` mechanism facts.

---

## C. UTD + Mob AI Tweaks

| Aspect | Assessment |
|--------|-----------|
| Compatibility verdict | **OVERLAPPING — conditional / defer pending live tests.** `[VERIFIED]` (mechanisms) |
| Load-time gate | Requires `fabricloader >=0.15.11` (UTD declared `0.15.10`) and `fabric-api` (present: `0.92.1+1.20.4`). `[VERIFIED]` declaration / `[UNTESTED]` runtime. |
| Known overlaps | zombie/skeleton goal co-influence (T1, T2); follow-range compounding (T3); attack-speed co-influence (T4); movement-control interaction (T5); passive flee (T6). `[VERIFIED]`/`[INFERRED]` |
| Potential conflicts | **T7** villager navigation double-write against `VillageActuator` (UTD's designated sole villager owner). `[VERIFIED]` |
| Expected behavioural additions | broad vanilla-AI quality improvements (LOS rework, melee reach/jump, ranged repositioning, boss enrage, zombie sit, chicken flee, villager roles, projectile fixes) — largely orthogonal to UTD's substrate conditioning. `[VERIFIED]` |
| Configuration mitigations | Disable the specific overlapping features via `config/mob-ai-tweaks/general_config.txt`: at minimum `villagers_eat_food`, `villagers_have_special_roles` (protects villager ownership), and optionally `line_of_sight_rework`, `melee_mobs_jump_to_reach`, `sneak_to_approach_animals`, `hostile_mobs_can_sit`. All toggles default **on**, so explicit disabling is mandatory for a controlled trial. `[VERIFIED]` |
| Remaining runtime uncertainties | whether the movement-control rewrite alters UTD navigation outcomes; whether attribute/follow-range compounding is observable; loader acceptance. `[UNTESTED]` |

**Verdict rationale:** Mob AI Tweaks is the *lesser-risk* candidate: MIT licence, no new persistent global state, no UTD-owned attribute/UUID collision, and — crucially — its overlaps are mostly in layers UTD does **not** own. Its one direct conflict (villager navigation) is disableable species-scoped. It is still not a "free" adoption: ~76 mixins default-on is a large behavioural surface, and the loader floor must be met.

---

## D. UTD + both enhancement mods

| Aspect | Assessment |
|--------|-----------|
| Compatibility verdict | **HIGH RISK — not recommended.** `[VERIFIED]` (mechanisms) |
| Load-time gate | Both loader floors exceed UTD's declared `0.15.10`; MobAwareness' `>=0.19.3` dominates. `[VERIFIED]` |
| Known overlaps | union of B and C. `[VERIFIED]` |
| Potential conflicts | union of B and C, **plus** the MobAwareness↔Mob AI Tweaks interaction: both add goals to the same `GoalSelector` (e.g. skeletons/zombies) at unrelated priorities, and both can drive navigation. Two independent competing AI layers on the same mobs. `[VERIFIED]` (both add goals) / `[INFERRED]` (interaction) |
| Expected behavioural additions | reactive sound/light/base AI (MobAwareness) **plus** broad vanilla-AI rework (Mob AI Tweaks). |
| Configuration mitigations | Would require disabling most of MobAwareness and the villager/overlap toggles of Mob AI Tweaks — i.e. reducing both to a shadow of themselves. `[INFERRED]` |
| Remaining runtime uncertainties | large; not meaningfully analysable statically. `[UNTESTED]` |

---

## Cross-configuration summary

| Config | Verdict | Loader gate met? | Direct conflict? | Recommended for trial? |
|--------|---------|------------------|------------------|------------------------|
| A — UTD alone | compatible (reference) | n/a | no | yes (baseline) |
| B — UTD + MobAwareness | conflicting | no (`>=0.19.3`) | yes (goal injection, continuous nav) | **no** |
| C — UTD + Mob AI Tweaks | overlapping / conditional | no (`>=0.15.11`) | yes but disableable (villager nav) | only after individual live tests |
| D — UTD + both | high risk | no | yes (compounded) | **no** |

`[UNTESTED]`: none of the combinations' *runtime* behaviour was observed; every verdict above is derived from static artifact + source inspection only.
