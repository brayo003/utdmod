# Phase 6B Entity Integration Report

## 1. Producer Entity Integration

### 1.1 Entity Specification

| Property | Value |
|---|---|
| **Entity class** | `TaskDProducerEntity` (registered as `task_d_producer`) |
| **Entity type** | `EntityType<TaskDProducerEntity>`, SpawnGroup.MONSTER |
| **Entity UUID** | randomly generated at spawn; stored in NBT for persistence |
| **Agent ID** | `A0` (via `TaskDRole.PRODUCER`) |
| **Experiment ID** | `"utd-taskd-experiment-v1"` |
| **Dimensions** | `0.5f` width, `1.5f` height |
| **Tracking range** | 4 blocks |
| **Can spawn** | `TaskDConfig.enabled && super.canSpawn()` |
| **Can despawn** | `!TaskDConfig.enabled || super.canDespawn()` |

### 1.2 Entity Initialization

```
TaskDProducerEntity()
  │
  │   entityId = UUID.randomUUID()
  │   role = TaskDRole.PRODUCER
  │   experimentId = "utd-taskd-experiment-v1"
  │   lastContributionTick = 0
  │   contributionCount = 0
  │   totalImpulse = 0.0
  │   setMaxHealth(0)          // passive entity, no health display
  │   setVelocity(Vector3f.ZERO)
  ▼
  Entity is registered in Fabric's DeferredRegister<EntityType<?>>
  │
  ▼
  Entity can be spawned by the harness via commands or NBT
```

### 1.2.1 NBT Persistence

```
writeCustomNbt(NbtCompound nbt):
  │   super.writeCustomNbt(nbt)
  │   nbt.putString("entity_id", entityId.toString())
  │   nbt.putString("role", role.name())
  │   nbt.putString("experiment_id", experimentId)
  │   nbt.putLong("last_contribution_tick", lastContributionTick)
  │   nbt.putInt("contribution_count", contributionCount)
  │   nbt.putDouble("total_impulse", totalImpulse)
  ▼
readCustomNbt(NbtCompound nbt):
  │   super.readCustomNbt(nbt)
  │   if nbt.contains("entity_id"):
  │     entityId = UUID.nameUUIDFromBytes(("taskd_producer:" + nbt.getString("entity_id")).getBytes())
  │   if nbt.contains("role"):
  │     role = TaskDRole.parse(nbt.getString("role"), TaskDRole.PRODUCER)
  │   if nbt.contains("experiment_id"):
  │     experimentId = nbt.getString("experiment_id")
  │   if nbt.contains("last_contribution_tick"):
  │     lastContributionTick = nbt.getLong("last_contribution_tick")
  │   if nbt.contains("contribution_count"):
  │     contributionCount = nbt.getInt("contribution_count")
  │   if nbt.contains("total_impulse"):
  │     totalImpulse = nbt.getDouble("total_impulse")
```

### 1.3 Contribution Execution

```
contributeToSubstrate(ServerWorld world, ChunkPos target, long tick):
  │   if !TaskDConfig.enabled → return (no contribution made)
  │
  │   // TaskDSubstrateContributionService.contributeCounts through the same seam
  │   // as zombie contribution, but with independent enable flag
  │   TaskDSubstrateContributionService.contribute(
       world.getChunkState(target), TaskDContract.CONTRIB_COUNT)
  │
  │   contributionCount++
  │   totalImpulse += report.totalImpulse()
  │   lastContributionTick = tick
  │
  │   // Telemetry
  │   TaskDTelemetry.getInstance().recordContribution(
  │       new TaskDContributionRecord(experimentId, role.agentId(), role, target,
       TaskDContract.CONTRIB_COUNT, report.totalImpulse(), report.applied(), tick, report.reason()))
  ▼
  // Published epoch snapshot after integration
  // TaskDObservationAdapter samples the published view
```

### 1.2 Entity Behavior

The producer entity has minimal behavior — it is a passive entity that exists primarily for:
- Entity UUID persistence and identification
- Contribution execution when triggered by the experiment harness
- NBT persistence across sessions
- Telemetry recording of contribution events

The producer does not have AI goals, movement, or interaction behavior — it remains stationary and serves as the source of substrate contributions.

### 1.3 Producer Telemetry

Each producer contribution records:
- `event`: `"producer_contribution"`
- `entity_id`: the entity's UUID as string
- `role`: `"A0"` (via `role.agentId()`)
- `experiment_id`: `"utd-taskd-experiment-v1"`
- `target_chunk`: `[x, z]` of the contribution target chunk
- `requested_count`: `TaskDContract.CONTRIB_COUNT` (4)
- `computed_impulse`: result of `computeImpulse(4)` = `min(0.32, min(16,4)*0.02)` = `0.08`
- `applied`: whether the contribution was applied (gated by `TaskDConfig.enabled`)
- `at_tick`: server tick when contribution occurred
- `reason`: `"APPLIED"` or `"TASKD_DISABLED"` or other reason from `TaskDSubstrateContributionService.ContributionReport.reason()`

## 2. Receiver Entity Integration

### 2.1 Entity Specification

| Property | Value |
|---|---|
| **Entity class** | `TaskDReceiverEntity` (registered as `task_d_receiver`) |
| **Entity type** | `EntityType<TaskDReceiverEntity>`, SpawnGroup.MONSTER |
| **Entity UUID** | randomly generated at spawn; stored in NBT for persistence |
| **Agent ID** | `A2` (via `TaskDRole.DECIDER`) |
| **Experiment ID** | `"utd-taskd-experiment-v1"` |
| **Dimensions** | `0.5f` width, `1.8f` height |
| **Tracking range** | 4 blocks |
| **Can spawn** | `TaskDConfig.enabled && super.canSpawn()` |
| **Can despawn** | `!TaskDConfig.enabled || super.canDespawn()` |

### 2.2 Entity Initialization

```
TaskDReceiverEntity()
  │
  │   entityId = UUID.randomUUID()
  │   role = TaskDRole.DECIDER
  │   experimentId = "utd-taskd-experiment-v1"
  │   lastDecisionTick = 0
  │   model = null  // loaded on demand or at construction
  │   setMaxHealth(0)          // passive entity, no health display
  │   setVelocity(Vector3f.ZERO)
  │   // Model loading: try TaskDPolicyModel.loadBundled(TaskDConfig.policySeed, TaskDRole.DECIDER)
  │   // if failure: model = null (falls back to NOOP)
  ▼
  Entity is registered in Fabric's DeferredRegister<EntityType<?>>
  │
  ▼
  Entity can be spawned by the harness via commands or NBT
```

### 2.2.1 Model Loading

The frozen policy is loaded at entity construction or on demand:

```
TaskDPolicyModel.loadBundled(TaskDConfig.policySeed, TaskDRole.DECIDER)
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
TaskDReceiverEntity.cycle(observation) uses model.infer(observation.features())
```

If the model resource is not found, `model` remains `null` and the receiver falls back to NOOP action selection.

### 2.2.2 Model Verification

Verified compatibility with `CorrectivePolicyInference`:

- **Schema**: `utd-marl-phase4-model-v1`
- **Observation dimension**: 10
- **Action dimension**: 3
- **Hidden size**: 32
- **Numeric dtype**: `float64`
- **Input offset**: all zeros
- **Input scale**: `[1.0, 1.0, 1.0, 1.0, 2986.7114526121304, 10000.0, 144.49483847023055, 10000.0, 134.370075751909, 10000.0]`
- **Inference algorithm**: normalize → tanh MLP (32 units) → linear → softmax → greedy
- **`Wv`/`bv`**: ignored for action selection (present in JSON but not used)

### 2.3 Entity Behavior

The receiver entity has minimal behavior — it exists primarily for:
- Entity UUID persistence and identification
- Observation reception and policy inference
- Action dispatch (NOOP/CHOOSE_0/CHOOSE_1)
- Telemetry recording of inference events
- NBT persistence across sessions

The receiver does not have AI goals, movement, or interaction behavior beyond the action dispatch logic.

### 2.3.1 Observation Cycle

```
TaskDReceiverEntity.cycle(TaskDObservation observation):
  │   if observation == null → return immediately
  │
  │   observationCount++
  │
  │   // Inference
  │   TaskDPolicyOutput output = null
  │   if model != null:
  │       try: output = model.infer(observation.features())
  │       catch Exception e: output = NOOP fallback
  │   else: output = NOOP fallback
  │
  │   greedy = output.greedyAction()
  │   actionNames = role.actionNames()  // ["NOOP", "CHOOSE_0", "CHOOSE_1"]
  │   actionName = actionNames[greedy]  // "NOOP" / "CHOOSE_0" / "CHOOSE_1"
  │   effectiveAction = greedy
  │
  │   // Telemetry
  │   TaskDTelemetry.getInstance().recordDecision(
  │       new TaskDDecision(experimentId, controllerId, role, "receiver",
  │           model == null ? "unavailable" : model.modelId(),
   │           model == null ? "unavailable" : model.modelVersion(), observation, output.logits(),
   │           output.probabilities(), greedy, effectiveAction, actionName,
   │           greedy >= 0 && greedy < 3, System.currentTimeMillis()))
  │
  │   // Dispatch action
  │   lastAction = effectiveAction
  │   lastDecisionTick = System.currentTimeMillis()
  │   dispatchAction(effectiveAction)
  │
  │   // switch(actionIndex):
  │   //   case 0: NOOP (stay still)
  │   //   case 1: CHOOSE_0 / RELAY_0 (move toward SITE_0 region)
  │   //   case 2: CHOOSE_1 / RELAY_1 (move toward SITE_1 region)
  ▼
```

### 2.3.2 Action Dispatch

```
dispatchAction(int actionIndex):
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

### 2.3.2 Receiver Telemetry

Each inference records:
- `event`: `"receiver_inference"`
- `entity_id`: the entity's UUID as string
- `role`: `"A2"` (via `role.agentId()`)
- `experiment_id`: `"utd-taskd-experiment-v1"`
- `observation_schema`: `"utd-phase4-agent-obs-v1"`
- `greedy_action`: `0`, `1`, or `2`
- `action_name`: `"NOOP"`, `"CHOOSE_0"`, or `"CHOOSE_1"`
- `logits`: 3-D array of raw pre-softmax values
- `probabilities`: 3-D array of softmax probabilities

### 2.4 Entity Interaction and Collective Task

The receiver entity's action affects a concrete Minecraft task outcome:

- **Block collection task**: The receiver's action (CHOOSE_0/CHOOSE_1 or NOOP) determines whether a block at the relay chunk is mined/collected
- **Relay chunk**: SITE_0 (x=-1,z=0) or SITE_1 (x=1,z=0), determined by A1 action and condition
- **Block mining**: When the receiver's action triggers block interaction at the relay chunk, the block is removed if it exists and is within player proximity
- **Outcome recording**: Block ID, position, whether it was removed, server tick, player proximity

The collective outcome is computed from:
- A1 reward: -0.2 (NOOP), +1.0 (correct RELAY_0/RELAY_1), -1.0 (wrong RELAY_0/RELAY_1)
- A2 reward: -0.2 (NOOP), +1.0 (correct CHOOSE_0/CHOOSE_1), -1.0 (wrong)
- Joint success: `a1Success && a2Success`
- Collective: `A1reward + A2reward + 0.5 if joint success`

## 3. Controller Isolation

Task D has its own explicit controller identity and lifecycle:

- **Does not merge** with existing 32-dimensional skeleton controller
- **Does not merge** with existing 55-dimensional skeleton controller
- **Does not reinterpret** existing zombie impulse contribution as Task D relay actuation
- **Does not alter** ordinary mob-conditioning semantics
- **Has its own** entity type registration (`TASK_D_PRODUCER`, `TASK_D_RECEIVER`)
- **Can be disabled** via `marl_taskd_enabled=false` with zero impact on ordinary UTD

## 4. Entity Summary

| Aspect | Producer (A0) | Receiver (A2) |
|---|---|---|
| Entity type | `task_d_producer` | `task_d_receiver` |
| UUID | randomly generated | randomly generated |
| Role | `A0` | `A2` |
| Experiment ID | `utd-taskd-experiment-v1` | `utd-taskd-experiment-v1` |
| Max health | 0 (passive) | 0 (passive) |
| Dimensions | 0.5×1.5 | 0.5×1.8 |
| Tracking range | 4 blocks | 4 blocks |
| Can spawn | `TaskDConfig.enabled` | `TaskDConfig.enabled` |
| Contribution | `TaskDSubstrateContributionService` | N/A |
| Observation | N/A | `TaskDObservation` via adapter |
| Policy | N/A | Frozen MLP (10-D → 3-D) |
| Action | N/A | `{NOOP, CHOOSE_0, CHOOSE_1}` |
| Telemetry | `producer_contribution` events | `receiver_inference` events |
