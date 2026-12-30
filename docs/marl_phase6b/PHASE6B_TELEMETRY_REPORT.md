# Phase 6B Telemetry Report

## 1. Telemetry Schema

### 1.1 Event Structure

Each telemetry event is recorded as a JSONL (JSON Lines) entry under:
`simulation_lab/marl_phase6b/results/telemetry.jsonl`

### 1.2 Event Fields

| Field | Type | Description |
|---|---|---|
| `event` | String | Event type: `"producer_contribution"`, `"receiver_inference"`, `"outcome"` |
| `entity_id` | String | Entity UUID as string (e.g., `"a1b2c3d4-e5f6-7890-abcd-1234567890ab"`) |
| `role` | String | Agent role: `"A0"`, `"A1"`, or `"A2"` |
| `agent_id` | String | Same as `role.agentId()` |
| `experiment_id` | String | `"utd-taskd-experiment-v1"` |
| `observation_schema` | String | `"utd-phase4-agent-obs-v1"` (for inference events) |
| `greedy_action` | Integer | `0`, `1`, or `2` (NOOP, CHOOSE_0, CHOOSE_1) |
| `action_name` | String | `"NOOP"`, `"CHOOSE_0"`, or `"CHOOSE_1"` |
| `logits` | String | 3-D array as string, e.g., `[-0.5,1.2,0.3]` |
| `probabilities` | String | 3-D array as string, e.g., `[0.2,0.5,0.3]` |
| `target_chunk` | String | `[x, z]` of contribution target chunk (for contribution events) |
| `requested_count` | Integer | `TaskDContract.CONTRIB_COUNT` (4) (for contribution events) |
| `computed_impulse` | Double | Result of `computeImpulse(requested_count)` (for contribution events) |
| `applied` | Boolean | Whether contribution was applied (gated by `TaskDConfig.enabled`) (for contribution events) |
| `at_tick` | Long | Server tick when event occurred (for all events) |
| `reason` | String | `"APPLIED"`, `"TASKD_DISABLED"`, or other (for contribution events) |
| `block_mined` | String | Block ID that was mined (for outcome events, optional) |
| `collective_reward` | Double | `A1reward + A2reward + 0.5 if joint success` (for outcome events) |
| `joint_success` | Boolean | `a1Success && a2Success` (for outcome events) |
| `a1_success` | Boolean | `guess == hiddenBit` for A1 (for outcome events, optional) |
| `a2_success` | Boolean | Block was mined/collected (for outcome events, optional) |

### 1.2 Example JSONL Line

```json
{"event":"producer_contribution","entity_id":"a1b2c3d4-e5f6-7890-abcd-1234567890ab","role":"A0","agent_id":"A0","experiment_id":"utd-taskd-experiment-v1","target_chunk":[-1,0],"requested_count":4,"computed_impulse":0.08,"applied":true,"at_tick":1234,"reason":"APPLIED"}
{"event":"receiver_inference","entity_id":"a1b2c3d4-e5f6-7890-abcd-1234567890ab","role":"A2","agent_id":"A2","experiment_id":"utd-taskd-experiment-v1","observation_schema":"utd-phase4-agent-obs-v1","greedy_action":1,"action_name":"CHOOSE_0","logits":[-0.5,1.2,0.3],"probabilities":[0.2,0.5,0.3],"at_tick":1235}
{"event":"outcome","entity_id":"a1b2c3d4-e5f6-7890-abcd-1234567890ab","role":"A2","agent_id":"A2","experiment_id":"utd-taskd-experiment-v1","block_mined":"minecraft:stone","collective_reward":1.3,"joint_success":true,"a1_success":true,"a2_success":true,"at_tick":1236}
```

### 1.2.1 Event Types

#### 1.2.1.1 Producer Contribution

Recorded when `TaskDSubstrateContributionService.contributeCounts()` is called.

Fields: `event`, `entity_id`, `role`, `agent_id`, `experiment_id`, `target_chunk`, `requested_count`, `computed_impulse`, `applied`, `at_tick`, `reason`

#### 1.2.1.2 Receiver Inference

Recorded when `TaskDReceiverEntity.cycle(observation)` is called.

Fields: `event`, `entity_id`, `role`, `agent_id`, `experiment_id`, `observation_schema`, `greedy_action`, `action_name`, `logits`, `probabilities`, `at_tick`

#### 1.2.1.3 Outcome

Recorded when an episode concludes and collective outcome is computed.

Fields: `event`, `entity_id`, `role`, `agent_id`, `experiment_id`, `block_mined`, `collective_reward`, `joint_success`, `a1_success`, `a2_success`, `at_tick`

### 1.3 Persistence

#### 1.3.1 JSONL File Path

`simulation_lab/marl_phase6b/results/telemetry.jsonl`

#### 1.3.2 Flush Behavior

- After each `recordContribution()`, `recordDecision()`, or `recordOutcome()` call, the current in-memory buffer is flushed to the JSONL file
- The JSONL file is appended to (not overwritten)
- On server stop, `TaskDTelemetry.getInstance().clear()` persists any remaining events then clears the in-memory buffer
- I/O failures never abort field simulation; silently drop records

#### 1.3.2 File Rotation

No automatic file rotation is implemented. The single JSONL file grows over time. For production deployments, periodic manual rotation is recommended.

### 1.4 Error Handling

- I/O failures never abort field simulation; silently drop records
- Incomplete or interrupted trials remain identifiable in the JSONL record (events up to the point of failure are recorded)
- Missing measurements are explicitly recorded, not treated as zero
- The telemetry path `simulation_lab/marl_phase6b/results/telemetry.jsonl` is created automatically if it does not exist

## 2. Test Integration

### 2.1 Level B — Production Integration Tests

#### 2.1.1 Test: Task D Initialization

**Objective**: Verify Task D initialization through the real entrypoint.

**Procedure**:
1. Start a Fabric server with the Phase 6B mod
2. Check server log for `[UTD] marl_taskd_enabled=true/false`
3. Verify `ModEntities.registerModEntities()` was called (no errors)
4. Verify `TaskDLiveRuntime.registerLifecycle()` was called

**Expected**: Server starts successfully; `marl_taskd_enabled` state logged; no errors from Task D initialization

#### 2.1.2 Test: Configuration Loading

**Objective**: Verify `TaskDConfig.load(props)` is called from `UTDMod.loadConfig()`.

**Procedure**:
1. Examine `UTDMod.loadConfig()` source code
2. Verify `TaskDConfig.load(props)` appears in the method
3. Check that `marl_taskd_*` keys are read from `utd-mod-config.properties`

**Expected**: `TaskDConfig.load(props)` called; all `marl_taskd_*` keys have defaults; defaults logged at startup

#### 2.1.3 Test: Lifecycle Registration

**Objective**: Verify `TaskDLiveRuntime.registerLifecycle()` registers ServerLifecycleEvents.

**Procedure**:
1. Examine `TaskDLiveRuntime.registerLifecycle()` source code
2. Verify `ServerLifecycleEvents.SERVER_STARTED` and `SERVER_STOPPING` are registered
3. Check that `TaskDTelemetry.getInstance().clear()` is called on server stop

**Expected**: Lifecycle events registered; `clear()` called on server stop

#### 2.1.4 Test: Producer Contribution

**Objective**: Verify `TaskDSubstrateContributionService.contributeCounts()` through the production pathway.

**Procedure**:
1. Enable `marl_taskd_enabled=true`
2. Spawn producer entity via `/utdharness start producer <x> <z>`
3. Observe server log for contribution events
4. Check `simulation_lab/marl_phase6b/results/telemetry.jsonl` for `producer_contribution` events

**Expected**: `producer_contribution` events recorded in JSONL; contribution counts and impulses recorded

#### 2.1.5 Test: Receiver Observation and Inference

**Objective**: Verify receiver observes 10-D substrate and infers action via frozen policy.

**Procedure**:
1. Enable `marl_taskd_enabled=true`
2. Spawn receiver entity via `/utdharness start receiver <x> <z>`
3. Observe server log for inference events
4. Check `simulation_lab/marl_phase6b/results/telemetry.jsonl` for `receiver_inference` events

**Expected**: `receiver_inference` events recorded in JSONL; greedy action, action name, logits, probabilities recorded

#### 2.1.6 Test: Outcome Recording

**Objective**: Verify outcome events are recorded with correct collective reward.

**Procedure**:
1. Run a full trial (producer contribution + receiver observation + action + block mined/Not mined)
2. Check `simulation_lab/marl_phase6b/results/telemetry.jsonl` for `outcome` events

**Expected**: `outcome` events recorded in JSONL; collective reward, joint success, block mined recorded

### 2.2 Level C — Causal Integration Tests

#### 2.2.1 Test: B_SHARED - D_RELAY_WRONG Contrast

**Objective**: Reproduce the corrected Phase 4 contrast where the only systematic variable is relay placement.

**Procedure**:
1. Select two seeds from [4101,4110], e.g., seed=4101 for both conditions
2. Run paired trials:
   - Trial A: `TaskDExperimentTask` with condition `"B_SHARED"`, seed=4101
   - Trial B: `TaskDExperimentTask` with condition `"D_RELAY_WRONG"`, seed=4101
3. Record collective rewards for both trials
4. Compute: `diff = mean(B_SHARED_collective) - mean(D_RELAY_WRONG_collective)`
5. Record trial counts, raw outcomes, effect sizes, CIs, seed variation

**Expected**: 
- Only systematic difference: relay location (correct vs opposite)
- diff value depends on policy-seed pairing
- diff may be positive, negative, or near zero depending on correlation between policy action and relay site

#### 2.2.2 Test: Matched-Seed Protocol

**Procedure**:
1. For each seed s in {4101, 4102, ..., 4110}:
   - Run `TaskDExperimentTask("B_SHARED", s)`
   - Run `TaskDExperimentTask("D_RELAY_WRONG", s)`
2. Record per-seed collective rewards: `b_s`, `d_s`
3. Compute difference: `delta_s = b_s - d_s`
4. After n=10 seeds: compute mean, median, std dev, 95% CI of delta_s
5. Report failed trials (if any) and exclusion reasons

#### 2.2.3 Test: Seed 4105 Qualification

**Note**: Seed 4105 is noted as a degenerate outlier qualification in the corrective protocol; all seeds 4101–4110 are accepted and used. The seed should be included in the trial cohort and its behavior documented.

## 3. Telemetry Verification

### 3.1 JSONL File Verification

1. Start server with `marl_taskd_enabled=true`
2. Run a trial
3. Check `simulation_lab/marl_phase6b/results/telemetry.jsonl` exists
4. Verify JSONL format: one valid JSON object per line
5. Verify expected event types present: `producer_contribution`, `receiver_inference`, `outcome`
6. Verify each line has required fields for its event type

### 2.2 Sample Verification

```bash
# Count events
wc -l simulation_lab/marl_phase6b/results/telemetry.jsonl

# Check first line is valid JSON
head -1 simulation_lab/marl_phase6b/results/telemetry.jsonl | python3 -m json.tool > /dev/null && echo "Valid JSON" || echo "Invalid JSON"

# Check event types present
grep -c "producer_contribution" simulation_lab/marl_phase6b/results/telemetry.jsonl
grep -c "receiver_inference" simulation_lab/marl_phase6b/results/telemetry.jsonl
grep -c "outcome" simulation_lab/marl_phase6b/results/telemetry.jsonl
```

## 2.2 Telemetry Persistence Verification

1. Start server
2. Run multiple trials
3. Stop server
4. Verify `simulation_lab/marl_phase6b/results/telemetry.jsonl` exists and has events from all trials
5. Restart server; verify telemetry persists (events from previous trials still in file)
6. Verify `TaskDTelemetry.getInstance().clear()` clears the in-memory buffer (new trials start with empty buffer)
