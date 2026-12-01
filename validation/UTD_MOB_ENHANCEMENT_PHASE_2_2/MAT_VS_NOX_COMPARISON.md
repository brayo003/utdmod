# MAT vs Nox: Renoxed — Candidate Comparison
## Phase 2.2 Gate A §3.3

**Artifact hashes verified:**
- MAT  `mob-ai-tweaks-1.6.4-1.20.4.jar` SHA-256: `683668a5e7d99125f6f796c94d669fc7f96ab816e1887911284376a4bc6503d3` ✅ matches Phase 2.1 record
- Nox  `nox-2.7.1+1.20.4.jar`            SHA-256: `3087d43dfa89cf5f14e76f850d4eaaa4ac4c584eeb9b86663ea1a3e43bbe4eb9`

---

## Criterion-by-criterion comparison

### 1. Fabric 1.20.4 compatibility — MANDATORY
| | MAT | Nox |
|---|---|---|
| fabric.mod.json minecraft field | `~1.20.4` | `1.20.X` |
| Result | **PASS** | **PASS** |

### 2. Fabric Loader 0.18.1 compatibility — MANDATORY
| | MAT | Nox |
|---|---|---|
| Declared minimum loader | `>=0.15.11` | `>=0.14.6` |
| Installed: Fabric Loader 0.18.1 | ✅ satisfies >=0.15.11 | ✅ satisfies >=0.14.6 |
| Result | **PASS** | **PASS** |

> **MAT note:** Requires 0.15.11+. The existing instance uses 0.18.1, which satisfies this.

### 3. Additional dependencies
| | MAT | Nox |
|---|---|---|
| Beyond Fabric Loader/API | fabric-api (already installed) | **midnightlib >=1.4.1** (NOT installed) |
| Result | **PASS** | **CONDITIONAL** — requires extra dep |

Nox bundles `polymer-core-0.7.6+1.20.4.jar` and `common-protection-api-1.0.0.jar` as nested JARs. These are auto-loaded. midnightlib must be provisioned separately.

### 4. UTD vanilla AI authority — CRITICAL
UTD applies bounded attribute modifiers and navigation writes after the vanilla AI cycle. Any mod that injects unconditional AI goal replacements at a higher priority threatens UTD's actuator authority.

| | MAT | Nox |
|---|---|---|
| Mixin count | 76 (server+client) | 67 (common) |
| Unconditional hostile entity mixins | AbstractSkeletonEntityMixin, AbstractZombieEntityMixin, BlazeEntityMixin, CreeperEntityMixin, DrownedEntityMixin, EndermanEntityMixin, GhastEntityMixin, HostileEntityMixin, HuskEntityMixin, MagmaCubeEntityMixin, PhantomEntityMixin, PiglinEntityMixin, PillagerEntityMixin, RavagerEntityMixin, SkeletonEntityMixin, SpiderEntityMixin, StrayEntityMixin, VexEntityMixin, WardenEntityMixin, WitherEntityMixin, WitherSkeletonEntityMixin, ZombifiedPiglinEntityMixin (22 hostile entities) | AbstractSkeletonEntityMixin, BlazeEntityMixin, CreeperEntityMixin, DrownedEntityMixin, EndermanEntityMixin, EndermiteEntityMixin, EvokerEntityMixin, GhastEntityMixin, GuardianEntityMixin, HostileEntityMixin, HuskEntityMixin, MagmaCubeEntityMixin, PiglinEntityMixin, PillagerEntityMixin, ShulkerEntityMixin, SilverfishEntityMixin, SlimeEntityMixin, SpiderEntityMixin, StrayEntityMixin, VindicatorEntityMixin, WitchEntityMixin, WitherEntityMixin, WitherSkeletonEntityMixin, ZombieEntityMixin, ZombifiedPiglinEntityMixin (25 hostile entities) |
| Configurable off (most hostile AI)? | YES — most features have per-key switches in general_config.txt | YES — most features have MidnightConfig boolean switches |
| Result | **ACCEPTABLE** (with restrictions applied) | **ACCEPTABLE** (with restrictions applied) |

### 5. Navigation and movement-control interference — CRITICAL
| | MAT | Nox |
|---|---|---|
| MoveControlMixin present | YES — `com.notunanancyowen.mixin.MoveControlMixin` | YES — `net.scirave.nox.mixin.MoveControlMixin` |
| Configurable off? | **NO** — no corresponding config key in general_config.txt | **NO** — no corresponding NoxConfig field |
| Impact on UTD navigation writes | RESIDUAL RISK — unconditional at load time | RESIDUAL RISK — unconditional at load time |
| Result | **FAIL** (unconditional; residual risk must be documented in L2c) | **FAIL** (unconditional; residual risk must be documented in L2c) |

Both candidates share this identical limitation. Neither can be isolated from MoveControlMixin impact.

### 6. Attribute modifier compatibility — CRITICAL
| | MAT | Nox |
|---|---|---|
| Modifies hostile mob attributes unconditionally | YES — HostileEntityMixin + per-entity classes | YES — HostileEntityMixin + per-entity classes |
| Can disable per-species | YES — per config key (e.g. crazyMobs=false) | YES — per NoxConfig boolean |
| Clashes with UTD's bounded modifier application | LOW when crazyMobs=false / equivalents disabled | LOW when per-species buffs disabled |
| Result | **ACCEPTABLE** with restricted config | **ACCEPTABLE** with restricted config |

### 7. Passive animal behaviour compatibility — HIGH
| | MAT | Nox |
|---|---|---|
| ChickenEntityMixin | YES — chickens flee from mobs, shed feathers | NO |
| SnifferEntityMixin | YES — sniffer rework | NO |
| Cow, Sheep, Pig mixins | NO | NO |
| Result | **RISK** (chickens affected; configurable off via chickens_flee_from_mobs=false, chickens_shed_feathers=false) | **PASS** — no passive animal mixins at all |

**NOX IS BETTER HERE.**

### 8. Villager ownership compatibility — HIGH
| | MAT | Nox |
|---|---|---|
| VillagerEntityMixin | YES — VillagerEatItemToHealGoal, VillagerSpecificRoleGoal | NO |
| villagers_eat_food default | true | N/A |
| villagers_have_special_roles default | true | N/A |
| Impact on UTD VillageActuator | RISK — competing goal injection | **NONE** |
| Result | **RISK** (configurable off; must be explicitly disabled) | **PASS** — villagers not modified |

**NOX IS BETTER HERE.**

### 9. Configuration isolation — HIGH
| | MAT | Nox |
|---|---|---|
| Config system | Text file (general_config.txt) + blacklist txt files | MidnightConfig (JSON/file-based, in-game GUI) |
| Granularity | Per-feature boolean + some int/float values | Per-feature boolean + numeric fields |
| All UTD-conflicting features disableable? | YES except MoveControlMixin | YES except MoveControlMixin |
| Result | **PASS** (with explicit disables) | **PASS** (with explicit disables) |

### 10. Server-side reliability — HIGH
| | MAT | Nox |
|---|---|---|
| environment | `*` | `*` |
| Server mixin array | 76 common mixins | 67 common mixins, all execute server-side |
| Result | **PASS** | **PASS** |

### 11. Licence and redistribution — HIGH
| | MAT | Nox |
|---|---|---|
| Licence | MIT | MPL-2.0 |
| Private test use | Permitted | Permitted |
| Result | **PASS** | **PASS** |

### 12. Useful additional behaviours — SECONDARY
| | MAT | Nox |
|---|---|---|
| Scope | Broad hostile AI, boss reworks, Allay rework, ranged mobs, Sniffer, villagers, chickens | Broad hostile AI, block-breaking, spawning, attribute buffs, creeper pounce, auras |
| UTD-complementary hostile behaviours | ranged_mobs_reposition, melee_mobs_jump_to_reach, skeleton_sniper_AI | mobXray (disable=vanilla), monsterRangeMultiplier, noFriendlyFire |
| Passive/villager risk | MEDIUM (chickens, villagers modified) | LOW (neither modified) |

---

## Summary scorecard

| Criterion | Importance | MAT | Nox |
|---|---|---|---|
| Fabric 1.20.4 compat | Mandatory | PASS | PASS |
| Loader 0.18.1 compat | Mandatory | PASS | PASS |
| UTD vanilla AI authority | Critical | ACCEPTABLE | ACCEPTABLE |
| Navigation/movement-control | Critical | FAIL (MoveControlMixin ungated) | FAIL (MoveControlMixin ungated) |
| Attribute modifier compat | Critical | ACCEPTABLE | ACCEPTABLE |
| Passive animal compat | High | RISK (chickens/sniffer) | **PASS** |
| Villager ownership compat | High | RISK (goal injection) | **PASS** |
| Configuration isolation | High | PASS | PASS |
| Server-side reliability | High | PASS | PASS |
| Licence | High | PASS | PASS |
| Additional deps | Practical | PASS | CONDITIONAL (midnightlib) |

**Nox wins on 2 of the 3 High criteria where the candidates differ.**
MAT has a practical advantage in requiring no additional dependency.
Both share the identical MoveControlMixin ungated residual risk.
