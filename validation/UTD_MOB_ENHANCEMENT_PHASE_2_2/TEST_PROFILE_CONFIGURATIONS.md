# Test Profile Configurations
## Phase 2.2 Gate E

Selected enhancement candidate: **MAT 1.6.4** (`mob-ai-tweaks-1.6.4-1.20.4.jar`)

---

## Profile inventory

| Profile | Config file | MAT installed? | UTD conditioning | Features active |
|---|---|---|---|---|
| L0 | configs/L0_utd_baseline.properties | NO | ENABLED | UTD only |
| L1 | configs/L1_mat_restricted.txt | YES | ENABLED | All configurable features disabled |
| L2a | configs/L2a_hostile_ai.txt | YES | ENABLED | Hostile sit + melee jump only |
| L2b | configs/L2b_targeting_detection.txt | YES | ENABLED | line_of_sight_rework only |
| L2c | configs/L2c_movement_control.txt | YES | ENABLED | Same as L1 — measures ungated MoveControlMixin |
| L2d | configs/L2d_passive_animals.txt | YES | ENABLED | Passive animal features only |
| L2e | configs/L2e_villagers_RESERVED.txt | — | — | RESERVED — separate authorization required |

---

## L0 — UTD baseline

No enhancement mod installed. UTD test build only.
Key configuration: `mob_conditioning_enabled=true`, `modal_enabled=false`.
VillageActuator runs independently of mob_conditioning_enabled — will be observed.

**Purpose:** Establish UTD-only baseline for all conditioning metrics.

---

## L1 — UTD + MAT restricted

MAT installed with ALL configurable features explicitly disabled.
Configuration file: `configs/L1_mat_restricted.txt` → deployed to `mob-ai-tweaks/general_config.txt`.

Explicitly disabled (direct evidence from bytecode-extracted config key list):
- `villagers_eat_food=false` ✅
- `villagers_have_special_roles=false` ✅
- `sneak_to_approach_animals=false` ✅
- `line_of_sight_rework=false` ✅
- `crazyMobs=false` ✅
- All 60+ other configurable feature keys set to false/0

**Residual risk — MoveControlMixin (ungated):**
MAT's `MoveControlMixin` is applied unconditionally at load time. It cannot be disabled by any configuration key. Any deviation in navigation write counts between L0 and L1 that persists with all features disabled is attributable to this mixin. This is not a failure of the configuration system — it is a known architectural constraint of MAT 1.6.4.

---

## L2a — Hostile AI

L1 baseline + `hostile_mobs_can_sit=true`, `hostile_mobs_sitting_can_be_startled=true`, `melee_mobs_jump_to_reach=true`.

**Purpose:** Isolate basic hostile AI goal additions. Measure whether added goals produce extra navigation writes or conditioning interference.

---

## L2b — Targeting and detection

L1 baseline + `line_of_sight_rework=true`.

**Purpose:** Isolate targeting / LOS changes. Measure effect on UTD interpretation lookups and conditioning decisions.

---

## L2c — Movement control

Configuration is identical to L1. This profile is a measurement designation, not a new feature enable.

**Purpose:** Attribute any L0→L1 navigation write delta to MoveControlMixin specifically. Because all other features are disabled, any observed movement difference between L0 and L2c is caused only by the ungated MoveControlMixin.

**Caution:** This cannot be isolated further. MoveControlMixin cannot be disabled via configuration. A claim that MoveControlMixin has zero effect can only be established if L2c navigation writes equal L0 navigation writes.

---

## L2d — Passive animals

L1 baseline + chicken/sniffer/animal approach features enabled.

**Purpose:** Measure whether MAT's passive-animal changes interfere with UTD's conditioning of cow/sheep/pig (the primary passive conditioned species).

---

## L2e — Villagers (RESERVED)

Reserved. Requires separate Phase 2.3 authorization before execution. The UTD VillageActuator interacts with villager conditioning independently of mob_conditioning_enabled. Installing competing villager goal classes (VillagerEatItemToHealGoal, VillagerSpecificRoleGoal) requires a dedicated test run with explicit acceptance criteria.
