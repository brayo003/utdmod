# Phase 6B Configuration and Lifecycle Report

## 1. Configuration Loading

### 1.1 Configuration Source

All Task D configuration is loaded from the existing `utd-mod-config.properties` file using the established `Properties` loading mechanism.

### 1.2 Configuration Keys

| Key | Type | Default | Validation | Effect |
|---|---|---|---|---|
| `marl_taskd_enabled` | boolean | `false` | `Boolean.parseBoolean(props.getProperty("marl_taskd_enabled", "false"))` | Gates ALL Task D activity; if `false`: no contributions, no observations, no decisions, no entity spawns |
| `marl_taskd_experiment_id` | String | `utd-taskd-experiment-v1` | `props.getProperty("marl_taskd_experiment_id", "utd-taskd-experiment-v1")` | Identifier for telemetry and reporting |
| `marl_taskd_relay_placement` | String | `correct` | `parsePlacement(props.getProperty("marl_taskd_relay_placement", "correct"))` | `correct`: A1 contributes at action-selected site; `wrong`: A1 contributes at opposite site |
| `marl_taskd_policy_seed` | int | `4101` | `parseSeed(props.getProperty("marl_taskd_policy_seed", "4101"))`; clamped to [4101,4110] | Selects frozen policy checkpoint; `TaskDPolicyModel.loadBundled(seed, role)` |
| `marl_taskd_telemetry_enabled` | boolean | `false` | `Boolean.parseBoolean(props.getProperty("marl_taskd_telemetry_enabled", "false"))` | If `true`: JSONL records appended to `telemetry.jsonl` |
| `marl_taskd_task_activation_enabled` | boolean | `false` | `Boolean.parseBoolean(props.getProperty("marl_taskd_task_activation_enabled", "false"))` | If `true`: task core runs (episode execution); if `false`: only config loaded, no episode |

### 1.2 Loading Path

```
UTDMod.loadConfig()
  │
  ├── props = new Properties()
  │   try (InputStream is = UTDMod.class.getClassLoader.getResourceAsStream("utd-mod-config.properties"))
  │   │   if (is != null) { props.load(is); }
  │   └─ catch (IOException) { LOGGER.warn("Failed to load config"); }
  │
  ├── UTDConfig.* ← existing keys (modal, semantic, causal, etc.)
  ├── MobConditioningConfig.load(props) ← existing
  ├── MarlSkeletonConfig.load(props) ← existing
  ├── ZombieSubstrateContributionConfig.load(props) ← existing
  ├── TaskDConfig.load(props) ← NEW: reads marl_taskd_* keys
  └── com.utdmod.integration.scriptor.ScriptorActuationConfig.load(props) ← existing
```

### 1.3 Default-Disabled Verification

With `marl_taskd_enabled=false` (the default):
- `TaskDConfig.enabled` = `false`
- No Task D entities spawn in the world
- No contribution calls are made (gated by `TaskDConfig.enabled`)
- No observations are sampled (gated by `TaskDConfig.enabled`)
- No decisions are made (gated by `TaskDConfig.enabled`)
- No telemetry events are recorded
- Ordinary UTD behaviour is completely unchanged
- Skeleton and zombie controller behaviour is unchanged
- Diagnostic: `[UTD] marl_taskd_enabled=false` printed at startup

### 1.4 Configuration Changes

When `marl_taskd_enabled=true` is set in `utd-mod-config.properties`:
- Server must be restarted for the change to take effect
- Task D entities can be spawned via harness commands
- Contribution calls are made when triggered
- Observations are sampled when the task is active
- Decisions are made when the task is active
- Telemetry events are recorded
- Shutdown: `TaskDTelemetry.getInstance().clear()` resets the in-memory buffer

## 2. Lifecycle Management

### 2.1 Initialization

```
UTDMod.onInitialize()
  │
  ├── loadConfig() → reads utd-mod-config.properties; TaskDConfig.load(props)
  │   ├── TaskDConfig.enabled gates all subsequent Task D activity
  │   └─ if false: no Task D classes instantiated in init path
  │   └─ if true: Task D components registered/available
  │
  ├── ModEntities.registerModEntities() → registers TaskDProducerEntity, TaskDReceiverEntity
  │   entity types in Fabric's DeferredRegister
  │
  ├── ModEntityAttributes.registerAllAttributes() → baseline attribute registration (unchanged)
  │
  ├── TensionEvents.registerEvents() → existing event hooks (unchanged)
  │
  ├── TaskDLiveRuntime.registerLifecycle() → ServerLifecycleEvents registration
  │   ├── SERVER_STARTED: initialization hook (gated by config)
  │   └── SERVER_STOPPING: TaskDTelemetry.getInstance().clear()
  │
  └── System.out.println("[UTD] marl_taskd_enabled=" + TaskDConfig.enabled)
```

### 2.2 Server Start

When the Fabric server starts:
1. `UTDMod.onInitialize()` runs
2. Config is loaded; `marl_taskd_enabled` determined
3. `TaskDLiveRuntime.registerLifecycle()` registers lifecycle hooks
4. Diagnostic: `[UTD] marl_taskd_enabled=true/false` printed
5. Server continues normal operation; Task D dormant unless activated

### 2.3 Controlled Activation

Authorized operators can activate Task D through:

```
/utdharness start producer <controlX> <controlZ>
/utdharness start receiver <controlX> <controlZ>
```

Or via direct NBT/spawn commands. The harness checks that:
- Server is running and RCON responds
- Task D is enabled (`marl_taskd_enabled=true`)
- Required chunks are loaded
- Entity spawn conditions met

### 2.4 Shutdown and Cleanup

```
Server shutdown sequence:
1. /save-all flush (or use menu Save & Quit to Title)
2. Click window → Esc → Save and Quit to Title (center button)
3. Confirm: "ThreadedAnvilChunkStorage: All dimensions are saved"
4. TaskDTelemetry.getInstance().clear() → persists remaining JSONL records, then clears buffer
5. JVM stays alive at title screen; safe to kill <pid>
6. session.json shows "interrupted":false
```

### 2.5 Disable-Isolation Verification

To verify enable-isolation:
1. Start server with `marl_taskd_enabled=false` (default)
2. Confirm no Task D entities spawn
3. Set `marl_taskd_enabled=true` in `utd-mod-config.properties`
4. Restart server
5. Spawn Task D producer and receiver entities via harness
6. Run a trial
7. Set `marl_taskd_enabled=false`
8. Restart server
9. Confirm no Task D entities spawn and ordinary UTD behaviour is unchanged
10. Verify skeleton/zombie controller behaviour is unchanged

## 3. Configuration Dependencies

### 3.1 Interactions with Existing Config

| Existing Key | Interaction | Effect |
|---|---|---|
| `modal_enabled` | unchanged | Modal substrate system, unchanged |
| `mob_conditioning_enabled` | unchanged | General mob conditioning, unchanged |
| `zombie_substrate_contribution_enabled` | unchanged | Independent; both can be true simultaneously |
| `marl_skeleton_controller_enabled` | unchanged | Skeleton controller, unchanged |
| `scriptor_actuation_enabled` | unchanged | Scriptor spell actuation, unchanged |

### 1.5 Configuration File Location

`utd-mod-config.properties` is loaded from the classpath resource:
```
src/main/resources/utd-mod-config.properties
```

The file is read during `UTDMod.loadConfig()` via:
```java
try (InputStream is = UTDMod.class.getClassLoader.getResourceAsStream("utd-mod-config.properties")) {
    if (is != null) { props.load(is); ... }
}
```

## 2. Lifecycle Events

### 2.1 ServerStarted

```
ServerLifecycleEvents.SERVER_STARTED.register((server) -> {
    // Task D initialization hook
    // No-op when disabled (gated by config at point of use)
    System.out.println("[UTD TaskD] SERVER_STARTED; marl_taskd_enabled=" + TaskDConfig.enabled);
});
```

### 2.2 ServerStopping

```
ServerLifecycleEvents.SERVER_STOPPING.register((server) -> {
    // Cleanup: clear telemetry state
    TaskDTelemetry.getInstance().clear();
    // Additional cleanup can be added here
});
```

### 2.3 Chunk Loaded

```
ServerChunkEvents.CHUNK_LOAD.register((world, chunk) -> {
    // Substrate chunk loaded awareness
    // TaskDLiveRuntime.isChunkLoaded() can be queried
});
```

### 2.4 Server Tick

```
ServerTickEvents.END_SERVER_TICK.register((server) -> {
    // Integration cadence
    TensionTraceClock.setServerTick(currentTick);
    // TaskDLiveRuntime.integrate(candidates, currentTick) called by experiment harness
});
```

## 3. Entity Lifecycle

### 2.1 Entity Spawning

Task D entities are **not** spawned by default world generation. They are placed by the experiment harness:

```
/utdharness start producer <controlX> <controlZ>
/utdharness start receiver <controlX> <controlZ>
```

The harness checks:
- Server is running and RCON responds
- `marl_taskd_enabled=true`
- Required chunks are loaded
- Entity spawn conditions met

### 2.2 Entity Despawning

- When `TaskDConfig.enabled` is `false`: entities despawn normally
- When `TaskDConfig.enabled` is `true`: entities remain despawnable (Minecraft default behavior)
- NBT persistence: `writeCustomNbt/``readCustomNbt` saves entityId, role, experimentId

### 2.2.1 Entity Unloading

When a chunk is unloaded or the server stops:
- Entity NBT persists (saved to disk)
- On next server start, entities can be respawned via harness commands
- Telemetry JSONL file persists across server restarts

## 3. Configuration Migration

### 3.1 New Keys Added

The following keys were added to `utd-mod-config.properties` during Phase 6B development:

```
# Task D Experiment Configuration
marl_taskd_enabled=false
marl_taskd_experiment_id=utd-taskd-experiment-v1
marl_taskd_relay_placement=correct
marl_taskd_policy_seed=4101
marl_taskd_telemetry_enabled=false
marl_taskd_task_activation_enabled=false
```

These keys are placed at the end of the existing properties file, after all existing keys. They do not conflict with any existing keys and follow the same `key=value` format.

### 1.6 Configuration Verification

At server startup, the following is verified and logged:
```
[UTD] marl_taskd_enabled=true/false
```
This allows operators to immediately verify whether Task D is active or running in default-disabled mode.

## 7. Configuration File Example

```
# UTD Mod V1.3 Configuration - Data-Validated Balance
# (existing keys unchanged)

# Task D Experiment Configuration
marl_taskd_enabled=false
marl_taskd_experiment_id=utd-taskd-experiment-v1
marl_taskd_relay_placement=correct
marl_taskd_policy_seed=4101
marl_taskd_telemetry_enabled=false
marl_taskd_task_activation_enabled=false

# (remaining existing keys unchanged)
```

## 7. Configuration Migration Path

If existing deployments need to enable Task D:
1. Edit `utd-mod-config.properties` adding the six new keys
2. Set `marl_taskd_enabled=true`
3. Restart the Fabric server
4. Spawn Task D entities via `/utdharness start producer` and `/utdharness start receiver`
5. Run the experiment trial
6. To disable: set `marl_taskd_enabled=false`, restart server, verify ordinary UTD unchanged
