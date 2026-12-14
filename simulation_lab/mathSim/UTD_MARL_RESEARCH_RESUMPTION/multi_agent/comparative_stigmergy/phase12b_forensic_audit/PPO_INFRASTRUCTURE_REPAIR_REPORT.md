# PPO Infrastructure Repair Report — Phase 12B

**Scope.** Preserve and document the two Phase‑12A PPO blockers, then repair them in an **isolated corrected module**. No production physics, reward, regeneration, or coefficients were changed. No PPO optimizer update, training, or hyperparameter tuning was performed.

**Artifacts.**
- Original (unchanged): `UTD_STAGE_C_CALIBRATION/scripts/MARL_LEARNING/ppo_architecture.py`
- Repaired (isolated): `phase12b_forensic_audit/ppo_repair/ppo_architecture_repaired.py`
- Test harness: `scripts/stage_d_ppo_repair_test.py`
- Results: `results/stage_d_ppo_repair_tests.json`

The original file was **not modified**; the original defects are preserved as evidence and are reproduced by the test harness.

---

## 1. Original defects (reproduced)

`results/stage_d_ppo_repair_tests.json → original_defects_preserved`:

| Defect | Reproduction | Error |
|---|---|---|
| Native low-dimensional forward | `PPODiscreteActor(observation_dim=7/12/17)(randn(2,dim))` | `RuntimeError: mat1 and mat2 shapes cannot be multiplied (2x12 and 32x12)` (and 2x7, 2x17) |
| Native 32 forward | `observation_dim=32` | works (out shape 2x6) |
| Checkpoint save | `PPOAgent(...).save_checkpoint(path)` | `NameError: name 'buffer' is not defined` |

**Root causes**

1. `PPODiscreteActor.__init__` and `PPOCritic.__init__` built
   `nn.Linear(32, observation_dim)` when `observation_dim < 32`. That layer expects a **32‑D input** and produces `observation_dim`, the reverse of what is needed, so every native 12/17/7 input fails. The critic also had `nn.Linear(hidden_dim, 64)` after a layer of width 64, which mismatches when `hidden_dim != 64`.
2. `PPOAgent.save_checkpoint` referenced an undefined local `buffer` while building `config['advantage_estimator']`.

## 2. Repair

### Defect 1 — dimensions

- Removed the inverted projection entirely.
- Actor and critic now start with `nn.Linear(observation_dim, hidden_dim)`; the critic uses `hidden_dim` consistently (`hidden_dim → hidden_dim → value_head`).
- `forward` **asserts** the incoming feature width equals `observation_dim` and raises `ValueError` on mismatch. There is **no silent padding or truncation**.
- CC (32‑D) remains supported because `observation_dim` is taken from the caller.

### Defect 2 — checkpoint

- `save_checkpoint(path, buffer=None, advantage_estimator=None)` resolves the estimator from the argument → attached buffer → agent default, so it never touches an undefined name.
- Serializes actor/critic state dicts, both optimizer state dicts, `total_steps`, `update_count`, `epoch`, parameter snapshots, RNG state, and config (including the two observation dims).
- When a rollout buffer is supplied, its arrays and estimator are serialized; `load_checkpoint(..., restore_buffer=True)` returns them.
- `load_checkpoint` restores params, optimizers and metadata and returns a verification dict.

## 3. Verification results

`results/stage_d_ppo_repair_tests.json → verdict`:

```json
{
  "original_forward_fails_low_dim": true,
  "original_save_fails": true,
  "repaired_actor_critic_all_dims": true,
  "repaired_checkpoint_roundtrip": true,
  "repaired_rollout_buffer": true,
  "repaired_real_backends": true,
  "all_repaired_checks_pass": true
}
```

### 3.1 Forward / contract (dims 7, 12, 17, 32)

For each dim: actor batch `[4,dim] → [4,6]`, actor single `[dim] → [6]`, critic batch `→ [4,1]`, critic single `→ [1]`; all finite. A deliberately wrong width (`dim+1`) raises `ValueError` (no silent concealment). CC‑32 and native 7/12/17 all pass.

### 3.2 Checkpoint round trip (dims 7, 12, 17, 32)

For each dim: save → fresh agent → load (strict) →
- actor parameters equal: yes,
- critic parameters equal: yes,
- optimizer state equal: yes (**serialization probe** — Adam state was hand‑seeded to exercise the round trip; **no gradient step** was taken),
- metadata `total_steps=777`, `update_count=5`, `epoch=3`: restored,
- RNG state restored,
- config advantage estimator (`gae`) and observation dim restored,
- deterministic inference: same action before and after reload.

### 3.3 Rollout buffer

`RolloutBuffer(dim=17, estimator="gae")` with three transitions was saved inside the checkpoint and reloaded: buffer flag, estimator, `pos`, observations, actions and agent ids all match. The checkpoint no longer depends on a bound local buffer.

### 3.4 Real backend observations

Actual environment observations were fed through the repaired actor/critic/agent for all four backends in both modes:

| Model | Native dim | CC dim | Forward OK |
|---|---|---|---|
| A1 | 12 | 32 | yes |
| A2 | 12 | 32 | yes |
| B | 17 | 32 | yes |
| C | 32 | 32 | yes |
| D | 7 | 32 | yes |

## 4. Restrictions honoured

- No optimizer step, no `update()` call, no training, no tuning.
- Original PPO file untouched; original defects preserved and reproduced.
- No production physics/reward/regeneration change.
- No historical experiment result changed.

## 5. Status

Both PPO interfaces are now **operational in the isolated repaired module**: native low‑dimensional inputs (12/17/7) and capacity‑controlled 32‑D inputs both forward correctly, and checkpoint save/load round‑trips parameters, optimizer state, metadata, RNG and rollout buffer. To adopt, replace the defective `save_checkpoint` and the two network definitions with the repaired module; this is delivered separately rather than overwriting the original so the defect evidence is retained.
