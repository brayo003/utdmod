# WP2 — Third-Party Integration Audit

**Scope:** every companion adapter that crosses the UTD boundary, with exact artifact identity,
the `UTD state/event → adapter → external API/consumer → behaviour` chain, S5 coverage
(including amendments F and G), missing-mod behaviour and init-failure containment.
**Mode:** source inspection + static structure only; no Minecraft, no companion runtime.

## 1. Exact third-party identities

There are **three** runtime companion integrations, plus one harness-only dependency. The deepest
adapter chain (state + actuation + objective evaluation) is **JustQuests**; it is therefore the
primary WP2 subject, but Scriptor and Jade are audited to the same standard.

| Role | Mod / library | Exact artifact | Version | Mod id | SHA-256 |
|---|---|---|---|---|---|
| Primary adapter chain | JustQuests | `assets/JustQuests-fabric-1.20.4-0.5.3.jar` | `0.5.3` | `justquests` | `a082dd3c…2854f2` |
| Spell adapter | Scriptor | `assets/scriptor-1.2.1-1.20.4-fabric-sgd.jar` | `1.2.1` | `scriptor` | `730d23d0…c668ad` |
| Tooltip adapter | Jade | `assets/Jade-1.20.4-fabric-13.3.1.jar` | `13.3.1` | `jade` | `1e1356fb…e654da` |
| Scriptor compile dependency | Architectury | `assets/architectury-11.1.17-fabric.jar` | `11.1.17` | `architectury` | `0762da4c…e04903` |
| Harness only (not an adapter) | Baritone API | `/home/lenovo/Git/baritone-api-fabric-1.10.4.jar` | `1.10.4` | n/a | `13e4928c…0ae65` |

These are the files named by `build.gradle` and `gradle.properties`. `fabric.mod.json` declares
them under `suggests`, never `depends`; the only hard dependencies are Minecraft, Fabric Loader and
Fabric API.

## 2. Global loading strategy

| Stage | Mechanism | Failure behaviour |
|---|---|---|
| Mod init | `UTDMod.onInitialize` calls companion-free `IntegrationManager.registerOptionalIntegrations()` | Never throws into UTD startup |
| Presence test | `FabricLoader.getInstance().isModLoaded(modId)` inside `try/catch(Throwable)` | Loader absent (unit tests) → `false` |
| Class load | `Class.forName(integrationClassName)` only when present | `NoClassDefFoundError` impossible when absent; caught if present-but-broken |
| Registration | reflective `register()` | `catch(Throwable)` logs `[UTD] optional integration '<class>' failed to register: …` and continues |
| Jade | Fabric `jade` entrypoint resolved by Jade itself | UTD main entrypoint never references `snownee.jade` |
| Server lifecycle | `SERVER_STARTED` → `IntegrationSourceRegistry.resyncPublicRegistry()`; `SERVER_STOPPING` → clear event subscriptions, actuation outcomes and source registrations | Same-JVM reload cannot leave a half-registered source |

This design means a missing companion costs nothing (no class resolution) and a broken companion
degrades to “integration off”, not “UTD fails to start”.

## 3. Adapter chain matrix

### 3.1 JustQuests (primary)

| Direction | UTD side | Adapter | External API | Consumer / behaviour |
|---|---|---|---|---|
| State → quest | `UTDEnvironmentApi.snapshot(world,pos)` + `UTDStateProvider.serverThreadProvider().getEcology(world,pos)` | `UTDJustQuestsIntegration.PlayerContext` (lazy, per player) | `QuestProgressService.advance(player, fn)` | Four objective types advance |
| State → objective | `EnvironmentSnapshot`, `EcologySnapshot` | `UTDRegionStateObjective`, `UTDSubstrateConditionObjective`, `UTDSuccessionObjective`, `UTDDiscoverRegionObjective` | `QuestObjective.amount(...)` | Returns `0` unless the condition holds; foreign objectives always `0` |
| Scheduling | `ServerTickEvents.END_SERVER_TICK` | `onEndServerTick` | `DRIVER_INTERVAL_TICKS = 5` | Polls each player at most once per 5 ticks |
| Registration | mod init | `UTDJustQuestsIntegration.register()` | `QuestObjective.register(id, MAP_CODEC)` | Four codecs resolve before quest datapacks decode |
| Actuation | `utdmod:justquests_reward` | `UTDJustQuestsActuationCommand` | `UTDIntegrationActuation.submit(...)` | Substrate sink + ecological disturbance (G-01) |
| Source validation | `IntegrationSourceRegistry` + `SubstrateSourceRegistry` | dual registration | gate rejects `UNREGISTERED_SOURCE` | No unregistered reward source |
| Duplicate reward | — | — | JustQuests progress model | `requiredCount = 1` and monotonic progress; UTD never re-advances a completed objective |

Objective semantics (from source):

- `utdmod:region_state` — optional state, `minAge`, `minMaturity`, `minChunks`, `requireRegion`
  (may be disabled, then any qualifying chunk counts).
- `utdmod:substrate_condition` — every field is a guaranteed minimum; no float equality.
- `utdmod:succession_stage` — stage and/or minimum stage index.
- `utdmod:discover_region` — always requires a real region; cannot be satisfied by an uninitialised
  chunk.

**Idempotency boundary:** UTD owns polling and amount calculation; JustQuests owns progress
persistence and reward dispatch. The source proves monotonic single-count progress, but the actual
reward-once behaviour is a JustQuests runtime property → **RUNTIME_ONLY**.

### 3.2 Scriptor

| Direction | UTD side | Adapter | External API | Consumer / behaviour |
|---|---|---|---|---|
| Registration | mod init | `UTDScriptorIntegration.register()` | `ScriptorRegistry.register(Identifier, Word)` | Four words: `infuse_region`, `tension_response`, `regional`, `region_target` |
| Actuation | `utdmod:scriptor_spell` | `UTDInfuseRegionAction` / `UTDTensionResponseAction` | `UTDIntegrationActuation.submit(...)` | Bounded substrate perturbation |
| Regional read | region snapshot | `UTDRegionalDescriptor` | Scriptor word output | Behaviour differs by region state |
| Target resolution | chunk target | `UTDRegionTargetSubject` | Scriptor subject | Graceful failure when no region |
| Rate limit | `ActuationRateLimiter` | gate step 5 | 5 ticks per source per chunk per dimension | Second cast in window → `RATE_LIMITED` |
| Math | `SpellSubstrateMath` | pure | magnitude/tension scaling | Bounded by `scriptor_max_magnitude` |

Registration is idempotent (`registered` latch) and independently additive in the source registry.
Casting a word requires the Scriptor runtime → **RUNTIME_ONLY**.

### 3.3 Jade

| Direction | UTD side | Adapter | External API | Consumer / behaviour |
|---|---|---|---|---|
| Entity target | `UTDStateProvider` snapshots | `UTDServerDataProvider` | `IWailaCommonRegistration.registerEntityDataProvider` | Server NBT under UTD key |
| Entity display | synchronised NBT | `UTDClientTooltip` | `IWailaClientRegistration.registerEntityComponent` | Tooltip lines |
| Block-entity target | `UTDStateProvider` snapshots | `UTDBlockServerDataProvider` | `registerBlockDataProvider(..., BlockEntity.class)` | Server NBT for any block entity |
| Block display | synchronised NBT | `UTDBlockClientTooltip` | `registerBlockComponent(..., Block.class)` | Tooltip lines |
| Coupling | `EcologicalEndogenousCoupling.signalFromInputs` | `JadeSnapshotCodec` | NBT GM/GD/GS | `Endogenous coupling` section |
| Absent state | availability enums | codec | `UNAVAILABLE` / `UNINITIALIZED` / `CHUNK_UNLOADED` | Never fabricates zeros |
| Missing Jade | `jade` entrypoint not resolved | — | — | Class never loaded; server starts clean |

**Known API limitation:** Jade 13.3.1 only invokes the block data provider when the target has a
block entity. A plain terrain block has no server data channel, so UTD cannot show
server-authoritative values there. This is documented in `UTDJadePlugin` and not hidden by
fabricated client values.

### 3.4 Baritone (not a companion adapter)

Baritone is used only by the live harness to drive mining/building. It is a `modCompileOnly` API
reference and is never loaded by UTD. It has no UTD state/event adapter and no S5 acceptance claim.

## 4. Public API coverage (Amendment F)

| API family | Actual surface | Adapter consumption | Offline verification |
|---|---|---|---|
| State provider | `getSubstrate`, `getSemantics`, `getModal`, `getEcology`, `getEndogenousCoupling`, `getRegion`, `getGlobal` | JustQuests (ecology/environment), Jade (all display families) | Matrices in `STATE_PROVIDER_COVERAGE_MATRIX.md`; live values RUNTIME_ONLY |
| Event provider | `SUCCESSION_CHANGED`, `SUBSTRATE_DISTURBED`, `ACTUATOR_EXECUTED`, `REGION_CREATED`, `REGION_DESTROYED`, `REGION_MERGED`, `REGION_STATE_CHANGED` | S5-G diagnostic listener; internal emitters | `EVENT_PROVIDER_COVERAGE_MATRIX.md`; live delivery RUNTIME_ONLY |
| Actuation provider | 7 typed reasons: `NO_WORLD`, `OFF_THREAD`, `NO_CHUNK`, `CHUNK_UNLOADED`, `UNREGISTERED_SOURCE`, `RATE_LIMITED`, `SINK_REJECTED` | JustQuests reward, Scriptor words | `ACTUATION_REJECTION_COVERAGE_MATRIX.md`; live rejection RUNTIME_ONLY |

Ordering is fixed: source → world → server thread → chunk presence/load → rate limit → sink
validation/apply. `validate()` runs the same chain read-only and does not consume a rate-limit slot;
`submit()` consumes it only after all earlier checks pass. The sink is the sole authority for
magnitude/aspect/dimension bounds and never partially applies an event.

## 5. Mob conditioning (Amendment G, S5-E/F)

Mob conditioning is not a third-party mod; it is a UTD consumer of substrate semantics. The source
defines **seven** bands and their mechanical effects:

| Band | Trigger family | Actual mechanical effect (from source) |
|---|---|---|
| `AVOID` | passive flee / hostile conflict hysteresis | AI goal / navigation away from the chunk; no attribute change |
| `MIGRATE` | passive migration band | navigation target change; no attribute change |
| `EXPLORE` | passive explore band | exploration corridor navigation |
| `BREED` | passive prosperity/stability | lifts an active post-breed cooldown only; never forces breeding |
| `WANDER` | very low pressure | ambient corridor wander |
| `STRESS` | hostile stress band | attribute modifiers `UTD_STRESS_SPEED`, `UTD_STRESS_FOLLOW`, `UTD_STRESS_ATTACK` (ADDITION, stable UUIDs) |
| `MODAL` | hostile modal band (`combativeIntensity ≥ 0.40`) | `UTD_MODAL_SPEED`, `UTD_MODAL_FOLLOW`; scale rises linearly to 1.0 at 1.0 combative |

Modifiers use stable UUIDs and `setModifier` is idempotent: an equal value is left untouched, a
changed value removes then re-adds, and a cleared band removes the modifier. Repeated conditioning
therefore cannot accumulate duplicates. Default `mob_conditioning_enabled = false`. Actual entity
attribute/AI observation is **RUNTIME_ONLY** (S5-E/F).

## 6. S5 coverage map

| Experiment | Subject | Offline status | Remaining live action |
|---|---|---|---|
| S5-A | JustQuests evaluation path + 4 objectives | Source path fully traced; driver cadence/amount/actuation proven structurally | Install quests, stand in/out of qualifying regions, verify advance/no-advance and one reward |
| S5-B | Scriptor 4 words | Registration, source id, rate limit traced | Cast each word; verify magnitude, scaling, region state and graceful failures |
| S5-C | Jade tooltip | Codec/tooltip/registration tested offline | Compare every field to server ground truth; chunk-unloaded/uninitialised; dedicated server without client |
| S5-D | Optional dependency matrix (8) | 4 configurations covered by S1-B; 4 missing (G-14) | Start UTD alone, +Jade, +JustQuests, +Scriptor |
| S5-E | Mob attribute mapping | 7 bands + UUIDs + operations extracted; default-disabled documented | Observe modifiers appear/removed without accumulation |
| S5-F | Mob causal chain | Ecology→semantics→band path traced | Disturb and recover; observe modifier direction and recovery |
| S5-G | Event delivery | 7 event types + emitters mapped | Register listener; trigger each type; verify payload/tick; restart clears |
| S5-H | Source registry enforcement | Gate order + dual registry traced | Submit unregistered and double-within-window; verify typed rejection |

## 7. Findings and caveats

1. **JustQuests is the exact primary third-party mod** for the state/event/actuation adapter chain.
   Its artifact version is `0.5.3` for Minecraft `1.20.4`.
2. `IntegrationManager` gates JustQuests and Scriptor; Jade is gated by its own entrypoint. Both
   patterns are correct for “missing mod must not break UTD”.
3. All init failures are contained by `catch(Throwable)` around reflective registration. No
   companion registration exception can abort UTD startup.
4. The **reward-once** and **modifier-visible** claims are owned by JustQuests/Minecraft runtime and
   cannot be proven offline. They remain RUNTIME_ONLY.
5. The plain-terrain-block Jade data path is impossible through Jade 13.3.1 without a block entity;
   this is an upstream API constraint, not a UTD defect to paper over.
6. S5-D and S5-E/F remain the largest live gaps; see `REMAINING_LIVE_CAMPAIGN_WORK.md`.

## 8. Evidence

- `src/main/java/com/utdmod/integration/IntegrationManager.java`
- `src/main/java/com/utdmod/integration/justquests/*`
- `src/main/java/com/utdmod/integration/scriptor/*`
- `src/main/java/com/utdmod/integration/jade/*`
- `src/main/java/com/utdmod/integration/UTDIntegrationActuation.java`
- `src/main/java/com/utdmod/integration/ActuationRateLimiter.java`
- `src/main/java/com/utdmod/integration/IntegrationSourceRegistry.java`
- `src/main/java/com/utdmod/api/UTDEventType.java`, `ActuationRejectReason.java`, `UTDStateProvider.java`
- `src/test/java/com/utdmod/integration/jade/JadeIntegrationTest.java`
- `PROVENANCE_TABLE.md`
