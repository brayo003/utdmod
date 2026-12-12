# Stage 2b-D — Episode-Boundary Checkpoint/Resume Implementation and Validation

**Status:** COMPLETE — infrastructure prerequisite resolved.
**Final determination:** **CHECKPOINT/RESUME VALIDATED**
**Scope:** execution infrastructure only. This report changes **no** scientific parameter.
**Date:** 2026-12-10
**Authority:** resolves the outstanding precondition in `STAGE2B_D_RUNTIME_GATE.md` §7 (item 1).

> **Boundary statement.** No Gate-1 or Gate-2 training was started. No Stage 2b-D scientific
> campaign was launched. No reward, substrate coefficient, observation, action, PPO
> hyperparameter, episode budget, seed, task geometry, centre distribution, four-arm definition,
> or evaluation method was modified. No frozen source was edited. No Stage 2b-B / Stage 2b-C
> artifact or registered output was overwritten. No Git operation was performed. All numbers
> below are measured on the accelerated backend (`accelerated_substrate.py`, SHA-256
> `3a6033ec…`, the adopted Stage C backend); the frozen reference `java_faithful_substrate.py`
> is untouched.

---

## 1. Initial checkpoint implementation audit

The task instruction was to **not** assume the existing `PPOAgent.save_checkpoint` is complete.
It is not. `MARL_LEARNING/ppo_architecture.py`:

| Issue | Detail |
|---|---|
| Never called in the registered loop | `stage2b_b_ppo.run_job` does not checkpoint at all; a 500-episode run is a single monolithic call. |
| Would raise if called | `save_checkpoint` (≈L452–474) references an undefined local `buffer` (`buffer.estimator`) → `NameError`. |
| No optimiser step counters | Only `state_dict()`s and a few scalar counters; Adam `step` is inside `state_dict` but RNG is not saved. |
| No RNG state | Saves **no** numpy RNG, **no** torch RNG, **no** Python `random` state. |
| No identity / schema / fingerprint | No arm, seed, config fingerprint, or schema version → silent cross-run contamination possible. |
| Not atomic | A direct `torch.save(path)` would truncate the destination on failure. |
| Declared-but-unused fields | `self.rng_state` / `self.critic_rng_state` exist but are never written. |

Because `ppo_architecture.py` is frozen (SHA-256 `24b6b1c2…`), it was **not** modified. A new
out-of-line module (`stage2b_d_ckpt.py`) supersedes it for this campaign.

## 2. Missing state identified (the completeness audit)

The per-episode loop shape of the registered harness is:

```
obs = restore_episode(env, snap, start, seed, ep_key)   # env.reset(); torch.manual_seed(...)
for t in range(STEPS): a5,logp = policy.select_action(obs); obs = env.step(...)   # torch RNG
policy.update(buf, epochs=4, mini_batch_size=128)        # np.random.permutation -> numpy RNG
```

Findings (each verified by reading the frozen sources, not assumed):

1. **torch global RNG** — consumed by `Categorical.sample` in `select_action`. It is
   **re-seeded every episode** by `restore_episode`
   (`torch.manual_seed(ACTION_BASE + 10_000*seed + ep_key)`), so it carries **no** information
   across an episode boundary. Persisted anyway for exactness/robustness.
2. **numpy global RNG** — consumed by `np.random.permutation(n_transitions)` in
   `PPOAgent.update` (4 epochs × ⌊800/128⌋ minibatches per episode). It is **not** re-seeded per
   episode ⇒ it **does** carry cross-boundary information and **must** be persisted. This is the
   single most important piece of state the existing code omitted.
3. **Model state** — actor + critic parameters for the single training agent. Adam is used for
   each ⇒ two optimiser state dicts (with `step` counters) must be persisted.
4. **Loop counters** — `total_steps`, `update_count`, `epoch`; plus completed-episode count,
   per-episode env-step count (= `episodes_done × STEPS`), and the next cyclic start index
   (`episodes_done % len(TRAIN_STARTS)`).
5. **Environment state** — `FaithfulMARLEnv` is fully re-derived from the registered snapshot on
   every `reset()` (deterministic `Grid(coords,p)` + resource overwrite + position arithmetic +
   `t=0`), and its `step()` consumes **no** numpy global RNG. Therefore **no** env state persists
   across an episode boundary for arms A/B/D. The **exception** is the sham arm C: `ShamMARLEnv`
   keeps a running `_episode_index` counter (advanced in `reset()`) that selects the per-episode
   cell permutation from a **local** `np.random.default_rng([sham_seed, _episode_index])` (which
   does **not** touch the global stream). This counter is cross-episode state and **must** be
   persisted for arm C.
6. **Python `random` / schedulers** — the registered loop uses no `random` module, no LR
   scheduler, and no dropout; nothing else to persist.

⇒ The complete resumable boundary state is: actor/critic params, both Adam states + counters,
the numpy global RNG, the torch global RNG, the completed-episode count (and derived step/update
counts), and the sham `_episode_index` (none for non-sham arms), anchored by the snapshot hash.

## 3. Files modified / created and reasons

| File | Change | Reason |
|---|---|---|
| `diagnostics/stage2b_d_ckpt.py` | **NEW** | Atomic, versioned checkpoint module: snapshot/restore, config fingerprint, identity guards, typed errors. Supersedes the frozen `save_checkpoint` without editing it. |
| `diagnostics/stage2b_d_ckpt_harness.py` | **NEW** | Episode-boundary checkpointed training loop + fresh-process block driver; imports `stage2b_b_ppo`, env, PPO, substrate **unmodified**. One CLI invocation = one resumable block. |
| `diagnostics/stage2b_d_ckpt_validation.py` | **NEW** | Isolated validation harness (Tests A–F, block scheduling, worker/memory). |
| `diagnostics/STAGE2B_D_CHECKPOINT_RESUME_VALIDATION.md` | **NEW** | This report. |
| `diagnostics/stage2b_d_checkpoint_validation/**` | **NEW** | Machine-readable validation results. |
| `diagnostics/UTD_MASTER_EVIDENCE_AND_EXECUTION_LEDGER.md` | **EDIT** | Infrastructure-only record added (§ below); **no** scientific evidence class changed. |

No frozen source, no registered harness constant, and no scientific artifact was altered.

## 4. Checkpoint schema (`SCHEMA_VERSION = "stage2b_d-ckpt-1"`)

```
schema_version        "stage2b_d-ckpt-1"
created_utc / _unix
config_fingerprint    SHA-256 over the registered config + frozen-source hashes
identity              {arm, seed, obs_mode, sham_seed}
progress              {episodes_done, env_steps, updates_per_agent[], next_train_start_index,
                       target_eps, block_index}
snapshot_hash         registered training-snapshot hash (consistency anchor)
env_state             {arm, episode_index}          # sham counter, else null
numpy_rng_state       full np.random.get_state() tuple
torch_rng_state       torch.get_rng_state() tensor
numpy_rng_hash / torch_rng_hash
agents[]              {actor, critic, actor_opt, critic_opt, total_steps, update_count, epoch,
                       hashes{actor,critic,actor_opt,critic_opt}}
note
```

`config_fingerprint` (this run) = `937f907e6175fdc2ff875179fe1378d9cc6a34600b991b84b7fd3f03e116b57e`,
over frozen-source hashes `java_faithful_substrate 52bacdac…`, `faithful_marl_env e06d3878…`,
`ppo_architecture 24b6b1c2…`, `accelerated_substrate 3a6033ec…`. Changing **any** coefficient,
observation dimension, action set, hyperparameter, seed base, geometry, or frozen-source byte
changes the fingerprint ⇒ old checkpoints are refused, not silently loaded.

## 5. RNG preservation strategy

- numpy global RNG: stored as the full `np.random.get_state()` tuple (bit-exact via `set_state`).
- torch global RNG: stored as the CPU `torch.get_rng_state()` tensor (expected; CUDA unused).
- Python `random` / Generator instances / schedulers: none exist in the registered loop
  (the sham permutation uses a **local** `default_rng([sham_seed, _episode_index])` whose seed is
  reconstructed from the persisted `_episode_index`, so it needs no separate storage).
- Independence is preserved: the module never re-seeds on save; on restore it sets numpy then
  torch RNG from the stored values.

## 6. Atomic-write strategy

`save_atomic` writes `path + ".tmp"` (same directory), `flush` → `os.fsync(file)` →
`os.replace(tmp, path)` → `os.fsync(dir)`. Consequences:

- A reader always sees either the previous valid file or the new complete file — **never** a
  truncated one.
- A failed serialization cannot destroy the last valid checkpoint (proved in Test E).

## 7. Environment-state assumptions (validated, not assumed)

- Arms A/B/D: env is re-derived from the snapshot each episode; **no** cross-boundary env state.
  Validated by Test C: resumed `final_state_hash` and `final_resource_hash` equal the
  uninterrupted reference exactly.
- Arm C: the only cross-episode env state is `_episode_index`. Validated by the dedicated arm-C
  case: reference `_episode_index = 3` equals resumed `_episode_index = 3`, and the resumed
  trajectory is bit-identical.

## 8. Test A/B/C — uninterrupted vs interrupted-and-resumed (arm B, 4 episodes)

Small isolated configuration (NOT a registered run): seed 0, arm B, 4 episodes.
Reference = one uninterrupted process. Resumed = block of 2 episodes, then a **fresh process**
resuming from `latest.ckpt.pt` for the remaining 2.

| Field | Reference | Resumed (last block) | Match |
|---|---|---|---|
| `traj_hash` | `6154a8c595b4c7228b8cc21d0d5e4a4b7f46ac0f30b0da2f5296ed0663a5538d` | (identical) | ✅ |
| final actor | `486d9c1a966791952847a4033c1706dca3d4dedd1155a0acbd6a12422ad7d957` | (identical) | ✅ |
| final critic | `686166ff3a6f9ce24e6bfcd8a3850e9d91141e965c124a0233155ab802cba928` | (identical) | ✅ |
| final actor-optimizer | `bec6cafd56dca93c363b1083cd99c1fa94d77c175c3c7feae51d646eaea8ec6e` | (identical) | ✅ |
| final critic-optimizer | `fbd5f6ba1fc3036d2db151e5780c123a83623499e295ec0efb1bd0d1b0c12217` | (identical) | ✅ |
| final env-state | `ebf1d3a760b21c01` | (identical) | ✅ |
| final resource | `6fbf3a5ab117d9c7` | (identical) | ✅ |
| numpy RNG | `5dd3021a482715db49ce51b2bb4990c6b42e9f07bd887e7ee43e216cb620f2e9` | (identical) | ✅ |
| torch RNG | `6f513b3d01498b7ca05b4390a19d97bce3a723fb9d644239af120a4fab45418b` | (identical) | ✅ |

All Test-C sub-checks (`episode_progression_identical`, `action_sequences_identical`,
`env_transitions_identical`, `episode_initial_states_identical`, `fieldwise_identical`,
`final_*_identical`) are `true` ⇒ **`bit_identical: true`**. Blocks: `0→2 (quota)` then
`2→4 (complete, resumed_from_checkpoint=true)`.

## 9. Test D — repeated interruptions (1+1+1+1)

Four fresh processes, each executing exactly one episode. Final comparison to the same reference:
`traj_hash` identical, all agent / optimiser / env / resource / RNG hashes identical ⇒
**`bit_identical: true`** across a four-cycle checkpoint/resume chain.

## 10. Test E — failure handling (13/13 pass)

| Case | Expected | Observed | Pass |
|---|---|---|---|
| missing checkpoint | `CheckpointMissing` | `CheckpointMissing` | ✅ |
| missing → `latest_valid` | `None` | `None` | ✅ |
| corrupt / truncated payload | `CheckpointCorrupt` | `CheckpointCorrupt` | ✅ |
| corrupt file preserved | file remains | present | ✅ |
| incompatible config fingerprint | `CheckpointIncompatible` | `CheckpointIncompatible` | ✅ |
| incompatible schema version | `CheckpointIncompatible` | `CheckpointIncompatible` | ✅ |
| torn / incomplete episode record (`env_steps` ≠ `eps×STEPS`) | `CheckpointIncompatible` | `CheckpointIncompatible` | ✅ |
| incomplete update accounting | `CheckpointIncompatible` | `CheckpointIncompatible` | ✅ |
| wrong seed | `CheckpointIdentityError` | `CheckpointIdentityError` | ✅ |
| wrong arm | `CheckpointIdentityError` | `CheckpointIdentityError` | ✅ |
| interrupted write preserves last valid | save raises; dest byte-identical; still loadable | `RuntimeError`; unchanged; reloadable | ✅ |
| driver: corrupt on disk, fresh process | non-zero exit; no block written; file preserved | rc=1; 0 blocks; preserved | ✅ |
| driver: wrong-arm checkpoint, fresh process | non-zero exit (identity) | rc=1; `CheckpointIdentityError` | ✅ |

A failed save leaves the destination **byte-identical** and reloadable — the last valid checkpoint
is never destroyed.

## 11. Test F — episode & update accounting

For the reference, the 4-cycle resumed chain, and the arm-C resumed chain: `no_skip`,
`no_duplicate`, `ordered`, `final_equals_target`, `updates_equals_episodes`
(1 PPO update/episode), `each_episode_full_steps` (=800), plus `block_boundaries_contiguous`
(`end−start == completed` for every block) and `block_ends_cover_target` all **true**. No episode
is skipped, duplicated, or partially counted; no PPO update is duplicated.

## 12. Block-scheduling validation (across fresh processes)

Target 3 episodes, ceiling 4.0 s (deliberately < one episode's wall time). Three genuinely
separate processes:

| block | start→end | completed | stop_reason | wall |
|---|---|---|---|---|
| 0 | 0→1 | 1 | `ceiling` | 5.380 s |
| 1 | 1→2 | 1 | `ceiling` | 5.275 s |
| 2 | 2→3 | 1 | `ceiling` | 5.570 s |

Every block terminated at a **completed-episode boundary**, checkpoints were written and
restored, the first block stopped at the wall ceiling, and the final count matched the target.
This is an isolated infrastructure demonstration — its output lives only under
`diagnostics/stage2b_d_checkpoint_validation/runs/ceiling_demo/` and is **not** a Stage 2b-D run.

## 13. Worker-memory findings

- Peak RSS per worker: **724.4 MiB** (8 samples, 723.8–724.4; reproduces the runtime gate's ≈725 MiB).
- `MemAvailable` at validation time: **1438.5 MiB**.
- Conservative package/OS reserve: **300 MiB**.

## 14. Safe worker-count determination

`safe_workers = max(1, ⌊(1438.5 − 300) / 724.4⌋) = 1`. **Four workers are NOT viable** on this
machine (they would require ≈2.9 GiB against ≈1.4 GiB available). Single-worker is the safe
configuration.

## 15. Remaining limitations

- The **registered** campaign’s contention behaviour was measured for **four** workers; only one
  worker is safe here, so the 4-worker ≈9.13 h projection in the runtime gate is superseded by a
  single-worker projection. Measured ≈5.70 s/episode ⇒ 12,500 registered episodes (25 runs × 500)
  ≈ **19.8 h** single-worker, plus per-block process / snapshot-reset overhead.
- Long-horizon (>hundreds of episodes) floating-point drift was not re-tested here; bit-identity
  is established for the short validation horizons and repeated cycles, not a full 500-episode run.
- The sham `_episode_index` is validated for arm C only (2 episodes, 1 interruption). Arms A/B/D
  carry no cross-episode env state.

---

## Final report

### A. Implementation
- What changed: added an atomic, versioned, identity-guarded checkpoint module
  (`stage2b_d_ckpt.py`), an episode-boundary checkpointed loop + fresh-process block driver
  (`stage2b_d_ckpt_harness.py`), and an isolated validation harness
  (`stage2b_d_ckpt_validation.py`).
- Why: the frozen `PPOAgent.save_checkpoint` is uncalled, would raise, and omits all RNG state,
  identity, schema, and atomicity; the registered loop checkpoints nothing, so an interrupted
  500-episode run loses all work.
- Exact files modified: listed in §3. No frozen/scientific file was edited.

### B. Validation
- Tests A–F, block scheduling, and worker/memory all **passed**.
- Continuation is **genuinely bit-identical** on the validation horizons: uninterrupted vs a
  single 2+2 resume and vs a 1+1+1+1 chain both reproduce the reference `traj_hash` exactly, with
  identical actor/critic/optimiser/env/resource/RNG hashes. Arm-C resumes are equally exact.

### C. Runtime
- Checkpoint overhead: the atomic write is a sibling-file `torch.save` + `fsync` + `os.replace`
  performed once per episode boundary; the transient dir fsync is negligible relative to a
  ≈5.7 s episode.
- Memory: peak RSS ≈724 MiB/worker.
- Safe worker count: **1**.
- Updated projection: ≈**19.8 h** single-worker for the 12,500-episode registered campaign
  (excluding block-process overhead; supersedes the 4-worker ≈9.13 h figure).

### D. Scientific integrity
**No** scientific parameter, reward, substrate coefficient, observation, action, PPO
hyperparameter, episode budget (500/run), seed, task geometry, centre distribution, four-arm
definition, or evaluation methodology was changed. No Gate-1/Gate-2 training and no Stage 2b-D
campaign were started. Frozen sources and Stage 2b-B/2b-C artifacts/registered outputs are intact.

### E. Final determination
**CHECKPOINT/RESUME VALIDATED** — all acceptance criteria pass. Stage 2b-D execution
infrastructure is ready for **separate explicit authorization**. Per instruction, Gate 1 and
Gate 2 were **not** launched and require a distinct go-ahead.
