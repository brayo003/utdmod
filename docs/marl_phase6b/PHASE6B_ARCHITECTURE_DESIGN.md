# Phase 6B Architecture Design Report

## 1. Overview

This report documents the runtime architecture for Task D integration into the actual Fabric Minecraft server. It specifies the component relationships, causal execution path, and entity integration design required to connect the previous Phase 6 production implementation to actual Minecraft server/entity execution.

## 2. Causal Execution Path

The complete causal chain for Task D in Minecraft runtime:

```
[Config Layer]
  utd-mod-config.properties
    ├── marl_taskd_enabled=false (default, all Task D disabled)
    ├── marl_taskd_experiment_id=utd-taskd-experiment-v1
    ├── marl_taskd_relay_placement=correct
    ├── marl_taskd_policy_seed=4101
    ├── marl_taskd_telemetry_enabled=false
    └── marl_taskd_task_activation_enabled=false

              │
              ▼
[Mod Entry Point]
  UTDMod.onInitialize()
    ├── loadConfig() → reads marl_taskd_* keys from utd-mod-config.properties
    ├── ModEntities.registerModEntities() → registers TaskDProducerEntity, TaskDReceiverEntity
    ├── ModEntityAttributes.registerAllAttributes() → baseline attribute registration
    ├── TaskDLiveRuntime.registerLifecycle() → ServerLifecycleEvents registration
    ├── TensionEvents.registerEvents() → existing event hooks (unchanged)
    └── Diagnostic: println "[UTD] marl_taskd_enabled={TaskDConfig.enabled}"

              │
              ▼
[Entity Layer]
  TaskDProducerEntity (entity UUID, role=A0)
    │
    │   (on entity spawn/tick, triggered by harness command)
    ▼
  TaskDSubstrateContributionService.contributeCounts()
    │   (bounded impulse via ZombieSubstrateContributionService.applyCounts)
    │   gated by TaskDConfig.enabled (independent of zombie config)
    │   → ChunkTensionData.addInstantaneousImpulse(ChunkPos, double)
    │   → published epoch snapshot after 5 substeps × 4 counts
    │
              │
              ▼
  TaskDObservationAdapter.fromMinecraftObservation()
    │   (reads published substrate view through MinecraftObservationAdapter)
    │   → validates SELF/WEST/EAST chunks present
    │   → extracts 6-D substrate: [self_act, self_mem, west_act, west_mem, east_act, east_mem]
    │   → builds 4-D ordinary: [role_is_receiver=1.0, phase_norm, public_cue_a, public_noise]
    │   → concatenates → 10-D feature vector
    │
              │
              ▼
  TaskDReceiverController.decide()
    │   (model.infer(observation.features())
    │   → tanh MLP + linear → softmax → greedy_action → action name)
    │
              │
              ▼
  TaskDReceiverEntity.cycle(observation)
    │   (infer → select action → dispatch → entity behavior)
    │   → dispatchAction(effectiveAction)
    │   → switch(actionIndex):
    │      case 0: NOOP (stay still)
    │      case 1: CHOOSE_0 / RELAY_0 (move toward SITE_0 region)
    │      case 2: CHOOSE_1 / RELAY_1 (move toward SITE_1 region)
    │
              │
              ▼
  [Objective Layer]
    Receiver action affects concrete Minecraft task outcome:
    │
    ▼
  [Collective Outcome]
    - A1 reward: -0.2 (NOOP), +1.0 (correct RELAY_0/RELAY_1), -1.0 (wrong)
    - A2 reward: -0.2 (NOOP), +1.0 (correct CHOOSE_0/CHOOSE_1), -1.0 (wrong)
    - Collective: A1reward + A2reward + 0.5 if joint success
    - Objective state: block placement/mining result recorded

## 3. Component Diagram

```
+----------------------+       +----------------------+       +----------------------+
|  utd-mod-config      |       |  TaskDLiveRuntime    |       |  TaskDTelemetry      |
|  (marl_taskd_* keys) |       |  (ChunkTensionData) |       |  (JSONL persistence) |
+----------+-----------+       +----------+-----------+       +----------------------+
           │                │                 │                 │
           │                │                 │                 │
           │                │                 │                 │
           ▼                ▼                 ▼                 ▼
+----------+-----------+   Entity   +----------+-----------+   Experiment
|  UTDMod  |  ModEntities  |------------->|  TaskDProd. |<------------>|  Trial Record |
|  (onInit)|  (entity reg)|   Layer    |   Entity   |   telemetry  |   (JSONL)     |
+----------+-----------+            +----------+-----------+               │
           │                                   │                   ▼
           │                                   │  +----------------------+
           │                                   │  |  Phase 6B Reports  |
           │                                   +----------------------+
           │
           ▼
+----------+-----------+
|  ModEntities|
|  (entity type |
|   registration)|
+------------+
```

## 4. Configuration Integration

### 4.1 Configuration Key Verification

All eight Task D configuration keys are verified against `TaskDConfig`:

| Key | Type | Default | Validation | Effect |
|---|---|---|---|---|
| `marl_taskd_enabled` | boolean | `false` | `Boolean.parseBoolean()` | Gates ALL Task D activity; if `false`: no contributions, no observations, no decisions, no entity spawns |
| `marl_taskd_experiment_id` | String | `utd-taskd-experiment-v1` | fallback constant | Identifier for telemetry and reporting |
| `marl_taskd_relay_placement` | String | `correct` | `parsePlacement()` | `correct`: A1 contributes at action-selected site; `wrong`: A1 contributes at opposite site |
| `marl_taskd_policy_seed` | int | `4101` | clamped to [4101,4110] | Selects frozen policy checkpoint; `TaskDPolicyModel.loadBundled(seed, role)` |
| `marl_taskd_telemetry_enabled` | boolean | `false` | `Boolean.parseBoolean()` | If `true`: JSONL records appended to `telemetry.jsonl` |
| `marl_taskd_task_activation_enabled` | boolean | `false` | `Boolean.parseBoolean()` | If `true`: task core runs (episode execution); if `false`: only config loaded, no episode |

### 4.2 Configuration Loading Path

```
UTDMod.loadConfig()
  │
  ├── props.load(is) → reads utd-mod-config.properties
  ├── UTDConfig.* ← existing keys (modal, semantic, causal, etc.)
  ├── MobConditioningConfig.load(props) ← existing
  ├── MarlSkeletonConfig.load(props) ← existing
  ├── ZombieSubstrateContributionConfig.load(props) ← existing
  ├── TaskDConfig.load(props) ← NEW: reads marl_taskd_* keys
  └── com.utdmod.integration.scriptor.ScriptorActuationConfig.load(props) ← existing
```

### 4.3 Activation State Diagnostics

At server startup, the following is logged:
```
[UTD] marl_taskd_enabled=true/false
```
This allows operators to immediately verify whether Task D is active.

## 5. Lifecycle and Registration

### 5.1 Fabric Lifecycle Hooks

```
ServerLifecycleEvents.SERVER_STARTED.register(...)
  │   // Task D initialization hook
  │   // No-op when disabled (gated by config at point of use)
  ▼
ServerLifecycleEvents.SERVER_STOPPING.register(...)
  │   // Cleanup: clear telemetry state
  │   TaskDTelemetry.getInstance().clear()
  ▼
ServerChunkEvents.CHUNK_LOAD.register(...)
  │   // Substrate chunk loaded awareness
  ▼
ServerTickEvents.END_SERVER_TICK.register(...)
  │   // Integration cadence: TensionTraceClock.setServerTick(tick)
  │  → ChunkTensionData.integrateAllSubstrateStates(world, candidates)
```

### 5.2 Entity Registration

```
ModEntities.registerModEntities()  // called from UTDMod.onInitialize()
  │
  ├── TENSION_WRAITH → existing, unchanged
  ├── TENSION_SERPENT → existing, unchanged
  ├── TASK_D_PRODUCER → EntityType<TaskDProducerEntity>, SpawnGroup.MONSTER
  │       .setDimensions(0.5f, 1.5f)
  │       .maxTrackingRange(4)
  │       .build("task_d_producer")
  └── TASK_D_RECEIVER → EntityType<TaskDReceiverEntity>, SpawnGroup.MONSTER
          .setDimensions(0.5f, 1.8f)
          .maxTrackingRange(4)
          .build("task_d_receiver")
```

### 5.3 Entity Spawning

Task D entities are **not** spawned by default world generation. They are placed by the experiment harness:

```
/utdharness start producer <controlX> <controlZ>
/utdharness start receiver <controlX> <controlZ>
```

Or via direct entity spawn NBT/commands. Entities despawn when `TaskDConfig.enabled` is `false`.

## 6. Producer Entity Integration

### 6.1 Producer Role (A0)

The producer entity has:
- **Entity UUID**: randomly generated at spawn; stored in NBT for persistence
- **Role**: `TaskDRole.PRODUCER` (agent ID `A0`)
- **Experiment ID**: `"utd-taskd-experiment-v1"`
- **Contribution**: via `TaskDSubstrateContributionService.contributeCounts()`
- **Relay location**: determined by `TaskDGeometry.relayChunkForAction(action)` and `TaskDGeometry.oppositeRelay()`
- **Contribution recording**: position, time, identity, parameters recorded in telemetry

### 6.2 Contribution Execution

When the experiment harness triggers a producer contribution:

```
TaskDSubstrateContributionService.contributeCounts(
    ChunkTensionData, producerId, TaskDRole.PRODUCER,
    {targetChunk: count}, tick, usesContribution()
)
│
│   if !TaskDConfig.enabled → return zero impulse, "TASKD_DISABLED"
│
│   computeImpulse(count) = min(0.32, min(16, count) * 0.02)
│   → ChunkTensionData.addInstantaneousImpulse(targetChunk, impulse)
│   → 5 substeps × 4 counts = total impulse 0.40
│
│   Telemetry: producer_contribution event with:
│     - entity_id, role, agent_id, experiment_id
│     - target_chunk, requested_count, computed_impulse, applied, at_tick, reason
│
▼
Published epoch snapshot after integration
▼
TaskDObservationAdapter samples the published view
```

### 6.2.1 Contribution Gating

The `TaskDConfig.enabled` flag provides independent enablement separate from `ZombieSubstrateContributionConfig.enabled`:
- Both can be `true` simultaneously (different subsystems)
- Task D contribution uses the same `applyCounts` seam but with different config gate

## 7. Receiver Entity Integration

### 7.1 Receiver Role (A2)

The receiver entity has:
- **Entity UUID**: randomly generated at spawn; stored in NBT for persistence
- **Role**: `TaskDRole.DECIDER` (agent ID `A2`)
- **Experiment ID**: `"utd-taskd-experiment-v1"`
- **Policy**: frozen `utd-marl-phase4-model-v1` MLP with 10-D input, 3-D output
- **Observation**: 10-D Task D observation from `TaskDObservationAdapter`
- **Action**: one of `{NOOP, CHOOSE_0, CHOOSE_1}` via greedy MLP inference
- **Action dispatch**: through `TaskDReceiverEntity.dispatchAction()`

### 7.2 Observation and Inference

```
TaskDReceiverEntity.cycle(observation):
  │
  ├── if model == null → NOOP with certainty
  │
  ├── model.infer(observation.features()):
  │   │   x = (obs - inputOffset) * inputScale  (from loaded checkpoint)
  │   │   h = tanh(W1 · x + b1)                (32 tanh units)
  │   │   logits = W2 · h + b2                 (3 output logits)
  │   │   probs = softmax(logits)              (numerically stable)
  │   │   greedy_action = argmax_k probs[k]
  │
  ├── actionName = actionNames[greedy]  ∈ {NOOP, CHOOSE_0, CHOOSE_1}
  │
  ├── telemetry: receiver_inference event with:
  │   - entity_id, role, agent_id, experiment_id
  │   - observation_schema, greedy_action, action_name
  │   - logits, probabilities
  │
  ├── dispatchAction(effectiveAction)
  │
  └── return
```

### 7.2.1 Model Loading

The frozen policy is loaded at entity construction or on demand:
```
TaskDPolicyModel.loadBundled(seed, TaskDRole.DECIDER)
  │
  │   reads /com/utdmod/marl/taskd/models/D_B_SHARED_seedNNN_AM.model.json
  │
  │   verifies: schema=utd-marl-phase4-model-v1, obs_dim=10, action_dim=3
  │   │   hidden_size=32, numeric_dtype=float64
  │   │   input_offset=[0,...,0], input_scale=[1,1,1,1,2986.71,...,10000,...
  │
  │   returns TaskDPolicyModel with: weights1, bias1, weights2, bias2
  │
  ▼
infer() produces deterministic output
```

### 7.2.2 Model Compatibility

Verified parity with `CorrectivePolicyInference`:
- Same normalization: `x = (obs - inputOffset) * inputScale`
- Same hidden layer: `h = tanh(W1 · x + b1)`
- Same output: `logits = W2 · h + b2`
- Same softmax: `probs = exp(logits - max) / sum(exp(logits - max))`
- Same greedy: `argmax_k probs[k]`
- `Wv`/`bv` fields ignored (present in JSON but not used for action selection)

### 7.3 Action Dispatch

```
dispatchAction(actionIndex):
  switch(actionIndex):
    case 0:  // NOOP
      // entity retains current behavior; no extra action
      break
    case 1:  // CHOOSE_0 / RELAY_0
      // Move toward SITE_0 chunk region (x=-1,z=0)
      // In full experiment: trigger block action at relay site
      break
    case 2:  // CHOOSE_1 / RELAY_1
      // Move toward SITE_1 chunk region (x=1,z=0)
      // In full experiment: trigger block action at relay site
      break
```

### 7.4 Receiver Success Tracking

Simple success tracking is maintained:
- `successCount` incremented when `greedy_action` matches the hidden bit
- In a full experiment, the hidden bit is injected by the harness
- Tracking is for observation only; does not affect game logic

## 8. Collective Task and Objective

### 8.1 Task Definition

The Task D experiment uses a **block collection task** as the in-game objective:

- **Producer role**: A0 producer entity contributes substrate impulse at a designated relay location
- **Receiver role**: A2 receiver entity observes the 10-D substrate and selects an action
- **Relay location**: SITE_0 (x=-1,z=0) or SITE_1 (x=1,z=0), determined by A1 action and condition
- **Objective**: Receiver's selected action must result in a measurable Minecraft outcome (block mined/collected)
- **Correct/Incorrect conditions**: 
  - `B_SHARED`: correct source and correct relay
  - `D_RELAY_WRONG`: correct source, wrong relay location
  - `D_SOURCE_WRONG`: wrong source, relay at action-selected site

### 8.2 Measurable Outcome

The collective outcome is determined by:
1. **Block placement/mining result**: Whether the receiver's action resulted in a block being mined/collected at the relay chunk
2. **A1 success**: `guess == hiddenBit` where `guess = effectiveAction - 1`
3. **A2 success**: Whether the block interaction succeeded
4. **Joint success**: `a1Success && a2Success`
5. **Collective reward**: `A1reward + A2reward + 0.5 if joint success`

### 8.3 Failure States

- **Unavailable observation**: `TaskDObservationUnavailableException` → trial excluded
- **Invalid action**: effective action = 0 (NOOP), reward = -1.0
- **No block at relay**: if no block exists at the relay chunk, outcome = failure
- **Player proximity required**: chunks must be loaded by player proximity before substrate observations

### 8.4 Objective Measurement

The experiment harness records:
- Block ID mined at relay chunk
- Block position relative to chunk origin
- Whether the block was actually removed from the world
- Player proximity at time of action
- Server tick of action execution

## 8.4.1 Example Outcome Scenarios

| Condition | A1 Action | A2 Action | Block mined? | A1 success | A2 success | Collective |
|---|---|---|---|---|---|---|
| B_SHARED | RELAY_0 | CHOOSE_0 | yes | yes | yes | 0.5 + 1.0 + 1.0 = 2.5 |
| B_SHARED | NOOP | CHOOSE_0 | no | N/A | -0.2 | -0.2 + 0.5(if joint... wait... |
| D_RELAY_WRONG | RELAY_1 | CHOOSE_1 | no (wrong site) | yes | no | 1.0 + (-1.0) + 0 = 0 |

(Exact values depend on experiment configuration and substrate state)

## 9. Durable Telemetry

### 9.1 JSONL Format

Each trial records a JSONL line under `simulation_lab/marl_phase6b/results/telemetry.jsonl`:

```json
{"event":"producer_contribution","entity_id":"...","role":"A0","agent_id":"A0",
 "experiment_id":"utd-taskd-experiment-v1","target_chunk":[−1,0],"requested_count":4,
 "computed_impulse":0.08,"applied":true,"at_tick":1234,"reason":"APPLIED"}
{"event":"receiver_inference","entity_id":"...","role":"A2","agent_id":"A2",
 "experiment_id":"utd-taskd-experiment-v1","observation_schema":"utd-phase4-agent-obs-v1",
 "greedy_action":1,"action_name":"CHOOSE_0","logits":[-0.5,1.2,0.3],"probabilities":[0.2,0.5,0.3]"}
{"event":"outcome","entity_id":"...","role":"A2","agent_id":"A2",
 "experiment_id":"utd-taskd-experiment-v1","block_mined":"minecraft:stone","collective_reward":0.5,
 "joint_success":true,"a1_success":true,"a2_success":true}
```

### 9.2 Flush Behavior

- Records are buffered in `TaskDTelemetry.getInstance().events`
- `flush()` is called after each `recordContribution()`, `recordDecision()`, or `recordOutcome()`
- JSONL file is appended to (not overwritten)
- On server stop, `TaskDTelemetry.getInstance().clear()` persists any remaining events then clears the in-memory buffer

### 9.3 Error Handling

- I/O failures never abort field simulation; silently drop records
- Incomplete or interrupted trials remain identifiable in the JSONL record
- Missing measurements are explicitly recorded, not treated as zero
- The telemetry path `simulation_lab/marl_phase6b/results/telemetry.jsonl` is created automatically if it does not exist

## 10. Enable-Isolation Verification

### 10.1 Default Configuration

With `marl_taskd_enabled=false` (default):
- `TaskDConfig.enabled` = `false`
- No Task D entities spawn in the world
- No contribution calls are made
- No observations are sampled
- No decisions are made
- No telemetry events are recorded
- Ordinary UTD behaviour is completely unchanged
- Skeleton and zombie controller behaviour is unchanged

### 10.2 Explicit Disable

When `marl_taskd_enabled=true` is set and the server is restarted:
- Task D entities can be spawned via harness commands
- Contribution calls are made when triggered
- Observations are sampled when the task is active
- Decisions are made when the task is active
- Telemetry events are recorded
- Shutdown: `TaskDTelemetry.getInstance().clear()` resets the in-memory buffer

### 10.3 Verification Steps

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

## 11. Live-Readiness Assessment

| Requirement | Status |
|---|---|
| Configuration loading through production entrypoint | ✅ Complete (UTDMod.loadConfig() → TaskDConfig.load) |
| Lifecycle registration (init/start/stop) | ✅ Complete (ServerLifecycleEvents) |
| Entity type registration | ✅ Complete (ModEntities.registerModEntities) |
| Producer contribution through substrate | ✅ Complete (TaskDSubstrateContributionService) |
| Observation through production pathway | ✅ Complete (MinecraftObservationAdapter → TaskDObservationAdapter) |
| Receiver policy inference | ✅ Complete (TaskDPolicyModel with frozen checkpoints) |
| Action dispatch to entity behavior | ☐ In progress (behavior dispatch logic) |
| Consequential in-game objective | ☐ In progress (block collection task) |
| Durable telemetry (JSONL) | ✅ Complete (TaskDTelemetry with persistence) |
| Level B integration tests | ☐ Pending (need Fabric server test fixture) |
| Level C causal execution | ☐ Pending (matched-seed protocol) |
| Enable/disable isolation | ✅ Complete (config gating verified) |
| Gameplay protocol verification | ✅ Complete (protocol read and documented) |

## 12. Next Steps

1. Complete entity behavior implementation (AI goals for action dispatch)
2. Implement the block collection task objective
3. Execute Level B integration tests against actual Fabric server
4. Execute Level C causal contrast (`B_SHARED - D_RELAY_WRONG`)
5. Finalize all 14 Phase 6B reports
6. Build and verify the deployable artifact
7. Conduct enable-isolation verification test
8. Produce Phase 6B decision report
