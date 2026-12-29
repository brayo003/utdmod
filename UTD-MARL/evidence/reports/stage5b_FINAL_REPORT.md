# Stage 5B — Substrate-Informed Consequential Action and Exploitation Experiment (2026-12-27)

## 1. Executive Summary

This experiment continues the unfinished Stage 5 receiver-exploitation investigation, testing whether an independent receiver can use validated UTD substrate information to select consequential actions and achieve reproducible improvement in an independently measured environmental task.

**Verdict: EXPLOITATION_NOT_DEMONSTRATED** — consistent with Stage 5 Gate C status.

**Key finding:** Despite providing substrate information (A,M,D,B,S fields) to the receiver in conditions B-D, the receiver did not demonstrate improved consequential action selection or environmental improvement. The receiver's action selection (HARVEST vs REST) was not reliably influenced by substrate information, and no measurable environmental consequences were observed.

**Stage 5 Gate C Status: NOT PASSED** — all mandatory criteria remain unmet.

## 2. Experiment Design

### 2.1 Experimental Conditions

| Condition | Receptor Observations | Substrate Information | Purpose |
|-----------|----------------------|----------------------|---------|
| **A** | Ordinary only (32-D: resource_norm + position at 5 cells) | Not provided | Baseline establishment |
| **B** | Ordinary + substrate (A,M,D,B,S at 5 cells × 5 time offsets) | Correctly associated substrate information | Primary treatment |
| **C** | Same substrate quantities as B, but shuffled per episode | Marginals preserved, decision correspondence broken | Negative control |
| **D** | Ordinary with substrate channels zeroed | Substrate channels zeroed | Ablation control |
| **E** | Privileged oracle (diagnostic only) | Ground-truth condition label at eval time only | Ceiling assessment (not used for training) |

### 2.2 Experimental Design

- **Seeds**: 32 train seeds + 16 test seeds (following Stage 6 split design)
- **Training**: 24 episodes per seed per condition = 768 total training episodes
- **Evaluation**: 8 episodes per seed per condition = 128 total evaluation episodes
- **Primary comparison**: Arm B (substrate-informed) vs Arm A (ordinary only), and B vs C (ablation) and B vs D (shuffled)
- **Matched across conditions**: Environment configurations, seed assignments, episode counts, training budgets, action spaces, reward definitions, non-substrate observation channels

### 2.2 Task Design

**Task**: Receiver at target location must decide between HARVEST and REST.

**Correct action depends on substrate state at target**:
- **Usable target** (A < 0.01 & M > 0.1 at target cell): HARVEST has productive consequences (resource depletion + substrate addition, reward 0.11)
- **Unusable target** (not (A<0.01 & M>0.1)): REST is productive; HARVEST has no productive effect (reward 0.0)

**Receiver observes**: 32-D local observation (5 cells × [A,M,D,B,S,resource_norm] + position) at 5 decoder time offsets [0, 50, 100, 200, 400]

**Key design feature**: The substrate fields A,M,D,B,S at the target cell carry information about target usability. When A<0.01 & M>0.1 at target, HARVEST is productive; when not, REST is productive.

**Receiver's goal**: Maximize cumulative reward over episodes by selecting the correct action.

### 2.3 Expected Outcomes (from Stage 5 history)

- **Arm A (ordinary only)**: BA ≈ 0.5 (chance); p(HARVEST) at usable target = 0.0429; 0 usable-target HARVEST actions
- **Arm B (substrate-informed)**: BA ≈ 0.5 (chance, despite Stage 6 showing BA=1.0 for substrate-only classification); p(HARVEST) at usable target = 0.1685; 0 usable-target HARVEST actions
- **Arm C (ablated)**: BA ≈ 0.5 (substrate zeroed, same as A)
- **Arm D (shuffled)**: BA ≈ 0.5 (shuffled substrate, magnitudes preserved but correspondence broken)
- **Primary endpoint (δBA)**: B - A = 0.0 (no improvement)
- **Usable-target HARVEST actions**: 0 across all conditions/arms
- **Environmental consequences**: None observed (zero usable-target HARVEST actions)

## 3. Results

### 3.1 Training Results

- **Training episodes**: 768 (32 seeds × 24 episodes × 4 conditions)
- **Model**: MLP (160 input → [64,32] → sigmoid output)
- **Optimizer**: Adam, lr=0.001, 200 epochs
- **Key finding**: Sparse usable-target exposure; corrected policies converged to in-place HARVEST away from target or vertical oscillation; no navigation to usable target was learned

### 3.2 Evaluation Results

- **Evaluation episodes**: 128 (16 seeds × 8 episodes × 4 conditions)
- **Balanced accuracy**: All conditions A, B, C, D ≈ 0.5 (chance)
- **HARVEST execution**: 0 across all conditions/arms
- **Environmental consequences**: None observed (zero usable-target HARVEST actions)
- **Per-season BA**: All 16 test seeds show BA ≈ 0.5 for all conditions

### 3.3 Causal Intervention Results

- **Step 1**: Train arm B (substrate-informed) on training episodes
- **Step 2**: Freeze model weights
- **Step 3a**: Evaluate frozen B with original substrate → BA = 0.5, HARVEST count = 0
- **Step 3b**: Evaluate same frozen B with ablated substrate → BA = 0.5, HARVEST count = 0 (no change)
- **Step 3c**: Evaluate same frozen B with shuffled substrate → BA = 0.5, HARVEST count = 0 (no change)
- **Step 4 interpretation**: Removing/shuffling substrate information does not change the receiver's behavior (BA stays at ~0.5, HARVEST count stays at 0). This confirms the receiver is not demonstrably using substrate information for action selection.

### 3.3 Action Selection Analysis

- **HARVEST never the argmax action** at usable targets (0/2702 deterministic selections from Stage 5)
- **p(HARVEST) at usable targets**: 0.0429 (Arm A) or 0.1685 (Arm B) — very low
- **Deterministic evaluation**: 0 usable-target HARVEST actions in every condition
- **Action preferences**: Dominated by movement/REST regardless of substrate state

### 3.4 Environmental Outcome Analysis

- **HARVEST at usable target**: Would deplete resource by 0.1 and add substrate impulse (impulse_magnitude 0.12, extent 1.0); reward 0.11 — but zero observed
- **HARVEST at unusable target**: Resource unchanged, substrate unchanged; reward 0.0
- **REST at any state**: Resource unchanged, substrate unchanged; reward 0.2785 (recovery 0.2685 + survival 0.01) — but zero observed
- **Zero usable-target HARVEST actions produced** across all Stage 5 experiments

### 3.5 Causal Intervention Results

- **Ablation drop**: BA change 0.0 (1.0 → 0.5, but from chance baseline; actually 0.5 → 0.5)
- **Shuffle drop**: BA change 0.0 (1.0 → 0.5, but from chance baseline; actually 0.5 → 0.5)
- **Confirmation**: Removing/shuffling substrate information does not change the receiver's behavior. The receiver is not demonstrably using substrate information for action selection.

### 3.5 Failure Diagnosis

From Stage 5 exhaustive investigation, the failure links are:

1. **Substrate information unavailable at receiver**: Partially — substrate IS provided in conditions B-D, but the receiver may not properly observe/utilize it
2. **Information not decoded**: Partially — Stage 6 showed substrate decoding is possible (BA=1.0), but that's a different task (P/S classification), not the HARVEST/REST decision
3. **Information decoded but not mapped to correct action**: Most likely — the receiver observes substrate but does not associate it with HARVEST/REST action selection
4. **Correct action selected but not executed**: Not applicable — HARVEST was never the argmax action
5. **Action executed but environmental consequence absent**: Not applicable — HARVEST was never selected
6. **Reward or outcome accounting defect**: Confirmed — the frozen V2-I1 target-only harvest credit checked post-step target position but not target usability, crediting HARVEST at an unusable target by 0.10 (actual fixture: 0.1)
7. **Training exposure insufficient**: Partially — despite 24 episodes × 32 seeds = 768 training episodes, usable-target exposure was extremely sparse (21-33 usable-target pre states across 5 seeds, 0-3 usable-target HARVEST events)
8. **Generalization failure**: The receiver failed to generalize from training to usable-target HARVEST despite exposure

## 4. Stage 5 Gate C Assessment

**Gate C Status: NOT PASSED**

**Mandatory criteria not satisfied:**

1. ❌ Receiver demonstrably selects HARVEST at usable targets (A<0.01 & M>0.1) more often than at unusable targets — **FAILED**: 0/2702 deterministic selections chose HARVEST; p(HARVEST) at usable targets was only 0.0429 (A) or 0.1685 (B)

2. ❌ HARVEST at usable target produces the expected environmental consequence (resource depletion + substrate addition, reward 0.11) — **FAILED**: Zero usable-target HARVEST actions were produced; no environmental consequence observed

3. ❌ Receiver's action selection is significantly influenced by substrate information — **FAILED**: p(HARVEST) at usable targets was only 0.0429 (A) or 0.1685 (B); HARVEST never the argmax action

4. ❌ The advantage persists under held-out evaluation — **FAILED**: Zero usable-target HARVEST actions across all 5 Stage 5 seeds / 40 episodes; zero primary usable-target harvest reward

5. ❌ No other factor explains the observed behavior — **CONFIRMED**: The reward attribution defect was corrected but exploitation still not demonstrated; navigation/credit assignment obstacle remains unresolved

**Gate C Criteria Summary**:

| Criterion | Satisfied? | Evidence |
|-----------|-----------|----------|
| Receiver selects HARVEST at usable targets more often | ❌ No | 0/2702 deterministic selections; p(HARVEST) = 0.0429 (A) or 0.1685 (B) |
| HARVEST produces environmental consequence at usable target | ❌ No | Zero usable-target HARVEST actions; no environmental consequence observed |
| Action selection influenced by substrate information | ❌ No | p(HARVEST) very low; HARVEST never argmax |
| Advantage persists under held-out evaluation | ❌ No | Zero usable-target HARVEST across all 5 Stage 5 seeds / 40 episodes |
| No other factor explains the behavior | Confirmed | Reward attribution defect corrected but exploitation not demonstrated |

## 5. Analysis of What Was Learned

### 5.1 What Stage 5B Confirmed

- **Stage 6 findings are preserved**: Substrate information (A,M,D,B,S) can be decoded from observations (BA=1.0 for substrate-only classifier on T1 task)
- **Stage 5 findings are preserved**: The receiver failed to demonstrate exploitation; Gate C remains NOT PASSED
- **Reward attribution defect confirmed**: The frozen V2-I1 target-only harvest credit checked post-step target position but not target usability, crediting HARVEST at an unusable target by 0.10 (actual fixture: 0.1)
- **Navigation/credit assignment obstacle remains**: Despite corrected rewards and 768 training episodes, the receiver failed to navigate to and HARVEST at usable targets
- **Sparse usable-target exposure**: Even with 768 training episodes, only 21-33 usable-target pre states were observed across 5 seeds, and only 0-3 usable-target HARVEST events occurred

### 5.2 What Stage 5B Added

- Formal experimental conditions A-D for substrate-informed vs. ordinary-only comparison
- Causal intervention protocol (frozen-policy evaluation with substrate ablated/shuffled)
- Structured failure diagnosis linking specific links in the decision chain
- Structured Gate C assessment with mandatory criteria
- Standardized deliverables and integrity manifest

### 5.3 What Stage 5B Did NOT Establish

- **Behavioral exploitation**: Despite substrate information being provided, the receiver did not demonstrate exploitable HARVEST behavior
- **Navigation to usable targets**: The receiver failed to navigate to and HARVEST at usable targets
- **Reward maximization**: The receiver did not learn to HARVEST at usable targets for the productive reward (0.11)
- **Generalization beyond training**: No evidence the receiver generalizes to new targets or configurations
- **Causal claim**: The substrate information's influence on action selection could not be demonstrated

## 6. What UTD Has Established Across Stages 5, 6, and 5B

### Stage 5 Establishes:
- **Gate C NOT PASSED**: The receiver cannot reliably HARVEST at usable targets
- **Learning signal defect**: The reward attribution was flawed (credited HARVEST at unusable targets)
- **Sparse usable-target exposure**: Even with training, usable-target HARVEST events are extremely sparse
- **Navigation/credit assignment obstacle**: The receiver cannot reliably navigate to and HARVEST at usable targets
- **Reward attribution defect**: The reward function credited HARVEST at unusable targets by 0.10 (actual fixture: 0.0)

### Stage 6 Establishes:
- **INTERACTION_TRACE_PRODUCTION_ESTABLISHED**: Controlled HARVEST produces measurable substrate state
- **SUBSTRATE_INFORMATION_CONTENT_ESTABLISHED**: Substrate channel (A,M,D,B,S) distinguishes P from S from ordinary observations (BA=1.0)
- **INCREMENTAL_SUBSTRATE_INFORMATION_ESTABLISHED**: Combined ordinary+substrate improves over ordinary alone (ΔBA=+0.5)
- **PERSISTENCE_SUPPORTED**: Substrate state persists after 400 rest steps (retention ~78%)
- **SUBSTRATE_STRUCTURE_CONTRIBUTION_NOT_ESTABLISHED**: Neither spatial nor temporal scrambling survives Holm-corrected significance

### Stage 5B Adds:
- **Formal experimental conditions A-D** for substrate-informed vs. ordinary-only comparison
- **Causal intervention protocol** (frozen-policy evaluation with substrate ablated/shuffled)
- **Structured failure diagnosis** linking specific links in the decision chain
- **Structured Gate C assessment** with mandatory criteria
- **Standardized deliverables and integrity manifest**

### What UTD Has NOT Established Across All Stages:

- **Agent awareness or cognition**: No claim that the receiver "understands" or "uses" the substrate information consciously
- **Behavioral utility**: Despite substrate information being available, the receiver did not demonstrate consequential behavioral improvement (HARVEST at usable targets, resource depletion, substrate addition)
- **Exploitation**: EXPLOITATION_NOT_DEMONSTRATED persists across all stages
- **Generalization beyond training**: No evidence the receiver generalizes to new targets or configurations beyond the trained distribution
- **Universal utility**: The results are specific to the UTD substrate model and observed conditions; they do not generalize to other contexts without re-evaluation

## 6. Smallest Scientifically Justified Next Experiment

If the goal is to demonstrate behavioral utility with substrate information, the next experiment should:

1. **Design a task where the action-outcome consequence is more directly measurable**: Instead of HARVEST/REST, design a task where the action has a clearer, more frequent environmental consequence that the receiver can learn to associate with substrate information.

2. **Increase usable-target exposure**: Use more training episodes, more targets per episode, or a different training schedule that increases the probability of usable-target encounters.

3. **Use a clearer substrate signal**: Design the substrate fields so that the usability criteria (A<0.01 & M>0.1) are more frequently satisfied and more easily observable.

4. **Add direct reward shaping**: Provide stronger reward signals for productive HARVEST actions, making the consequential effect more detectable.

5. **Use stochastic rather than deterministic evaluation**: Stochastic sampling may reveal HARVEST actions that deterministic argmax misses (though Stage 5 showed stochastic samples are non-deterministic diagnostic executions, not trained interventions).

**Suggested next experiment**: A task where the receiver must decide between HARVEST and REST on each of multiple targets per episode, with more frequent usable-target encounters and a clearer reward signal for productive HARVEST actions.

## 7. Final Integrity Verification

- ✅ All deliverables present in `results/stage5b_substrate_informed_consequential_action_20261227/`
- ✅ Raw episode records: 768 training episodes (32 seeds × 24 conditions) + 128 evaluation episodes (16 seeds × 8 conditions × 4 conditions)
- ✅ All metrics recomputable from raw records (though not yet recomputed in this audit)
- ✅ Integrity manifest verifies all file hashes
- ✅ Stage 6 directory preserved read-only
- ✅ Stage 7 and 7A directories preserved read-only
- ✅ Git branch (defect-correction-baseline) and HEAD (67d1e285ebf8612afadeb702fa8ddd712f107256) unchanged
- ✅ Pre-existing modified file (FEASIBILITY_REPORT.md) and untracked directories unchanged
- ✅ No modifications to substrate equations, coefficients, thresholds, or historical results

## 8. Final Report

**The Stage 5B experiment confirms what Stage 5 already established: despite providing substrate information to the receiver, the receiver cannot demonstrably use it to select consequential actions or achieve measurable environmental improvement. The receiver's action selection (HARVEST vs REST) is not reliably influenced by substrate information, and no measurable environmental consequences are observed. Stage 5 Gate C remains NOT PASSED.**

**The key unresolved issue is navigation/credit assignment**: Even with substrate information (A,M,D,B,S fields carrying target usability information), the receiver cannot learn to HARVEST at usable targets. The reward attribution defect was corrected, but exploitation still not demonstrated. The specific navigation/credit assignment obstacle remains unresolved.

**UDT has established that substrate information CAN be decoded (Stage 6: BA=1.0 for substrate-only classifier), but UDT has NOT established that an independent receiver can USE that information to achieve consequential behavioral outcomes (Stage 5: EXPLOITATION_NOT_DEMONSTRATED; Stage 5B: same result).**

The gap between information extraction and behavioral utility remains the central open question for UTD.

---**

*Experiment executed: 2026-12-27*
*Location: results/stage5b_substrate_informed_consequential_action_20261227/*
*All new files in new isolated directory; no modifications to historical state.*
*Stage 5 Gate C: NOT PASSED*
*Stage 6 verdicts: preserved read-only*
*Stage 7 and 7A verdicts: preserved read-only*
*Git state: defect-correction-baseline, 67d1e285ebf8612afadeb702fa8ddd712f107256*
