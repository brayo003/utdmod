# Stage 2a — Revised Implementation Plan (PPO discovery screen)

**Status:** PLAN ONLY. No training, no execution, no frozen-file edits, no Git operations.
This document specifies exactly what will be built and run **after separate authorization**.
Planned artifact: `diagnostics/stage2a_ppo_screen.py` (+ `stage2a_ppo_screen.json`).

---

## 0. Bounded hypothesis

> Starting from a fixed farmer-generated substrate snapshot, can PPO — with harvesting
> structurally disabled — discover and exploit the already-existing local memory field
> (locate the patch, rest on recovery-eligible cells), and does that behaviour depend on the
> genuine spatial arrangement of the observation?

This is a **screen**, not a learning result. Ten episodes/run cannot establish learning or
generalization; outcomes are labelled accordingly (§9).

## 1. Fixed specification (from your decisions)

| Parameter | Value |
|---|---|
| Algorithm | PPO (frozen hyperparameters) |
| Arms | A, B, C, D |
| Seeds | 2 (`s=0,1`) |
| Episodes per run | 10 |
| Steps per episode | 500 |
| Seeker harvesting | **Disabled structurally** (5-action head) |
| Initial substrate | Frozen farmer snapshot, restored every episode |
| Hyperparameter tuning | Prohibited |
| Frozen source modifications | Prohibited |
| Git operations | Prohibited |
| Runtime ceiling | 600 s wall clock |
| Regime | impulse 0.12, harvest_yield 0.1, regen 0.02 (Stage 0/1b) |

Runs = 2 seeds × 4 arms = 8 training runs. The unit of replication is the **run**.

## 2. Arms differ ONLY in the observation condition

Common to all arms: identical snapshot, identical seeker start, identical farmer start,
identical action mapping, identical policy initialisation (same seed), identical PPO
hyperparameters, identical episode length, identical reward/dynamics. All arms produce a
32-dim observation; the position (obs[30:32]) and normalised resource (`res_norm`, block
index 5) are **identical across arms**. Only the five substrate fields differ:

| Arm | Env construction | Observation difference |
|---|---|---|
| A | `FaithfulMARLEnv(obs_mode="resource_only")` | A,M,D,B,S zeroed; res_norm + position kept |
| B | `FaithfulMARLEnv(obs_mode="full")` | genuine A,M,D,B,S |
| C | `ShamMARLEnv(sham_seed=…)` (underlying full) | per-episode marginal-preserving joint permutation of A,M,D,B,S; res_norm + position unpermuted |
| D | `FaithfulMARLEnv(obs_mode="m_ablation")` | only M zeroed; A,D,B,S kept |

Note on D: it ablates the **memory channel**, but other fields (e.g. `fieldDepth`) may still
carry weak spatial structure; D is not a "pure no-information" arm. This is reported as-is.

Constructed directly (NOT via `stagec_env.make_env`, which does not forward task params):
`FaithfulMARLEnv(grid_size=(32,32), n_agents=2, max_steps=500, impulse_magnitude=0.12,
resource_regen_rate=0.02, harvest_yield=0.1, obs_mode=…, seed=run_seed)`.

## 3. Exact action mapping (harvest disabled)

The seeker policy has **5 actions**; `HARVEST` is not in the policy's action space, so it cannot
be selected (disabled, not discouraged).

| Policy index | Env action | Constant (from `faithful_marl_env`) |
|---|---|---|
| 0 | REST | `REST = 1` |
| 1 | MOVE_N | `MOVE_N = 2` |
| 2 | MOVE_S | `MOVE_S = 3` |
| 3 | MOVE_E | `MOVE_E = 4` |
| 4 | MOVE_W | `MOVE_W = 5` |

Implementation:
- `PPODiscreteActor(observation_dim=env.obs_dim (32), hidden_dim=64, n_actions=5)`
- `PPOCritic(observation_dim=32, hidden_dim=64)`
- `PPOAgent(actor_critic=(actor,critic), **FROZEN_PPO)` with `FROZEN_PPO` imported read-only from
  `stagec_harness` (lr=3e-4, gamma=0.99, lam=0.95, clip=0.2, entropy=0.01, value_coeff=0.5,
  grad_clip=0.5), `PPO_EPOCHS=4`, `MINI_BATCH=128`.
- `RolloutBuffer(32, n_actions=5, 500, gamma, lam, estimator="gae")`.
- Per step: `a5, logp = agent.select_action(obs_seeker)`; `env_actions = [REST, MAP[a5]]`.
  Agent 0 (farmer) is fixed REST for the whole seeker phase and does not perturb the field.
- Only the **seeker (agent 1)** is trained (one trained policy per run). This matches Stage 1b
  and halves update cost.

## 3a. RNG isolation and matched streams (Correction 2)

Each run has its own RNG stream, and within a seed the streams are **matched across arms** by
using the same seed values, while being **re-seeded at every episode** so incidental consumption
in one arm cannot leak into another.

- **Policy initialisation:** for seed `s`, every arm calls `torch.manual_seed(POLICY_INIT_BASE + s)`
  and builds `PPODiscreteActor`+`PPOCritic` in a fixed order → identical initial weights across
  arms. Assert by hashing the initial parameter tensors; record seed + hash per arm.
- **PPO action sampling:** at the start of every episode of every run, call
  `torch.manual_seed(ACTION_BASE + 10_000*s + ep)`. Same value for all arms of seed `s`, and
  because it is reset per episode, `PPOAgent.update()` randomness (minibatch permutation) in one
  arm cannot shift another arm's sampling stream. Record.
- **Environment stochasticity:** `FaithfulMARLEnv` is deterministic given construction; its
  `seed` is recorded. No per-step env RNG.
- **Sham permutations:** `ShamMARLEnv` uses its own `np.random.default_rng([sham_seed,
  episode_index])` (independent generator). `sham_seed = SHAM_BASE + s`, recorded for arm C.
- **Harness randomness (random baseline):** a dedicated
  `np.random.default_rng([BASELINE_BASE, s, purpose])` per run; same seed across arms so baselines
  are matched, but separate generator objects so there is no cross-arm leakage.
- All seeds (policy-init hash, action seed, env seed, sham seed, baseline seed) are recorded per
  run in the JSON.

## 4. Farmer snapshot: construction and per-episode restoration

**Construction (once per seed, reused by all 4 arms of that seed):**
- Deterministic patch centre from `seed` (fixed coarse set, e.g. {(16,16),(10,16),(16,10)}).
- Build with the Stage 1b procedure: plus-shaped 5-cell path, `FARM_DWELL=140` steps/cell,
  `COOLDOWN=160` rest steps, agent 0 harvests, agent 1 rests.
- `snapshot = {states: {pos: State.copy()}, resource: copy}`.
- Deterministic seeker `start` from `seed`, far from the patch, identical for all arms.
- Build on the accelerated backend (same bound `AccelGrid`, SHA-recorded).

**Restoration (before EVERY episode, EVERY arm):**
```
env.reset()                      # advances sham permutation for arm C; harmless for A/B/D
env.grid = AccelGrid.from_states(env.grid.coords, env.grid.p,
                                 {pos: st.copy() for pos, st in snapshot.states.items()})
env.resource = snapshot.resource.copy()
env.pos = [farmer_start, seeker_start]
env.t = 0
env.last_records = []
```
`AccelGrid.from_states` is mandatory: `grid.states` is only a mirror; writing it is silently
overwritten on the next integrate (the Stage 1b bug). This is the same corrected path.

**Snapshot-integrity verification (required):**
- After restore, compute `h = sha256(env.grid.state_matrix().tobytes() + env.resource.tobytes())`.
- For each `(seed, episode)`, assert the hash is identical across **all four arms**; record every
  hash and any mismatch (expected: none, since permutation/ablation affect only `_block`). A
  mismatch aborts that run and is reported.
- **One-step physics probe** (once per seed): restore all four arms, `step([REST,REST])`, compare
  `state_matrix()` + resource; require byte-identical, then restore again before training. This
  confirms the arms also agree under dynamics.

**Subsequent physical-state divergence (Correction 3).** Initial equality is asserted; **after**
that, arms legitimately diverge because their policies act differently. This divergence is
measured and reported as part of the mechanism, not treated as an experimental failure:
- At episode end (and sampled every 100 steps), for each pair B−A, B−C, B−D, compute over the
  13-field `state_matrix()` and resource: `max_abs` and L2, with `activation` and `memory` broken
  out separately.
- Per run: store the sampled divergence trajectory, the end-of-episode divergence, and the peak;
  average across episodes. Same for evaluation episodes.
- Reported separately from the initial-equality hash so "started identical" and "later diverged"
  are never conflated. Divergence is expected (different actions), and is itself part of what the
  arms compare.

## 5. Training loop (per run = seed × arm)

```
policy = make_5action_agent(seed = run_seed*131 + 7, n_actions=5)
for ep in range(10):
    obs = restore_episode(env, snapshot, seed)      # §4, incl. integrity hash
    buf = RolloutBuffer(32, 5, 500, gamma, lam, estimator="gae")
    ent_sum = 0.0; a_counts = zeros(5); rec = 0.0; disc = None; elig = 0
    for t in range(500):
        a5, logp = policy.select_action(obs[1])
        with no_grad: v = policy.critic(tensor(obs[1])).item()
        # diagnostics: entropy of current 5-action dist
        obs, rews, dones, _ = env.step([REST, MAP[a5]])
        buf.add(obs_prev[1], a5, logp, rews[1], v, done=False, truncated=bool(dones[1]))
        # accumulate rec, elig, patch discovery, action histogram
        if dones[0]: break
    policy.update(buf, epochs=4, mini_batch_size=128)
    record_episode_diagnostics(ep, ent_sum, a_counts, rec, elig, disc, actor_weight_delta)
```

Episode-0 pre-update behaviour is recorded as the **initial-policy** baseline at zero extra cost.

## 6. Evaluation (in-sample, frozen policy; Stage 2b is separate)

For each run, after training:
- `eval`: 3 episodes, greedy (argmax over 5 logits), same snapshot and start, no updates.
- Metrics: recovery captured, recovery-eligible steps, patch discovery + time-to-first-discovery,
  steps-on-patch, action histogram, total return.
- **Random baseline**: 2 episodes with uniform random 5-action policy on the same snapshot/start
  (no network update), to establish whether the task is reachable at all.
- **Initial-policy baseline**: episode-0 pre-update metrics (free).

This is **in-sample** (same patch). No generalization claim is made; unseen farmer paths /
starts are Stage 2b.

## 7. Learning diagnostics (distinguish learning from random exploration)

Per episode, per run:
- Mean policy entropy over steps (drop ⇒ sharpening).
- Action histogram (5 actions) and fraction REST vs MOVE.
- **Actor-weight change**: L2 norm of `‖θ_actor(after) − θ_actor(init)‖` and per-episode increments.
- Recovery captured and recovery-eligible steps.
- Patch discovery (first step within patch) and time-to-discovery.
- Fraction of steps on recovery-eligible cells.
- Total return (secondary).
- Update stats returned by `PPOAgent.update` if provided (policy/value loss), else omitted.

## 8. Runtime accounting (conservative; hard ceiling 600 s) — and a budget conflict to resolve

**Correction 1 applied:** use the measured Stage C **6.4 s per 500-step episode** as the
conservative training estimate until a short benchmark establishes otherwise (the 5-action head
and single trained agent may be faster, but that is unmeasured).

Conservative projection at 6.4 s/episode:

| Item | Count | Est. each | Est. total |
|---|---|---|---|
| Farmer snapshot build | 2 seeds | 5 s | 10 s |
| Training episode (500 steps, 1 agent + update) | 8×10 = 80 | 6.4 s | **512 s** |
| Frozen-policy eval (3 eps/run, no update) | 8×3 = 24 | 2.8 s | 67 s |
| Random baseline (2 eps/run) | 8×2 = 16 | 2.8 s | 45 s |
| Setup / JSON / integrity | — | — | 10 s |
| **Projected total** | | | **~644 s** |

**This exceeds the 600 s ceiling.** Per your instruction the budget will never be extended to
finish incomplete runs, so this conflict must be resolved before execution. A **benchmark**
(time one training episode at start, before committing the schedule) will replace the 6.4 s
estimate with the actual measured value.

Resolution options (science unchanged in all; only execution/timing differs):

- **P1 — Parallel workers (recommended).** Run the 8 `(seed, arm)` runs as independent
  single-threaded processes (up to 4 workers; each `NUMBA_NUM_THREADS=1`,
  `torch.set_num_threads(1)`, own deterministic seeds). Same 10×500×8 work and full evaluation;
  wall ≈ slowest run (~64 s training) + eval + builds, well under 180 s. Independent processes
  also **enforce** RNG isolation (Correction 2). Hard 580 s guard still applies.
- **P2 — Single process, protected training.** Train first (critical path), then spend the
  remaining ~78 s on eval: 2 greedy episodes/run (~45 s) and a random baseline only if time
  remains (~1 episode/run); any unrun eval/baseline is reported as skipped. ~589 s projected.
- **P3 — Single process, full plan, deadline-truncated.** Attempt the full plan; the 580 s guard
  stops new work and marks later runs/eval `skipped_by_deadline`; all skips reported. May lose the
  last run(s) or evaluation.

Guard (all options): monotonic wall-clock deadline of **580 s**. Before each episode/run, if the
deadline would be exceeded, launch nothing further, write partial results, and mark every
remaining run/episode `skipped_by_deadline`. Never extend the budget.

## 9. Pre-specified interpretation gate (not data-tuned)

- **Opportunity check (sufficiency):** if neither the initial policy nor the random baseline ever
  reaches the patch on arm B, the task may be unreachable within 500 steps → a negative result is
  **inconclusive**, not evidence against learned use.
- **Preliminary positive screen:** arm B's post-training recovery capture exceeds A, C, and D and
  exceeds its own initial/random baseline, together with evidence of learning (entropy decrease
  and/or non-trivial actor-weight change and a REST/MOVE distribution shift). Label
  **preliminary only**.
- **All arms similar / no divergence:** **inconclusive** — PPO may not learn this within 10
  episodes; do not convert to a negative claim about the substrate.
- **B ≈ C (sham):** genuine spatial correspondence may not be necessary; report as such.
- **B ≈ D (M-ablation):** the tested memory channel may not be necessary; report as such.
- Ten episodes per run **cannot** establish learning or generalization.

## 10. Explicit non-goals / boundaries

- No substrate equation, threshold, or reward-coefficient change; no hyperparameter tuning.
- No PPO training of the farmer phase; training starts from the fixed snapshot.
- No harvesting-enabled variant in this run (separate future experiment for endogenous memory).
- No generalization claim (Stage 2b, separately authorized).
- No claim of general UTD memory utility. Result is bounded to these conditions and, if
  positive, labelled preliminary.

## 11. Deliverables when authorized

- `diagnostics/stage2a_ppo_screen.py` (read-only imports; builds nothing outside `diagnostics/`).
- `diagnostics/stage2a_ppo_screen.json`: per-run, per-episode diagnostics; snapshot hashes;
  integrity/physics-probe results; eval + baselines; skipped runs; wall time.
- A short bounded report with the interpretation gate applied verbatim.
