# Restricted Test Profile Proposal — Phase 2.1

**Status: PROPOSED — NOT APPLIED.** No configuration was created or modified in this phase. Every key/value below is drawn only from keys verified in `MAT_CONFIGURATION_CATALOGUE.md`. This document is a design artifact for a future authorized phase.

---

## 0. Preconditions common to all profiles

These must be satisfied by a **future authorized phase** before any profile can run. They are recorded, not performed.

| # | Precondition | Why | Required action (future) |
|---|---|---|---|
| P1 | A **clean, dedicated test instance** (MC 1.20.4, Fabric Loader ≥ 0.15.11, Fabric API for 1.20.4) — not the user's live instance | Isolation; the live instance co-loads Baritone (BLK-2) | Create instance (authorized action) |
| P2 | Install the verified UTD JAR (`utdmod-1.4.0-road-ecology.jar`, SHA-256 `110283ff…`) | Baseline system under test | Copy verified artifact |
| P3 | Enable UTD conditioning. The installed JAR's bundled config **lacks** `mob_conditioning_enabled`; enabling requires a **rebuilt JAR** (source resource now carries the key) or a JAR resource edit | `mob_conditioning_enabled=true` is required for L0/L1 conditioning observation | Build/repack a UTD test JAR (authorized) |
| P4 | Pin UTD modal state (the installed JAR runs `modal_enabled=true`; source default is `false`) — choose one value and hold it constant across L0/L1/L2 | Prevent modal as an uncontrolled variable (BLK-5) | Fix `modal_enabled` in the test config |
| P5 | Install MAT **only for L1/L2** (L0 is MAT-absent) | Controlled variable | Copy verified MAT JAR |
| P6 | Keep game rule `crazyMobs=false` in all profiles | Quiesce MAT combat escalation | Set gamerule (default false) |

> MAT reads `config/mob-ai-tweaks/general_config.txt`. Semantics: `getModConfigValue(key)` returns `true` **unless** the key is present and set to `false`. Therefore **disabling = write `key=false`**; enabling = write `key=true` (or omit).

---

## 1. Profile L0 — UTD baseline (MAT absent)

**Purpose:** establish the reference behaviour of UTD conditioning with no third-party AI mod.

| Aspect | Value |
|---|---|
| UTD General Mobs | **Enabled** for the test: `mob_conditioning_enabled=true` (via rebuilt/repacked JAR — P3) |
| MAT | **Absent** (JAR not installed) |
| Vanilla AI | comparison baseline (authoritative) |
| Modal | pinned per P4 (`modal_enabled=<fixed>`) |
| `crazyMobs` | n/a (MAT absent) |

**Features active:** UTD General Mobs conditioning only (cow/sheep/pig/zombie/skeleton); `VillageActuator` villager conditioning (always on — see invariant-B note).

**UTD invariants under test:** all six (A–F) as reference.

**Expected observable behaviour:**
- Bounded attribute modifiers appear on ZOMBIE/SKELETON (movement-speed or attack-speed, follow-range) and are removed on recovery.
- Passive COW/SHEEP/PIG occasionally receive an edge/idle navigation write (flee/migrate/explore/wander) plus breeding-cooldown lifts.
- No target acquisition/clearing by UTD; no navigation overwrite while a path is active.

**Failure conditions:** any UTD targeting write; attribute modifier leakage; navigation write while a vanilla path is active; villager conditioned by the General-Mobs layer.

**Required instrumentation:** `MobConditioningMetrics` snapshot (evaluated/conditioned/transitions/modifier add-remove/navigation writes/duration) — see `INSTRUMENTATION_GAP_REPORT.md`.

---

## 2. Profile L1 — Restricted MAT coexistence

**Purpose:** run MAT alongside UTD while disabling every MAT feature that directly threatens a UTD invariant, preserving MAT features that do not.

| Aspect | Value |
|---|---|
| UTD General Mobs | **Enabled** (`mob_conditioning_enabled=true`) |
| MAT | **Enabled** (verified JAR) |
| `crazyMobs` | **false** |
| Modal | pinned per P4 (same value as L0) |

**Exact MAT keys (verified) for L1:**

| Key | Value | Reason |
|---|---|---|
| `villagers_eat_food` | **false** | protect villager ownership (invariant B) |
| `villagers_have_special_roles` | **false** | protect villager ownership (invariant B) |
| `sneak_to_approach_animals` | **false** | avoid confounding UTD passive flee (invariant D) |
| `line_of_sight_rework` | **false** | avoid global targeting-confounding (invariant A) |
| `disable_golem_infighting` | *leave enabled* (irrelevant to conditioned species) | not UTD-conditioned |
| all other gated keys | *left at default/`true`* | preserve non-conflicting MAT features |

**Features active:** MAT's non-conflicting reworks (creeper, drowned, phantom, wither, dragon, sniffer, snow-golem, allay, etc.) and — unavoidably — the **ungated movement-control mixins** (§ below).
**Features disabled:** MAT villager goals; passive-flee sneak modifier; LOS rework.

**UTD invariants under test:** primarily A, B, D — plus regression watch on C and E.

**Expected observable behaviour:** UTD conditioning metrics (L1) ≈ L0, after accounting for MAT's non-conflicting reworks; villager behaviour shows **no** MAT goal additions; passive flee responds to UTD, not to MAT's sneak rule.

**Residual risks (cannot be removed by configuration):**
- **Movement-control overhaul** (`MoveControlMixin`/`BodyControlMixin`) is **ungated** → it always affects mob locomotion and can change navigation-write *effects* even though UTD's write *policy* is unchanged.
- Several combat/projectile/item mixins are ungated (see catalogue §4).

**Failure conditions:** any increase in UTD navigation-write frequency attributable to MAT; villager goal injection; passive flee suppressed relative to L0; attribute-modifier leakage; AI oscillation.

**Required instrumentation:** as L0, plus a MAT-present discriminator (see instrumentation gaps).

---

## 3. Profile L2 — Feature-isolation profiles (one group at a time)

**Rule enforced:** do **not** combine groups and then attribute behaviour to a specific feature. Each L2 profile starts from the L1 restricted base and enables exactly one group.

### L2a — Zombie & skeleton goal modifications

| Key | Value |
|---|---|
| Base | L1 restricted base (all L1 disables applied) |
| `hostile_mobs_can_sit` | `true` |
| `hostile_mobs_sitting_can_be_startled` | `true` |
| `zombie_dads_from_bedrock` | `true` |
| `skeleton_babies` | `true` |
| `skeleton_sniper_AI` | `true` |
| `skeleton_strafe_speed_buff` | `true` |
| `skeleton_horsemen` | `true` |
| `skeleton_special_attacks` | `true` |
| `skeletons_can_convert_to_wither` | `true` |

**Active:** MAT zombie/skeleton goals. **Disabled:** all other groups.
**Invariants under test:** A (goal injection on UTD-conditioned species), C (movement/navigation), E (modifier interaction).
**Expected:** new observable goals on ZOMBIE/SKELETON coexist with UTD modifiers; UTD conditioning counts unchanged.
**Failure:** UTD modifier leakage; AI oscillation between MAT goal and UTD conditioning; uncontrolled navigation writes.
**Instrumentation:** UTD metrics + per-species conditioning counts + reduced-repro observation.

### L2b — Line-of-sight & follow-range changes

| Key | Value |
|---|---|
| Base | L1 restricted base |
| `line_of_sight_rework` | `true` |
| `ranged_mobs_reposition` | `true` |

**Active:** LOS rework + ranged repositioning. **Disabled:** all other groups.
**Invariants under test:** A (targeting acquisition), plus follow-range interaction with UTD's `GENERIC_FOLLOW_RANGE` modifier.
**Expected:** changed target-acquisition timing; UTD BAND_STRESS follow-range modifier still additive/removable.
**Failure:** target acquisition misattributed to UTD; follow-range modifier conflict/leakage.
**Instrumentation:** UTD metrics + target-acquisition observation (manual/telemetry).

### L2c — Movement-control changes

| Key | Value |
|---|---|
| — | **No key exists.** The feature is ungated. |

> **This feature cannot be isolated through configuration alone** (`MAT_CONFIGURATION_CATALOGUE.md` §2.4; evidence: `MoveControlMixin`/`BodyControlMixin` `getModConfigValue` count = 0). In any MAT-present profile (L1, L2) this feature is **always active**. The only way to attribute a movement/navigation effect to it is a **MAT-absent vs MAT-present A/B** (L0 vs L1), which cannot separate it from MAT's other always-on mixins. → Record as a **persistent, non-isolable residual risk**.

**Invariants under test:** C (pathing substrate beneath UTD navigation writes).
**Instrumentation:** UTD navigation-write counts (L0 vs L1) + reduced-repro observation.

### L2d — Passive animal approach/flee interaction

| Key | Value |
|---|---|
| Base | L1 restricted base |
| `sneak_to_approach_animals` | `true` |
| `chickens_flee_from_mobs` | `true` |

**Active:** MAT passive flee/sneak changes. **Disabled:** all other groups.
**Invariants under test:** D (UTD-driven passive fleeing must survive).
**Expected:** UTD BAND_AVOID flee still fires; MAT alters the vanilla flee gate for a sneaking player.
**Failure:** UTD flee writes suppressed or masked; passive response no longer matches L0 for non-sneaking stimuli.
**Instrumentation:** UTD metrics (passive navigation writes) + manual passive-flee observation.

### L2e — Villager behaviour (separately authorized ownership test)

| Key | Value |
|---|---|
| Base | L1 restricted base, but villager keys turned **on** |
| `villagers_eat_food` | `true` |
| `villagers_have_special_roles` | `true` |

**Active:** MAT villager goals. **Disabled:** all other groups.
**Invariants under test:** **B (villager ownership)** — the single highest-priority ownership test.
**Expected:** MAT adds `VillagerEatItemToHealGoal` / `VillagerSpecificRoleGoal`; UTD `VillageActuator` remains the only *conditioning* owner.
**Failure:** duplicate/competing villager conditioning; `VillageActuator` behaviour masked or overridden; villager AI oscillation.
**Governance:** this profile requires **separate explicit authorization** (the prompt designates villager behaviour as an ownership test only).
**Instrumentation:** `VillageActuator` activity (always-on) vs MAT villager goal observation; per-species counts exclude VILLAGER by design.

---

## 4. Profile matrix (summary)

| Profile | MAT | UTD conditioning | Villager MAT keys | Passive flee key | LOS key | Movement mixins |
|---|---|---|---|---|---|---|
| L0 | absent | on | n/a | n/a | n/a | absent |
| L1 | restricted | on | off | off | off | **active (ungated)** |
| L2a | zombie/skeleton | on | off | off | off | active |
| L2b | LOS/follow | on | off | off | **on** | active |
| L2c | (n/a) | on | off | off | off | **active (cannot isolate)** |
| L2d | passive approach | on | off | **on** | off | active |
| L2e | villager | on | **on** | off | off | active |

---

## 5. Residual risks that configuration cannot remove

1. **Ungated movement control** (`MoveControlMixin`, `BodyControlMixin`) — always active whenever MAT is present (BLK-3).
2. **Ungated combat/projectile/item mixins** — always active (catalogue §4).
3. **Installed-JAR config gap (P3)** — the current installed UTD JAR cannot enable conditioning without a rebuild/repack; the L0/L1/L2 reference cannot be produced from the installed artifact as-is.
4. **Modal active in the installed JAR** (`modal_enabled=true`) — must be pinned (P4).
5. **No master MAT switch** — full isolation requires enumerating every key; unknown/ungated behaviour remains.

These are recorded so no future phase treats a proposed profile as an applied one.
