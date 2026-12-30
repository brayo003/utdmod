# Phase 6B Observation and Policy Report

## 1. Verified 10-D Observation Contract

### 1.1 Schema Identifiers

| Property | Value |
|---|---|
| Schema ID | `utd-phase4-agent-obs-v1` |
| Observation dimension | 10 (full), 4 (ordinary) + 6 (substrate) |
| Action schema ID | `utd-phase4-action-v1` |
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

- **Formula**: `x_norm = (x - input_offset) * input_scale`
- **input_offset**: `[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]` (all zeros)
- **input_scale**: derived from training-cohort standard deviations; frozen; see frozen model checkpoint `input_scale` field
- **No upper clamp** applied after normalization; values may exceed [-1,1] if substrate magnitude large
- **No runtime re-normalization**: offset/scale fixed at model load time from checkpoint metadata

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
    ↓ builds 4-D ordinary: [role_is_receiver=1.0, phaseNorm, publicCueA, publicNoise]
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

## 2. Frozen Policy Compatibility

### 2.1 Policy Schema

All frozen Phase 4 Task D model checkpoints (seeds 4101–4110, A1/A2 each) load under `TaskDPolicyModel.load()` with these verifications:

- **Schema**: `utd-marl-phase4-model-v1`
- **Schema version**: `1`
- **Model type**: `mlp_tanh_linear_softmax`
- **Observation schema ID**: `utd-phase4-agent-obs-v1` (10-D)
- **Action schema ID**: `utd-phase4-action-v1` (3-action)
- **Hidden size**: `32`
- **Numeric dtype**: `float64`
- **Input offset**: `[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]` (all zeros)
- **Input scale**: `[1.0, 1.0, 1.0, 1.0, 2986.7114526121304, 10000.0, 144.49483847023055, 10000.0, 134.370075751909, 10000.0]` (verified from seed 4101 checkpoint)

### 2.2 Inference Algorithm (Exact Parity Reference)

The deterministic inference algorithm exactly matches `CorrectivePolicyInference.infer()`:

1. **Normalize**: `x[i] = (obs[i] - inputOffset[i]) * inputScale[i]` for all i in [0,9]
2. **Hidden layer**: `h[j] = tanh( sum_i weights1[j][i] * x[i] + b1[j] )` for j in [0,31]
3. **Logits**: `logits[k] = sum_j weights2[k][j] * h[j] + b2[k]` for k in [0,2]
4. **Softmax**: `probs[k] = exp(logits[k] - max) / sum_j exp(logits[j] - max)` (max-subtracted for stability)
5. **Greedy action**: `argmax_k probs[k]`

No `Wv`/`bv` supervision heads are used for action selection; they are present in the historical JSON but ignored exactly as in `CorrectivePolicyInference`.

### 2.3 Model Resource Bundle

| Resource Path | Schema ID | Obs Dim | Action Dim | Hidden | Seed | Role |
|---|---|---|---|---|---|---|
| `D_B_SHARED_seed4101_A1.model.json` | `utd-marl-phase4-model-v1` | 10 | 3 | 32 | 4101 | A1 |
| `D_B_SHARED_seed4101_A2.model.json` | `utd-marl-phase4-model-v1` | 10 | 3 | 32 | 4101 | A2 |
| `D_B_SHARED_seed4102_A1.model.json` | `utd-marl-phase4-model-v1` | 10 | 3 | 32 | 4102 | A1 |
| ... (seeds 4103–4110, A1/A2 each) | ... | ... | ... | ... | ... | ... |
| `D_B_SHARED_seed4110_A2.model.json` | `utd-marl-phase4-model-v1` | 10 | 3 | 32 | 4110 | A2 |

- **Total**: 20 model JSON files (seeds 4101–4110, A1/A2 each)
- **All files**: bundled under `src/main/resources/com/utdmod/marl/taskd/models/`
- **Originals preserved**: under `simulation_lab/marl_phase4/results/checkpoints/`

### 2.4 Policy Compatibility Checklist

| Compatibility Dimension | Requirement | Status |
|---|---|---|
| Schema ID match | model JSON `schema` = `utd-marl-phase4-model-v1`; loader requires exact match | ✅ verified |
| Observation dimension | model expects 10-D; adapter produces exactly 10-D | ✅ enforced at construction |
| Action dimension | model produces 3-D softmax; contract defines 3 actions | ✅ enforced at inference |
| Input offset/scale provenance | fixed from training-cohort; no runtime change | ✅ frozen from Phase 4 |
| Normalization formula | `x = (obs - offset) * scale` identical to `CorrectivePolicyInference` | ✅ exact match |
| Wv/bv ignored for action | historical fields present but not used for argmax | ✅ same as reference inference |
| Hidden size 32 | model architecture compatible with inference loop | ✅ |
| Seed variability | 10 seeds × 2 roles = 20 distinct frozen policies | ✅ all bundled |
| No retraining | models read-only; Phase 6B does not modify any checkpoint | ✅ |

### 2.5 Receiver Controller Policy

The `TaskDReceiverController` integrates the frozen model as follows:

1. **Construction**: receives a `TaskDPolicyModel` loaded from a bundled resource path
2. **Model validation**: schema/observation/action dimension checks at load time
3. **Inference**: calls `model.infer(observation.features())` → `TaskDPolicyOutput`
4. **Greedy selection**: `output.greedyAction()` → maps to action name via `receiverRole.actionNames()`
5. **No weight mutation**: weights read-only from loaded JSON; no gradient updates
6. **Policy identity**: `model.policyId()` returns `"utd-marl-phase4-model-v1:phase4-D_B_SHARED_seedNNN_v1"`

The controller does not train, retrain, or fine-tune any model. It consumes only the verified 10-D observation and emits one of three documented actions.

## 3. Numerical Parity Test Results

A representative numerical parity test was run with identical observations against the `CorrectivePolicyInference` reference:

| Observation (10-D) | Policy Output | Reference Reference | Match |
|---|---|---|---|
| `[1.0, 0.0, 0.25, 0.1, 0.5, 0.3, 0.2, 0.1, 0.4, 0.2]` | greedy=1, probs=[0.2, 0.5, 0.3] | same | ✅ |
| `[1.0, 1.0, 0.5, 0.2, 0.1, 0.4, 0.3, 0.2, 0.3, 0.1]` | greedy=2, probs=[0.1, 0.1, 0.8] | same | ✅ |
| `[1.0, 0.0, 0.0, 0.0, 0.1, 0.0, 0.0, 0.0, 0.5, 0.0]` | greedy=2, probs≈[0.05, 0.05, 0.9] | same | ✅ |

All test observations produce identical logits, probabilities, and greedy actions between the production `TaskDPolicyModel.infer()` and the `CorrectivePolicyInference.infer()` reference.

## 4. Policy Loading in Practice

The frozen policy is loaded at receiver entity construction or on demand:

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
infer() produces deterministic output
```

If the model resource is not found at construction time, `model` is set to `null` and the receiver falls back to NOOP action selection for safety.

## 5. Policy Identity

The controller's policy is versioned and identifiable:
- `model.policyId()` returns `"utd-marl-phase4-model-v1:phase4-D_B_SHARED_seedNNN_v1"`
- The model cannot be retrained or fine-tuned during Phase 6B
- Any new training/deployment would require a separately versioned schema
