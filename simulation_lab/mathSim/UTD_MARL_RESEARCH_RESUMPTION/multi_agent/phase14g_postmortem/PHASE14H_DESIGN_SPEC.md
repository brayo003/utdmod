# Phase 14H — Recurrent Autonomous Self-Conditioning

**Design specification — written after Phase 14G postmortem audit**  
**Specification date:** 2026-12-14  
**Based on:** PHASE14G_POSTMORTEM_REPORT.md (multi_agent/phase14g_postmortem/)

---

## 1. Motivation and justification

The Phase 14G postmortem established three layered causes for the continued failure of autonomous self-conditioning:

1. **External persistence wrapper prevents policy learning.** The sticky-action wrapper (sticky_p = 0.95) forces 95% of REST decisions, which produces recovery during training but cannot be transferred to the autonomous policy. When the wrapper is removed at evaluation, the feedforward policy reverts to its own REST probability (~0.14–0.84), which is insufficient and unstable.

2. **Gradient asymmetry.** Under the mixture denominator b(a|s) = sticky_p + (1 − sticky_p)·π(a|s), policy-selected REST transitions receive approximately 133× larger gradients than wrapper-forced ones (at π(REST) = 0.15, sticky_p = 0.95). This creates an ill-conditioned optimisation that collapses to a pure-REST attractor without producing recovery.

3. **Feedforward temporal blindness.** The production gate requires 76–84 consecutive REST steps. A feedforward policy that observes only the current-step substrate values (A, M) cannot represent how many consecutive steps it has already been resting, nor decide to continue on the basis of elapsed duration.

**Recurrent PPO (Phase 14H) addresses all three causes simultaneously:**
- No external persistence wrapper is used at any point: the policy must generate and sustain REST behaviour from its own parameters and hidden state.
- The gradient is on-policy (π_new / π_old), eliminating the mixture-denominator asymmetry.
- The LSTM/GRU hidden state can represent elapsed REST duration, cumulative substrate exposure, and the trajectory context needed to decide "continue resting."

This specification constrains Phase 14H to testing the recurrent-architecture hypothesis only. The production substrate, reward, observation, and movement rules are unchanged.

---

## 2. Central hypothesis

A recurrent actor-critic policy (LSTM or GRU hidden state h_t, carried across timesteps within each episode and reset to zero at episode boundaries) will:

1. Independently generate REST sequences of ≥76 consecutive steps during training without an external persistence mechanism.
2. Collect production recovery rewards (recovery = 0.3 × M, gated by activation decay below threshold).
3. Retain this behaviour when evaluated with no external wrapper and h_0 = 0.
4. Achieve a mean total reward exceeding the matched local-harvest baseline (≈ 88.00).
5. Show reduced total reward under zeroed-substrate observation, confirming substrate information use.

If the recurrent policy fails to generate ≥76-step REST sequences by update 40 across three seeds, the hypothesis is falsified and the evidence will determine whether the next bottleneck is credit assignment, reward economics, or observation coverage.

---

## 3. What remains unchanged

**Absolute invariants — must not be modified:**

- Production UTD activation/memory/depth/baseline equations.
- Recovery eligibility gate (activation must decay below threshold; consecutive REST requirement 76–84 steps).
- Recovery payout (0.3 × M at eligibility).
- Harvest reward schedule.
- Movement and collision mechanics.
- Episode horizon (800 steps).
- Observation content and dimensionality (32-D, one-cell radius, includes A and M for own cell).
- Environment reset, geometry, and start position sampling.
- Three-part judge (Claim 1: recovery > 0; Claim 2: recovery falls under zeroed substrate; Claim 3: total beats local harvest).
- Local-harvest baseline computation.

**Testing isolation:** Only the actor-critic architecture and the rollout storage/training loop change. The environment, reward, and judges are frozen.

---

## 4. Architecture specification

### 4.1 Recurrent actor

```
LSTMActor:
  Input:  observation o_t ∈ ℝ^32, hidden state h_{t-1} ∈ ℝ^hidden_dim
  LSTM:   nn.LSTM(input_size=32, hidden_size=hidden_dim, num_layers=1, batch_first=True)
  Output: logits ∈ ℝ^6 (one per action), h_t ∈ ℝ^hidden_dim

  forward(o_t, h_{t-1}) → (logits_t, h_t)
  
  At episode start: h_0 = torch.zeros(1, 1, hidden_dim)
  At episode end:   h is discarded (not carried across episodes)
  hidden_dim: 64 (matches existing feedforward hidden size; ablation with 128 optional)
```

### 4.2 Recurrent critic

```
LSTMCritic:
  Input:  observation o_t ∈ ℝ^32, hidden state h_{t-1} ∈ ℝ^hidden_dim
  LSTM:   nn.LSTM(input_size=32, hidden_size=hidden_dim, num_layers=1, batch_first=True)
  Output: value ∈ ℝ, h_t ∈ ℝ^hidden_dim

  forward(o_t, h_{t-1}) → (value_t, h_t)
  
  Actor and critic have separate LSTM parameters (no weight sharing).
  At episode start: h_0 = torch.zeros(1, 1, hidden_dim)
```

### 4.3 Why LSTM over GRU

LSTM is specified as the primary architecture. GRU is a valid alternative if LSTM training is unstable. The key property required is that the hidden state can carry a "time since last HARVEST" or "consecutive REST count" signal — both LSTM and GRU provide this. LSTM is chosen because Phase 12B repaired the existing architecture for discrete action spaces with hidden dim 64; LSTM adds a cell state that provides additional capacity for the multi-timescale problem (activation decay takes ~76 steps, substrate deposition takes ~250+ steps).

---

## 5. Rollout storage and training

### 5.1 Sequential rollout storage

The existing `RolloutBuffer` must be extended to:

1. Store hidden states: add fields `actor_hiddens` (n_steps × hidden_dim) and `critic_hiddens` (n_steps × hidden_dim) for the hidden state **before** the step.
2. Store episode boundaries: `episode_starts` (boolean array marking the first step of each episode).
3. Maintain episode order: steps must be stored in temporal sequence, not shuffled.

### 5.2 Episode collection

For each episode:

```
h_actor = zeros(1, 1, hidden_dim)
h_critic = zeros(1, 1, hidden_dim)

for t in range(800):
    logits_t, h_actor_next = actor(o_t, h_actor)
    value_t, h_critic_next = critic(o_t, h_critic)
    
    store: (o_t, a_t, log_pi_t, r_t, value_t, done_t,
            h_actor_before=h_actor, h_critic_before=h_critic,
            episode_start=(t==0))
    
    h_actor = h_actor_next
    h_critic = h_critic_next
    
    if done_t: break
```

**No external wrapper.** `Explorer(sticky_p=0.0, k=1)` is used for all training and evaluation. This is identical to the Phase 14 baseline; the only change is the architecture.

### 5.3 Recurrent minibatch construction

Random permutation of individual timesteps (as in the current `agent.update()`) breaks the LSTM's temporal dependencies and must be replaced with **whole-episode sequences**:

For each PPO epoch:
1. Shuffle episode indices (not step indices).
2. For each episode, re-run the LSTM forward pass from h_0 = 0 to get per-step (new_log_probs, new_values, entropy).
3. Compute PPO ratio: r_t = exp(new_log_probs_t − old_log_probs_t).
4. Clip and apply standard PPO surrogate loss.
5. Apply entropy bonus.
6. Update critic with MSE on returns.

**Alternative (TBPTT with burn-in):** If whole-episode sequences are memory-constrained, use T-step chunks (T ≥ 100 to cover the gate horizon) with K burn-in steps (K ≥ 20) where gradients are not propagated. The burn-in reconstructs a reasonable h_0 for the main chunk.

### 5.4 GAE

GAE is computed on stored values using the existing backward-pass formula. The non-terminal gate is `1 − done_t − truncated_t`, which is correct. No change needed.

Recommended: γ = 0.995, λ = 1.0 (same as Phase 14/14G, validated by Phase 14F credit analysis).

### 5.5 Entropy coefficient

Starting entropy_coeff = 0.01 (same as Phase 14/14G baseline). Unlike Phase 14G, there is no sticky-wrapper-induced collapse risk, but the value is kept the same to maintain comparability. Add a diagnostic check: if pREST reaches 0.9 by update 10, the entropy coefficient should be increased.

---

## 6. Evaluation protocol

### 6.1 Autonomous evaluation

```
h = zeros(1, 1, hidden_dim)  # reset at episode start
for t in range(800):
    logits, h = actor(o_t, h)
    action = argmax(logits)        # deterministic
    o_{t+1}, r_t, done, rec = env.step(action)
```

No external persistence. No sticky wrapper. `Explorer(sticky_p=0.0, k=1)` as call wrapper for uniformity.

### 6.2 Ablation conditions

Same as Phase 14 / Phase 14G:

| Condition | Description |
|-----------|-------------|
| intact | Standard evaluation, full observation |
| zeroed | Substrate fields (A, M) set to zero in observation |
| permuted | Substrate fields spatially permuted |
| M-ablation | M field set to zero |
| local_harvest | Scripted HARVEST every step, matched geometry |

### 6.3 Pre-registered claims

**Claim 1 (recovery discovery):** `mean_intact_recovery > GAIN_EPS` across 3 seeds, with ≥1 recovery event per seed.

**Claim 2 (substrate dependence):** `mean_intact_recovery − mean_zeroed_recovery > GAIN_EPS` and `mean_intact_recovery > 0`.

**Claim 3 (economic advantage):** `mean_intact_total − local_harvest_total > GAIN_EPS`.

Success requires all three claims. Partial outcomes are classified:
- A: all three claims
- B: Claim 1 only (recovery but no economic advantage)
- C: recovery during forced evaluation only (not applicable — Phase 14H has no forced evaluation)
- D: REST runs ≥76 without recovery
- E: no meaningful improvement

### 6.4 Seeds

Three seeds (0, 1, 2), same as Phase 14 and Phase 14G. Seeds set at agent initialisation, environment reset, and minibatch shuffling. Additional seeds may be run after primary evaluation to characterise variance but are not required for the main judgement.

---

## 7. Pre-registered diagnostics

The following diagnostics must be recorded per update (not post-hoc):

| Diagnostic | Purpose |
|-----------|---------|
| REST run length distribution (max, mean, ≥76 count) | Track whether qualifying sequences appear |
| pREST trajectory (mean over rollout) | Detect collapse |
| Policy entropy | Detect collapse |
| Hidden state magnitude (mean L2 norm of h_t) | Verify hidden state is active and non-zero |
| Hidden state variance across timesteps | Verify h_t carries temporal signal |
| Recovery events per update | Direct measure of gate penetration |
| Clip fraction | Training stability |
| Approximate KL | Training stability |
| Explained variance of critic | Critic quality |
| Mean advantage on REST transitions (separately from other actions) | Credit signal quality |

**Key diagnostic not in Phase 14G:** mean advantage on REST transitions specifically. If the recurrent policy reaches eligibility but pREST collapses, this diagnostic will show whether the REST advantage is negative (credit assignment failure) or positive-but-small (entropy collapse overrides it).

---

## 8. Implementation checklist

The following components must be implemented from scratch; none of the existing Phase 14G source files should be modified:

| Component | File | Notes |
|-----------|------|-------|
| LSTMActor | phase14h_architecture.py | Extends or replaces PPODiscreteActor |
| LSTMCritic | phase14h_architecture.py | Extends or replaces PPOCritic |
| SequentialRolloutBuffer | phase14h_architecture.py | Extends RolloutBuffer with hidden state fields |
| RecurrentPPOAgent | phase14h_architecture.py | Extends PPOAgent with recurrent update logic |
| phase14h_trainer.py | collect_episode (recurrent), train, evaluation | No Explorer wrapper in training |
| phase14h_evaluation.py | Evaluation with h reset, ablations, claims | Identical evaluation judges as Phase 14G |
| phase14h_config.py | Arm definitions, hyperparameters | |
| run_phase14h.py | Orchestration, integrity checks, reports | Same structure as run_phase14g.py |

**Production files that must not be modified:**
- `multi_agent/self_conditioning_experiment/sce_env.py`
- `multi_agent/self_conditioning_experiment/sce_common.py`
- `multi_agent/phase14_autonomous_discovery/phase14_env.py` (all production env files)
- Any Phase 14 or Phase 14G source file

---

## 9. What success and failure mean

### Success (Outcome A)

The recurrent policy discovered autonomous self-conditioning: it generated qualifying REST sequences from its own hidden state, collected production recovery, and beat local harvest. The architectural hypothesis is confirmed. The natural next questions are: (a) cooperation — whether two recurrent policies discover partner-dependent recovery, and (b) generalisation — whether the result holds across geometries and resource densities.

### Partial success (Outcome B or D)

If the policy generates qualifying REST runs but zero recovery (Outcome D), the bottleneck has moved: the policy generates the required behaviour but the gate still does not trigger. This would require re-examining whether the substrate state preceding the REST run was sufficient (M built up enough). If the policy gets recovery but does not beat local harvest (Outcome B), the economic trade-off is unfavourable at this geometry or budget.

### Failure (Outcome E)

If the recurrent policy with 40 updates and 3 seeds produces zero recovery and no REST runs ≥76 steps, the fault is not in the temporal-state hypothesis alone. The fallback investigation would determine whether the credit assignment is the bottleneck (Hypothesis 3 from Section 5.4 of the postmortem) — specifically, whether a shaped auxiliary reward for REST duration, without changing the production recovery gate, would allow the policy to discover the required behaviour pattern.

**Under no outcome should the production substrate parameters, recovery gate, or payout formula be changed to make the experiment pass.**

---

## 10. Comparison baseline

Phase 14H results will be compared against:

| Baseline | Source | Total | Recovery |
|----------|--------|-------|----------|
| Phase 14 (feedforward PPO, original exploration) | Phase 14 records | 59.31 | 0.00 |
| Phase 14G final (feedforward PPO, sticky exploration) | Phase 14G records | 34.67 | 0.00 |
| Local harvest (scripted) | Phase 14G evaluation | 87.9954 | 0.00 |
| Phase 12D scripted self-conditioning | Phase 12D records | reference | > 0 |

Phase 12D's scripted result is the existence proof that recovery is reachable with the production substrate and reward. Phase 14H's claim is that a recurrent learner can find it without being told what to do.

---

## 11. Prohibitions (unchanged from Phase 14 / Phase 14G)

- No change to production UTD activation/memory/decay equations
- No change to production recovery eligibility conditions
- No change to production resource regeneration
- No change to production reward coefficients
- No special reward for depositing substrate
- No resting bonus
- No cooperation bonus
- No artificial activation-progress reward
- No modified recovery thresholds
- No manually prescribed dwell duration
- No oracle action schedule
- No hardcoded harvest-then-rest strategy in the recurrent policy
- No claim of recovery discovery from a policy that only rests without prior HARVEST
- No claim of cooperation from independent self-exploitation
- No external persistence wrapper in training or evaluation
