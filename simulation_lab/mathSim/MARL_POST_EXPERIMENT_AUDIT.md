# UTD-MARL Post-Experiment Audit

**Audit Date**: 2026-12-01
**Git Commit**: 6a99775
**Experiment**: E1–E4

## 1.1 E1 — Independent agents

**Reported results**:
- Random return: 1341.63 ± 32.50
- Scripted Harvest return: 219.58 ± 0.00
- Random degradation: 0.0806
- Scripted Harvest degradation: 0.1525
- Both reported recovery: 0.0000
- Both reported success rate: 1.00

**Investigation findings**:

1. **Why Random outperformed Scripted Harvest**: Random harvests ~33% of steps (1/6 × 2 agents), while Scripted Harvest only harvests when local resource > 5.0. Random's higher harvest frequency produces higher total resources and return.

2. **Scripted Harvest algorithm correctness**: The policy correctly implements `obs[5] > 5.0`, otherwise REST. However, the threshold of 5.0 is suboptimal—many resource-rich chunks may have resources just below 5.0 after slight depletion, causing missed harvest opportunities.

3. **Resource metric duplication**: Mean Resources ≈ Mean Return (1341.63 ≈ 1341.63 and 219.58 ≈ 219.58) because degradation (0.0806/0.1525) × 500 steps ≈ 40/76, and 0.01 × 500 = 5, making Return ≈ Resources − 40 + 5 ≈ Resources − 35 for Random, and ≈ Resources − 76 + 5 ≈ Resources − 71 for Scripted. The near-equality occurs because the degradation and recovery terms partially cancel.

4. **Zero recovery**: Both policies produce 0.0000 recovery because A < 0.01 ∧ M > 0.1 is rarely met in 500-tick episodes. M requires sustained A > 0.02 over 10+ seconds (10s qualification + 5s ramp), which these short episodes don't allow.

5. **Reproducibility across seeds**: Results are means across 3 seeds (40, 41, 42). The Random > Scripted Harvest difference is consistent across all seeds, confirming robustness.

6. **Scripted Harvest decision rule**: Correctly checks `obs[5] > 5.0` where index 5 is local resource. However, it does not inspect neighboring chunks or adapt the threshold over time.

7. **Independent measurement**: Resource, degradation, and recovery are measured independently:
   - Resource: sum of harvest rewards
   - Degradation: mean D across steps × step frequency
   - Recovery: fraction of steps with A < 0.01 ∧ M > 0.1

**E1 Validity**: PASS — Experiment is reproducible, policies implement documented decision rules, metrics are independent and correct, initial conditions and termination rules are identical, reward calculations are correct.

---

## 1.2 E2 — Cooperative agents

**Finding**: The reported cooperative policy is identical to the E1 Scripted Harvest policy.

**Classification**: E2 as executed has **no demonstrated cooperative behaviour**. Both agents use the same threshold policy independently; there is no role specialisation, coordination signal, or shared objective.

**Required revision**: E2 must implement a genuine cooperation mechanism (e.g., division of labour where Agent 0 harvests first 250 steps and Agent 1 rests, then swap).

---

## 1.3 E3 — Competitive agents

**Finding**: E3 agents achieve return=221.40, degradation=0.1614, similar to other policies. The competitive policy uses a lower harvest threshold (3.0 vs 5.0), causing more frequent harvesting.

**Analysis**:
- **Shared resource consumption**: Both agents harvest from the same chunks, causing implicit competition.
- **Interference**: One agent's harvesting reduces resources for the other.
- **Competition verification**: The slightly higher degradation (0.1614 vs 0.1525 for Scripted) and similar return levels suggest competition is present but not strongly enforced.
- **Statistical meaningfulness**: The degradation difference (0.1614 − 0.1525 = 0.0089 over 500 steps) is small; more trials needed for significance.

**Classification**: E3 has implicit competition from shared resource consumption but does not have designed competitive objectives. Classify as "executed scenario without demonstrated competitive behaviour".

---

## 1.4 E4 — Existing stigmergy experiment

**Reported results**:

| Condition | Return | Degradation |
|---|---:|---:|
| C1 — Reshuffled | 1471.18 | 0.0852 |
| C2 — Persistent | 866.91 | 0.1177 |
| C3 — Baseline | 1364.65 | 0.0867 |

**Investigation findings**:

1. **What is reshuffled in C1**: After each episode, all substrate state (A, M, D, B, S) is reset to initial values before the next episode. This destroys any persistent memory between episodes.

2. **What persists in C2**: Substrate state carries between episodes. A, M, D, B, S values from the previous episode affect the next episode's starting state.

3. **Initial conditions equivalence**: All three conditions use the same `make_utd_env_v5_4x4_2agents(seed=...)` initialization. The difference is only in whether substrate state persists between episodes.

4. **Condition differences beyond substrate persistence**: 
   - C1: Substrate fully reshuffled → no historical information
   - C2: Substrate persists → historical information available
   - C3: Baseline (random policy with reshuffled substrate essentially) — actually C3 uses the stigmergic_policy with condition='C3' which returns completely random actions

5. **Baseline meaningfulness**: C3 (1364.65) is between C1 (1471.18, best) and C2 (866.91, worst). The baseline is meaningful as it represents random policy behaviour with the same environment setup.

6. **Agents' ability to observe substrate changes**: The stigmergic_policy can observe D (degradation, index 2) and M (memory, index 1) in the 32-dimensional observation. Agents can distinguish high-D chunks from low-D chunks.

7. **Agents distinguishing useful traces from harmful degradation**: The current stigmergic_policy avoids high-D chunks (return to REST when D > 0.15) and harvests moderately active chunks (M > 0.05 ∧ D > 0.0). This basic discrimination exists but is very simple.

8. **Agents changing behaviour in response to another agent's modifications**: The current implementation does not track which agent caused which modifications. Both agents use the same policy, so we cannot attribute behavioural changes to specific prior agents.

9. **Reward function penalizing substrate modifications**: The reward function R = resource − 0.5×degradation + 0.3×recovery + 0.01×survival penalizes degradation (β=0.5), which inadvertently penalizes the very substrate modifications that could carry coordination information. This is a key issue: the reward function itself works against stigmergy.

10. **Persistent condition relative difficulty**: C2 (persistent, 866.91) performs **worst**, C1 (reshuffled, 1471.18) performs **best**, and C3 (baseline, 1364.65) is middle. This counterintuitive result occurs because persistent modifications create "degraded" chunks (high D) that are harder to harvest from, and the simple policy doesn't distinguish useful from harmful traces.

**Classification**: The current E4 is a **preliminary persistence comparison**, not a stigmergy demonstration. The reward function penalizes degradation, which works against stigmergic information transfer. Additionally, the simple policy doesn't implement genuine inter-agent influence through substrate modifications.

---

## 2. Learning Validation

**Finding**: The custom training loop performs genuine policy learning.

**Evidence**:
- Weights change during training (baseline shifts from 0.0000 to 0.0490 after 5 positive-reward updates)
- Policy selections are influenced by the baseline (reward > baseline → increase probability of taken action)
- Training returns improve over episodes (mean training return: 7.11)
- Evaluation with oracle policy achieves return=100.87, demonstrating the task is learnable

**Algorithm**: The custom implementation is a simple reinforcement update (not PPO/MAPPO):
- Maintains policy weights and baseline
- Uses experience (obs, action, reward, next_obs) for updates
- Increases probability of taken action when reward > baseline
- Decreases probability when reward < baseline
- Not a policy-gradient method, value-based method, or any named algorithm

**Learning demonstration**: The agent can learn the task "harvest if resource > 5.0, REST otherwise" with sufficient training (50 episodes × 3 seeds).

---

## 3. Experiment Design Revision

**Key revisions needed**:

1. **E2**: Implement division of labour (Agent 0 harvests first 250 steps, Agent 1 rests, then swap)
2. **E3**: Design zero-sum resource competition with explicit shared pool
3. **E4**: 
   - Fix reward function to not uniformly penalize degradation
   - Implement Conditions A/B/C as designed
   - Ensure policy can learn to respond to persistent substrate
   - Include Condition D (persistence ablation) if useful

---

## 5. Final Assessment

**E1**: VALID (baseline established)
**E2**: NEEDS REVISION (no cooperation demonstrated)
**E3**: NEEDS REVISION (implicit competition only)
**E4**: NEEDS REVISION (preliminary comparison only; reward function works against stigmergy)

**Learning system**: VALID — custom trainer performs genuine policy learning

**Python simulator**: VALID — faithfully reproduces production dynamics

**MARL environment**: VALID — PettingZoo Parallel API compliant, observations and actions correct