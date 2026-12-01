# MOBAWARENESS_IMPLEMENTATION_AUDIT.md

**Artifact:** `mobawareness-1.20.4-fabric-1.0.0.jar`
**SHA-256:** `3f0d596d63f37f25a2c956bf580e2e6996256c8c8ffda62f3bda044ca99ed4bd`
Method of inspection: `fabric.mod.json`, `mobawareness.mixins.json`, refmap (`mobawareness-1.20.4-common-common-refmap.json`), `javap`, and read-only CFR 0.2.1 decompilation of the JAR.

Tag legend: `[VERIFIED]` (from JAR/UTD source) · `[DOCUMENTED]` (authoritative docs) · `[INFERRED]` · `[UNTESTED]` (needs a live session).

---

## 1. Mixin surface — the exact modification mechanism

All four mixins are declared in `mobawareness.mixins.json` with `required=true`, `compatibilityLevel=JAVA_17`. `[VERIFIED]`

| Mixin class | Target class (intermediary) | Injected member(s) | Point |
|-------------|-----------------------------|--------------------|-------|
| `dev.domkss.mobawareness.mixin.MonsterGoalMixin` | `class_1308` = `HostileEntity` | `<init>` | `@Inject` at `TAIL` |
| `dev.domkss.mobawareness.mixin.LivingEntityMixin` | `class_1309` = `LivingEntity` | `method_5623` (checkFallDamage), `method_5728` (setSprinting) | hooks to observe player falling / sprinting |
| `dev.domkss.mobawareness.mixin.PlayerMixin` | `class_1657` = `PlayerEntity` | `method_7324` (attack), `method_18866` (eatFood) | hooks to observe combat / eating |
| `dev.domkss.mobawareness.mixin.ServerPlayerGameModeMixin` | `class_3225` = `ServerPlayerGameMode` | `method_14266` (destroyBlock), `method_14262` (useItemOn) | hooks to observe mining / block placement |

Refmap-verified signatures (verbatim from `mobawareness-1.20.4-common-common-refmap.json`) `[VERIFIED]`:

```
MonsterGoalMixin.<init>      -> Lnet/minecraft/class_1308;<init>(Lnet/minecraft/class_1299;Lnet/minecraft/class_1937;)V
LivingEntityMixin.checkFallDamage -> Lnet/minecraft/class_1309;method_5623(DZLnet/minecraft/class_2680;Lnet/minecraft/class_2338;)V
LivingEntityMixin.setSprinting    -> Lnet/minecraft/class_1309;method_5728(Z)V
PlayerMixin.attack           -> Lnet/minecraft/class_1657;method_7324(Lnet/minecraft/class_1297;)V
PlayerMixin.eat              -> Lnet/minecraft/class_1657;method_18866(Lnet/minecraft/class_1937;Lnet/minecraft/class_1799;)Lnet/minecraft/class_1799;V
ServerPlayerGameModeMixin.destroyBlock -> Lnet/minecraft/class_3225;method_14266(Lnet/minecraft/class_2338;)Z
ServerPlayerGameModeMixin.useItemOn    -> Lnet/minecraft/class_3225;method_14262(...)Lnet/minecraft/class_1269;
```

### 1.1 The core mechanism — competing goal injection `[VERIFIED]`

`MonsterGoalMixin` (decompiled) injects at the **tail of the vanilla `HostileEntity` constructor** and adds goals to the vanilla goal selector:

```java
@Mixin(value = { class_1308.class })                 // HostileEntity
public abstract class MonsterGoalMixin {
  @Final @Shadow protected class_1355 field_6201;     // goalSelector

  @Inject(method = {"<init>"}, at = { @At("TAIL") })
  private void mobawareness$addCustomGoals(CallbackInfo ci) {
    class_1308 self = (class_1308) this;
    if (!(self instanceof class_1588)) return;        // Monster only
    class_1588 monster = (class_1588) self;
    ModConfig cfg = MobAwarenessMod.modConfig;
    String mobId = Registries.ENTITY_TYPE.getId(monster.getType()).toString();

    if (cfg.isArtificialLightAttractionEnabled() && cfg.isArtificialLightAttractionEnabledForMob(mobId))
      this.field_6201.method_6277(cfg.getArtificialLightAttractionGoalPriority(),
                                  new AttractedToArtificialLightGoal(monster, cfg));
    if (cfg.isPlayerSoundTrackingEnabled() && cfg.isPlayerSoundTrackingEnabledForMob(mobId))
      this.field_6201.method_6277(cfg.getPlayerSoundAttractionGoalPriority(),
                                  new AttractedToPlayerSoundGoal(monster, cfg, PlayerSoundTracker.get()));
    if (cfg.isBaseRaidEnabled() && cfg.isBaseRaidEnabledForMob(mobId))
      this.field_6201.method_6277(cfg.getBaseRaidGoalPriority(), new BaseRaidGoal(monster, cfg));
  }
}
```

Mappings: `class_1355` = `GoalSelector`, `method_6277` = `GoalSelector.add(int priority, Goal goal)`, `class_1588` = `Monster`. `[VERIFIED]`

**Consequence.** MobAwareness adds a *new AI goal layer* into the same vanilla `GoalSelector` that vanilla AI (and therefore UTD's "vanilla-AI-authoritative" assumption) relies on. The goals are added to **every `Monster`** (zombies, skeletons, spiders, endermen, witches, creepers-but-disabled-by-default, etc.), i.e. it is **unconditional on constructor** apart from the config/per-mob gates. There is no UTD-side arbitration point. `[VERIFIED]`

---

## 2. Behaviour-by-behaviour implementation

### 2.1 Hostile mob response to artificial light
Goal: `dev.domkss.mobawareness.goals.AttractedToArtificialLightGoal extends class_1352 (Goal)`. `[VERIFIED]`

| Property | Value | Tag |
|----------|-------|-----|
| Target source | block tag `c:artificial_light_sources` | `[VERIFIED]` |
| Minimum light emission | `MIN_LIGHT_EMISSION = 7` | `[VERIFIED]` |
| Default goal priority | `8` (`artificialLightAttractionGoalPriority`) | `[VERIFIED]` |
| Move speed | `0.8` | `[VERIFIED]` |
| Search radii | horizontal `32`, vertical `12` | `[VERIFIED]` |
| Cadence constants | search `40` ticks, list refresh `80`, repath `20`, LOS check `5`, min/max dwell `30`/`100`, max stays before switch `3`, recent-memory `5` | `[VERIFIED]` |
| Controls | `MOVE`, `LOOK` (`class_1352$class_4134.field_18405/…06`) | `[VERIFIED]` |
| Vanilla interaction | `canStart()` returns false while the mob already has a target (`method_5968() != null`) and in the client world; it drives the mob with `navigation.startMovingTo` (repath cadence 20) | `[VERIFIED]` |

### 2.2 Detection/investigation of player-generated sounds
Goal: `AttractedToPlayerSoundGoal`; recorder `sound.PlayerSoundHooks` + `sound.PlayerSoundTracker`. `[VERIFIED]`

| Property | Value | Tag |
|----------|-------|-----|
| Default goal priority | `7` | `[VERIFIED]` |
| Move speed | `1.0` | `[VERIFIED]` |
| Search radii | horizontal `22`, vertical `8` | `[VERIFIED]` |
| Max investigated sound age | `80` ticks | `[VERIFIED]` |
| Sound types | `MINING`, `BLOCK_PLACING`, `SPRINTING`, `FALLING`, `EATING`, `COMBAT` (enum `PlayerSoundType`) | `[VERIFIED]` |
| Loudness weights | mining/placing `1.25`, sprint/fall/eat `0.85`, combat `1.75`; min retained loudness `0.1` | `[VERIFIED]` |
| Tracker retention | max age `160` ticks, max `128` entries per dimension | `[VERIFIED]` |
| Tracker storage | singleton, `ConcurrentHashMap<RegistryKey<World>, Deque<SoundHit>>` | `[VERIFIED]` |

### 2.3 Responses to mining / placing / sprinting / falling / eating / combat
Implemented as **event capture on the player side** via `PlayerMixin`, `LivingEntityMixin`, `ServerPlayerGameModeMixin` (see §1), which feed `PlayerSoundHooks` → `PlayerSoundTracker`. There is **no** change to the player's own movement; the hooks are observational and only record a "sound ping" for mobs to investigate. Each sound type has an individual config toggle (§3). `[VERIFIED]`

### 2.4 Gathering/approach around occupied bases
Goal: `BaseRaidGoal extends Goal`. `[VERIFIED]`

| Property | Value | Tag |
|----------|-------|-----|
| Default priority | `4` | `[VERIFIED]` |
| Speed | `0.8` | `[VERIFIED]` |
| Distance band | min `32`, max `64` blocks from base | `[VERIFIED]` |
| Cooldown after losing interest | `200` ticks | `[VERIFIED]` |
| Gating | only at night (`level.isNight()`), only when a player is present at the base | `[VERIFIED]` |
| Controls | `MOVE` | `[VERIFIED]` |
| Base discovery | `findNearestPlayerBase()` + `isPlayerAtBase()` | `[VERIFIED]` |

### 2.5 Per-species configuration
`ModConfig` is a `jconfiglib` `@ConfigField` class loaded by `MobAwarenessMod.init()` from `config/MobAwareness.yaml`. It provides **per-feature master toggles** plus **per-mob disable lists**:
- `artificialLightAttractionDisabledMobs` (default `["minecraft:creeper"]`)
- `playerSoundTrackingDisabledMobs` (default `["minecraft:creeper"]`)
- `baseRaidDisabledMobs` (default `["minecraft:creeper"]`)

All three features default to `enabled = true`. Blocked-mob matching is by entity-type id (`minecraft:zombie`, `minecraft:skeleton`, …). `[VERIFIED]`

### 2.6 Navigation, target selection, sensing, goal scheduling
- Navigation: the three goals call vanilla `Navigation.startMovingTo` on their own timers (repath every 20 ticks for the light goal). `[VERIFIED]`
- Target selection: light/sound/base goals each independently select a destination; each `canStart()` yields while the mob already has a vanilla attack target (`method_5968() != null`), so they bias *idle* monsters. `[VERIFIED]`
- Sensing: block-state light query (light-emission ≥ 7, `c:artificial_light_sources` tag), a per-dimension ring buffer of player sounds, and a base-position lookup. `[VERIFIED]`
- Goal scheduling: injected at **fixed priorities 8 / 7 / 4** into the vanilla `GoalSelector`; there is no wrapping or replacement of vanilla goals — they are **added alongside** vanilla goals. `[VERIFIED]`

---

## 3. Vanilla entities affected and goal disposition

| Question | Answer | Tag |
|----------|--------|-----|
| Which vanilla entities are affected? | Every instance of `Monster` (`class_1588`) — includes zombie, skeleton (+stray), spider, enderman, witch, drowned, husk, phantom, etc. Creeper is excluded from all three behaviours by default via the disable lists, but *not* structurally excluded. | `[VERIFIED]` |
| Are vanilla goals added, replaced, wrapped or modified? | **Added** (three new goals). No vanilla goal is replaced, wrapped, or removed by MobAwareness. | `[VERIFIED]` |
| Mechanism? | Mixin `@Inject` at `HostileEntity.<init>` TAIL + `GoalSelector.add(...)`, plus player-side observational mixins. | `[VERIFIED]` |
| Custom goals? | Yes — three custom `Goal` classes. | `[VERIFIED]` |
| Direct AI manipulation? | Not of vanilla goals; only insertion into the shared selector and navigation writes from the new goals. | `[VERIFIED]` |

---

## 4. Can its configuration disable individual overlapping behaviours?

Yes, at feature granularity, and per-mob:
- `artificialLightAttractionEnabled` (bool) + `artificialLightAttractionDisabledMobs` (list)
- `playerSoundTrackingEnabled` (bool) + `playerSoundTrackingDisabledMobs` (list) + per-source toggles (`playerSoundMiningEnabled`, `…BlockPlacingEnabled`, `…EatingEnabled`, `…SprintingEnabled`, `…FallingEnabled`, `…CombatEnabled`)
- `baseRaidEnabled` (bool) + `baseRaidDisabledMobs` (list)

With the three master toggles set to `false`, **no goals are added** (the `if` guards in `MonsterGoalMixin` short-circuit). `[VERIFIED]`
There is **no** per-behaviour priority-only or per-dimension disable, and **no** "disable for UTD-conditioned species while keeping it for others" switch beyond the shared per-mob list. `[VERIFIED]`

---

## 5. Coexistence with UTD's conditioning (static assessment)

UTD conditions exactly `ZOMBIE` (movement speed) and `SKELETON` (attack speed) among hostiles; it does **not** add goals, does **not** set targets, and writes navigation only on the *edge* or when vanilla navigation is idle (`MobConditioningEngine.shouldWriteNavigation`). `[VERIFIED — UTD source]`

Overlaps / conflicts with MobAwareness (detailed in `UTD_OVERLAP_AND_CONFLICT_MATRIX.md`):
1. **Competing goal layer** on the same entities (zombie/skeleton) — MobAwareness inserts goals at priorities 8/7/4 into the same `GoalSelector`. `[VERIFIED]`
2. **Navigation ownership** — MobAwareness' goals repath continuously (every 20 ticks), while UTD deliberately declines to write navigation unless the mob is idle or on an engagement edge. A continuously-busy navigation makes UTD's `isIdle()` write-eligibility rarely true, and MobAwareness may overwrite a UTD corridor target. `[VERIFIED — both sides]`
3. **Attribute-vs-goal interaction** — UTD also raises `GENERIC_MOVEMENT_SPEED`/`GENERIC_FOLLOW_RANGE` (bounded additions); MobAwareness moves the mob via its own paths at fixed speeds. The two force different intents on the same mob. `[INFERRED]`
4. No conflicts from MobAwareness on cow/sheep/pig (it targets `Monster` only). `[VERIFIED]`

## 6. Integration API

There is **no public integration API**. All classes are in `dev.domkss.mobawareness.*`; the only external surface is the YAML config file and the ModMenu GUI. The `suggests` entries (`quantumtools`, `keepequipped`, `shieldedzombies`) are other mods, not APIs. `[VERIFIED]`
The ARR licence forbids deriving an adapter from its source. `[VERIFIED]`

---

## 7. Verdict (MobAwareness)

- Mechanism: **adds three competing AI goals to every `Monster`** at the tail of the vanilla constructor, plus player-action observation hooks. `[VERIFIED]`
- Directly relevant to UTD's conditioned hostiles (zombie, skeleton). `[VERIFIED]`
- Therefore it can **undermine UTD's vanilla-AI-authoritative architecture** via goal injection + continuous navigation repathing (exact mechanism in `INTEGRATION_RECOMMENDATION.md` §3). `[VERIFIED]`
- Loader floor `>=0.19.3` is above UTD's declared `0.15.10`. `[VERIFIED]`
- Licence ARR: not adoptable as a source-level integration; binary-only. `[VERIFIED]`
- Runtime behaviour under UTD: `[UNTESTED]`.
