# Phase 14I — Preliminary Audit

**Date:** 2026-12-15  
**Based on direct inspection of:** Phase 14, 14F, 14G, 14G postmortem, 14H source, reports, logs and production substrate code.  
**Purpose:** Establish exact production conditions, review every verified finding, and identify what Phase 14I must test.

---

## 1. Exact production recovery conditions (from source)

### Eligibility gate (sce_env.py line 222)

```python
eligible = (st.activation < 0.01 and st.memory > 0.1)
```

Both conditions must hold simultaneously on the same step. There is no consecutive-step counter in the eligibility condition itself — it is a point-in-time test. The 76–84 step figure from Phase 14F refers to how many consecutive REST steps are empirically required to drive activation below 0.01 from a typical post-harvest level.

### Payout (sce_env.py line 223)

```python
r_full = self.reward_recovery * st.memory if eligible else 0.0
```

With `REWARD_RECOVERY = 0.3` (p12_common.py line 50), the payout is `0.3 × M` on every eligible step. Recovery fires on every step where both conditions hold — it is not a one-shot gate.

### Activation dissipation without input (java_faithful_substrate.py)

```
dA ≈ -(0.015 + 0.025*M/(1+M) + 0.020*D/(1+D)) * A - 0.04*A^2
```

With zero external input (REST or MOVE), `input_drive = 0`. The linear decay coefficient is approximately 0.021/step at typical post-harvest M ≈ 0.3. The empirically measured 76–84 REST steps for A < 0.01 are consistent with an initial A of approximately 0.1–0.2 after a moderate HARVEST phase.

### HARVEST impulse (p12_common.py line 45)

```python
IMPULSE = 0.12   # deposited per HARVEST step
REWARD_RECOVERY = 0.3
REWARD_SURVIVAL = 0.01
INITIAL_RESOURCE = 100.0
```

Memory forms only when A > `memoryFormationThreshold = 0.012`. Building M above 0.1 from zero requires sustained HARVEST. Phase 14F's empirical estimate of ≥250 HARVEST steps was verified against recorded credit traces. Phase 14I uses 300 HARVEST steps in the positive control.

### Verified numerical thresholds

| Condition | Value | Source |
|---|---|---|
| Eligibility: activation | A < 0.01 | sce_env.py:222 |
| Eligibility: memory | M > 0.1 | sce_env.py:222 |
| Memory formation onset | A > 0.012 | java_faithful_substrate.py memoryFormationThreshold |
| HARVEST impulse | 0.12/step | p12_common.py:45 |
| Payout | 0.3 × M per eligible step | p12_common.py:50 |
| Memory decay base rate | 0.0002/step | java_faithful_substrate.py:56 |
| REST steps for A < 0.01 | ~76–84 empirical | Phase 14F verified |
| HARVEST steps for M > 0.1 | ~250 empirical | Phase 14F verified |

---

## 2. Earliest verified failure in each phase

### Phase 14 (feedforward PPO)
**Failure:** Sequence-generation. Max REST run ≤ 5 across all 40 updates. Recovery events = 0. p(REST) collapsed to 0.041. The sampling probability of a 76-step run under p(REST)=0.17 is 0.17^76 ≈ 10^{−62}.  
**Ruled out:** Gate malfunction, credit implementation errors, observation content.

### Phase 14G (sticky exploration, sticky_p=0.95)
**Failure (primary):** Gradient asymmetry. Wrapper-forced REST boundaries (95%) receive ~1× gradient; policy-selected REST (5%) receive ~133× gradient. No cumulative increase in voluntary REST probability.  
**Gate was reached:** Screening arm b1_sticky_095 generated 7 runs ≥76 steps, 293 recovery events. Gate confirmed reachable.  
**Ruled out:** Gate defect, credit horizon inadequacy (γ^80 ≈ 0.67 adequate, Phase 14F), observation coverage.

### Phase 14H (recurrent PPO, no wrapper)
**Failure:** Sequence-generation persists. Max REST run = 8 (seed 0), 5 (seed 1), 6 (seed 2) across 40 updates each. Recovery events = 0 everywhere.  
**New diagnostic signal:** Critic explained variance = −0.019 to −0.036 throughout. EV < 0 means the critic is worse than predicting the mean. GAE advantages are dominated by baseline noise.  
**advREST was positive early** (~4.0–4.6 at updates 1–5) then decayed to noise level (~0) by update 15–20. The LSTM hidden state is active (mean per-unit variance ~0.0005) but not building a "sustain REST" signal.  
**Ruled out:** Reconstruction error (= 0.00 exactly), entropy collapse, hidden-state leakage.

---

## 3. Remaining unresolved hypotheses

**H1 — Insufficient exploration depth.** Under i.i.d. sampling with p(REST)=0.17, P(76 consecutive REST) ≈ 10^{−62}. Neither feedforward nor LSTM policy generates runs beyond 8. Whether targeted exploration (state-conditional p(REST) boost, or duration-parameterized actions) can generate qualifying sequences has not been tested.

**H2 — Critic failure blocks GAE signal.** Phase 14H EV < 0 means advantages are noisier than raw Monte Carlo returns. The 300+ step delay between early HARVEST and eventual recovery, combined with a poor critic baseline, may suppress any positive advantage signal for the HARVEST phase. This is unquantified.

**H3 — Effective discount under realistic trajectory length.** For a 300-HARVEST + 76-REST episode, the first HARVEST step is 376 steps before recovery: γ^376 = 0.995^376 ≈ 0.15. Whether this is enough to reinforce HARVEST has not been tested on actual production traces.

**H4 — Two-stage planning horizon.** The required behaviour spans ~376 steps: first build M, then decay A. An 800-step episode provides one opportunity. The LSTM must maintain a "phase" representation across 300+ steps — whether 64 hidden units are sufficient has not been tested.

---

## 4. Implementation defects already ruled out

- Gate malfunction: ruled out by Phase 12D scripted schedules and Phase 14G b1_sticky_095.
- Reward-channel malfunction: ruled out by both above.
- PPO ratio error: ruled out by Phase 14G postmortem and Phase 14H reconstruction error = 0.
- GAE formula error: ruled out by Phase 14F and Phase 14H audit.
- Credit horizon for 80-step delay: ruled out by Phase 14F (γ^80 = 0.67).
- Observation inadequacy: M is in OBS indices 1, 7, 13, 19, 25.
- Entropy collapse: ruled out in Phase 14H (1.787 → 1.696, pREST stable at 0.14–0.19).
- Hidden-state leakage across episodes: ruled out by reconstruction error = 0.

---

## 5. What Phase 14I tests and why

**Stage A (positive_control):** Scripted HARVEST-then-REST verifies the Phase 14I environment integration is correct and measures exact substrate state trajectory, eligibility transition, and payout. Without this, any learning failure is uninterpretable.

**Stage B (sequence_generation):** Tests whether targeted exploration can generate qualifying REST sequences. Two approaches: (1) state-conditional REST bias that increases p(REST) when M is elevated; (2) duration-parameterized actions where the policy selects both action and duration. These are distinct mechanisms for a distinct question: can the sequence be generated at all, without prescribing the whole schedule?

**Stage C (credit_analysis):** Uses the real Phase 14G b1_sticky_095 recovery traces (293 events, verified) to measure GAE credit propagation under production conditions. Computes per-step advantage for HARVEST steps preceding recovery, tests advantage normalization effects, and isolates whether EV < 0 (Phase 14H finding) would have suppressed useful signal even if sequences had occurred.

**Stage D (learning):** Only after Stage B establishes how to generate qualifying sequences — trains an agent with that exploration assistance and tests autonomous retention. Final evaluation uses no assistance.

---

## 6. Existing code that Phase 14I reuses

| Component | Source |
|---|---|
| `ProductionSession`, `HARVEST`, `REST`, `GAIN_EPS`, `behaviour_metrics` | phase14_autonomous_discovery/phase14_env.py |
| `rest_spans`, `run_length_stats` | phase14g_temporally_correlated_exploration/exploration.py |
| `episode_diagnostics`, `judge_claims`, `run_local_harvest` | phase14g_temporally_correlated_exploration/phase14g_evaluation.py |
| `LSTMActor`, `LSTMCritic`, `RecurrentPPOAgent`, `SequentialRolloutBuffer`, `gae_episode` | phase14h_recurrent_autonomous_discovery/phase14h_architecture.py |
| `gae_episode` reference implementation | phase14h_recurrent_autonomous_discovery/phase14h_architecture.py |
| Production constants (`IMPULSE=0.12`, `REWARD_RECOVERY=0.3`, thresholds) | phase12_substrate_economics/p12_common.py |

---

## 8. Positive control schedule

HARVEST 300 steps, then REST 150 steps, within a single 800-step episode (remaining steps: HARVEST again or MOVE).  
Expected: M > 0.1 after 300 HARVEST steps, A < 0.01 after ~80–100 REST steps, eligibility flag fires, recovery payout = 0.3 × M per eligible step.  
If positive control fails: stop all learning stages and report the environment integration failure.
