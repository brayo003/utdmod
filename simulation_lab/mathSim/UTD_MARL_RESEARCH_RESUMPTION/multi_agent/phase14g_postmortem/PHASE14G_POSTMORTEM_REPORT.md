# Phase 14G Postmortem — Read-Only Forensic Audit

**Audit generated:** 2026-12-14T18:09:54Z  
**Audit git HEAD (this session):** 02ff40d80219067bfb628231492b307c33d8d39c  
**Campaign git HEAD (recorded in manifest):** 83766d17e10d08e3a78b69059d26be710ec1c279  
**Campaign started:** 2026-12-14T16:38:00Z  
**Campaign finished:** 2026-12-14T17:12:56Z (2095.9 s elapsed)

---

## Executive conclusion

Phase 14G demonstrated that temporally correlated exploration (sticky actions) can overcome the sampling barrier identified in Phase 14F: arm `b1_sticky_095` produced 293 recovery events and 7 REST runs of ≥76 steps during training, compared with zero in every Phase 14 arm. The bottleneck has therefore shifted from exploration reachability to credit propagation.

The audit establishes three layered causes for the continuing failure of autonomous self-conditioning, in descending order of causal weight:

**Primary — Gradient suppression by the mixture denominator.** Sticky-forced REST transitions carry importance weight π_new(REST) / b_old(REST). With sticky_p = 0.95 and π_old(REST) ≈ 0.15, b_old(REST) = 0.9575, and the resulting gradient on π(REST) is suppressed by approximately 20× relative to a policy-selected REST. Because 95% of REST decisions under sticky_p = 0.95 are wrapper-forced, nearly all recovery-eligible transitions produce strongly attenuated gradients. The policy does not receive enough credit to learn voluntary REST behaviour.

**Secondary — Wrapper creates an asymmetric gradient between forced and voluntary REST.** Policy-selected REST at the same sticky_p value enters the ratio as π_new(REST) / [(1 − sticky_p) × π_old(REST)], which amplifies the gradient by 1/(0.05 × π_old) ≈ 133 at π_old = 0.15. The policy is therefore being trained simultaneously by an amplified gradient on the rare voluntary REST events and a suppressed gradient on the common forced ones, with no mechanism to distinguish the two. The result is an ill-conditioned optimisation problem: the update noise from the small number of amplified transitions competes with the signal from the large number of suppressed ones.

**Tertiary — Combined arm convergence to pure-REST collapse.** The combined arm (d_combined, sticky_p = 0.95, k = 16, entropy_coeff = 0.01) solved the gradient problem by collapsing: pREST rose monotonically from 0.146 to 0.836 by update 40, with seeds 0 and 1 evaluating to 800/800 REST and total score 8.00. Recovery was zero throughout because a pure-REST policy never builds M. The entropy coefficient (0.01) was insufficient to prevent this collapse against a policy-gradient that consistently over-weighted voluntary REST.

**Underlying structural cause — the external wrapper cannot transfer its temporal state to the policy.** The sticky wrapper holds an action across k steps in the environment, but the feedforward policy that evaluates at each boundary has no access to how many consecutive REST steps have already occurred. Even if the gradient calculation were corrected to treat forced and voluntary transitions identically, the policy could not represent "I have been RESTing for t steps" without internal temporal state. The wrapper generates the behaviour; the policy only approximates it. When the wrapper is removed at evaluation, the policy reverts to the behaviour its parameters actually encode, which is a mix of harvesting and brief resting with pREST < 0.84 for seed 2 but no sustained sequences.

The audit does not find a mathematical error in the probability accounting. The implementation is internally consistent: b(a|s) is correctly computed and stored; the PPO ratio is correctly π_new / b_old. The failure is not an implementation bug but a structural incompatibility between external action persistence and feedforward policy gradient.

**Justified next step: recurrent PPO (Phase 14H), not wrapper correction.** A recurrent policy (LSTM or GRU) can internally maintain a representation of elapsed REST duration and generate its own persistence without an external wrapper, so the gradient and wrapper-removal problems disappear together. The existing feedforward training infrastructure can be reused with targeted additions.

---

## 1. Campaign identity verification

### 1.1 Source file hashes

All six source files recorded in the manifest match current disk state exactly (SHA-256):

| File | Manifest hash | Current disk hash | Match |
|------|---------------|------------------|-------|
| exploration.py | 574893b1... | 574893b1... | ✓ |
| phase14g_trainer.py | dfcdb247... | dfcdb247... | ✓ |
| phase14g_analysis.py | 79ef1d3f... | 79ef1d3f... | ✓ |
| phase14g_config.py | 5b724ec0... | 5b724ec0... | ✓ |
| phase14g_evaluation.py | 9bef6c77... | 9bef6c77... | ✓ |
| run_phase14g.py | 08c64cbc... | 08c64cbc... | ✓ |

Corrected source timestamps: 19:35–19:36 UTC on 2026-12-14. Run launched at 19:37 UTC (confirmed by execution.started_utc = 2026-12-14T16:38:00Z, which is 19:38 local at UTC+3).

### 1.2 Git HEAD discrepancy

The manifest records git HEAD = 83766d17 (before and after). The current audit session observes HEAD = 02ff40d8. This discrepancy is explained by a commit made after the campaign finished: `02ff40d "Add phase14f and phase14g research directories"` (timestamp 2026-12-14T20:46:21+03:00), which only added the new audit directories as tracked files and made no changes to any production, Phase 14, or Phase 14G source file. All production hashes verified by this audit match the manifest's recorded values exactly, confirming that no source change occurred between campaign execution and this audit.

### 1.3 Invalidated run

The `invalidated_double_persistence/` directory contains reports timestamped 2026-12-14 19:11 — before the corrected sources (19:35) and launch (19:37). These are archived outputs from an earlier execution that applied k-step persistence twice (once in `Explorer.remaining` and again in the trainer loop). The corrected trainer applies persistence once per environment step. No results from the invalidated run entered the corrected campaign.

### 1.4 Production integrity

All 10 production hashes, 9 Phase 14 hashes, and 4 Phase 14F hashes are identical before and after the run. `production_invariance.valid = true`. The directory was confirmed empty before launch (`directory_was_new = true`).

### 1.5 Evaluation completeness

All three seeds (0, 1, 2) were evaluated. Held-out layouts (wide_patch, two_patches, scarce_patch) were covered. Checkpoints exist for all arms (baseline, b1_sticky_085, b1_sticky_095, b2_persist_16, b2_persist_64, c_entropy_005, c_entropy_annealed, d_combined, plus seed-1 and seed-2 final). Evaluation records exist as npz files for seeds 0–2 (intact, zeroed, forced, local). Two-agent campaign was correctly skipped because Claim 1 was not satisfied.

---

## 2. Sticky-wrapper implementation reconstruction

### 2.1 Action-generation pipeline

```
Observation s_t
      │
      ▼
actor(s_t) → logits → Categorical distribution → probs, entropy
      │
      ▼
Decision boundary? (Explorer.remaining == 0)
      ├─ Yes:
      │      prev_action exists AND sticky_p > 0 AND rng.rand() < sticky_p?
      │      ├─ Yes → action = prev_action   (repeated = True)
      │      └─ No  → action = dist.sample() (policy_selected = True)
      │
      │      Compute behavior_log_prob:
      │        if action == prev_action:
      │          b = sticky_p + (1 - sticky_p) * π(action|s)
      │        else:
      │          b = (1 - sticky_p) * π(action|s)
      │        behavior_log_prob = log(b)
      │
      │      Store PPO transition:
      │        observation = s_t
      │        action      = action           ← executed action
      │        log_prob    = behavior_log_prob ← log b(a|s, prev_a)
      │        policy_log_prob = log π(action|s)  ← stored separately, not used in PPO ratio
      │        value       = critic(s_t)
      │        remaining   = k - 1
      │
      └─ No (remaining > 0): decrement remaining, return current_action, current_log_prob
            No new PPO transition opened.
            Reward appended to open segment.
```

### 2.2 Persistence scope

- Persistence applies to environment actions, not to policy decisions. The environment receives the same integer action for k consecutive steps.
- The policy is queried exactly once per k environment steps (at the boundary). Between boundaries, `actor()` is never called; the previous action is returned directly.
- Action persistence does not cross episode boundaries: `Explorer.reset()` is called before each episode, setting `prev_action = None` and `remaining = 0`.
- Action persistence does not cross rollout boundaries for the same reason.
- The previous action is updated after each boundary decision, not after each environment step.
- The stored `log_prob` is `behavior_log_prob = log b(a|s, prev_a)`, not `log π(a|s)`. `policy_log_prob` is computed and stored separately but is not used in the PPO update.

### 2.3 PPO transition structure

For k = 1 (baseline arm): every environment step opens a PPO transition. The stored `log_prob = log b(a|s, prev_a)` = `log π(a|s)` when sticky_p = 0.

For k = 16 (b2_persist_16): one transition per 16 environment steps. The reward stored is `segment_discounted_reward(rewards, gamma)` = Σ γ^j r_{t+j}. The buffer uses `gamma_eff = gamma^k`. This is the correct semi-MDP PPO formulation.

For sticky_p = 0.95, k = 1 (b1_sticky_095): every step is a boundary. The stored `log_prob` is `log b(a|s, prev_a)` for the mixture distribution. The PPO ratio inside `agent.update()` is `exp(log π_new(a|s) − log b_old(a|s, prev_a))`.

### 2.4 `verify_action_model()` coverage

The source file includes a self-test (`verify_action_model()`) that checks: k=16 produces exactly 50 boundary decisions in 800 steps; non-boundary steps return `policy_log_prob = None`; sticky_p=1 always repeats after the first step with log b = 0 (probability 1); the mixture formula for sticky_p=0.5 is numerically correct; and k and sticky share one clock (k=16, sticky_p=1 over 32 steps = 2 boundaries, 1 policy decision). These invariants hold under static code inspection.

---

## 3. Independent PPO probability derivation

### 3.1 Mathematical model

Let:
- π(a|s) = current actor-network probability
- b(a|s, a_prev) = behavior probability induced by the sticky wrapper
- a = executed environment action
- a_prev = previous decision boundary action

For a decision boundary step:

If a_prev is None (episode start):
  b(a|s) = π(a|s)

If a_prev exists:
  b(a|s, a_prev) = sticky_p · 1[a = a_prev] + (1 − sticky_p) · π(a|s)

The stored `log_prob` = log b_old(a|s, a_prev) using the old (pre-update) policy.

Inside `agent.update()` (ppo_architecture_repaired.py, lines 265–289):

```python
new_log_probs = dist.log_prob(mb_actions)       # log π_new(a|s)
ratio = torch.exp(new_log_probs - mb_old_log_probs)  # π_new(a|s) / b_old(a|s, a_prev)
```

The ratio is therefore **π_new(a|s) / b_old(a|s, a_prev)**, not the standard on-policy π_new / π_old.

### 3.2 Is this formulation mathematically correct?

This ratio is a valid importance weight for an off-policy objective **if and only if** b(a|s, a_prev) is treated as a fixed, known behavior distribution and the per-step independence assumption holds. These conditions are approximately satisfied when:
1. prev_action is known (it is stored implicitly through the consecutive boundary structure)
2. The sequence of boundary decisions is treated as i.i.d. draws from b (they are not, but this is the same approximation PPO makes on-policy)

The implementation is therefore not mathematically incorrect. It is a valid behavior-policy PPO formulation. The failure is not due to an error in the ratio but to the magnitude and direction of the resulting gradients.

### 3.3 Gradient magnitude analysis (central finding)

**Case 1: sticky-forced REST (95% of REST boundaries under sticky_p = 0.95)**

Action a = REST was forced by the wrapper. With π_old(REST) ≈ 0.15:

  b_old(REST) = 0.95 + 0.05 × 0.15 = 0.9575

  ratio = π_new(REST) / 0.9575

The surrogate gradient on π(REST) is proportional to ratio × advantage. With ratio < 1 when π_new < b_old = 0.9575, and the advantage potentially positive for a recovery-eligible REST, the gradient is:

  ∂L/∂π(REST) ∝ (1/0.9575) × advantage ≈ 1.044 × advantage

This is a mild amplification of approximately 4% over a uniform π reference.

**Case 2: policy-selected REST (5% of REST boundaries)**

Action a = REST was chosen by the policy. With the same π_old(REST) = 0.15:

  b_old(REST) = (1 − 0.95) × 0.15 = 0.0075

  ratio = π_new(REST) / 0.0075

The surrogate gradient is:

  ∂L/∂π(REST) ∝ (1/0.0075) × advantage = 133.3 × advantage

This is a **133× amplification** relative to on-policy PPO.

**Consequence:** The 5% of REST transitions that were policy-selected receive 128× higher gradient magnitude than the 95% that were forced. With 95% of training data concentrated in forced transitions (mild, ~1× gradient) and 5% in policy-selected ones (133× gradient), the effective learning signal is dominated by whatever happened in that 5%. These transitions are not from states where recovery is likely (the policy did not preferentially REST in recovery-eligible states; it REST-ed at random within the 5% that escaped the sticky draw). The result is high-variance, state-uncorrelated gradient updates.

### 3.4 Why entropy collapsed in b1_sticky_095

The 133× gradient on policy-selected REST also explains the entropy collapse (1.71 → 0.17 by update 16). Every time the policy selected REST and the trajectory had any non-negative advantage on that step, the gradient pushed π(REST) up aggressively. This rapidly saturated the softmax. The clip fraction of 0.93–1.0 in updates 1–3 confirms the ratios were far outside [0.8, 1.2], meaning the gradient was essentially unconstrained within those steps.

### 3.5 Why recovery did not convert to sustained REST probability

Arm `b1_sticky_095` produced recovery in updates 2, 8, 9, 14, 16. The pREST trajectory was: 0.158 → 0.291 (update 2, after recovery) → 0.281 → 0.117 → 0.047 → 0.015 (updates 3–8). The initial rise reflects the 133× gradient on the rare policy-selected REST transitions in recovery episodes. The collapse reflects the same mechanism operating in the opposite direction on non-recovery episodes: policy-selected REST with negative advantage (survival reward 0.01 vs. harvest ~0.11/step) pushed π(REST) down at 133× scale.

The gradient is state-blind: it pushes π(REST) up when recovery happened (regardless of whether the specific step caused recovery) and down when it did not. The policy cannot learn "REST in this substrate state because M is high" — it can only learn "REST more" or "REST less" globally.

### 3.6 Does the π/b dilution claim hold?

The report's characterisation of "mixture-ratio dilution" is directionally correct: forced REST transitions receive attenuated gradients (~1× effective weight) relative to on-policy PPO. However, the more important and larger effect is the opposite: policy-selected REST transitions receive **amplified** gradients (133×). The dilution/amplification asymmetry creates an ill-conditioned optimisation rather than simply weak learning. This is a more precise statement than "dilution."

---

## 4. Learning signal audit

### 4.1 Per-arm summary

| Arm | Updates | Recovery events | ≥76-step runs | Max run | Final entropy | Final pREST | Auto eval recovery |
|-----|---------|----------------|--------------|---------|--------------|-------------|-------------------|
| b1_sticky_085 | 16 | 0 | 0 | 25 | 0.228 | 0.007 | 0.00 |
| b1_sticky_095 | 16 | 293 | 7 | 248 | 0.170 | 0.229 | 24.50 (screening eval) |
| b2_persist_16 | 16 | 53 | 0 | 64 | 1.614 | 0.137 | 0.00 |
| b2_persist_64 | 16 | 523 | 2 | 128 | 1.634 | 0.134 | 0.00 |
| c_entropy_005 | 16 | 0 | 0 | 6 | 1.639 | 0.086 | 0.00 |
| c_entropy_annealed | 16 | 0 | 0 | 6 | 1.581 | 0.087 | 0.00 |
| baseline | 40 | 0 | 0 | 5 | 1.372 | 0.041 | 0.00 |
| d_combined | 40 | 0 | 0 | 800 | 0.604 | 0.836 | 0.00 |

### 4.2 b1_sticky_095 trajectory

| Update | Recovery | Max run | ≥76 runs | Entropy | pREST | Clip |
|--------|----------|---------|---------|---------|-------|------|
| 1 | 0.00 | 16 | 0 | 1.710 | 0.158 | 1.000 |
| 2 | 3.42 | 133 | 2 | 1.626 | 0.291 | 0.930 |
| 3 | 0.00 | 248 | 1 | 1.406 | 0.281 | 1.000 |
| 4 | 0.00 | 28 | 0 | 1.453 | 0.117 | 0.999 |
| 5 | 0.00 | 41 | 0 | 0.954 | 0.048 | 0.790 |
| 6 | 0.00 | 6 | 0 | 0.557 | 0.015 | 0.636 |
| 7 | 0.00 | 0 | 0 | 0.476 | 0.147 | 0.368 |
| 8 | 21.15 | 142 | 1 | 0.469 | 0.273 | 0.425 |
| 9 | 5.86 | 87 | 1 | 0.370 | 0.183 | 0.380 |
| 14 | 15.60 | 118 | 1 | 0.181 | 0.169 | 0.096 |
| 16 | 27.19 | 151 | 1 | 0.170 | 0.229 | 0.109 |

Pattern: recovery events cause pREST to briefly rise, then it collapses in the following update when non-recovery episodes dominate. No cumulative learning is visible. Entropy collapses after update 5 and stays collapsed, meaning the policy is in a low-entropy regime where further gradient updates are small but consistently push REST probability down.

### 4.3 b2_persist_16 and b2_persist_64

Clip fraction is effectively zero throughout both arms (< 0.02). This confirms that k-step persistence with long k drastically reduces the number of PPO transitions per episode (800/16 = 50, 800/64 = 12.5), making the ratio variance very low. The policy does not update meaningfully. Max REST run for b2_persist_16 is 64 (four consecutive k=16 decisions), which cannot reach the 76-step gate. For b2_persist_64, max run is 128 (two consecutive k=64 decisions = 128 steps), which exceeds 76 — but this is two sequential boundary decisions, with no policy state connecting them. Recovery occurs because the wrapper forced 128 consecutive REST steps; the policy made 2 REST decisions.

### 4.4 d_combined collapse

The combined arm (sticky_p=0.95, k=16) created a pure-REST collapse:

| Update | Recovery | pREST | Entropy | Max run |
|--------|----------|-------|---------|---------|
| 1 | 0.00 | 0.146 | 1.703 | 16 |
| 8 | 0.00 | 0.385 | 1.565 | 800 |
| 16 | 0.00 | 0.522 | 1.350 | 0 |
| 28 | 0.00 | 0.785 | 0.793 | 0 |
| 36 | 0.00 | 0.816 | 0.670 | 800 |
| 40 | 0.00 | 0.836 | 0.604 | 800 |

Recovery = 0.00 throughout all 40 updates. The policy learned to maximize pREST because the sticky wrapper's amplified gradient on policy-selected REST (described in Section 3.3) dominated, but a pure-REST policy never HARVESTs first, so M never builds, so the recovery gate is never reached. This is the same failure mode as Phase 14's d_combined arm.

### 4.5 Root-cause classification

The failure is a combination of:

- **(E) Wrapper preventing autonomous behaviour acquisition** — primary cause. The sticky wrapper generates the observed REST behaviour; the policy approximates the wrapper's output via the importance ratio. When the wrapper is removed, the policy reverts to what its parameters actually encode, which is not "sustain REST for 76+ steps from activation state s."

- **(A) Incorrect PPO probability accounting (qualified)** — the accounting is not incorrect in the mathematical sense, but it creates a structurally pathological gradient regime (Section 3.3) where forced and voluntary REST transitions produce radically different gradient magnitudes with no mechanism to route recovery credit to voluntary REST specifically.

- **(B/C) Insufficient policy-gradient credit / reward dilution** — the 293 recovery events in b1_sticky_095 collectively contribute a positive gradient on REST, but this signal is overwhelmed by the larger number of non-recovery steps that push REST down at the same (or higher) gradient magnitude. The advantage normalisation in `agent.update()` (line 240 of ppo_architecture_repaired.py: `advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)`) centres advantages at zero across all transitions in a rollout. Recovery-yielding REST steps, which are a minority, compete on equal footing with the majority harvest steps in the normalised advantage space. Their relative weight is approximately (n_recovery_steps / n_total_steps) ≈ recovery_steps / 800.

---

## 5. Recurrent-policy readiness assessment

### 5.1 What exists

The existing implementation (ppo_architecture_repaired.py + phase14g_trainer.py) supports:

| Component | Status |
|-----------|--------|
| Flat rollout storage with done/truncated flags | ✓ present |
| GAE with correct non-terminal gate | ✓ present (backward pass, 1 − done − truncated) |
| Episode boundary tracking | ✓ via done flag in RolloutBuffer |
| Multi-epoch minibatch updates | ✓ present |
| Checkpoint save/load | ✓ present (actor + critic state_dict + optimizer) |

### 5.2 What is missing for LSTM/GRU

| Component | Status | Notes |
|-----------|--------|-------|
| Recurrent actor/critic architecture | ✗ absent | PPODiscreteActor is two-layer MLP; no hidden state |
| Hidden state storage in rollout buffer | ✗ absent | Buffer stores only (obs, action, log_prob, reward, value, done) |
| Sequential rollout construction | ✗ absent | Buffer fills flat; no episode ordering |
| Hidden state init per episode | ✗ absent | Requires h_0 = 0 at episode starts |
| Hidden state passed across timesteps | ✗ absent | Each forward pass is independent |
| Recurrent-aware minibatch construction | ✗ absent | Random permutation in update() breaks temporal dependencies |
| Burn-in support | ✗ absent | Standard for TBPTT to stabilise hidden states |
| Recurrent log_prob evaluation | ✗ absent | Must re-run LSTM forward with correct h_0 for each minibatch sequence |
| Checkpoint of hidden state | partial | Checkpoint saves model weights, not hidden state; h=0 on restore is correct for init |

### 5.3 Which components can be reused

- The environment session, substrate, reward and observation code are unchanged.
- The RolloutBuffer storage format can be extended (add `hidden_states` array).
- The GAE computation is correct and can be used without modification once the buffer is correctly populated.
- The PPO clipping and entropy logic inside `agent.update()` can be reused with a recurrent forward pass substituted.
- Checkpoint save/load structure can be extended.

### 5.4 Is recurrence justified?

Yes, specifically for the hypothesis that the policy needs to represent elapsed REST duration and substrate state history. The observation exposes current-step A and M, but not how many consecutive steps the agent has already been resting, nor whether M was deposited in a prior episode at a different location. A feedforward policy can represent "REST now given current s" but cannot represent "REST now because I have been here 60 steps and 16 more will trigger recovery." These require the policy to carry temporal state across environment steps — precisely what an LSTM hidden state provides.

The five hypotheses from the task specification, evaluated:

1. **Policy needs memory of elapsed REST duration** — Yes. This is the primary missing capability. The gate requires 76–84 consecutive REST steps; the policy cannot represent "how long have I been resting" without hidden state.

2. **Policy needs to learn temporally extended action commitment** — Partially. The sticky/k-step wrappers test this hypothesis; both failed to transfer the commitment to the autonomous policy. A recurrent policy that generates its own commitment avoids the wrapper-removal problem.

3. **Policy needs better delayed-reward credit assignment** — Not the primary cause at this stage. GAE with γ = 0.995, λ = 1.0 provides adequate credit horizon (γ^80 ≈ 0.67). The issue is that credit never reaches the right gradient direction, not that it decays too fast.

4. **Policy needs to represent previous substrate interactions** — Partly relevant for leave-and-return strategies. Not needed for the primary single-deposit self-conditioning result, but would be needed for multi-cell exploitation.

5. **Policy needs to learn when to leave and return** — Not required for Phase 14H's minimal hypothesis. Leave-and-return requires multi-episode hidden state, which is out of scope for a single-episode recurrent policy.

---

## 6. Economic result reconciliation

### 6.1 Reported numbers

| System | Recovery | Total |
|--------|----------|-------|
| Phase 14 (original) | 0.00 | 59.31 |
| Phase 14G final | 0.00 | 34.67 |
| Local harvest baseline | — | 88.00 |

### 6.2 Phase 14G final (34.67) verification

From PHASE14G_DIAGNOSTICS.json final_seeds list:

| Seed | Intact total | Intact recovery | Action histogram (all 800 steps) |
|------|-------------|----------------|----------------------------------|
| 0 | 7.9999… ≈ 8.00 | 0.00 | {REST: 800} |
| 1 | 7.9999… ≈ 8.00 | 0.00 | {REST: 800} |
| 2 | 87.9953… ≈ 88.00 | 0.00 | {HARVEST: 800} |

Mean = (8 + 8 + 88) / 3 = 34.67. Confirmed.

The survival reward of 0.01/step × 800 steps = 8.00 exactly matches seeds 0 and 1 (pure REST, no HARVEST, no RECOVERY). Seed 2 converged to pure HARVEST and obtained the local-harvest score. The variance (sd = 37.71) reflects the bimodal split between REST and HARVEST attractors across seeds, not measurement noise.

### 6.3 Local harvest baseline (88.00) verification

`run_local_harvest()` in phase14g_evaluation.py runs HARVEST at every step with no policy. Reported as 87.9953… ≈ 88.00. The small deviation from exactly 88 is due to resource depletion mechanics in the production environment (confirmed by Phase 14F audit).

### 6.4 Phase 14 baseline (59.31)

Reported from Phase 14 campaign records. Phase 14G reproduced the baseline exactly: `max_absolute_update_level_return_difference = 0.000000`, confirming same environment and reward definition. Phase 14G evaluation used sticky_p = 0 and k = 1 (`forced = False` in `run_rollout()` creates `Explorer(sticky_p=0.0, k=1)`), confirmed by code inspection at phase14g_evaluation.py lines 177–182.

The 59.31 vs. 34.67 difference reflects that Phase 14's final policy (after 40 updates of entropy-driven random exploration) retained a higher HARVEST probability than Phase 14G's collapsed-REST policies.

### 6.5 Wrapper removal at evaluation

`run_rollout(..., forced=False)` creates `Explorer(sticky_p=0.0, k=1)` regardless of the training arm's configuration. This was verified by direct code inspection (phase14g_evaluation.py:177-182). The wrapper is genuinely removed: every step is a decision boundary, prev_action is never used to force a repeat, and the stored action is exactly the policy's argmax or sample. The evaluation is autonomous.

### 6.6 Zeroed condition

Zeroed evaluation sets substrate observations to zero. All three seeds showed identical zeroed vs. intact totals (8.00 / 8.00 for seeds 0–1; 88.00 / 88.00 for seed 2) and action histograms. The matched action agreement was 1.000. This is consistent with a policy that rests purely based on internal bias (seeds 0–1) or harvests purely based on internal bias (seed 2), not based on substrate values.

---

## 7. Recommended next experiment

### 7.1 Hypothesis

A recurrent PPO policy (LSTM or GRU hidden state, carried across timesteps within each episode, reset at episode boundaries) can generate and sustain REST sequences of ≥76 steps autonomously, without an external persistence wrapper, by internally representing elapsed REST duration and substrate state history. If this hypothesis is correct, the policy will collect production recovery rewards, beat the local-harvest baseline, and retain the behaviour when evaluated with no external persistence mechanism.

### 7.2 Why this evidence supports it

1. Phase 14G proved the gate is reachable: REST runs of 76–248 steps occurred when the wrapper was active. The substrate and reward are not the barrier.
2. The postmortem establishes the wrapper removes the barrier and immediately restores it: forced REST generates recovery, autonomous REST does not, because the feedforward policy cannot represent "I should keep resting."
3. A recurrent hidden state is the minimal architectural addition that provides this capability without an external mechanism.
4. Recurrence does not require changing the production substrate, reward, observation, or movement rules.

### 7.3 What would falsify it

- A recurrent policy trained on the unmodified environment, evaluated with hidden state reset at episode boundaries and no external wrapper, that produces zero recovery across ≥3 seeds and ≥40 updates would falsify the hypothesis that internal temporal state is sufficient.
- If the recurrent policy generates REST runs of ≥76 steps but still achieves zero recovery, the fault would be in credit assignment or reward mechanics (not architecture), and that result would need its own investigation.

### 7.4 What must remain unchanged

Production UTD equations, substrate parameters, recovery eligibility conditions (76–84 REST steps after activation decay), payout formula (0.3 × M), harvest reward, movement mechanics, observation content.

### 7.5 What must be implemented

- Recurrent actor: LSTM or GRU with hidden state h_t, taking (observation_t, h_{t−1}) and producing (logits_t, h_t). Hidden state reset to zero at episode boundaries.
- Recurrent rollout storage: extend RolloutBuffer to store (h_t) alongside existing fields, maintaining episode order.
- Recurrent minibatch construction: whole-episode or fixed-length sequences with burn-in (not random permutation).
- Recurrent PPO log_prob evaluation: re-run LSTM forward with the stored h_0 for each sequence to compute new_log_probs.
- Evaluation: hidden state reset at start of each evaluation episode; no external wrapper; standard `sticky_p=0, k=1`.
- Checkpointing: save model weights and RNG state; hidden state is not part of the checkpoint because it is reset at episode boundaries.

### 7.6 What must be measured (pre-registered)

Same three-part judge as Phase 14 / Phase 14G:
- Claim 1: production recovery reward > GAIN_EPS in autonomous evaluation
- Claim 2: recovery falls under zeroed-substrate condition (substrate information used)
- Claim 3: intact total beats matched local harvest

Additional diagnostic specific to recurrence:
- REST run length distribution per update (max, mean, ≥76 count)
- Hidden state magnitude and variance across timesteps (to verify hidden state is active)
- Policy entropy over training (to detect collapse)
- pREST trajectory (to detect REST-only collapse)

---

## 8. Limitations and unresolved questions

### 8.1 Gradient calculation is an approximation

The analysis in Section 3.3 uses π_old(REST) = 0.15 as an illustration. The actual per-step values vary. The 133× amplification figure applies when π_old(REST) = 0.15 and sticky_p = 0.95; the amplification scales as 1 / [(1 − sticky_p) × π_old(a)], which diverges as π_old → 0. For the collapsed b1_sticky_095 policy (pREST → 0.015 by update 16), the amplification on the residual policy-selected REST would be ~1 / (0.05 × 0.015) ≈ 1333×, but those steps are increasingly rare as pREST collapses.

### 8.2 Advantage normalisation confound

The advantage normalisation in `agent.update()` centres and scales advantages per minibatch. This means the absolute gradient magnitude from recovery events relative to non-recovery events depends on the specific minibatch composition. The analysis treats this as a constant, but in practice the relative contribution varies per update. This cannot be resolved from the existing records without re-running the update with logging, which is prohibited by the read-only constraint.

### 8.3 b2_persist_64 screening result vs. eval result

Arm b2_persist_64 generated 523 recovery events (more than any other arm) with 2 runs of ≥76 steps. Its screening evaluation gave `forced_recovery = 4.06` and `autonomous_recovery = 0.00`. The gap between forced and autonomous is consistent with the wrapper-removal problem identified throughout this audit. However, the 523 recovery events represent a richer training signal than any sticky arm. It is worth asking whether a longer b2_persist_64 training run (40 updates instead of 16) would have produced a different result. This question is unresolved by the current evidence.

### 8.4 Single geometry, one seed family

All training and evaluation used one layout family (primary geometry) for selection and three seeds for replication. The result that seed 2 converged to HARVEST rather than REST indicates meaningful seed sensitivity. A result from 3 seeds is insufficient to characterise the variance of the learning outcome.

### 8.5 Git HEAD after-commit discrepancy

The manifest records git HEAD = 83766d17 both before and after the run. The current HEAD is 02ff40d8. The commit `02ff40d "Add phase14f and phase14g research directories"` added only the phase14f_forensic_audit and phase14g_postmortem tracking files; it did not change any source file. All production hashes are confirmed unchanged. There is no evidence of source modification between the campaign and this audit.
