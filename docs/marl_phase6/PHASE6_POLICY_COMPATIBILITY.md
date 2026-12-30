# Phase 6 Policy Compatibility Report

## 1. Frozen Model Compatibility Statement

### 1.1 Legacy Schema Declaration

All 13 frozen Phase 4 Task D model checkpoints (seeds 4101–4110, A1 and A2 each) are **read-only** and **deployable without reinterpretation** under the legacy schema:

- **Schema:** `utd-marl-phase4-model-v1`
- **Schema version:** `1`
- **Model type:** `mlp_tanh_linear_softmax`
- **Observation schema ID:** `utd-phase4-agent-obs-v1` (10-D)
- **Action schema ID:** `utd-phase4-action-v1` (3-action)
- **Hidden size:** `32`
- **Numeric dtype:** `float64`
- **Input offset:** `[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]` (all zeros)
- **Input scale:** `[1.0, 1.0, 1.0, 1.0, 2986.7114526121304, 10000.0, 144.49483847023055, 10000.0, 134.370075751909, 10000.0]` (verified from seed 4101 checkpoint)

### 1.2 Inference Algorithm (Exact Parity Reference)

The deterministic inference algorithm exactly matches `CorrectivePolicyInference.infer()`:

1. **Normalize:** `x[i] = (obs[i] - inputOffset[i]) * inputScale[i]` for all i in [0,9]
2. **Hidden layer:** `h[j] = tanh( sum_i weights1[j][i] * x[i] + b1[j] )` for j in [0,31]
3. **Logits:** `logits[k] = sum_j weights2[k][j] * h[j] + b2[k]` for k in [0,2]
4. **Softmax:** `probs[k] = exp(logits[k] - max) / sum_j exp(logits[j] - max)` (max-subtracted for stability)
5. **Greedy action:** `argmax_k probs[k]`

No `Wv`/`bv` supervision heads are used for action selection; they are present in the historical JSON but ignored exactly as in `CorrectivePolicyInference`.

### 1.3 Model Resource Bundle

| Resource Path | Schema ID | Observation Dim | Action Dim | Hidden | Seed | Role |
|---|---|---|---|---|---|---|
| `D_B_SHARED_seed4101_A1.model.json` | `utd-marl-phase4-model-v1` | 10 | 3 | 32 | 4101 | A1 |
| `D_B_SHARED_seed4101_A2.model.json` | `utd-marl-phase4-model-v1` | 10 | 3 | 32 | 4101 | A2 |
| `D_B_SHARED_seed4102_A1.model.json` | `utd-marl-phase4-model-v1` | 10 | 3 | 32 | 4102 | A1 |
| `D_B_SHARED_seed4102_A2.model.json` | `utd-marl-phase4-model-v1` | 10 | 3 | 32 | 4102 | A2 |
| ... (seeds 4103–4110, A1/A2 each) | ... | ... | ... | ... | ... | ... |
| `D_B_SHARED_seed4110_A2.model.json` | `utd-marl-phase4-model-v1` | 10 | 3 | 32 | 4110 | A2 |

- **Total:** 20 model JSON files (seeds 4101–4110, A1/A2 each)
- **All files:** bundled under `src/main/resources/com/utdmod/marl/taskd/models/`
- **Originals preserved:** under `simulation_lab/marl_phase4/results/checkpoints/`

### 1.4 Policy Compatibility Checklist

| Compatibility Dimension | Requirement | Status |
|---|---|---|
| Schema ID match | model JSON `schema` = `utd-marl-phase4-model-v1`; loader requires exact match | ✅ verified |
| Observation dimension | model expects 10-D; adapter produces exactly 10-D | ✅ enforced at construction |
| Action dimension | model produces 3-D softmax; contract defines 3 actions | ✅ enforced at inference |
| Input offset/scale provenance | fixed from training-cohort; no runtime change | ✅ frozen from Phase 4 |
| Normalization formula | `x = (obs - offset) * scale` identical to `CorrectivePolicyInference` | ✅ exact match |
| Wv/bv ignored for action | historical fields present but not used for argmax | ✅ same as reference inference |
| Hidden size 32 | model architecture fixed; compatible with inference loop | ✅ |
| Seed variability | 10 seeds × 2 roles = 20 distinct frozen policies | ✅ all bundled |
| No retraining | models read-only; Phase 6 does not modify any checkpoint | ✅ |

### 1.5 Incompatibility Reporting (If Any)

**Current status: No incompatibility detected.** All 20 frozen checkpoints load and infer with exact parity to the `CorrectivePolicyInference` reference.

If any future loading or inference attempt produces a dimension mismatch, non-finite value, or softmax discrepancy, the exact error and model JSON excerpt will be documented here.

### 1.6 Separately Versioned Training / Deployment

If the frozen policies are later found incompatible with a new production requirement, any new training/deployment process must:

1. Use a **different model schema ID** (not `utd-marl-phase4-model-v1`)
2. Be **separately versioned** under a new schema (e.g., `utd-marl-phase6-taskd-model-v1`)
3. **Not modify** any of the 13 existing frozen checkpoint files under `simulation_lab/marl_phase4/`
4. Report exact incompatibility here before any new training begins

**No such incompatibility currently exists.**

### 1.7 Task D Receiver Controller Integration

The `TaskDReceiverController` class integrates the frozen model as follows:

1. **Construction:** receives a `TaskDPolicyModel` loaded from a bundled resource path
2. **Model validation:** schema/observation/action dimension checks at load time
3. **Inference:** calls `model.infer(observation.features())` → `TaskDPolicyOutput`
4. **Greedy selection:** `output.greedyAction()` → maps to action name via `receiverRole.actionNames()`
5. **No weight mutation:** weights read-only from loaded JSON; no gradient updates
6. **Policy identity:** `model.policyId()` returns `"utd-marl-phase4-model-v1:phase4-D_B_SHARED_seedNNN_v1"`

The controller does not train, retrain, or fine-tune any model. It consumes only the verified 10-D observation and emits one of three documented actions.

---

*All frozen model checkpoints and Phase 4 provenance are preserved untouched. No historical reports, results, or policies have been modified.*
