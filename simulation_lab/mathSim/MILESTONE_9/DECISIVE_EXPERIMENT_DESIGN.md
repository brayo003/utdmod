# Decisive Experiment Design

## Overview

This document specifies the smallest experiments capable of testing the central predictions of surviving candidate mechanisms for functional environmental information transfer. Each experiment is designed to establish causal substrate-mediated influence before any learning experiment is justified.

**Core principle**: A mechanism must demonstrate causal substrate-mediated influence before any learning experiment is justified. Experiments test mechanistic predictions, not agent learning capacity.

---

## Experimental Design Framework

### Common Elements Across All Experiments

| Element | Specification |
|---------|--------------|
| **Detection threshold** | 0.0001 (float32 precision floor, verified in Milestone 8 Stage E) |
| **Action dominance constraint** | Experiments must account for the new action dominance principle: Agent B's HARVEST external_input=0.042 produces A_spike≈0.0044 that overwhelms prior substrate state |
| **Double-buffer semantics** | All experiments must respect the pre-step/post-step threshold check; 6 consecutive harvests may be needed to cross A > 0.02 |
| **Falsification criterion** | If treatment-control difference < 0.0001 with p < 0.05 (or appropriate non-parametric test), the mechanism is falsified for the tested conditions |
| **Control condition** | Identical experiment without Agent A's modification, or with Agent A's actions sequenced to produce no persistent modification |

### Experiment Classification

| Experiment Type | Purpose |
|----------------|---------|
| **Substrate intervention** | Compare matched treatment and control conditions to establish whether Agent A's actions produce a measurable substrate modification |
| **Delayed response** | Have Agent B encounter the resulting substrate after a defined delay to test persistence (C1) and causal influence (C2) |
| **Causal ablation** | Disable the proposed mechanism while preserving other conditions to test necessity |
| **Spatial and temporal persistence** | Measure effects across relevant distances and delays to test persistence horizon (C1) |
| **Natural reachability** | Establish whether tested substrate states can arise through intended agent actions (distinguishing structural from operating-regime failures) |

---

## Experiment A — Substrate Intervention

### Central Prediction

If Agent A performs a defined sequence of actions that modifies the substrate, then Agent B's observable outcomes will differ from control when encountering the modified substrate. The size of the difference is proportional to the mechanism's information-transfer capacity.

### Design

| Element | Specification |
|---------|--------------|
| **Independent variable** | Agent A's action sequence: (a) 5× HARVEST + 5× REST, (b) 6× HARVEST (consecutive), (c) single HARVEST, (d) HARVEST + REST alternation |
| **Dependent variable** | Agent B's A_spike, resource yield, D change, reward upon HARVEST. Measured as: $O_B(\text{treatment}) - O_B(\text{control})$ |
| **Controls** | - Identical grid configuration - Identical initial substrate state (A=M=D=B=S=0) - Identical Agent B's action (HARVEST) - Identical resource conditions |
| **Intervention procedure** | 1. Reset environment. 2. Agent A performs action sequence. 3. Agent A departs (moves away, no further actions). 4. Agent B encounters modified substrate. 5. Agent B performs HARVEST. 6. Measure outcomes. |
| **Expected effect** | - Single HARVEST: TC difference ≈ 0 (new action dominance overwhelms prior state) - 5× HARVEST + 5× REST: TC difference ≈ 0 (D grows to 0.0113 but still 21–130× below threshold) - 6× consecutive HARVEST: If M formation triggers (M = 0.000028), potentially measurable TC difference > 0.0001 if M-dependent couplings amplify - Alternating HARVEST/REST: TC difference ≈ 0 (A never accumulates above 0.02) |
| **Detection threshold** | $|TC\_difference| > 0.0001$ |
| **Repetition requirements** | n ≥ 30 paired experiments per condition for statistical robustness (Milestone 8 used paired designs with n per seed; 30 provides sufficient power to detect effects near 0.0001) |
| **Falsification criteria** | If $|TC\_difference| < 0.0001$ for all conditions including 6× consecutive HARVEST, the mechanism is falsified. If 6× HARVEST produces TC difference > 0.0001, the mechanism is supported (M-mediated persistence route opened). |

### Interpretation

| Result | Classification |
|--------|---------------|
| 6× consecutive HARVEST produces TC difference > 0.0001 | **Mechanism supported**: Memory formation threshold crossed, enabling cross-agent influence |
| 6× consecutive HARVEST produces 0 < TC difference ≤ 0.0001 | **Partial support**: Memory forms but effects too small for reliable detection |
| 6× consecutive HARVEST produces TC difference = 0 | **Mechanism falsified**: Even with M formation, cross-agent influence not demonstrable |
| All conditions produce TC difference ≈ 0 | **Mechanism falsified**: New action dominance overwhelms all prior modifications |

---

## Experiment B — Delayed Response

### Central Prediction

If Agent A modifies the substrate, then after a defined delay (τ), Agent B's encounter with the modified substrate will produce outcomes different from control. The delay tolerance determines the persistence horizon (C1).

### Design

| Element | Specification |
|---------|--------------|
| **Independent variable** | Delay duration τ between Agent A's departure and Agent B's encounter. Values: τ = 0 (immediate), τ = 1 epoch (0.25s), τ = 10 epochs (2.5s), τ = 50 epochs (12.5s), τ = 500 epochs (125s), τ = 5000 epochs (1250s ≈ 21 min) |
| **Dependent variable** | Agent B's A_spike, D change, reward upon HARVEST. Measured as TC difference = $O_B(\text{modified}, \tau) - O_B(\text{control})$ |
| **Controls** | - Identical pre-delay substrate state - Identical Agent B's action - Identical environmental conditions aside from delay |
| **Intervention procedure** | 1. Reset environment. 2. Agent A performs action sequence (e.g., 6× consecutive HARVEST to trigger M formation). 3. Agent A departs. 4. Wait for delay τ (no agent activity in the chunk). 5. Agent B encounters the delayed-modified substrate. 6. Agent B performs HARVEST. 7. Measure outcomes. |
| **Expected effect** | - τ = 0: Maximum TC difference (no decay yet) - τ = 1 epoch: A decayed but still present (A ≈ 0.0020); TC difference still ≈ 0 due to action dominance - τ = 10 epochs: A ≈ 0.0005; D still ≈ 0.0113 (persists); TC difference still ≈ 0 - τ = 50 epochs: A ≈ 0 (decayed); D ≈ 0.0113 (still persistent, half-life ~23 min); TC difference determined by D-mediated coupling (expected ≈ 0 based on Milestone 8) - τ = 500 epochs: A = 0; D ≈ 0.0001 (significant decay from 0.0113; half-life 23 min, so after 21 half-lives, D ≈ 0.0113 × 2^−21 ≈ 5.3×10⁻⁹ ≈ 0) - τ = 5000 epochs (21 min): D ≈ 0 (fully decayed per half-life ~23 min); TC difference = 0 |
| **Detection threshold** | $|TC\_difference| > 0.0001$ |
| **Repetition requirements** | n ≥ 20 per delay value (Milestone 8 tested limited delays; 20 provides robustness) |
| **Falsification criteria** | If TC difference ≈ 0 for all delay values, including τ = 0, the mechanism is falsified for the tested action sequences. If TC difference is non-zero only at τ = 0 and drops to 0 within 1 epoch, new action dominance completely overwrites prior modifications each step (strong structural result). |

### Interpretation

| Result | Classification |
|--------|---------------|
| Non-zero TC difference at some τ > 0 | **Mechanism supported**: Modification persists long enough for Agent B to encounter it |
| Non-zero only at τ = 0, zero at τ ≥ 1 epoch | **New action dominance structural**: Agent B's own action overwrites any prior modification within one integration epoch |
| Non-zero at τ = 50 epochs (D-mediated) | **D-mediated persistence supported**: D persists across delays of several minutes |
| TC difference decreases monotonically with τ | **Persistence horizon established**: Quantifies how long modifications survive |

---

## Experiment C — Causal Ablation

### Central Prediction

If the proposed mechanism is disabled (ablated), then Agent B's outcomes will be indistinguishable from control, even when Agent A's modification would otherwise produce a difference. This tests necessity.

### Design

| Element | Specification |
|---------|--------------|
| **Independent variable** | Mechanism ablation condition: (a) Full V0_PRODUCTION (no ablation), (b) M-formation blocked (e.g., 5× HARVEST, which prevents A > 0.02 pre-step check), (c) D-mediated coupling disabled (e.g., set depthSusceptibility = 0 in susceptibility formula), (d) S-mediated attenuation disabled (e.g., set sResistanceRho = 0, removing S's modulation of external input) |
| **Dependent variable** | Agent B's TC difference = $O_B(\text{treatment}) - O_B(\text{control})$ for each ablation condition |
| **Controls** | - Identical action sequences in treatment and control - Identical parameter values aside from ablation - Identical observation pipeline |
| **Intervention procedure** | 1. Select ablation condition. 2. Run paired experiments (treatment vs. control) with identical Agent A and Agent B action sequences. 3. Measure TC difference for each condition. |
| **Expected effect** | - Full V0_PRODUCTION: TC difference ≈ 0 (new action dominance) - M-formation blocked (5× HARVEST): TC difference ≈ 0 (confirms M formation is blocked; if TC diff ≠ 0, other mechanism at work) - D-mediated coupling disabled: TC difference ≈ 0 (confirms D pathway cannot produce influence) - S-mediated attenuation disabled (sResistanceRho = 0): If prior S > 0 existed, TC difference might increase; but since S = 0 throughout tested sequences, TC difference ≈ 0 (no change expected) |
| **Detection threshold** | $|TC\_difference| > 0.0001$ considered significant |
| **Repetition requirements** | n ≥ 20 per ablation condition |
| **Falsification criteria** | - If ablating M formation (5× HARVEST) produces TC difference ≠ 0, then M is not the sole mediator (other pathways at work). - If disabling D-mediated coupling (sResistanceRho = 0) produces TC difference ≠ 0 when S > 0, then S-mediated attenuation is contributing. - If no ablation condition changes TC difference from ≈ 0, the mechanism is confirmed: all pathways are blocked by new action dominance. |

### Interpretation

| Result | Classification |
|--------|---------------|
| Specific ablation changes TC difference from ≈ 0 to measurable | **Mechanism supported**: The ablated pathway was contributing to (or preventing) cross-agent influence |
| No ablation changes TC difference | **Mechanism confirmed**: New action dominance overwhelms all pathways; ablation has no additional effect |
| Ablation unexpectedly increases TC difference | **Unexpected finding**: The ablated mechanism was suppressing influence; removing it reveals latent pathway |

---

## Experiment D — Spatial and Temporal Persistence

### Central Prediction

If Agent A modifies the substrate at position (x,y), then the modification's influence on Agent B decays with spatial distance and temporal delay. Measuring this decay establishes the persistence horizon and spatial scope.

### Design

| Element | Specification |
|---------|--------------|
| **Independent variable** | (a) Spatial distance between Agent A's chunk and Agent B's chunk: d = 0 (same chunk), d = 1 (von Neumann neighbor), d = 2 (next-neighbor), d = 3, d = 4 (grid corner). (b) Temporal delay τ between Agent A's departure and Agent B's encounter: τ = 0, 1, 10, 50, 500 epochs. |
| **Dependent variable** | TC difference = $O_B(\text{treatment}, d, \tau) - O_B(\text{control}, d, \tau)$ for each (d, τ) combination. Measured variables: A_spike, D change, reward. |
| **Controls** | - Identical action sequence for Agent A - Identical initial substrate state - Identical Agent B action - Grid symmetry controls (ensure A starts at same relative position) |
| **Intervention procedure** | 1. Configure grid with Agent A at position x_A, Agent B at position x_B. 2. Agent A performs action sequence (e.g., 6× consecutive HARVEST). 3. Agent A moves to depart. 4. Delay τ. 5. Agent B encounters substrate at distance d. 6. Agent B performs HARVEST. 7. Measure outcomes. |
| **Expected effect** | - d = 0, τ = 0: Maximum TC difference (if mechanism operable) - d > 0: TC difference decreases with distance (spatial decay expected from transport model; with v3FieldDepthRadius = 0.0, influence should drop to zero at d > 1) - τ > 0: TC difference decreases with delay (A decays within ~1 epoch; D decays within ~23 min) - d > 1 and/or τ > 50: TC difference ≈ 0 (no influence at distance > 1 chunk or delay > several minutes) |
| **Detection threshold** | $|TC\_difference| > 0.0001$ for any (d, τ) combination |
| **Repetition requirements** | n ≥ 15 per (d, τ) combination (25 combinations would require n ≥ 15 each = 375 experiments; practical design may use fractional factorial) |
| **Falsification criteria** | If TC difference > 0.0001 for any (d, τ) with d ≥ 2 or τ ≥ 50, the mechanism has broader scope than currently understood. If TC difference = 0 for all (d, τ), mechanism is fully falsified under tested conditions. |

### Interpretation

| Result | Classification |
|--------|---------------|
| TC difference non-zero only at d = 0, τ = 0 | **Localized, instantaneous**: Influence exists only at the source chunk, immediately |
| TC difference non-zero at d = 1, τ = 0 | **Immediate neighbor influence**: Transport-mediated (consistent with v3FieldDepthRadius = 0.0, radius = 1) |
| TC difference non-zero at d = 0, τ > 0 | **Temporal persistence**: Modification survives across delays (unexpected given A decay) |
| TC difference non-zero at d ≥ 2 or τ ≥ 50 | **Extended scope**: Mechanism operates at distance/delay beyond current theory; requires theoretical revision |

---

## Experiment E — Natural Reachability

### Central Prediction

The substrate states tested in cross-agent experiments must arise through intended agent actions. If the required substrate states (A > 0.02 for M formation, D > 0.05 for stability gate, etc.) cannot be naturally reached, the mechanism's failure is structural (operating-regime dependent), not contingent on particular substrate regimes.

### Design

| Element | Specification |
|---------|--------------|
| **Independent variable** | Agent action sequences designed to reach target substrate states: (a) 1× HARVEST, (b) 5× consecutive HARVEST, (c) 6× consecutive HARVEST, (d) 10× consecutive HARVEST, (e) 6× HARVEST + 1× REST, (f) alternating HARVEST/REST across episode, (g) learned policy that maximizes A accumulation, (h) larger impulses (diamond 0.11, ancient_debris 0.14) |
| **Dependent variable** | Resulting substrate state: A post-step, A pre-step, M, D, B, S values after the action sequence. Also: whether memory formation threshold A > 0.02 is crossed, whether S stability gate conditions are met. |
| **Controls** | - Identical initial state (A=M=D=B=S=0) - Identical grid configuration - No Agent B present (pure single-agent substrate formation) |
| **Intervention procedure** | 1. Reset environment with specified initial state. 2. Agent performs designated action sequence. 3. After sequence, record all substrate variable values. 4. Check threshold conditions: A_pre-step > 0.02?, M > 0?, D ≥ 0.05?, A < 0.01 ∧ M > 0.1? |
| **Expected effect** | - 1× HARVEST: A ≈ 0.0044, M = 0, D ≈ 0.002 (small), S = 0 - 5× consecutive HARVEST: A_post = 0.0214, A_pre_before_5th = 0.0173 < 0.02, M = 0 - 6× consecutive HARVEST: A_pre = 0.0214 > 0.02, M formation triggers (M = 0.000028), D accumulates incrementally - 10× consecutive HARVEST: A may exceed 0.02 significantly, M formation long since triggered, D larger - 6× HARVEST + 1× REST: A decays below 0.02 during REST, M formation blocked - Alternating HARVEST/REST: A never accumulates above ~0.005, M never forms - Larger impulses (0.11/0.14): Fewer harvests needed to cross A > 0.02; may cross at 3–4 harvests - Scripted policies that maximize A: May sustain A > 0.02 for longer; may cross threshold |
| **Detection threshold** | A_pre-step > 0.02 (memory formation trigger); M > 0; D ≥ 0.05 (stability gate); A < 0.01 ∧ M > 0.1 (recovery bonus) |
| **Repetition requirements** | n ≥ 10 per action sequence (10 repetitions verifies the average substrate state) |
| **Falsification criteria** | - If 6× consecutive HARVEST does NOT produce A_pre > 0.02, the double-buffer check fundamentally prevents memory formation under any scripted action sequence. - If larger impulses (0.11/0.14) also fail to produce A_pre > 0.02 within reasonable harvest counts (e.g., < 10), the threshold structure itself is the obstacle. - If no action sequence among tested produces D ≥ 0.05 or A < 0.01 ∧ M > 0.1, those pathways are structurally inaccessible. |

### Interpretation

| Result | Classification |
|--------|---------------|
| 6× consecutive HARVEST produces A_pre > 0.02, M > 0 | **Threshold accessible**: Memory formation is possible; the bottleneck was action sequence, not equation structure. |
| Larger impulses (0.11/0.14) produce A_pre > 0.02 in ≤ 4 harvests | **Impulse-dependent accessibility**: Threshold is mathematically accessible with sufficient impulse magnitude; the V0 stone impulse (0.042) is sub-threshold-optimized. |
| 6× HARVEST + 1× REST prevents M formation (A_decays below 0.02) | **REST disrupts accumulation**: Confirms that memory formation requires uninterrupted harvest sequence. |
| No action sequence among tested produces D ≥ 0.05 or A < 0.01 ∧ M > 0.1 | **Structural inaccessibility**: Confirms that those pathways are outside the natural operating regime of scripted HARVEST/REST actions. |
| Learned policy sustains A > 0.02 for extended durations | **Learned policies could enable memory formation**: The theoretical framework supports it; the question is whether PPO/other learners can discover it. |

---

## Experiment Summary Matrix

| Experiment | Tests | Key Independent Variable | Key Dependent Variable | Falsification Threshold |
|------------|---------|-----------------------|----------------------|----------------------|
| **A** — Substrate Intervention | C1, C2 | Agent A's action sequence (1×, 5×, 6× HARVEST variants) | TC difference = $O_B(\text{treatment}) - O_B(\text{control})$ | $|TC\_diff| < 0.0001$ for all conditions including 6× HARVEST |
| **B** — Delayed Response | C1, C2 | Delay τ between Agent A departure and Agent B encounter | TC difference as function of τ | TC difference ≈ 0 for all τ including τ = 0 |
| **C** — Causal Ablation | C2 (necessity) | Mechanism ablation (M-blocked, D-disabled, S-disabled) | TC difference per ablation condition | Ablation changes TC difference from ≈ 0 to ≠ 0 |
| **D** — Spatial-Temporal Persistence | C1, C2 | Spatial distance d and delay τ | TC difference per (d, τ) combination | TC difference > 0.0001 for any (d, τ) with d ≥ 2 or τ ≥ 50 |
| **E** — Natural Reachability | C1 (persistence feasibility) | Action sequence variant | Resulting A, M, D, S values; threshold conditions | 6× HARVEST does not produce A_pre > 0.02; no sequence produces D ≥ 0.05 or A < 0.01 ∧ M > 0.1 |

**Mechanism must demonstrate causal substrate-mediated influence** ( Experiments A–B showing TC difference > 0.0001 under some condition) **before any learning experiment is justified**.

---

## Post-Experiment Classification

After conducting these experiments, the mechanism's status is classified as:

| Outcome | Classification | Meaning |
|---------|---------------|---------|
| **Outcome A** | Mechanism validated | Causal substrate-mediated influence demonstrated under some experimentally controlled condition. Warrants investigation of whether agents learn to exploit it. |
| **Outcome B** | Mechanisms present but ineffective | Mechanisms exist in the theory but produce no measurable cross-agent influence under any tested condition. Limitations are structural or operating-regime dependent. |
| **Outcome C** | Structural disconnection | Theoretical couplings exist but are missing or disabled; or the substrate architecture cannot mediate the required influence. |
| **Outcome D** | Experimental validity unresolved | Insufficient evidence to classify; more experiments needed. |

**No outcome justifies V1 automatically**. V1 is justified only when a candidate demonstrates all 10 criteria from the Milestone 9 requirements (theoretical legitimacy, falsifiable prediction, measurable cross-agent causal influence, meaningful persistence, information utility, actionability, successful causal ablation, natural state reachability, reproducibility, scientific integrity).
