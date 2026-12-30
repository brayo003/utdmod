# Phase 6 Observation and Action Contract Report

## 1. Corrected Task D Observation Contract

### 1.1 Schema Identifiers

| Property | Value |
|---|---|
| Schema ID | `utd-phase4-agent-obs-v1` |
| Observation dimension | 10 (full), 4 (ordinary) + 6 (substrate) |
| Action schema ID | `utd-phase4-action-v1` |
| Action dimension | 3 |
| Implementation version | `utd-marl-phase6-taskd-v1` |
| Telemetry schema ID | `utd-phase6-taskd-telemetry-v1` |

### 1.2 Feature Specification (Full 10-D)

| Index | Feature Name | Type | Range / Normalization | Source |
|---|---|---|---|---|
| `o[0]` | `role_is_receiver` | double | exactly `1.0` when observation is for receiver role | fixed |
| `o[1]` | `phase_norm` | double | `0.0` (phase 0) or `1.0` (phase 1) | corrected Phase 4 |
| `o[2]` | `public_cue_a` | double | `(seed & 0xFFFF) / 65535.0` — per-episode noise cue | corrected Phase 4 |
| `o[3]` | `public_noise` | double | `(seed & 0xFFFF) / 65535.0` — independent per-episode noise | corrected Phase 4 |
| `o[4]` | `self_activation` | double | substrate published activation value at SELF chunk | `MinecraftObservationAdapter.sample` |
| `o[5]` | `self_memory` | double | substrate published memory value at SELF chunk | `MinecraftObservationAdapter.sample` |
| `o[6]` | `west_activation` | double | substrate published activation at WEST chunk (−1,0) | `MinecraftObservationAdapter.sample` |
| `o[7]` | `west_memory` | double | substrate published memory at WEST chunk (−1,0) | `MinecraftObservationAdapter.sample` |
| `o[8]` | `east_activation` | double | substrate published activation at EAST chunk (+1,0) | `MinecraftObservationAdapter.sample` |
| `o[9]` | `east_memory` | double | substrate published memory at EAST chunk (+1,0) | `MinecraftObservationAdapter.sample` |

### 1.3 Normalization

- **Formula:** `x_norm = (x - input_offset) * input_scale`
- **input_offset:** `[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]` (all zeros)
- **input_scale:** derived from training-cohort standard deviations; frozen; see frozen model checkpoint `input_scale` field
- **No upper clamp** applied after normalization; values may exceed [-1,1] if substrate magnitude large
- **No runtime re-normalization:** offset/scale fixed at model load time from checkpoint metadata

### 1.4 Missing / Unhandled Value Semantics

| Situation | Handling |
|---|---|
| Chunk loaded but substrate not yet published | raise `TaskDObservationUnavailableException` |
| Chunk **unloaded** (not in world) | raise `TaskDObservationUnavailableException` with reason `UNLOADED_CHUNK` |
| Chunk **present** but not in published view | raise `TaskDObservationUnavailableException` with reason `MISSING_PUBLISHED_CHUNK` |
| Non-finite substrate value (NaN/Inf) | raise `TaskDObservationUnavailableException` with reason `NON_FINITE_SUBSTRATE` |
| **Never** treated as zero sentinel | explicit exception, not zero-fill |

### 1.5 Observation Construction Path (Production)

```
ChunkTensionData.getPublishedSubstrateView()
  ↓
MinecraftObservationAdapter.sample(data, chunkX, chunkZ, ex, ez, tick)
  ↓ features[] = 32-D array with block activation/memory etc.
  ↓
TaskDObservationAdapter.fromMinecraftObservation()
    ↓ validates required blocks present: SELF(0,0), WEST(−1,0), EAST(+1,0)
    ↓ extracts 6-D substrate: [self_act, self_mem, west_act, west_mem, east_act, east_mem]
    ↓ builds 4-D ordinary: [role_is_receiver=1.0, phase_norm, public_cue_a, public_noise]
    ↓ concatenates → 10-D feature vector
    ↓ TaskDObservation (schema-checked, finiteness-checked)
```

### 1.6 C_RELAY_CLEARED Controlled Override

- **Only** permitted controlled zeroing: when condition is `C_RELAY_CLEARED` and role is DECIDER,
  the substrate slice may be explicitly zeroed through `TaskDObservation.withControlledSubstrateOverride()`
- **Never** used for missing data; always labelled with `controlId = "C_RELAY_CLEARED"`
- The override replaces the 6-D substrate slice with all zeros while preserving the 4-D ordinary features
- All other conditions leave substrate slice untouched

### 1.7 Observation Provenance Metadata

Each `TaskDObservation` carries:

| Field | Source |
|---|---|
| `schema_id` | constant `utd-phase4-agent-obs-v1` |
| `receiver_id` | string; set at observation creation |
| `receiver_role` | `TaskDRole.RELAY` or `TaskDRole.DECIDER` |
| `receiver_chunk` | `ChunkPos` of the chunk the observation is for |
| `sampled_server_tick` | long; from `MinecraftObservationAdapter.sample()` |
| `published_epoch_id` | long; from `ChunkTensionData.getPublishedEpochId()` |
| `published_tick` | long; from `ChunkTensionData.getPublishedTick()` |
| `chunk_presence_mask` | bitmask of which of the 5 blocks are present in published view |
| `controlled_override` | boolean; true only when `withControlledSubstrateOverride` applied |
| `control_id` | string; `"C_RELAY_CLEARED"` or `null` |

## 2. Corrected Task D Action Contract

### 2.1 Action Schemas

| Role | Schema ID | Dimension | Action Names |
|---|---|---|---|
| Relay A1 | `utd-phase4-action-v1` | 3 | `{NOOP=0, RELAY_1=1, RELAY_2=2}` |
| Decider A2 | `utd-phase4-action-v1` | 3 | `{NOOP=0, CHOOSE_0=1, CHOOSE_1=2}` |

### 2.2 Action Definitions

| Action | Meaning | Reward | Success Condition |
|---|---|---|---|
| `NOOP` (0) | No action; stay idle | -0.2 | N/A (always partial failure) |
| `RELAY_0` / `CHOOSE_0` (1) | Execute relay at RELAY_SITE_0 / guess hidden bit = 0 | +1.0 if correct; -1.0 if wrong | `guess == hiddenBit` where `guess = effectiveAction - 1` |
| `RELAY_1` / `CHOOSE_1` (2) | Execute relay at RELAY_SITE_1 / guess hidden bit = 1 | +1.0 if correct; -1.0 if wrong | `guess == hiddenBit` where `guess = effectiveAction - 1` |

### 2.3 Invalid Action Handling

- If `requestedAction < 0` or `requestedAction >= 3`:
  - effective action = 0 (NOOP)
  - reward = -1.0
  - action valid = false
- The action is logged as invalid; substrate contribution still proceeds per condition

### 2.4 Decision Path

```
receiver observes 10-D TaskDObservation
  ↓
TaskDReceiverController.decide()
  ↓
model.infer(observation.features()) → logits → softmax → greedy_action
  ↓
greedy_action in {0,1,2} mapped to actionName
  ↓
TaskDOutcome.score(greedyAction, hiddenBit, receiverRole)
    ↓ reward and success computed
  ↓
task collective = A1reward + A2reward + 0.5 if joint success
```

### 2.5 Greedy Action Determination

1. `x = (obs - input_offset) * input_scale` (normalization, same as observation)
2. `h = tanh(W1 · x + b1)` (hidden layer, 32 tanh units)
3. `logits = W2 · h + b2` (3 output logits)
4. `probs = softmax(logits)` (numerically stabilized: max subtraction before exp)
5. `greedy_action = argmax_k probs[k]`

### 2.6 Policy Inversion / Readability

- The frozen model maps 10-D observation → 3 action probabilities via tanh MLP + softmax
- No direct interpretation of hidden weights; action meaning determined by reward structure
- `CHOOSE_0` = guess hiddenBit=0; `CHOOSE_1` = guess hiddenBit=1
- Model **not** trained for Phase 6; read-only deployment of frozen Phase 4 checkpoints

### 2.7 Action Logging per Decision

Each `TaskDDecision` records:

| Field | Description |
|---|---|
| `requested_action` | the action number 0/1/2 that was requested (before validation) |
| `effective_action` | 0/1/2 after validation (0=NOOP if invalid) |
| `action_name` | `"NOOP"` / `"RELAY_0"` / `"RELAY_1"` or `"CHOOSE_0"` / `"CHOOSE_1"` |
| `action_valid` | boolean; true if requested in [0,2] |
| `logits` | 3-D array; raw pre-softmax values |
| `probabilities` | 3-D array; softmax probabilities |
| `model_id` / `model_version` | frozen checkpoint identifiers |

## 3. Cross-Contract Consistency

| Check | Requirement | Status |
|---|---|---|
| Observation schema matches model input | `utd-phase4-agent-obs-v1` / 10-D | ✅ enforced at construction |
| Action schema matches model output | `utd-phase4-action-v1` / 3-D | ✅ enforced at inference |
| Normalization identical for obs and model | same `input_offset`/`input_scale` from checkpoint | ✅ verified frozen |
| No private state leakage from producer to receiver | receiver observes only published substrate; no A0→A1 signal bypass | ✅ production substrate only |
| Missing data raises exception, never zero | `TaskDObservationUnavailableException` | ✅ explicit semantics |
| C_RELAY_CLEARED override labelled and separate | `withControlledSubstrateOverride(..., "C_RELAY_CLEARED")` | ✅ documented control |
| Action space identical across all conditions | `{NOOP, RELAY_0, RELAY_1}` for A1; `{NOOP, CHOOSE_0, CHOOSE_1}` for A2 | ✅ constant across conditions |
| Role-is-receiver feature always 1.0 for observation | fixed | ✅ contract |

---

*This contract is derived from `CorrectiveContracts.java`, `CorrectiveTaskEnvironment.java`, `CorrectivePolicyInference.java`, and the 13 frozen Phase 4 model checkpoints (seeds 4101–4110). No retraining or reinterpretation has occurred.*
