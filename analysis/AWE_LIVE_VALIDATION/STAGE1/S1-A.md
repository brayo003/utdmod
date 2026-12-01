# S1-A — Server startup and mod initialization

**Stage:** 1 (Runtime smoke tests)
**World:** `WORLD_A` (`world_a`, seed `awe_live_stage1_20261121`)
**Date:** 2026-11-21 (UTC)
**Evidence log:** `runtime/server/logs/S1A_startup.log`
**JAR under test:** `utdmod-1.4.0-road-ecology.jar`, SHA-256
`1da5749a0b31fae0c7b34101dd3b007d3f17f6bf051536b212ff43cf118e1c94`, build id
`20261121_061742`, git `6a997755b235f5bd84590bc8d583b8cd8560973e` (dirty).

---

## Procedure executed

1. Dedicated server launched from `runtime/server` with Fabric Loader 0.18.1
   (Java 17.0.17), `server.jar` 1.20.4, and mods: UTD, Fabric API 0.97.3,
   JustQuests 0.5.3, Scriptor 1.2.1, Architectury 11.1.17, Jade 13.3.1.
2. `start_server.sh logs/S1A_startup.log` (loader classpath includes ASM 9.9 +
   Sponge Mixin 0.8.7 + intermediary 1.20.4).
3. Waited for `Done (…)` ready line.
4. Scanned the log for UTD init, actuator registration, integration status, and
   every `WARN`/`ERROR` line.
5. Queried `/utdserver perf`, `/utdserver ecology`, `/utdserver regions`,
   `/utdserver chunkinfo` over RCON to confirm the runtime is live.

**Deviation:** server runs Fabric Loader 0.18.1 rather than the loader bundled
with `test_server` (0.15.10), because JustQuests declares
`fabricloader >=0.16`. Recorded in `PRE_CAMPAIGN_FINDINGS.md` §9.2. The loader
classpath is assembled from `~/.minecraft/libraries` because the 0.18.1
`fabric-server-launch.jar` is a thin launcher.

---

## Loaded mods (Fabric Loader list)

```
- architectury 11.1.17
- fabric-api 0.97.3+1.20.4
   \-- fabric-transitive-access-wideners-v1 5.0.15+78d798af4f
- fabricloader 0.18.1
   \-- mixinextras 0.5.0
- jade 13.3.1
- java 17
- justquests 0.5.3
   \-- fabric-permissions-api-v0 0.3.1
- minecraft 1.20.4
- scriptor 1.2.1-1.20.4
- utdmod 1.4.0-road-ecology
```

All three companions (JustQuests, Scriptor, Jade) plus Architectury loaded.

---

## UTD initialization messages (log excerpts)

```
[09:56:52] [main/INFO]: [STDOUT]: [UTDMod] Starting initialization...
[09:56:52] [main/INFO]: [STDOUT]: [UTD] modalEnabled = false
[09:56:52] [main/INFO]: [STDOUT]: [UTDMOD_DIAG] terminal: [GLOBAL_FLOW]/20t [REGION]/200t [TENSION_STATE] [EVENT_EFFECT] transitions [STORM] on trigger/end
[09:56:52] [main/INFO]: [UTD] JustQuests integration registered: 4 objectives, reward source=utdmod:justquests_reward
[09:56:52] [main/INFO]: [UTD] Scriptor integration registered: words infuse_region, tension_response, regional, region_target; source=utdmod:scriptor_spell
[09:56:52] [main/INFO]: [STDOUT]: [UTDMod] Mod initialized!
...
[09:57:47] [Server thread/INFO]: Start loading plugin from Jade
[09:57:47] [Server thread/INFO]: Start loading plugin from UTD Mod
[09:57:47] [Server thread/INFO]: [UTD] Jade integration registered: server data provider for entity targets
[09:57:47] [Server thread/INFO]: Done (49.889s)! For help, type "help"
```

The Jade line appears later (server-started phase) because Jade resolves its
`jade` entrypoint during its own plugin load, not during `UTDMod.onInitialize`.

---

## Actuator registry — 8 actuators verified from source

`FieldActuatorRegistry.initialize()` (`src/main/java/com/utdmod/field/FieldActuatorRegistry.java`
lines 69–79) registers exactly eight, and `UTDMod.onInitialize()` invokes it
(`UTDMod.java:100`). IDs read from each class's `getId()`:

| # | ID (source) | Class | Spec Appendix A name |
|---|---|---|---|
| 1 | `mob_behavior` | `MobBehaviorActuator` | `mob_behavior` ✔ |
| 2 | `village` | `VillageActuator` | `village` ✔ |
| 3 | `weather` | `WeatherActuator` | `weather` ✔ |
| 4 | `resource_regeneration` | `ResourceRegenerationActuator` | `resource_regen` ✘ |
| 5 | `particle_visual` | `ParticleVisualActuator` | `particle_visual` ✔ |
| 6 | `grass_wear` | `GrassWearActuator` | `grass_wear` ✔ |
| 7 | `settlement_structure` | `SettlementStructureActuator` | `settlement` ✘ |
| 8 | `ecological_vegetation` | `EcologicalVegetationActuator` | `ecological_veg` ✘ |

Source governs; the three Appendix-A names are corrected in
`PRE_CAMPAIGN_FINDINGS.md` §4. Runtime evidence that the actuator subsystem is
scheduled: the `SCHEDULER_BUDGET` heartbeat lists
`ECOLOGICAL_ACTUATORS=0` (budget used, no eligible targets in a fresh world).

---

## Integration status

| Companion | Managed by | Result | Evidence |
|---|---|---|---|
| JustQuests | `IntegrationManager.loadIfPresent("justquests", …)` | loaded, 4 objectives registered | init log line |
| Scriptor | `IntegrationManager.loadIfPresent("scriptor", …)` | loaded, 4 words registered | init log line |
| Jade | Jade's own `jade` entrypoint (`UTDJadePlugin`) | loaded, entity server-data provider registered | server-started log line |

`IntegrationManager` intentionally covers only JustQuests and Scriptor; Jade is
discovered by Jade itself through the `jade` Fabric entrypoint, so it is not
expected in `IntegrationManager`. No `Throwable` was swallowed by
`IntegrationManager` (no `[UTD] optional integration … failed to register`
warning appears).

---

## Endogenous ecological provider

`RegionEcologyManager.register()` is invoked from `UTDMod.onInitialize()`
(`UTDMod.java:105`) and calls
`EndogenousCoupling.installProvider(ENDOGENOUS_PROVIDER)`
(`RegionEcologyManager.java:408`). Runtime confirmation: `/utdserver ecology`
reports `registered=true`, and `RegionEcologyManager.register()` is idempotent
and is the only production caller of `installProvider` (verified by grep).
The provider is observational (`peekLocal`) and returns `NONE` when a chunk has
no local ecological unit, so installing it cannot create state or force-load
chunks.

---

## Log hygiene — every WARN/ERROR in the startup log

| Line | Level | Message | Classification |
|---|---|---|---|
| 68 | WARN | `Error loading class: net/minecraft/class_776 (ClassNotFoundException)` | **Scriptor** client-only mixin `BlockRenderDispatcherAccessor` applied on a dedicated server; Mixin catches it. Not UTD, no functional impact. |
| 69 | WARN | `@Mixin target net.minecraft.class_776 was not found scriptor.mixins.json:BlockRenderDispatcherAccessor from mod scriptor` | Same event, Scriptor. |
| 71 | ERROR | `No data fixer registered for projectile` | Vanilla DataFixer log for a modded entity type; platform noise, not a UTD simulation defect. |
| 72 | ERROR | `No data fixer registered for colorful_sheep` | Scriptor entity type; platform noise. |
| 82 | ERROR | `No data fixer registered for tension_wraith` | UTD entity type; vanilla logs this for every modded entity without a data fixer. Not a simulation defect. |
| 83 | ERROR | `No data fixer registered for tension_serpent` | Same, UTD entity type. |
| 124–127 | WARN | `SERVER IS RUNNING IN OFFLINE/INSECURE MODE` | Expected: `online-mode=false` for a local disposable test server. |

No `NoClassDefFoundError`, no UTD-thrown exception, no swallowed `Throwable`.
The only `ClassNotFoundException` belongs to Scriptor's client mixin and is
handled by Mixin. This is the same class of platform/companion noise recorded in
`PRE_CAMPAIGN_FINDINGS.md` and is documented rather than treated as a UTD
defect.

---

## Runtime liveness at S1-A

- `Done (49.889s)` — ready state reached.
- `/utdserver perf` (no players): `tps=20.000`, mean MSPT ≈ 1.6 ms over the
  measured window (see S1-D).
- `/utdserver ecology`: `registered=true`.
- `/utdserver regions`: `total=0` (expected in a fresh world with no region
  formation yet).
- `/utdserver chunkinfo 0 0`: no substrate state (expected before player
  activity).

---

## Post-fix re-run (fixed build)

The S1-A startup/shutdown was repeated with the rebuilt JAR after the S1
shutdown metric-underflow fix (`DEFECT_REPORT.md`):

- JAR SHA-256 `d586d92d4509e65f184c5130e5258e0bfda5127f241ac55977cd57d16b891278`,
  build id `20261121_072857`, fingerprint `38f65de2750c…`.
- Evidence log: `runtime/server/logs/S1A_startup_v2.log`.

Result: `Done (11.779s)`, all three companions loaded, UTD init lines identical,
Jade entity provider registered, and **no `Failed to save chunk` / `Missing global
metric contribution`** during shutdown — all dimensions report
`All chunks are saved`. The pre-fix run's only functional defect is gone; the
pre-fix log is retained as the defect reproduction.

## Verdict

**PASS (functional), with documented log-hygiene exceptions.**

- Server reaches ready state; UTD, all companions, and Fabric API load.
- 8 actuators registered with the exact source IDs.
- JustQuests (4 objectives) and Scriptor (4 words) registered; Jade entity
  provider registered.
- Ecological endogenous provider installed by `RegionEcologyManager.register()`.
- No UTD exception, no `NoClassDefFoundError`, no swallowed `Throwable`.
- The 4 `No data fixer registered` ERRORs and the Scriptor mixin
  `ClassNotFoundException` are vanilla/companion platform noise, classified and
  documented, not UTD simulation defects.
