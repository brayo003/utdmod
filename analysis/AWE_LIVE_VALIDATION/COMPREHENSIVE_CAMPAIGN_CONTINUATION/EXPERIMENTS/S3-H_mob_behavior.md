# S3-H — Individual actuator coverage: `mob_behavior` (General Mobs conditioning)

**Batch:** COMPREHENSIVE_CAMPAIGN_CONTINUATION (batch 3g)
**Date:** 2026-12-05 (session `2026-12-05T15-36-33`)
**World:** `world_run1_s3b` · **Build:** `utdmod-1.4.0-road-ecology` (sha256 `c62004a8…cd7605`, server==client==build)
**Sites:** live `mob_behavior` dispatch captured world-wide; control mobs summoned near `AWEAgent` (3032,80,2984, region identity=10)
**Governing spec:** `check.txt` §5 (all eight registered actuators need explicit trigger + live-output evidence;
"do not claim an actuator works merely because it registered") · Campaign V2 S5-E/S5-F (L1359–L1419)
**Evidence:**
- LIVE OBSERVED — 1,098,505 `mob_behavior` actuator-invocation records this session, **100 % `NO_CHANGE`**
- LIVE OBSERVED — summoned cow/zombie/skeleton attribute dumps carry **no UTD modifiers**
- NOT VERIFIED — the *enabled* (conditioning) output path (switch is off in the deployed artifact; see §Blocked)
**Raw:** `RAW/s3h_mob_behavior.txt`

## Source / trigger / threshold / output map (mandatory S5-E pre-step)

| Aspect | Value | Source |
|---|---|---|
| Registry key | `"mob_behavior"` | [MobBehaviorActuator.java L40-L43](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/MobBehaviorActuator.java#L40-L43) |
| Registration | `FieldActuatorRegistry.initialize()` registers `new MobBehaviorActuator()` (8/8 actuators) | [FieldActuatorRegistry.java L69-L79](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java#L69-L79) |
| Dispatch | `FieldActuatorRegistry.actuateAll()` runs every registered actuator per interpreted, loaded chunk each actuator cycle (5-tick UTD cadence) | [FieldActuatorRegistry.java L25-L67](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java#L25-L67) |
| **Gate (master switch)** | `MobConditioningConfig.enabled` ← property `mob_conditioning_enabled` (default **false**), loaded from **classpath** `utd-mod-config.properties` at mod init | [MobConditioningConfig.java L26-L31](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningConfig.java#L26-L31) · [UTDMod.java L168-L189](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/UTDMod.java#L168-L189) |
| Disabled outcome | `NO_CHANGE` — short-circuits **before any world access** (zero conditioning work) | [MobConditioningService.java L90-L93](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningService.java#L90-L93) |
| Enabled trigger | approved species only (COW/SHEEP/PIG/ZOMBIE/SKELETON), resolved by exact `EntityType`; all other mobs untouched | [SpeciesConditioning.java L62-L74](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/SpeciesConditioning.java#L62-L74) |
| Hysteresis bands | passive flee .65/.55, migrate .55/.45, explore .45/.35, breed .55/.45 & .45/.35, wander .02/.01; hostile stress .50/.40, conflict .55/.45, territory .30/.20, modal .40/.30 | [MobConditioningEngine.java L44-L55](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningEngine.java#L44-L55) |
| **Output** (hostile) | bounded attribute modifiers, fixed UUIDs: `utd_stress_speed` (MOVEMENT_SPEED, zombie), `utd_stress_attack_speed` (ATTACK_SPEED, skeleton), `utd_stress_follow` (FOLLOW_RANGE); caps 0.15 / 0.50 / 12.0; explicit **removal** when the band is left | [MobConditioningService.java L213-L244](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningService.java#L213-L244) |
| **Output** (passive) | corridor navigation preference (edge-triggered; never overrides an in-progress vanilla path) + breeding-cooldown lift (`setBreedingAge(0)`) | [MobConditioningService.java L160-L208](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningService.java#L160-L208) |
| Vanilla authority | never sets/clears a vanilla target; attribute modifiers are temporary and vanish with the entity | MobBehaviorActuator class doc L18-L28 |

## What was observed (live)

### 1. Dispatch / reachability — PASS
The actuator is **registered *and* dispatched** (not merely registered): the current session's
`experiment.jsonl` contains **1,098,505** `actuator_invocation` records with `"actuator":"mob_behavior"`,
every one reporting `"observed_outcome":"NO_CHANGE"`. Sample record:

```json
{"event":"actuator_invocation","tick":5,"chunk":{"x":-30,"z":24},"actuator":"mob_behavior",
 "intent":"NO_CHANGE","reason":"ambient","observed_outcome":"NO_CHANGE","execution_time_ns":22519}
```

### 2. Disabled-path control (S5-E steps 1–3) — PASS
The deployed artifact has `mob_conditioning_enabled=false` (§Blocked confirms there is no live toggle).
Summoned one approved passive (cow), one approved hostile (zombie), one approved hostile (skeleton) next to
the player and inspected their attributes after more than one conditioning cycle:

| species | `/data get entity … Attributes` | `Modifiers` present? |
|---|---|---|
| cow | `[{Base: 0.20000000298023224d, Name: "minecraft:generic.movement_speed"}]` | **no** |
| zombie | `[{Base: 0.23000000417232513d, Name: "minecraft:generic.movement_speed"}]` | **no** |
| skeleton | `[{Base: 0.25d, Name: "minecraft:generic.movement_speed"}]` | **no** |

Full zombie NBT confirmed `has_Modifiers=False`. **No UTD attribute modifier (and no UUID from
`MobConditioningService`) was present on any approved species** → the conservative default preserves
vanilla behaviour exactly. (Test entities were removed: `kill @e[tag=utds3h]` → 3 killed.)

## Why the *enabled* path is BLOCKED (class G — harness/config gate)

Exercising the conditioning output requires `MobConditioningConfig.enabled == true`. That value is read
**once, at mod init, from the classpath resource** `utd-mod-config.properties` embedded in the deployed
JAR ([UTDMod.java L170-L184](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/UTDMod.java#L170-L184)):

- The JAR's embedded value is `mob_conditioning_enabled=false` (line 109) and the loaded server/client
  JARs hash-match the build artifact (`c62004a8…cd7605`).
- There is **no external override file** and **no live command** that toggles the switch
  (grep: only the test seam `MobConditioningConfig.setEnabled` and the unit test reference it).
- Enabling it would require editing the resource and **rebuilding/redeploying the JAR**, producing a
  different artifact hash. That is a source/artifact change during evidence collection and is outside the
  current authorization boundary (which forbids modifying thresholds/defaults or substituting a JAR that
  does not match the verified source state).

Consequently the S5-E acceptance items *"Enabled: correct modifier appears"*, *"modifier removed when
entity leaves"* and *"no accumulation across cycles"* — and the whole of S5-F (mob causal chain) — are
**NOT EXERCISED** in this batch.

## Verdict

| sub-criterion | verdict | evidence |
|---|---|---|
| Registered + dispatched (trigger occurred) | **PASS** | 1,098,505 invocation records |
| Disabled default: no UTD modifiers on any mob | **PASS** | live attribute dumps, no `Modifiers` |
| Enabled conditioning output (modifier applied / removed / no accumulation) | **BLOCKED** (class G) | switch off in deployed artifact; no live toggle; flipping needs a rebuild outside authorization |
| Mob causal chain (S5-F) | **NOT EXERCISED** | depends on the enabled path |

**Overall: `mob_behavior` = PARTIAL — dispatch + safe-default PASS, conditioning output BLOCKED.**

## Occurrence notes (per the whole-run fidelity requirement)

- **Observability (class E), minor:** `/data get entity <target> Attributes` returned only the
  `minecraft:generic.movement_speed` entry for each summoned mob (no `max_health`/`follow_range` etc.).
  This is a display/serialisation narrowness of the RCON path, not an entity fault — the full entity NBT
  was otherwise coherent (Health, Pos, Brain, Tags all present). No UTD field appeared in any dump.
- **No anomaly / no corruption:** unlike S3-G, no toggling, no invalid host overwrite, no exceptions in
  the window. `mob_behavior` writes nothing while disabled.
- **Storage (informational):** the current session's `experiment.jsonl` is **~3.1 GB** and still growing;
  it holds the dispatch evidence used here. Flagged for the post-analysis prune policy.

## Consequences / next

- `mob_behavior` is the 5th of 8 actuators to receive individual coverage (after S3-G's combined run:
  `resource_regen`, `grass_wear`, `ecological_veg`, `settlement`). Remaining individual actuators:
  `village`, `weather` (weather likely BLOCKED/INCONCLUSIVE per A11), `particle_visual`.
- To upgrade `mob_behavior` from BLOCKED to PASS, the owner must authorize a **config flip**
  (`mob_conditioning_enabled=true`) with a matching rebuild+graceful redeploy, or a dedicated test seam
  exposed at runtime — both are explicit-decision items, not evidence-collection actions.
